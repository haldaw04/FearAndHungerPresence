import ctypes
from ctypes import wintypes
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import threading
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion import WindowsPipeReader


def windows_pipe_round_trip():
    """Exercise a real local pipe without contacting Discord."""
    from multiprocessing.connection import Listener
    from companion import RPC

    address = r"\\.\pipe\fhp-test-" + str(uuid.uuid4())
    listener = Listener(address, family="AF_PIPE")
    errors = []

    def frame(opcode, payload):
        raw = json.dumps(payload).encode("utf-8")
        return struct.pack("<II", opcode, len(raw)) + raw

    def server():
        try:
            with listener.accept() as connection:
                connection.recv_bytes()
                connection.send_bytes(frame(1, {"evt": "READY"}))
                request = connection.recv_bytes()
                payload = json.loads(request[8:])
                connection.send_bytes(frame(1, {"nonce": payload["nonce"]}))
        except Exception as exc:
            errors.append(exc)

    thread = threading.Thread(target=server, daemon=True)
    thread.start()
    with patch("companion.ipc_paths", return_value=[address]):
        rpc = RPC.connect("123")
    if rpc is None:
        raise AssertionError("Pipe handshake failed")
    try:
        rpc.send(1, {"nonce": "test"})
        kind, response = rpc.events.get(timeout=3)
        assert kind == "response" and response["nonce"] == "test"
    finally:
        rpc.close()
        listener.close()
    thread.join(timeout=2)
    if errors:
        raise errors[0]


class PipeReaderTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows named pipes required")
    def test_real_windows_pipe_round_trip(self):
        # Isolate the test so a regression cannot hang the test runner.
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--pipe-child"],
                       check=True, timeout=12)

    def make_reader(self, stream, peek):
        reader = WindowsPipeReader.__new__(WindowsPipeReader)
        reader.stream = stream
        reader.closed = threading.Event()
        reader.ctypes = ctypes
        reader.available_type = wintypes.DWORD
        reader.handle = 0
        reader.peek = peek
        return reader

    def test_reads_only_available_bytes(self):
        def peek(handle, buffer, size, count, available, remaining):
            available._obj.value = 2
            return True

        reader = self.make_reader(io.BytesIO(b"abcd"), peek)
        self.assertEqual(reader.read(8), b"ab")
        self.assertEqual(reader.read(1), b"c")

    def test_idle_pipe_never_performs_a_blocking_read(self):
        class NoRead:
            def read(self, size):
                raise AssertionError("Read attempted with no bytes available")

        def peek(*args):
            reader.closed.set()
            return True

        reader = self.make_reader(NoRead(), peek)
        with self.assertRaises(EOFError):
            reader.read(8)


if __name__ == "__main__":
    if "--pipe-child" in sys.argv:
        windows_pipe_round_trip()
    else:
        unittest.main()
