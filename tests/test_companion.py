import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import companion
import installer

class CompanionTests(unittest.TestCase):
    def test_state_and_menu(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text(json.dumps({"active": True, "updated_at": time.time(), "game_state": "Main menu"}))
            activity = companion.activity_for(companion.read_state(path))
            self.assertEqual(activity["details"], "In Main Menu.")
            self.assertNotIn("small_image", activity["assets"])
            path.write_text(json.dumps({"active": True, "updated_at": 1}))
            self.assertIsNone(companion.read_state(path))

    def test_party_and_form(self):
        activity = companion.activity_for({"game_state": "Exploring", "protagonist_form": "Marriage",
            "party": [{"name": "Cahara", "hp": 80, "mind": 55}, {"name": "Marriage", "hp": 100, "mind": 90}]})
        self.assertEqual(activity["assets"]["large_image"], "marriage")
        self.assertIn("Mind 55", activity["assets"]["large_text"])
        self.assertIn("\n", activity["assets"]["large_text"])

    def test_install_and_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "www"
            (root / "js").mkdir(parents=True)
            registry = root / "js/plugins.js"
            registry.write_text("var $plugins = [];")
            installer.install(Path(directory), ["companion"])
            self.assertIn("FearHungerPresence", registry.read_text())
            self.assertTrue((root / "js/plugins/FearHungerPresence.js").exists())
            self.assertTrue(json.loads((root / "fhp-config.json").read_text())["autostart"])
            self.assertEqual(next((root / ".fhp-backups").glob("*/plugins.js")).read_text(), "var $plugins = [];")
            installer.install(Path(directory), ["companion"], proton=sys.platform == "linux")
            self.assertEqual(registry.read_text().count('"name": "FearHungerPresence"'), 1)

if __name__ == "__main__":
    unittest.main()
