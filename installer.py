"""Install the exporter into an RPG Maker MV game."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sys


def resource(name):
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


def find_webroot(game):
    game = game.expanduser().resolve()
    candidates = (game / "www", game, game / "Contents/Resources/app.nw/www",
                  game / "Contents/Resources/app.nw")
    for root in candidates:
        if (root / "js/plugins.js").is_file():
            return root
    raise SystemExit("Cannot find js/plugins.js. Supply the game folder or its www folder.")


def replace(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".fhp-tmp")
    temp.write_text(content, encoding="utf-8")
    if path.exists():
        shutil.copymode(path, temp)
    os.replace(temp, path)


def install(game, command, proton=False):
    if proton and sys.platform != "linux":
        raise SystemExit("Proton setup must be run on Linux.")
    root = find_webroot(game)
    registry = root / "js/plugins.js"
    plugin = root / "js/plugins/FearHungerPresence.js"
    config = root / "fhp-config.json"
    text = registry.read_text(encoding="utf-8")
    try:
        start = text.index("[", text.index("var $plugins"))
        entries, length = json.JSONDecoder().raw_decode(text[start:])
    except (ValueError, json.JSONDecodeError):
        raise SystemExit("The plugin registry is not a supported RPG Maker MV registry.")
    if not isinstance(entries, list):
        raise SystemExit("Invalid plugin registry.")
    found = [p for p in entries if isinstance(p, dict) and p.get("name") == "FearHungerPresence"]
    if not found:
        entry = {"name": "FearHungerPresence", "status": True,
                 "description": "Live Discord Rich Presence exporter", "parameters": {}}
        pos = start + length - 1
        text = text[:pos] + ("," if entries else "") + "\n" + json.dumps(entry) + "\n" + text[pos:]
    elif not found[0].get("status"):
        found[0]["status"] = True
        text = text[:start] + json.dumps(entries, ensure_ascii=False, indent=2) + text[start + length:]

    backup = root / ".fhp-backups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True)
    for path, name in ((registry, "plugins.js"), (plugin, "FearHungerPresence.js"), (config, "fhp-config.json")):
        if path.exists():
            shutil.copy2(path, backup / name)
    replace(plugin, resource("FearHungerPresence.js").read_text(encoding="utf-8"))
    replace(config, json.dumps({"autostart": not proton, "command": command}, indent=2) + "\n")
    replace(registry, text)
    print("Installed exporter in", root)
    print("Backup:", backup)
    if proton:
        state = root / "save/fear-hunger-presence.json"
        print("Set these Steam Launch Options for the game once")
        print(shlex.join(command + ["--launch", "--state-file", str(state), "--"]) + " %command%")
    else:
        print("The companion will start automatically when the game opens.")
