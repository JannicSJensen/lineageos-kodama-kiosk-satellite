import hashlib
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prepare", ROOT / "prepare.py")
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.kukui = root / "kukui"
        self.kukui.mkdir()
        original = self.kukui / "device/google/kukui/lineage_kukui.mk"
        original.parent.mkdir(parents=True)
        original.write_text("PRODUCT_NAME := lineage_kukui\n")
        for args in (
            ("init", "-q"),
            ("add", "."),
            ("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
             "commit", "-qm", "fixture"),
        ):
            subprocess.run(["git", "-C", str(self.kukui), *args], check=True)
        revision = subprocess.check_output(
            ["git", "-C", str(self.kukui), "rev-parse", "HEAD"], text=True
        ).strip()
        self.apk = root / "kiosk.apk"
        self.apk.write_bytes(b"test apk")
        self.lineage = root / "lineage"
        self.product = self.lineage / "device/google/kukui/lineage_kukui.mk"
        self.product.parent.mkdir(parents=True)
        self.product.symlink_to(original)
        audio = self.lineage / "hardware/interfaces/audio/aidl/default/include/core-impl/KukuiMixer.h"
        audio.parent.mkdir(parents=True)
        audio.touch()
        self.revision_patch = patch.object(prepare, "KUKUI_REVISION", revision)
        self.apk_patch = patch.object(
            prepare, "APK_SHA256", hashlib.sha256(b"test apk").hexdigest()
        )
        self.revision_patch.start()
        self.apk_patch.start()
        self.addCleanup(self.revision_patch.stop)
        self.addCleanup(self.apk_patch.stop)

    def stage(self):
        prepare.stage(self.lineage, self.kukui, self.apk)

    def test_stages_once_without_editing_upstream_and_can_rerun(self):
        original = self.product.resolve()
        self.stage()
        self.assertFalse(self.product.is_symlink())
        self.assertEqual(self.product.read_text(), original.read_text() + prepare.INCLUDE)
        self.assertEqual((self.lineage / "vendor/kodama-ks/kiosk-satellite.apk").read_bytes(),
                         b"test apk")
        self.stage()
        self.assertEqual(self.product.read_text().count(prepare.INCLUDE), 1)

    def test_rejects_wrong_apk_before_changing_tree(self):
        self.apk.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.stage()
        self.assertTrue(self.product.is_symlink())
        self.assertFalse((self.lineage / "vendor/kodama-ks").exists())

    def test_rejects_unknown_vendor_without_replacing_product(self):
        vendor = self.lineage / "vendor/kodama-ks"
        vendor.mkdir(parents=True)
        (vendor / "keep").write_text("mine")
        with self.assertRaisesRegex(ValueError, "unexpected contents"):
            self.stage()
        self.assertEqual((vendor / "keep").read_text(), "mine")
        self.assertTrue(self.product.is_symlink())

    def test_rejects_modified_staged_product(self):
        self.stage()
        self.product.write_text("user changes")
        with self.assertRaisesRegex(ValueError, "expected upstream link"):
            self.stage()
        self.assertEqual(self.product.read_text(), "user changes")

    def test_rejects_modified_staged_overlay(self):
        self.stage()
        overlay = self.lineage / "vendor/kodama-ks/kiosk.mk"
        overlay.write_text("user changes")
        with self.assertRaisesRegex(ValueError, "differs"):
            self.stage()
        self.assertEqual(overlay.read_text(), "user changes")

    def test_rejects_tracked_upstream_changes_and_missing_patch(self):
        source = self.product.resolve()
        source.write_text("changed")
        with self.assertRaisesRegex(ValueError, "tracked modifications"):
            self.stage()
        source.write_text("PRODUCT_NAME := lineage_kukui\n")
        audio = self.lineage / "hardware/interfaces/audio/aidl/default/include/core-impl/KukuiMixer.h"
        audio.unlink()
        with self.assertRaisesRegex(ValueError, "patches are not applied"):
            self.stage()
        self.assertTrue(self.product.is_symlink())


if __name__ == "__main__":
    unittest.main()
