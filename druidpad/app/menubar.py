"""DruidPad as a Mac menu bar app, started by DruidPad.app (made by install.sh).

macOS gives the two permissions DruidPad needs, Accessibility (press keys) and Screen Recording (pictures of your
buttons), to DruidPad.app, so Terminal never needs them. The menu bar shows "DruidPad", or "DruidPad !" when
something needs you; its menu says in words what works, opens the phone link page, asks for the permissions and
restarts or stops DruidPad. It also restarts by itself when its own files change (an update).
Joy-Con keys (--joycon) are not part of the app: try WoW's own controller mode first.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import druidpad  # noqa: E402

SUPPORT = os.path.expanduser("~/Library/Application Support/DruidPad")
LINK = os.path.join(SUPPORT, "link.html")
LOG = os.path.expanduser("~/Library/Logs/DruidPad.log")
SETTINGS = {
    "keys": "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
    "pictures": "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture",
}


def keys_allowed(ask=False):
    """Accessibility for DruidPad.app (macOS drops key presses without it). None when macOS can't say."""
    try:
        import ApplicationServices as AS

        return bool(AS.AXIsProcessTrustedWithOptions({AS.kAXTrustedCheckOptionPrompt: bool(ask)}))
    except (ImportError, AttributeError):
        pass
    try:
        lib = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
        lib.AXIsProcessTrusted.restype = ctypes.c_bool
        return bool(lib.AXIsProcessTrusted())
    except (OSError, AttributeError):
        return None


def pictures_allowed(ask=False):
    """Screen Recording for DruidPad.app. macOS only uses a new 'allowed' after DruidPad is opened again."""
    try:
        import Quartz
    except ImportError:
        return None
    fn = getattr(Quartz, "CGRequestScreenCaptureAccess" if ask else "CGPreflightScreenCaptureAccess", None)
    return bool(fn()) if fn else None


def status_lines(keys, pictures, map_status, wow_front, summary="", phone=False):
    """What the menu says, in words. Returns (lines, needs_you)."""
    lines = [
        {True: "Keys: allowed", False: "Keys: not allowed yet. Choose Allow keys"}.get(keys, "Keys: macOS can't say"),
        {
            True: "Pictures: allowed",
            False: "Pictures: not allowed yet. Choose Allow pictures, then reopen DruidPad",
        }.get(pictures, "Pictures: macOS can't say"),
        map_status or summary or "Pad map: ready",
        "Phone: connected" if phone else "Phone: not connected. Choose Show phone link",
        "WoW: in front" if wow_front else "WoW: not in front (taps wait until it is)",
    ]
    return lines, keys is False or pictures is False or bool(map_status)


def alert(msg):
    """A plain macOS alert, without needing AppKit (used when the app itself can't start)."""
    text = msg.replace("\\", "\\\\").replace('"', '\\"')
    subprocess.run(["/usr/bin/osascript", "-e", f'display alert "DruidPad" message "{text}"'], check=False)


def run():
    try:
        import objc
        from AppKit import (
            NSApplication,
            NSApplicationActivationPolicyAccessory,
            NSMenu,
            NSMenuItem,
            NSStatusBar,
            NSVariableStatusItemLength,
            NSWorkspace,
        )
        from Foundation import NSURL, NSObject, NSTimer
    except ImportError:
        alert("DruidPad is missing its Mac packages. Open Terminal and run druidpad/app/install.sh again.")
        return 1
    try:
        srv, _url, state, presser, _capture, _layout = druidpad.start(link_file=LINK)
    except OSError as e:
        alert(f"DruidPad couldn't start its phone link (is DruidPad already running?): {e}")
        return 1
    except SystemExit as e:
        alert(str(e))
        return 1
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    druidpad.watch_save(state)
    druidpad.watch_code()  # a new version on disk: start again by itself
    ws = NSWorkspace.sharedWorkspace()

    def open_url(u):
        ws.openURL_(NSURL.fileURLWithPath_(u) if u.startswith("/") else NSURL.URLWithString_(u))

    class DruidPadMenu(NSObject):
        @objc.python_method
        def setUp(self):
            self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
            self.item.button().setTitle_("DruidPad")
            self.menu = NSMenu.alloc().init()
            self.menu.setAutoenablesItems_(False)
            self.menu.setDelegate_(self)
            self.item.setMenu_(self.menu)
            self.lines = []
            self.refresh()
            NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(3.0, self, "tick:", None, True)

        @objc.python_method
        def add(self, title, action=None):
            mi = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, "")
            if action:
                mi.setTarget_(self)
            else:
                mi.setEnabled_(False)
            self.menu.addItem_(mi)

        @objc.python_method
        def refresh(self):
            lines, needs = status_lines(
                keys_allowed(),
                pictures_allowed(),
                state.status(),
                presser.wow_in_front(),
                state.summary(),
                state.phone_connected(),
            )
            self.item.button().setTitle_("DruidPad !" if needs else "DruidPad")
            if lines == self.lines:
                return
            self.lines = lines
            self.menu.removeAllItems()
            self.add("DruidPad is on")
            for line in lines:
                self.add(line)
            self.menu.addItem_(NSMenuItem.separatorItem())
            self.add("Show phone link", "showLink:")
            self.add("Allow keys…", "allowKeys:")
            self.add("Allow pictures…", "allowPictures:")
            self.add("Open log", "openLog:")
            self.add("Restart DruidPad", "restart:")
            self.menu.addItem_(NSMenuItem.separatorItem())
            self.add("Stop DruidPad", "stop:")

        def tick_(self, _timer):
            self.refresh()

        def menuNeedsUpdate_(self, _menu):
            self.refresh()

        def showLink_(self, _sender):
            open_url(LINK)

        def allowKeys_(self, _sender):
            if not keys_allowed(ask=True):
                open_url(SETTINGS["keys"])

        def allowPictures_(self, _sender):
            if not pictures_allowed(ask=True):
                open_url(SETTINGS["pictures"])

        def openLog_(self, _sender):
            open_url(LOG)

        def restart_(self, _sender):
            druidpad.restart_self()  # same program, same app: the permissions stay

        def stop_(self, _sender):
            NSApplication.sharedApplication().terminate_(None)

        def applicationShouldHandleReopen_hasVisibleWindows_(self, _app, _visible):
            open_url(LINK)  # opening DruidPad again while it runs shows the phone link instead of doing nothing
            return True

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    menu = DruidPadMenu.alloc().init()
    menu.setUp()
    app.setDelegate_(menu)
    print("DruidPad app ready; phone link page:", LINK, flush=True)
    if keys_allowed() is False:
        keys_allowed(ask=True)  # macOS's own prompt; it also puts DruidPad in the Accessibility list
    elif pictures_allowed() is False:
        pictures_allowed(ask=True)
    if not presser.wow_in_front():
        open_url(LINK)
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(run())
