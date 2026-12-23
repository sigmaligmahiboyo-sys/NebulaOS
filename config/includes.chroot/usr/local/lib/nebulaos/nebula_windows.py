"""Tells the taskbar when a window fills the screen.

A very small Wayland client for the wlr-foreign-toplevel protocol: the window
manager sends a message whenever a window changes, so nothing has to be polled.
"""

import os
import socket
import struct

MAXIMIZED, MINIMIZED, FULLSCREEN = 0, 1, 3
MANAGER = "zwlr_foreign_toplevel_manager_v1"
REGISTRY_ID, MANAGER_ID = 2, 3


def _string(text):
    raw = text.encode() + b"\0"
    return struct.pack("=I", len(raw)) + raw + b"\0" * (-len(raw) % 4)


class Windows:
    def __init__(self, on_change, on_event=None):
        """on_change(True) while a maximised or fullscreen window is showing."""
        self.on_change = on_change
        self.on_event = on_event
        self.states = {}
        self.pending = {}
        self.big = False
        self.buffer = b""
        path = os.environ.get("WAYLAND_DISPLAY", "wayland-0")
        if not os.path.isabs(path):
            path = os.path.join(os.environ["XDG_RUNTIME_DIR"], path)
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(path)
        self._send(1, 1, struct.pack("=I", REGISTRY_ID))  # wl_display.get_registry
        self.sock.setblocking(False)

    def fileno(self):
        return self.sock.fileno()

    def _send(self, obj, opcode, payload=b""):
        self.sock.sendall(struct.pack("=II", obj, ((8 + len(payload)) << 16) | opcode) + payload)

    def read(self):
        """Handle everything waiting on the socket. False once it is closed."""
        try:
            data = self.sock.recv(65536)
        except BlockingIOError:
            return True
        except OSError:
            return False
        if not data:
            return False
        self.buffer += data
        while len(self.buffer) >= 8:
            obj, word = struct.unpack_from("=II", self.buffer)
            size, opcode = word >> 16, word & 0xFFFF
            if size < 8:
                return False
            if len(self.buffer) < size:
                break
            body, self.buffer = self.buffer[8:size], self.buffer[size:]
            self._event(obj, opcode, body)
        return True

    def _event(self, obj, opcode, body):
        if obj == REGISTRY_ID and opcode == 0:  # a global was announced
            name, length = struct.unpack_from("=II", body)
            interface = body[8:8 + length - 1].decode(errors="replace")
            if interface == MANAGER:
                offset = 8 + length + (-length % 4)
                version = min(struct.unpack_from("=I", body, offset)[0], 3)
                self._send(REGISTRY_ID, 0, struct.pack("=I", name) + _string(MANAGER)
                           + struct.pack("=II", version, MANAGER_ID))
        elif obj == MANAGER_ID and opcode == 0:  # a new window
            handle = struct.unpack_from("=I", body)[0]
            self.pending[handle] = set()
            self.states[handle] = set()
        elif obj in self.states:
            if opcode == 4:  # state array
                length = struct.unpack_from("=I", body)[0]
                self.pending[obj] = set(struct.unpack_from("=%dI" % (length // 4), body, 4))
            elif opcode == 5:  # done: the new state is complete
                self.states[obj] = self.pending[obj]
                self._update()
            elif opcode == 6:  # closed
                del self.states[obj]
                del self.pending[obj]
                self._send(obj, 7)
                self._update()

    def _update(self):
        if self.on_event:
            self.on_event()
        big = any(MINIMIZED not in state and (MAXIMIZED in state or FULLSCREEN in state)
                  for state in self.states.values())
        if big != self.big:
            self.big = big
            self.on_change(big)
