#!/usr/bin/env python3
"""Tests for scripts/make-mobileconfig.py: the sample profile is a valid
property list for the brand's domain, and its keys are the ones the app reads.

  python3 scripts/test_make_mobileconfig.py
"""
import contextlib
import importlib.util
import io
import json
import plistlib
import re
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("make_mobileconfig", HERE / "make-mobileconfig.py")
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

BRAND = json.loads(mm.BRAND.read_text())
KEYS = {"DisableMigrate", "DisableWriteMedia", "AllowedImages", "DefaultImage"}
POLICY_SWIFT = HERE.parent / "macos-app" / "Bootsahi" / "Sources" / "Bootsahi" / "Models" / "ManagedPolicy.swift"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = mm.main(["make-mobileconfig.py", *args])
    return code, out.getvalue()


class MakeMobileconfig(unittest.TestCase):
    def test_profile_targets_the_brand_domain(self):
        code, text = run()
        self.assertEqual(code, 0)
        profile = plistlib.loads(text.encode())
        self.assertEqual(profile["PayloadType"], "Configuration")
        self.assertEqual(profile["PayloadScope"], "System")
        self.assertEqual(profile["PayloadDisplayName"], BRAND["productName"])
        [payload] = profile["PayloadContent"]
        self.assertEqual(payload["PayloadType"], BRAND["appId"])
        self.assertTrue(payload["PayloadIdentifier"].startswith(BRAND["appId"] + "."))
        self.assertNotEqual(payload["PayloadUUID"], profile["PayloadUUID"])

    def test_every_key_is_present_with_a_neutral_value(self):
        _, text = run()
        [payload] = plistlib.loads(text.encode())["PayloadContent"]
        self.assertEqual({k for k in payload if not k.startswith("Payload")}, KEYS)
        self.assertIs(payload["DisableMigrate"], False)
        self.assertIs(payload["DisableWriteMedia"], False)
        self.assertEqual(payload["AllowedImages"], [])
        self.assertEqual(payload["DefaultImage"], "")

    def test_plist_format_holds_only_the_keys(self):
        code, text = run("--format", "plist")
        self.assertEqual(code, 0)
        self.assertEqual(plistlib.loads(text.encode()),
                         {"DisableMigrate": False, "DisableWriteMedia": False,
                          "AllowedImages": [], "DefaultImage": ""})

    def test_every_key_is_commented_with_a_real_example(self):
        image_id, ref = mm.example_image()
        for fmt in ("mobileconfig", "plist"):
            _, text = run("--format", fmt)
            for key in KEYS:
                self.assertRegex(text, rf"<!-- [^\n]* -->\s*<key>{key}</key>", f"{fmt}: {key} has no comment")
            self.assertIn(f"<string>{image_id}</string>", text)
            self.assertIn(f"<string>{ref}</string>", text)

    def test_uuids_are_stable(self):
        self.assertEqual(run()[1], run()[1])
        self.assertRegex(mm.stable_uuid("a.b.c", "x"), r"^[0-9A-F-]{36}$")
        self.assertNotEqual(mm.stable_uuid("a.b.c", "x"), mm.stable_uuid("a.b.d", "x"))

    def test_brand_values_are_escaped(self):
        brand = dict(BRAND, productName="A & B <Writer>")
        profile = plistlib.loads(mm.render_mobileconfig(brand, ("x", "y")).encode())
        self.assertEqual(profile["PayloadDisplayName"], "A & B <Writer>")

    def test_brand_without_app_id_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brand.json"
            path.write_text(json.dumps({"productName": "X"}))
            with self.assertRaisesRegex(mm.ProfileError, "appId"):
                mm.load_brand(path)

    def test_out_writes_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sample.mobileconfig"
            code, printed = run("--out", str(out))
            self.assertEqual((code, printed), (0, ""))
            plistlib.loads(out.read_bytes())

    def test_keys_match_the_app(self):
        # ManagedPolicy.Key in the Swift app names the same four keys.
        swift = POLICY_SWIFT.read_text()
        names = set(re.findall(r'static let \w+ = "(\w+)"', swift))
        self.assertEqual(names & KEYS, KEYS)
        self.assertEqual({k for k, _, _ in mm.KEYS}, KEYS)


if __name__ == "__main__":
    unittest.main()
