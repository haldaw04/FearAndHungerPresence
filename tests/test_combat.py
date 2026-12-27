import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import companion


class CombatTests(unittest.TestCase):
    def test_small_portrait_and_distinct_enemies(self):
        parts = [{"name": "torso", "hp": 90, "max_hp": 100},
                 {"name": "head", "hp": 20, "max_hp": 30}]
        combat = {"portrait_name": "Jaggedjaw",
                  "enemies": [{"name": "Jaggedjaw", "parts": parts},
                              {"name": "Jaggedjaw", "parts": parts}]}
        activity = companion.activity_for({"game_state": "In combat", "combat": combat})
        self.assertEqual(activity["assets"]["small_image"], "hound")
        tooltip = activity["assets"]["small_text"]
        self.assertIn("Jaggedjaw #1", tooltip)
        self.assertIn("Jaggedjaw #2", tooltip)
        self.assertIn("torso", tooltip)
        self.assertLessEqual(len(tooltip), 128)
        outside = companion.activity_for({"game_state": "Exploring", "combat": combat})
        self.assertNotIn("small_image", outside["assets"])

    def test_single_enemy_shows_parts(self):
        tooltip = companion.combat_tooltip([{"name": "Jaggedjaw", "parts": [
            {"name": "torso", "hp": 90, "max_hp": 100},
            {"name": "head", "hp": 20, "max_hp": 30}]}])
        self.assertIn("torso 90/100", tooltip)
        self.assertIn("head 20/30", tooltip)

    def test_long_tooltip_is_bounded(self):
        enemies = [{"name": "Cavemother", "parts": [
            {"name": "right wing", "hp": 100, "max_hp": 120}] * 20},
            {"name": "Cavegnome", "parts": [{"name": "Body", "hp": 20, "max_hp": 30}]}]
        tooltip = companion.combat_tooltip(enemies)
        self.assertLessEqual(len(tooltip), 128)
        self.assertIn("Cavemother", tooltip)
        self.assertIn("Cavegnome", tooltip)
        self.assertIn("100/120", tooltip)

    def test_night_lurch_with_brain_flower(self):
        enemies = [
            {"name": "Night lurch", "parts": [
                {"name": name, "hp": 20, "max_hp": 20}
                for name in ("torso", "head", "left arm", "right arm", "left leg", "right leg", "horn")
            ]},
            {"name": "Brain flower", "parts": [{"name": "Body", "hp": 10, "max_hp": 10}]}
        ]
        tooltip = companion.combat_tooltip(enemies, 0)
        self.assertIn("torso 20/20", tooltip)
        self.assertIn("head 20/20", tooltip)
        self.assertIn("Brain flower", tooltip)
        self.assertLessEqual(len(tooltip), 128)

    def test_unknown_enemy_uses_cover(self):
        activity = companion.activity_for({"game_state": "In combat",
            "combat": {"portrait_name": "Unknown", "enemies": []}})
        self.assertEqual(activity["assets"]["small_image"], "funger_cover")


if __name__ == "__main__":
    unittest.main()
