"""Synthetic demo only. Run under the harness's private Xvfb and AT-SPI bus."""

import ctypes
import importlib
import os
import sys
import time


def zoom(action):
    x = ctypes.CDLL("libX11.so.6")
    xtest = ctypes.CDLL("libXtst.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    display = ctypes.c_void_p(x.XOpenDisplay(None))
    if not display.value:
        raise RuntimeError

    def key(symbol, down):
        code = x.XKeysymToKeycode(display, symbol)
        if not code or not xtest.XTestFakeKeyEvent(display, code, down, 0):
            raise RuntimeError
        x.XSync(display, 0)

    try:
        key(0xFFE3, 1)  # Control_L in the private X server
        for symbol in "0=====" if action == "zoom" else "0":
            key(ord(symbol), 1)
            key(ord(symbol), 0)
            time.sleep(0.12)
    finally:
        key(0xFFE3, 0)
        x.XCloseDisplay(display)


def verify_speech():
    # Inspect the real focused AT-SPI object and the Orca Chromium speech
    # generator. Never write names, speech strings or page content to stdout.
    gi = importlib.import_module("gi")
    gi.require_version("Gdk", "3.0")
    gi.require_version("Atspi", "2.0")
    atspi = importlib.import_module("gi.repository.Atspi")
    atspi.init()
    desktop = atspi.get_desktop(0)
    if desktop.get_child_count() != 1:
        raise RuntimeError
    app = desktop.get_child_at_index(0)
    pending = [app]
    for _ in range(10000):
        if not pending:
            break
        node = pending.pop()
        if node is None:
            continue
        if node.get_role() == atspi.Role.PUSH_BUTTON and node.get_state_set().contains(
            atspi.StateType.FOCUSED
        ):
            name = node.get_name()
            if not name or name.strip() != sys.stdin.read(512).strip():
                raise RuntimeError
            settings = importlib.import_module("orca.settings_manager")
            settings.getManager().activate()
            chromium = importlib.import_module("orca.scripts.toolkits.Chromium.script")
            utterance = chromium.Script(app).speechGenerator.generateSpeech(node)
            words = [word for word in utterance if isinstance(word, str)]
            if name not in words or not any("button" in word.casefold() for word in words):
                raise RuntimeError
            return
        pending.extend(node.get_child_at_index(i) for i in range(node.get_child_count()))
    raise RuntimeError


if __name__ == "__main__":
    try:
        if (
            not os.getenv("DISPLAY")
            or os.getenv("DISPLAY") != os.getenv("FINCOPILOT_MATRIX_DISPLAY")
            or not os.getenv("AT_SPI_BUS_ADDRESS")
            or os.getenv("AT_SPI_BUS_ADDRESS") != os.getenv("DBUS_SESSION_BUS_ADDRESS")
        ):
            raise RuntimeError
        if sys.argv[1:] == ["speech"]:
            verify_speech()
        elif sys.argv[1:] in (["zoom"], ["restore"]):
            zoom(sys.argv[1])
        else:
            raise RuntimeError
    except Exception:
        raise SystemExit(1) from None
