"""Package a standalone build for distribution."""
from pathlib import Path
import shutil
import sys

label, arch = sys.argv[1:3]
binary = Path("dist") / ("fearhunger-presence.exe" if sys.platform == "win32" else "fearhunger-presence")
folder = Path("package") / f"fearhunger-presence-{label}-{arch}"
folder.mkdir(parents=True, exist_ok=True)
shutil.copy2(binary, folder / binary.name)
shutil.copy2("README.md", folder / "README.md")
shutil.make_archive(str(folder), "zip", root_dir=folder)
