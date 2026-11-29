//go:build windows

package main

import (
	"errors"
	"fmt"
	"io"
	"os"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

// readPolicyKey reads HKLM\<path> from the 64-bit registry view, with its
// AllowedImages and ManagedInstall subkeys. Only the machine hive counts.
func readPolicyKey(path string) (rawPolicyKey, bool, error) {
	root, present, err := readPolicyKeyValues(path)
	if err != nil || !present {
		return rawPolicyKey{}, present, err
	}
	root.Subkeys = map[string]rawPolicyKey{}
	for _, name := range []string{policyAllowedImages, policyManagedInstall} {
		sub, ok, err := readPolicyKeyValues(path + `\` + name)
		if err != nil {
			return rawPolicyKey{}, true, err
		}
		if ok {
			root.Subkeys[name] = sub
		}
	}
	return root, true, nil
}

func readPolicyKeyValues(path string) (rawPolicyKey, bool, error) {
	k, err := registry.OpenKey(registry.LOCAL_MACHINE, path, registry.QUERY_VALUE|registry.WOW64_64KEY)
	if errors.Is(err, registry.ErrNotExist) {
		return rawPolicyKey{}, false, nil
	}
	if err != nil {
		return rawPolicyKey{}, false, err
	}
	defer k.Close()
	names, err := k.ReadValueNames(0)
	if err != nil {
		return rawPolicyKey{}, true, err
	}
	values := make(map[string]rawPolicyValue, len(names))
	for _, name := range names {
		_, kind, err := k.GetValue(name, nil)
		if err != nil {
			return rawPolicyKey{}, true, fmt.Errorf("%s: %w", name, err)
		}
		switch kind {
		case registry.DWORD:
			v, _, err := k.GetIntegerValue(name)
			if err != nil {
				return rawPolicyKey{}, true, fmt.Errorf("%s: %w", name, err)
			}
			values[name] = rawPolicyValue{Kind: policyValueDWord, DWord: uint32(v)}
		case registry.SZ, registry.EXPAND_SZ:
			// Not expanded: an image ref or a path is taken as written.
			s, _, err := k.GetStringValue(name)
			if err != nil {
				return rawPolicyKey{}, true, fmt.Errorf("%s: %w", name, err)
			}
			values[name] = rawPolicyValue{Kind: policyValueString, Strings: []string{s}}
		case registry.MULTI_SZ:
			s, _, err := k.GetStringsValue(name)
			if err != nil {
				return rawPolicyKey{}, true, fmt.Errorf("%s: %w", name, err)
			}
			values[name] = rawPolicyValue{Kind: policyValueMultiString, Strings: s}
		default:
			values[name] = rawPolicyValue{Kind: policyValueOther}
		}
	}
	return rawPolicyKey{Values: values}, true, nil
}

// readProtectedPasswordFile reads the first line of PasswordFile through
// one handle, after it checked that handle's owner and DACL: only SYSTEM and
// Administrators may read the file. The check and the read use the same open
// file, so a swapped path cannot slip a different file in between.
func readProtectedPasswordFile(path string) (string, error) {
	p, err := windows.UTF16PtrFromString(path)
	if err != nil {
		return "", err
	}
	h, err := windows.CreateFile(p, windows.GENERIC_READ|windows.READ_CONTROL, windows.FILE_SHARE_READ, nil,
		windows.OPEN_EXISTING, windows.FILE_FLAG_OPEN_REPARSE_POINT, 0)
	if err != nil {
		return "", fmt.Errorf("open password file: %w", err)
	}
	file := os.NewFile(uintptr(h), path)
	defer file.Close()
	var info windows.ByHandleFileInformation
	if err := windows.GetFileInformationByHandle(h, &info); err != nil {
		return "", err
	}
	if info.FileAttributes&(windows.FILE_ATTRIBUTE_REPARSE_POINT|windows.FILE_ATTRIBUTE_DIRECTORY) != 0 {
		return "", fmt.Errorf("the password file must be a plain file, not a link or a folder")
	}
	sd, err := windows.GetSecurityInfo(h, windows.SE_FILE_OBJECT, windows.OWNER_SECURITY_INFORMATION|windows.DACL_SECURITY_INFORMATION)
	if err != nil {
		return "", err
	}
	owner, _, err := sd.Owner()
	if err != nil {
		return "", err
	}
	acl, _, err := sd.DACL()
	if err != nil {
		return "", err
	}
	var aces []passwordFileACE
	if acl != nil {
		for i := uint32(0); i < uint32(acl.AceCount); i++ {
			var ace *windows.ACCESS_ALLOWED_ACE
			if err := windows.GetAce(acl, i, &ace); err != nil {
				return "", err
			}
			entry := passwordFileACE{
				Type:        ace.Header.AceType,
				InheritOnly: ace.Header.AceFlags&windows.INHERIT_ONLY_ACE != 0,
				Mask:        uint32(ace.Mask),
			}
			if entry.Type == windows.ACCESS_ALLOWED_ACE_TYPE || entry.Type == windows.ACCESS_DENIED_ACE_TYPE {
				entry.SID = (*windows.SID)(unsafe.Pointer(&ace.SidStart)).String()
			}
			aces = append(aces, entry)
		}
	}
	if err := checkPasswordFileACL(owner.String(), acl != nil, aces); err != nil {
		return "", err
	}
	data, err := io.ReadAll(io.LimitReader(file, maxPasswordFileBytes+1))
	if err != nil {
		return "", err
	}
	return firstPasswordLine(data)
}

// installerAccountCheck is checkSystem's account half, read-only: the engine
// runs elevated, as the signed-in desktop user (profiles.go). SYSTEM, a
// service account or another administrator's credentials are refused, so
// the right Windows profile is the one migrated.
func installerAccountCheck() (string, error) {
	if !isAdmin() {
		return reasonInstallerNotElevated, fmt.Errorf("%s must run with administrator rights", productName())
	}
	if _, err := verifiedPrimaryUsername(); err != nil {
		return reasonInstallerAccount, err
	}
	return "", nil
}
