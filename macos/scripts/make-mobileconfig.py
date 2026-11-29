#!/usr/bin/env python3
"""Write a sample managed-preferences profile for the macOS app.

  python3 scripts/make-mobileconfig.py > sample.mobileconfig
  python3 scripts/make-mobileconfig.py --format plist > settings.plist
  python3 scripts/make-mobileconfig.py --out sample.mobileconfig

The app reads its policy from managed preferences in its own domain, the
bundle ID (`appId` in ../brand/brand.json). This script reads that brand file,
so a fork gets a profile for its own domain.

--format mobileconfig (default): a configuration profile with one payload
whose PayloadType is the app's domain. Upload it to an MDM that accepts
custom profiles, or install it on a test Mac.
--format plist: only the keys, for an MDM that asks for a preference domain
and a property list (Jamf Pro "Application & Custom Settings", Intune
"Preference file").

Every key carries a comment and a neutral value: nothing is turned off and
no image is restricted. Edit the values before you deploy the profile.
docs/managed-preferences.md describes each key.
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT.parent / "brand" / "brand.json"
CATALOG = ROOT / "macos-app" / "Bootsahi" / "Sources" / "Bootsahi" / "Resources" / "catalog.json"

HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
    '<plist version="1.0">\n'
)

# (key, comment lines, neutral value as plist XML). The names and meanings
# match the Windows Group Policy templates.
KEYS = (
    ("DisableMigrate", (
        "Boolean. <true/> turns off the \"install on this Mac\" mode.",
        "The app shows the choice as \"Turned off by your organization.\"",
    ), "<false/>"),
    ("DisableWriteMedia", (
        "Boolean. <true/> turns off \"Write a USB installer\" and refuses",
        "links that open it. With both keys <true/>, the app shows only a",
        "screen that says your organization turned it off.",
    ), "<false/>"),
    ("AllowedImages", (
        "Array of strings: catalog IDs or exact image references.",
        "Empty: no restriction. Otherwise the app offers only these images.",
        "Example: <string>{id}</string> or <string>{ref}</string>",
    ), "<array/>"),
    ("DefaultImage", (
        "String: the catalog ID to preselect. Empty: no preselection.",
        "The app ignores an image that AllowedImages does not allow.",
        "Example: <string>{id}</string>",
    ), "<string></string>"),
)


class ProfileError(Exception):
    pass


def load_brand(path: Path = BRAND) -> dict:
    brand = json.loads(path.read_text())
    for field in ("appId", "productName"):
        if not isinstance(brand.get(field), str) or not brand[field]:
            raise ProfileError(f"{path}: missing {field}")
    return brand


def example_image(path: Path = CATALOG) -> tuple[str, str]:
    """(catalog ID, image reference) of the first bundled entry, for comments."""
    entries = json.loads(path.read_text())["entries"]
    if not entries:
        raise ProfileError(f"{path}: no entries")
    return entries[0]["id"], entries[0]["imgref"]


def stable_uuid(app_id: str, part: str) -> str:
    """The same UUID on every run, so a new profile replaces the old one."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{part}.managed-preferences.{app_id}")).upper()


def comment(text: str) -> str:
    if "--" in text:
        raise ProfileError(f"an XML comment cannot hold '--': {text!r}")
    return f"<!-- {text} -->"


def keys_xml(example: tuple[str, str], indent: str) -> list[str]:
    image_id, ref = example
    lines: list[str] = []
    for key, notes, value in KEYS:
        lines += [indent + comment(n.format(id=image_id, ref=ref)) for n in notes]
        lines += [f"{indent}<key>{key}</key>", f"{indent}{value}"]
    return lines


def render_plist(example: tuple[str, str]) -> str:
    lines = ["<dict>", *keys_xml(example, "\t"), "</dict>"]
    return HEADER + "\n".join(lines) + "\n</plist>\n"


def render_mobileconfig(brand: dict, example: tuple[str, str]) -> str:
    app_id, name = brand["appId"], escape(brand["productName"])

    def entry(key: str, value: str, indent: str) -> list[str]:
        return [f"{indent}<key>{key}</key>", f"{indent}{value}"]

    payload = [
        "\t\t<dict>",
        *entry("PayloadType", f"<string>{escape(app_id)}</string>", "\t\t\t"),
        *entry("PayloadIdentifier", f"<string>{escape(app_id)}.managed-preferences.settings</string>", "\t\t\t"),
        *entry("PayloadUUID", f"<string>{stable_uuid(app_id, 'settings')}</string>", "\t\t\t"),
        *entry("PayloadVersion", "<integer>1</integer>", "\t\t\t"),
        *entry("PayloadDisplayName", f"<string>{name} settings</string>", "\t\t\t"),
        *keys_xml(example, "\t\t\t"),
        "\t\t</dict>",
    ]
    lines = [
        "<dict>",
        "\t" + comment(f"Sample profile for {name}. Edit the values before you deploy it."),
        "\t<key>PayloadContent</key>",
        "\t<array>",
        *payload,
        "\t</array>",
        *entry("PayloadDisplayName", f"<string>{name}</string>", "\t"),
        *entry("PayloadDescription", f"<string>Managed preferences for {name}.</string>", "\t"),
        *entry("PayloadIdentifier", f"<string>{escape(app_id)}.managed-preferences</string>", "\t"),
        *entry("PayloadScope", "<string>System</string>", "\t"),
        *entry("PayloadType", "<string>Configuration</string>", "\t"),
        *entry("PayloadUUID", f"<string>{stable_uuid(app_id, 'profile')}</string>", "\t"),
        *entry("PayloadVersion", "<integer>1</integer>", "\t"),
        "</dict>",
    ]
    return HEADER + "\n".join(lines) + "\n</plist>\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--format", choices=("mobileconfig", "plist"), default="mobileconfig")
    parser.add_argument("--out", type=Path, help="output file (default: standard output)")
    args = parser.parse_args(argv[1:])
    try:
        example = example_image()
        text = (render_mobileconfig(load_brand(), example) if args.format == "mobileconfig"
                else render_plist(example))
    except (ProfileError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    if args.out:
        args.out.write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
