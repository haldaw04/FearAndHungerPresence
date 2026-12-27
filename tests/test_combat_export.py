import shutil
import subprocess
import unittest
from pathlib import Path


class ExporterTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_combat_exporter(self):
        subprocess.run(["node", str(Path(__file__).with_suffix(".js"))], check=True)
