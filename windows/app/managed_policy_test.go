package main

import (
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"
)

func dword(v uint32) rawPolicyValue { return rawPolicyValue{Kind: policyValueDWord, DWord: v} }
func sz(v string) rawPolicyValue {
	return rawPolicyValue{Kind: policyValueString, Strings: []string{v}}
}

// stubManagedPolicy stands in an effective policy for one test.
func stubManagedPolicy(t *testing.T, m ManagedPolicy, err error) {
	t.Helper()
	previous := managedPolicyReader
	managedPolicyReader = func() (ManagedPolicy, error) { return m, err }
	t.Cleanup(func() { managedPolicyReader = previous })
}

var policyTestCatalog = []Image{
	{ID: "bluefin", Name: "Bluefin", ImageRef: "ghcr.io/ublue-os/bluefin:stable", Status: "green"},
	{ID: "dakota", Name: "Dakota", ImageRef: "ghcr.io/projectbluefin/dakota:latest", Status: "green"},
	{ID: "aurora", Name: "Aurora", ImageRef: "ghcr.io/ublue-os/aurora:stable", Status: "green"},
}

func TestLoadManagedPolicyReadsTheBrandKeyAndAbsentMeansNone(t *testing.T) {
	var asked string
	m, err := loadManagedPolicy(func(path string) (rawPolicyKey, bool, error) {
		asked = path
		return rawPolicyKey{}, false, nil
	}, `TunaOS\MediaWriter`)
	if err != nil {
		t.Fatal(err)
	}
	if asked != `SOFTWARE\Policies\TunaOS\MediaWriter` || m.Source != `HKLM\SOFTWARE\Policies\TunaOS\MediaWriter` {
		t.Fatalf("read %q, source %q", asked, m.Source)
	}
	if m.Present || m.DisableMigrate || m.restrictsImages() || m.DiskSizeGB != 0 || m.ManagedInstall.RebootPolicy != "defer" {
		t.Fatalf("absent key produced a policy: %+v", m)
	}
	data, _ := json.Marshal(m)
	if !strings.Contains(string(data), `"allowedImages":[]`) || !strings.Contains(string(data), `"invalid":[]`) {
		t.Fatalf("lists must never be null on the wire: %s", data)
	}
}

func TestLoadManagedPolicyReportsAnUnreadableKey(t *testing.T) {
	_, err := loadManagedPolicy(func(string) (rawPolicyKey, bool, error) {
		return rawPolicyKey{}, true, errors.New("access denied")
	}, "wootc")
	if err == nil || !strings.Contains(err.Error(), "access denied") {
		t.Fatalf("err = %v", err)
	}
}

func TestParseManagedPolicyReadsEveryValueCaseInsensitively(t *testing.T) {
	raw := rawPolicyKey{
		Values: map[string]rawPolicyValue{
			"disablemigrate":    dword(1),
			"DisableWriteMedia": dword(7),
			"DefaultImage":      sz(" dakota "),
			"DiskSizeGB":        dword(64),
		},
		Subkeys: map[string]rawPolicyKey{
			"allowedimages": {Values: map[string]rawPolicyValue{
				"2": sz("dakota"),
				"1": sz("bluefin"),
				"3": {Kind: policyValueMultiString, Strings: []string{"ghcr.io/x/y:1", "bluefin", ""}},
			}},
			"ManagedInstall": {Values: map[string]rawPolicyValue{
				"Enabled": dword(1), "Image": sz("dakota"), "Username": sz("alice"),
				"Hostname": sz("desk-1"), "PasswordFile": sz(`C:\ProgramData\Org\pw.txt`), "RebootPolicy": sz("NOW"),
			}},
		},
	}
	got := parseManagedPolicy("wootc", raw, true)
	want := ManagedPolicy{
		Source: `HKLM\SOFTWARE\Policies\wootc`, Present: true, DisableMigrate: true, DisableWriteMedia: true,
		AllowedImages: []string{"bluefin", "dakota", "ghcr.io/x/y:1"}, DefaultImage: "dakota", DiskSizeGB: 64,
		ManagedInstall: ManagedInstallPolicy{Enabled: true, Image: "dakota", Username: "alice", Hostname: "desk-1",
			PasswordFile: `C:\ProgramData\Org\pw.txt`, RebootPolicy: "now"},
		Invalid: []string{}, imagesListed: true,
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("policy =\n%+v\nwant\n%+v", got, want)
	}
}

func TestParseManagedPolicyIgnoresWrongTypesAndRanges(t *testing.T) {
	raw := rawPolicyKey{
		Values: map[string]rawPolicyValue{
			"DisableMigrate": sz("1"),
			"DiskSizeGB":     dword(4096),
		},
		Subkeys: map[string]rawPolicyKey{
			"AllowedImages": {Values: map[string]rawPolicyValue{"a": dword(1)}},
			"ManagedInstall": {Values: map[string]rawPolicyValue{
				"PasswordFile": sz(`relative\pw.txt`), "RebootPolicy": sz("later"),
			}},
		},
	}
	got := parseManagedPolicy("wootc", raw, true)
	if got.DisableMigrate || got.DiskSizeGB != 0 || got.ManagedInstall.PasswordFile != "" || got.ManagedInstall.RebootPolicy != "defer" {
		t.Fatalf("invalid values took effect: %+v", got)
	}
	// A malformed allow-list allows nothing rather than everything.
	if !got.restrictsImages() || got.allowsImage(Image{ID: "dakota", ImageRef: "ghcr.io/x/dakota:latest"}) {
		t.Fatalf("an all-malformed AllowedImages must allow no image: %+v", got)
	}
	want := []string{"DisableMigrate", "DiskSizeGB", `AllowedImages\a`, `ManagedInstall\PasswordFile`, `ManagedInstall\RebootPolicy`}
	if !reflect.DeepEqual(got.Invalid, want) {
		t.Fatalf("invalid = %v, want %v", got.Invalid, want)
	}
}

func TestManagedPolicyFiltersImagesByIDOrExactRef(t *testing.T) {
	m := ManagedPolicy{AllowedImages: []string{"dakota", "ghcr.io/ublue-os/aurora:stable"}}
	var ids []string
	for _, img := range m.filterImages(policyTestCatalog) {
		ids = append(ids, img.ID)
	}
	if !reflect.DeepEqual(ids, []string{"dakota", "aurora"}) {
		t.Fatalf("offered %v", ids)
	}
	if got := (ManagedPolicy{}).filterImages(policyTestCatalog); len(got) != len(policyTestCatalog) {
		t.Fatal("no AllowedImages must mean no restriction")
	}
	if !m.allowsRef("ghcr.io/projectbluefin/dakota:latest", policyTestCatalog) {
		t.Fatal("an allowed id must allow its ref")
	}
	if m.allowsRef("ghcr.io/ublue-os/bluefin:stable", policyTestCatalog) || m.allowsRef("ghcr.io/evil/custom:1", policyTestCatalog) {
		t.Fatal("refs outside AllowedImages must be refused")
	}
	if pol := m.applySupport(SupportPolicy{CustomImageAllowed: true}); pol.CustomImageAllowed {
		t.Fatal("AllowedImages must hide the custom image entry")
	}
}

func TestManagedPolicyGateInstall(t *testing.T) {
	cfg := InstallConfig{ImageRef: "ghcr.io/ublue-os/bluefin:stable", DiskSizeGB: 40}
	cases := []struct {
		name   string
		policy ManagedPolicy
		cfg    InstallConfig
		code   string
		size   int
	}{
		{"none", ManagedPolicy{}, cfg, "", 40},
		{"migrate-disabled", ManagedPolicy{DisableMigrate: true}, cfg, reasonPolicyMigrateDisabled, 0},
		{"image-not-allowed", ManagedPolicy{AllowedImages: []string{"dakota"}}, cfg, reasonPolicyImageNotAllowed, 0},
		{"image-allowed", ManagedPolicy{AllowedImages: []string{"bluefin"}}, cfg, "", 40},
		{"disk-size-other", ManagedPolicy{DiskSizeGB: 80}, cfg, reasonPolicyDiskSize, 0},
		{"disk-size-same", ManagedPolicy{DiskSizeGB: 40}, cfg, "", 40},
		{"disk-size-filled", ManagedPolicy{DiskSizeGB: 80}, InstallConfig{ImageRef: cfg.ImageRef}, "", 80},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			got, err := c.policy.gateInstall(c.cfg, policyTestCatalog)
			if policyReasonCode(err) != c.code || (c.code == "") != (err == nil) {
				t.Fatalf("err = %v, want code %q", err, c.code)
			}
			if err == nil && got.DiskSizeGB != c.size {
				t.Fatalf("disk size = %d, want %d", got.DiskSizeGB, c.size)
			}
		})
	}
	if migrateDisabledRefusal().Error() != "Turned off by your organization." {
		t.Fatal("DisableMigrate text is the shared contract")
	}
}

// The shell's StartInstall and native plan path run installPolicy.validate:
// policy refuses there before any probe of this computer.
func TestInstallPolicyRefusesByManagedPolicyBeforeProbing(t *testing.T) {
	probed := false
	policy := installPolicy{
		support:       SupportPolicy{ExperimentalImages: true, BitLockerSupported: true},
		systemInfo:    func() SystemInfo { probed = true; return SystemInfo{} },
		checkPlatform: func(InstallConfig) error { probed = true; return nil },
		checkSpace:    func(context.Context, InstallConfig) error { probed = true; return nil },
		profiles:      func(string, []ProfileAccount) ([]ProfileAccount, error) { return nil, nil },
		managed: func() (ManagedPolicy, error) {
			return ManagedPolicy{AllowedImages: []string{"dakota"}}, nil
		},
		policyCatalog: func() ([]Image, error) { return policyTestCatalog, nil },
	}
	_, err := policy.validate(context.Background(), InstallConfig{ImageRef: "ghcr.io/ublue-os/bluefin:stable", DiskSizeGB: 40})
	if policyReasonCode(err) != reasonPolicyImageNotAllowed || probed {
		t.Fatalf("err = %v, probed = %v", err, probed)
	}
	data, ok := policyErrorData(err).(map[string]string)
	if !ok || data["reasonCode"] != reasonPolicyImageNotAllowed {
		t.Fatalf("JSON-RPC data = %#v", policyErrorData(err))
	}

	policy.managed = func() (ManagedPolicy, error) { return ManagedPolicy{}, errors.New("unreadable") }
	if _, err := policy.validate(context.Background(), InstallConfig{ImageRef: "ghcr.io/ublue-os/bluefin:stable"}); policyReasonCode(err) != reasonPolicyUnreadable {
		t.Fatalf("an unreadable policy must refuse, got %v", err)
	}
}

func TestGetImagesHonoursAllowedImages(t *testing.T) {
	stubManagedPolicy(t, ManagedPolicy{AllowedImages: []string{"nothing-matches"}}, nil)
	images, err := imagesAt(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	if len(images) != 0 {
		t.Fatalf("AllowedImages offered %v", images)
	}
}

func TestGetManagedPolicyRPC(t *testing.T) {
	stubManagedPolicy(t, ManagedPolicy{Present: true, DisableWriteMedia: true, AllowedImages: []string{}, Invalid: []string{}}, nil)
	legacy := NewServer(&App{}, &synchronizedWriter{out: &strings.Builder{}})
	result, failure := legacy.dispatch(context.Background(), jsonrpcRequest{Method: "GetManagedPolicy"})
	if failure != nil || !result.(ManagedPolicy).DisableWriteMedia {
		t.Fatalf("result %+v failure %+v", result, failure)
	}
	if _, failure := legacy.dispatch(context.Background(), jsonrpcRequest{Method: "GetManagedPolicy", Params: json.RawMessage(`{}`)}); failure == nil || failure.Code != errCodeInvalidParams {
		t.Fatalf("parameters accepted: %+v", failure)
	}
	bare := NewAssessmentServer(&App{}, &synchronizedWriter{out: &strings.Builder{}})
	if _, failure := bare.dispatch(context.Background(), jsonrpcRequest{Method: "GetManagedPolicy"}); failure == nil || failure.Code != errCodeMethodNotFound {
		t.Fatalf("bare assessment session served policy: %+v", failure)
	}
	configured := newConfigurationAssessmentServer(&App{}, &synchronizedWriter{out: &strings.Builder{}},
		func(context.Context) (NativeConfigurationSnapshot, error) { return NativeConfigurationSnapshot{}, nil })
	if _, failure := configured.dispatch(context.Background(), jsonrpcRequest{Method: "GetManagedPolicy"}); failure != nil {
		t.Fatalf("configuration session refused policy: %+v", failure)
	}
}

func TestPolicyKeyComesFromTheCompiledBrand(t *testing.T) {
	previous := brandID
	t.Cleanup(func() { brandID = previous })
	for id, want := range map[string]string{
		"tunaos": `Bluefin\MediaWriter`, "wootc": "wootc", "bluefin": `Bluefin\Installer`,
		"aurora": `Aurora\Installer`, "bazzite": `Bazzite\Installer`, "no-such-brand": "wootc",
	} {
		brandID = id
		if got := policyKey(); got != want {
			t.Errorf("policyKey(%s) = %q, want %q", id, got, want)
		}
	}
	brandID = "tunaos"
	root := t.TempDir()
	writeTestFile(t, root+"/brand.json", `{"policyKey":"Evil\\Key"}`)
	if got := effectiveBrandingAt(root).PolicyKey; got != `Bluefin\MediaWriter` {
		t.Fatalf("a runtime overlay moved the policy key to %q", got)
	}
}
