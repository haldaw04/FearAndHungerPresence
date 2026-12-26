import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import companion


class MenuStatusTests(unittest.TestCase):
    def test_all_statuses_are_displayable(self):
        self.assertEqual(len(set(companion.MENU_STATUSES)), 7)
        for status in companion.MENU_STATUSES:
            with self.subTest(status=status):
                activity = companion.activity_for({"game_state": "Main menu"}, status)
                self.assertEqual(activity["state"], status)

    def test_status_stays_until_leaving_menu(self):
        menu = {"game_state": "Main menu"}
        with patch.object(companion.random, "choice", side_effect=[
            companion.MENU_STATUSES[1], companion.MENU_STATUSES[2]
        ]) as choose:
            status = companion.menu_status_for(menu, None)
            self.assertEqual(companion.menu_status_for(menu, status), status)
            choose.assert_called_once_with(companion.MENU_STATUSES)
            self.assertIsNone(companion.menu_status_for({"game_state": "Exploring"}, status))
            self.assertEqual(companion.menu_status_for(menu, None), companion.MENU_STATUSES[2])
            self.assertIsNone(companion.menu_status_for(None, status))


if __name__ == "__main__":
    unittest.main()
