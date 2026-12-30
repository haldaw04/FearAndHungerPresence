#!/usr/bin/env python3
"""Local Discord Rich Presence companion for Fear & Hunger."""
import argparse
from collections import Counter
import contextlib
import errno
import json
import os
from pathlib import Path
import queue
import random
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import uuid
from enemy_assets import enemy_asset

APP_ID = "1585755495442948169"
STALE_SECONDS = 120
REFRESH_SECONDS = 60
MENU_STATUSES = (
    "Status: Pants have been shitten.",
    "Status: Preparing to lose 5 coin flips in a row",
    "Status: Breathing deep while it goes in slow",
    "Status: Staring at the title screen of doom and despair",
    "Status: Grieving over the run I just sold",
    "Status: Mentally preparing to be Chambara",
    "Status: A terrifying presence is approaching the dungeons (me)",
)
PORTRAITS = {"Cahara": "cahara", "D'arce": "d_arce", "Enki": "enki",
             "Ragnvaldr": "ragnvaldr", "Marriage": "marriage",
             "Abominable Marriage": "abominablemarriage"}


def read_state(path):
    try:
        if path.stat().st_size > 65536:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        age = time.time() - float(data.get("updated_at", 0))
        return data if data.get("active") and -60 <= age <= STALE_SECONDS else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def log_path(state_file):
    return state_file.with_name("fhp-presence.log")


def log_event(state_file, message):
    # Managed launches have no terminal. Keep a small local diagnostic log.
    path = log_path(state_file)
    try:
        if path.exists() and path.stat().st_size > 65536:
            path.replace(path.with_suffix(".log.1"))
        with path.open("a", encoding="utf-8") as output:
            output.write(time.strftime("%Y-%m-%d %H:%M:%S") + " " + message + "\n")
    except OSError:
        pass
    # Redirected Windows consoles can use a legacy code page.
    with contextlib.suppress(OSError, UnicodeError):
        print(message, flush=True)


def party_tooltip(party):
    members = [m for m in party if isinstance(m, dict) and m.get("name")] if isinstance(party, list) else []
    if not members:
        return "Fear & Hunger"

    def stat(m, key, maximum, full):
        value = m.get(key)
        if not isinstance(value, (int, float)):
            return "?"
        result = str(int(value))
        if full and isinstance(m.get(maximum), (int, float)):
            result += "/" + str(int(m[maximum]))
        return result

    for full, divider in ((True, " · "), (False, " · "), (False, " ")):
        rows = [str(m["name"]) + divider + "HP " + stat(m, "hp", "max_hp", full)
                + divider + "Mind " + stat(m, "mind", "max_mind", full) for m in members]
        result = "\n".join(rows)
        if len(result) <= 128:
            return result
    return "\n".join(rows)[:128]


def menu_status_for(data, previous):
    """Choose once on entering the title screen, and keep it until leaving."""
    if not data or data.get("game_state") != "Main menu":
        return None
    return previous if previous is not None else random.choice(MENU_STATUSES)


def combat_tooltip(enemies, portrait_index=0):
    """Fit distinct enemy and limb statistics into Discord's 128-character field."""
    if not isinstance(enemies, list):
        return ""
    enemies = [e for e in enemies if isinstance(e, dict) and e.get("name")]
    if not enemies:
        return ""
    counts = Counter(str(e["name"]) for e in enemies)
    seen = Counter()
    rows = []
    for enemy in enemies:
        name = str(enemy["name"])
        seen[name] += 1
        title = f"{name} #{seen[name]}" if counts[name] > 1 else name
        parts = []
        for part in enemy.get("parts", []) if isinstance(enemy.get("parts"), list) else []:
            if not isinstance(part, dict) or not part.get("name"):
                continue
            hp, maximum = part.get("hp"), part.get("max_hp")
            value = str(int(hp)) if isinstance(hp, (int, float)) else "?"
            value += "/" + (str(int(maximum)) if isinstance(maximum, (int, float)) else "?")
            parts.append((str(part["name"]), value))
        rows.append((title, parts))

    def render(compact=0):
        lines = []
        for title, parts in rows:
            fields = []
            for name, value in parts:
                if compact:
                    name = (name.replace("right ", "R ").replace("left ", "L ")
                            .replace("front ", "F ").replace("hind ", "H "))
                if compact == 2:
                    name = {"torso": "Tor", "head": "Hd", "Body": "Body",
                            "R arm": "R arm", "L arm": "L arm",
                            "R leg": "R leg", "L leg": "L leg"}.get(name, name)
                fields.append(f"{name} {value}")
            lines.append(title + (": " + ", ".join(fields) if fields else ""))
        return "\n".join(lines)

    full = render()
    if len(full) <= 128:
        return full
    for level in (1, 2):
        compact = render(level)
        if len(compact) <= 128:
            return compact
    # Keep every title where possible, then distribute remaining space across
    # enemies. Full, untruncated values remain in the local game-state file.
    original_count = sum(len(parts) for _, parts in rows)
    while True:
        omitted = original_count - sum(len(parts) for _, parts in rows)
        suffix = f"\n… +{omitted} parts" if omitted else ""
        result = render(2) + suffix
        if len(result) <= 128:
            return result
        candidates = [i for i, (_, parts) in enumerate(rows) if parts]
        if not candidates:
            break
        other = [i for i in candidates if i != portrait_index]
        index = max(other or candidates, key=lambda i: len(rows[i][1]))
        rows[index][1].pop()
    titles = []
    for title, _ in rows:
        candidate = "\n".join(titles + [title])
        remaining = len(rows) - len(titles) - 1
        if len(candidate + (f"\n… +{remaining} enemies" if remaining else "")) > 128:
            break
        titles.append(title)
    remaining = len(rows) - len(titles)
    return ("\n".join(titles) + (f"\n… +{remaining} enemies" if remaining else ""))[:128]


def activity_for(data, menu_status=None):
    if not data:
        return None
    state = str(data.get("game_state") or "In game")
    menu = state == "Main menu"
    over = state == "Game over"
    location = str(data.get("location") or "")
    form = str(data.get("protagonist_form") or "")
    protagonist = str(data.get("protagonist") or "")
    details = "In Main Menu." if menu else state + (": " + location if location else "")
    label = (menu_status or MENU_STATUSES[0]) if menu else (
        "Fear & Hunger" if over else form or protagonist or "Playing Fear & Hunger")
    if not menu and not over:
        count, maximum = data.get("party_current"), data.get("party_max")
        if isinstance(count, int) and isinstance(maximum, int) and count > 0:
            label += f" | Party {count}/{maximum}"
    image = "funger_cover" if menu or over else PORTRAITS.get(form or protagonist, "funger_cover")
    tooltip = "Fear & Hunger" if menu or over else party_tooltip(data.get("party"))
    result = {"name": "Fear & Hunger", "type": 0, "details": details[:128], "state": label[:128],
              "assets": {"large_image": image, "large_text": tooltip}}
    combat = data.get("combat")
    if state == "In combat" and isinstance(combat, dict):
        enemies = combat.get("enemies") or []
        first = enemies[0] if enemies and isinstance(enemies[0], dict) else {}
        key = enemy_asset(combat.get("portrait_name"), combat.get("portrait_battlers"))
        if not key and combat.get("portrait_name"):
            key = "funger_cover"
        if key:
            result["assets"]["small_image"] = key
            hover = combat_tooltip(combat.get("enemies"), combat.get("portrait_index", 0)) or str(combat.get("portrait_name"))
            result["assets"]["small_text"] = hover[:128]
    start = data.get("run_start")
    if not menu and not over and isinstance(start, (int, float)) and 0 < start <= time.time() + 60:
        result["timestamps"] = {"start": int(start)}
    return result


def ipc_paths():
    if sys.platform == "win32":
        return [rf"\\?\pipe\discord-ipc-{n}" for n in range(10)]
    dirs = [os.environ.get(k) for k in ("XDG_RUNTIME_DIR", "TMPDIR", "TMP", "TEMP")]
    dirs += [str(Path.home() / ".var/app/com.discordapp.Discord/xdg-run"), "/tmp"]
    return list(dict.fromkeys(str(Path(d) / f"discord-ipc-{n}")
                              for d in dirs if d for n in range(10)))


class WindowsPipeReader:
    """Read only available bytes so a synchronous pipe read cannot block writes."""

    def __init__(self, stream, closed):
        import ctypes
        from ctypes import wintypes
        import msvcrt

        self.stream = stream
        self.closed = closed
        self.handle = msvcrt.get_osfhandle(stream.fileno())
        self.ctypes = ctypes
        self.available_type = wintypes.DWORD
        self.peek = ctypes.WinDLL("kernel32", use_last_error=True).PeekNamedPipe
        self.peek.argtypes = (wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                              wintypes.LPDWORD, wintypes.LPDWORD, wintypes.LPDWORD)
        self.peek.restype = wintypes.BOOL

    def read(self, size):
        while not self.closed.is_set():
            available = self.available_type()
            if not self.peek(self.handle, None, 0, None, self.ctypes.byref(available), None):
                raise self.ctypes.WinError(self.ctypes.get_last_error())
            if available.value:
                return self.stream.read(min(size, available.value))
            self.closed.wait(0.02)
        raise EOFError()


class RPC:
    def __init__(self, stream, sock=None):
        self.stream, self.sock = stream, sock
        self.events = queue.Queue()
        self.write_lock = threading.Lock()
        self.closed = threading.Event()
        self.reader = WindowsPipeReader(stream, self.closed) if sys.platform == "win32" else stream

    @classmethod
    def connect(cls, client_id):
        for name in ipc_paths():
            sock = None
            try:
                if sys.platform == "win32":
                    stream = open(name, "r+b", buffering=0)
                else:
                    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    sock.settimeout(2)
                    sock.connect(name)
                    sock.settimeout(None)
                    stream = sock.makefile("rwb", buffering=0)
                rpc = cls(stream, sock)
                rpc.send(0, {"v": 1, "client_id": client_id})
                threading.Thread(target=rpc.receive, daemon=True).start()
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    try:
                        kind, message = rpc.events.get(timeout=max(0.01, deadline - time.monotonic()))
                    except queue.Empty:
                        break
                    if kind == "ready":
                        return rpc
                    if kind == "closed":
                        break
                rpc.close()
            except (OSError, ValueError):
                if sock:
                    sock.close()
        return None

    def send(self, opcode, payload):
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        frame = memoryview(struct.pack("<II", opcode, len(raw)) + raw)
        with self.write_lock:
            while frame:
                written = self.stream.write(frame)
                if not written:
                    raise OSError("Discord IPC write failed")
                frame = frame[written:]

    def read_exact(self, length):
        chunks = bytearray()
        while len(chunks) < length:
            part = self.reader.read(length - len(chunks))
            if not part:
                raise EOFError()
            chunks.extend(part)
        return bytes(chunks)

    def receive(self):
        try:
            while not self.closed.is_set():
                opcode, length = struct.unpack("<II", self.read_exact(8))
                if length > 1024 * 1024:
                    raise ValueError("Unexpected Discord IPC frame size")
                message = json.loads(self.read_exact(length))
                if not isinstance(message, dict):
                    raise ValueError("Unexpected Discord IPC response")
                if opcode == 3:
                    self.send(4, message)
                elif opcode == 2:
                    break
                elif opcode == 1:
                    if message.get("evt") == "READY":
                        self.events.put(("ready", message))
                    else:
                        self.events.put(("response", message))
        except (OSError, EOFError, ValueError, TypeError):
            pass
        finally:
            self.closed.set()
            self.events.put(("closed", None))

    def close(self):
        self.closed.set()
        if self.sock:
            with contextlib.suppress(OSError):
                self.sock.shutdown(socket.SHUT_RDWR)
        with contextlib.suppress(OSError):
            self.stream.close()
        if self.sock:
            self.sock.close()


@contextlib.contextmanager
def instance_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(str(path) + ".lock", "a+b")
    try:
        if sys.platform == "win32":
            import msvcrt
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise BlockingIOError(errno.EAGAIN, "Companion already running") from exc
                raise
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        handle.close()


def run_companion(args):
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    rpc = None
    last_sent = "null"
    published = False
    last_success = 0
    next_send = 0
    pending = None
    began = time.monotonic()
    seen_active = False
    inactive_since = None
    connection_status = None
    state_status = None
    returned_activity = None
    menu_status = None
    def report(message):
        log_event(args.state_file, message)
    try:
        while running:
            now = time.monotonic()
            if args.visibility_check and now - began >= 90:
                break
            data = read_state(args.state_file)
            menu_status = menu_status_for(data, menu_status)
            current_state = "Game state available." if data else "No fresh game state."
            if current_state != state_status:
                report(current_state)
                state_status = current_state
            if data:
                seen_active = True
                inactive_since = None
            elif inactive_since is None:
                inactive_since = now
            if args.managed and not data:
                if (seen_active and now - inactive_since > 5) or now - began > STALE_SECONDS:
                    break
            desired = ({"name": "Fear & Hunger", "type": 0, "details": "Presence visibility check",
                        "state": "Checking Discord activity sharing"}
                       if args.visibility_check else activity_for(data, menu_status))
            key = json.dumps(desired, sort_keys=True)
            if rpc and rpc.closed.is_set():
                rpc.close()
                rpc = None
                pending = None
                published = False
                connection_status = None
                report("Discord connection closed; reconnecting.")
            if rpc:
                while True:
                    try:
                        kind, response = rpc.events.get_nowait()
                    except queue.Empty:
                        break
                    if kind == "response" and pending and response.get("nonce") == pending[0]:
                        if response.get("evt") == "ERROR":
                            report("Discord rejected the presence update: " + str(response.get("data")))
                            next_send = now + 15
                        else:
                            last_sent = pending[1]
                            published = last_sent != "null"
                            last_success = now
                            if last_sent == "null":
                                report("Discord acknowledged clearing presence.")
                            else:
                                report("Discord acknowledged the presence update (local client).")
                                returned = response.get("data")
                                if isinstance(returned, dict):
                                    returned_assets = returned.get("assets")
                                    if isinstance(returned_assets, dict):
                                        report("Discord returned assets=" + json.dumps(returned_assets, ensure_ascii=False))
                                    identity = (returned.get("name"), returned.get("application_id"))
                                    if identity != returned_activity:
                                        report("Returned activity name=" + str(identity[0] or "unreported") +
                                               " application_id=" + str(identity[1] or "unreported"))
                                        returned_activity = identity
                        pending = None
                if pending and now - pending[2] > 15:
                    report("Discord did not acknowledge the update; reconnecting.")
                    rpc.close()
                    rpc = None
                    pending = None
                    next_send = now + 5
            if not rpc and now >= next_send:
                rpc = RPC.connect(args.client_id)
                next_send = time.monotonic() + 5
                last_sent = "null"
                published = False
                if rpc:
                    report("Connected to Discord.")
                    connection_status = "connected"
                elif connection_status != "unavailable":
                    report("Discord desktop IPC unavailable; retrying.")
                    connection_status = "unavailable"
            refresh = desired is not None and last_success and now - last_success >= REFRESH_SECONDS
            if rpc and not pending and (key != last_sent or refresh) and now >= next_send:
                nonce = str(uuid.uuid4())
                try:
                    if desired is not None:
                        report("Sending assets=" + json.dumps(desired.get("assets", {}), ensure_ascii=False))
                    rpc.send(1, {"cmd": "SET_ACTIVITY", "args": {"pid": os.getpid(),
                             "activity": desired}, "nonce": nonce})
                    if desired is not None:
                        published = True
                    pending = (nonce, key, now)
                    next_send = now + 5
                except OSError:
                    rpc.close()
                    rpc = None
                    next_send = now + 5
                    connection_status = None
                    report("Discord write failed; reconnecting.")
            time.sleep(0.5)
    finally:
        if rpc:
            if published:
                with contextlib.suppress(OSError):
                    rpc.send(1, {"cmd": "SET_ACTIVITY", "args": {"pid": os.getpid(), "activity": None},
                                 "nonce": str(uuid.uuid4())})
                time.sleep(0.2)
            rpc.close()


def executable_command():
    return [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).resolve())]


def launch_game(args):
    command = args.game_command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise SystemExit("Provide a game command after --.")
    child = subprocess.Popen(executable_command() + ["--state-file", str(args.state_file),
                             "--client-id", args.client_id, "--managed"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             start_new_session=(os.name == "posix"))
    try:
        return subprocess.call(command)
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def interactive_install():
    """Open the installer when a standalone build is launched without arguments."""
    import io
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
        root = tk.Tk()
        root.withdraw()
    except (ImportError, RuntimeError) as exc:
        print("Graphical installer unavailable. Use --install /path/to/game:", exc, file=sys.stderr)
        return 2
    except Exception as exc:
        print("Could not open the installer:", exc, file=sys.stderr)
        return 2
    try:
        folder = filedialog.askdirectory(title="Select your Fear & Hunger game folder", mustexist=True)
        if not folder:
            return 0
        proton = sys.platform == "linux" and messagebox.askyesno(
            "Steam and Proton", "Does this game run through Steam Proton?", parent=root)
        output = io.StringIO()
        try:
            from installer import install
            with contextlib.redirect_stdout(output):
                install(Path(folder), executable_command(), proton)
        except (SystemExit, OSError, ValueError) as exc:
            messagebox.showerror("Installation failed", str(exc), parent=root)
            return 1
        messagebox.showinfo("Installation complete", output.getvalue(), parent=root)
        return 0
    finally:
        root.destroy()


def main():
    if getattr(sys, "frozen", False) and len(sys.argv) == 1:
        return interactive_install()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-file", type=Path)
    parser.add_argument("--install", type=Path, help="Install into a game folder")
    parser.add_argument("--proton", action="store_true", help="Print Steam launch options for Linux/Proton")
    parser.add_argument("--diagnostics", action="store_true", help="Show recent local Discord connection messages")
    parser.add_argument("--visibility-check", action="store_true",
                        help="Show a minimal activity for 90 seconds, then clear it")
    parser.add_argument("--client-id", default=os.environ.get("FHP_CLIENT_ID", APP_ID))
    parser.add_argument("--managed", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--launch", action="store_true", help="Run a host game command, for Proton")
    parser.add_argument("game_command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not (args.client_id.isascii() and args.client_id.isdecimal()
            and 17 <= len(args.client_id) <= 20 and int(args.client_id) < 2**64):
        parser.error("--client-id must be the numeric Application ID from Discord Developer Portal; "
                     "omit it to use the built-in Fear & Hunger ID")
    if args.install:
        from installer import install
        install(args.install, executable_command(), args.proton)
        return 0
    if args.proton:
        parser.error("--proton requires --install")
    if not args.state_file:
        parser.error("--state-file or --install is required")
    args.state_file = args.state_file.expanduser().resolve()
    if args.diagnostics:
        try:
            print("\n".join(log_path(args.state_file).read_text(encoding="utf-8").splitlines()[-30:]))
        except OSError:
            print("No companion diagnostic log exists yet.")
        return 0
    if args.launch:
        return launch_game(args)
    try:
        with instance_lock(args.state_file):
            run_companion(args)
    except BlockingIOError:
        print("A companion is already running for this game.", flush=True)
    except OSError as exc:
        print("Companion could not start:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
