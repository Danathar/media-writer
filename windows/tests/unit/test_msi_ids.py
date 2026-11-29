"""shell/packaging/msi/msi-ids.json: one stable set of MSI GUIDs per brand.

A changed UpgradeCode makes the next MSI install beside the old one instead
of upgrading it, so every value must stay its UUIDv5 derivation.
"""
import json
import unittest
import uuid
from pathlib import Path

WINDOWS = Path(__file__).resolve().parents[2]
IDS = WINDOWS / 'shell/packaging/msi/msi-ids.json'
SUFFIXES = {'upgradeCode': '', 'linkSchemeComponent': '/link-scheme', 'startMenuComponent': '/start-menu'}


class MsiIdTests(unittest.TestCase):
    def test_every_brand_has_its_derived_ids(self):
        record = json.loads(IDS.read_text(encoding='utf-8'))
        namespace = uuid.UUID(record['namespace'])
        brands = sorted(p.parent.name for p in (WINDOWS / 'app/branding').glob('*/brand.json'))
        self.assertEqual(sorted(record['brands']), brands)
        for brand in brands:
            for field, suffix in SUFFIXES.items():
                with self.subTest(brand=brand, field=field):
                    self.assertEqual(record['brands'][brand][field], str(uuid.uuid5(namespace, brand + suffix)))

    def test_ids_are_unique(self):
        record = json.loads(IDS.read_text(encoding='utf-8'))
        values = [v for ids in record['brands'].values() for v in ids.values()]
        self.assertEqual(len(values), len(set(values)))


if __name__ == '__main__':
    unittest.main()
