"""Regression tests for the Update Centre's UAC/exit/progress sequence."""
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "update_centre.py"


class UpdateHandoffSequenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")

    def test_progress_window_is_shown_only_after_erp_process_exits(self):
        wait = self.source.index("while(Get-Process -Id $ownerPid")
        show = self.source.index('$f.Show(); $f.Refresh()', wait)
        self.assertLess(wait, show)

    def test_indeterminate_activity_starts_after_erp_exit_and_determinate_progress_after_backup(self):
        wait = self.source.index("while(Get-Process -Id $ownerPid")
        show = self.source.index('$bar.Style="Marquee"', wait)
        backup = self.source.index('Creating and verifying recovery point...', show)
        determinate = self.source.index('$bar.Style="Continuous"', backup)
        file_loop = self.source.index('$n=0;foreach($x in $items)', determinate)
        self.assertLess(wait, show)
        self.assertLess(show, backup)
        self.assertLess(backup, determinate)
        self.assertLess(determinate, file_loop)

    def test_update_centre_explains_that_progress_waits_for_approval_and_exit(self):
        self.assertIn("Waiting for Windows Administrator approval", self.source)
        self.assertIn("progress begins only after it exits", self.source)


if __name__ == "__main__":
    unittest.main()
