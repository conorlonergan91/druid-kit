"""The Mac side of DruidPad: press keys (Quartz events) and take pictures of the WoW window.

Needs: python3 -m pip install pyobjc-framework-Quartz pyobjc-framework-Cocoa (and pyobjc-framework-ScreenCaptureKit
for newer macOS). Permissions: Accessibility (keys) and Screen Recording (pictures) go to DruidPad.app
(app/install.sh), which starts Python, so Terminal never needs them.
"""

from __future__ import annotations

import threading
import time

from padmap import KEYCODES, parse_key

MOD_KEYS = {"SHIFT": (56, 0x20000), "CTRL": (59, 0x40000), "ALT": (58, 0x80000), "META": (55, 0x100000)}
NUMPAD_FLAG = 0x200000
NUMPAD_CODES = {65, 67, 69, 75, 78, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92}


class DrySender:
    """Prints instead of pressing (tests, or trying the phone page on any computer)."""

    def __init__(self):
        self.log = []

    def down(self, key):
        self.log.append("down " + key)
        print("down", key, flush=True)

    def up(self, key):
        self.log.append("up " + key)
        print("up  ", key, flush=True)

    def front_app(self):
        return "World of Warcraft"

    def get_clip(self):
        return getattr(self, "clip", None)

    def set_clip(self, text):
        self.log.append(f"clip {text!r}")
        self.clip = text


class MacSender:
    def __init__(self):
        import Quartz
        from AppKit import NSWorkspace

        self.Q = Quartz
        self.ws = NSWorkspace.sharedWorkspace()
        self.lock = threading.Lock()

    def _post(self, code, is_down, flags):
        ev = self.Q.CGEventCreateKeyboardEvent(None, code, is_down)
        self.Q.CGEventSetFlags(ev, flags | (NUMPAD_FLAG if code in NUMPAD_CODES else 0))
        self.Q.CGEventPost(self.Q.kCGHIDEventTap, ev)

    def _split(self, key):
        p = parse_key(key)
        if not p:
            raise ValueError(f"can't press {key!r}")
        return p[0], KEYCODES[p[1]]

    def down(self, key):
        mods, code = self._split(key)
        flags = 0
        with self.lock:
            for m in mods:
                flags |= MOD_KEYS[m][1]
                self._post(MOD_KEYS[m][0], True, flags)
            self._post(code, True, flags)

    def up(self, key):
        mods, code = self._split(key)
        flags = 0
        for m in mods:
            flags |= MOD_KEYS[m][1]
        with self.lock:
            self._post(code, False, flags)
            for m in reversed(mods):
                flags &= ~MOD_KEYS[m][1]
                self._post(MOD_KEYS[m][0], False, flags)

    def front_app(self):
        app = self.ws.frontmostApplication()
        return str(app.localizedName()) if app else ""

    def get_clip(self):
        from AppKit import NSPasteboard, NSPasteboardTypeString

        s = NSPasteboard.generalPasteboard().stringForType_(NSPasteboardTypeString)
        return str(s) if s is not None else None

    def set_clip(self, text):
        from AppKit import NSPasteboard, NSPasteboardTypeString

        pb = NSPasteboard.generalPasteboard()
        pb.clearContents()
        if text is not None:
            pb.setString_forType_(text, NSPasteboardTypeString)


class Presser:
    """One tap = one key: down, a short hold so the game sees it, up. Only while WoW is the front window."""

    def __init__(self, sender, app_names, any_app=False):
        self.sender, self.app_names, self.any_app = sender, [n.lower() for n in app_names], any_app
        self.lock = threading.Lock()  # one tap at a time: two at once would mix their Shift/Ctrl/Alt

    def wow_in_front(self):
        if self.any_app:
            return True
        name = (self.sender.front_app() or "").lower()
        return any(n in name for n in self.app_names)

    def tap(self, key):
        if not parse_key(key):
            return False
        with self.lock:
            if not self.wow_in_front():
                return False
            self.sender.down(key)
            time.sleep(0.04)
            self.sender.up(key)
        return True

    def _press(self, key):
        self.sender.down(key)
        time.sleep(0.04)
        self.sender.up(key)

    def paste(self, text):
        """Into whatever text box is open in WoW (chat, the group finder's note, a search box): paste only, no Enter
        (Enter could submit a form). With no box open the paste does nothing."""
        if not text:
            return False
        with self.lock:
            if not self.wow_in_front():
                return False
            old = self.sender.get_clip()
            try:
                self.sender.set_clip(text)
                time.sleep(0.05)
                self._press("META-V")
                time.sleep(0.2)
            finally:
                self.sender.set_clip(old)
        return True

    def say(self, open_key, text):
        """Chat from the phone: Druid Kit's key opens the chat box on a channel, the text goes in by paste (Cmd+V,
        never typed key by key: if the box isn't open a paste does nothing in the game) and Enter sends it. Your
        clipboard is put back afterwards. Only while WoW is the front window."""
        if not parse_key(open_key) or not text:
            return False
        with self.lock:
            if not self.wow_in_front():
                return False
            old = self.sender.get_clip()
            try:
                self._press(open_key)
                time.sleep(0.35)  # Druid Kit tidies the box 0.05 s after it opens (a stray "/" from the key)
                self.sender.set_clip(text)
                time.sleep(0.05)
                self._press("META-V")
                time.sleep(0.15)
                self._press("ENTER")
                time.sleep(0.2)
            finally:
                self.sender.set_clip(old)
        return True


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------
class MacCapture:
    """Takes the WoW window's picture and packs the crops the phone needs into one JPEG."""

    def __init__(self, app_names):
        import Quartz

        self.Q = Quartz
        self.app_names = [n.lower() for n in app_names]
        self.wid, self.wid_at = None, 0.0
        self.sck = None
        self.sck_win, self.sck_at = None, 0.0
        self.why = ""

    def _window(self):
        if self.wid and time.time() - self.wid_at < 2:
            return self.wid
        Q = self.Q
        info = Q.CGWindowListCopyWindowInfo(
            Q.kCGWindowListOptionOnScreenOnly | Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID
        )
        best, area = None, 0
        for w in info or []:
            owner = str(w.get("kCGWindowOwnerName", "")).lower()
            if w.get("kCGWindowLayer", 1) != 0 or not any(n in owner for n in self.app_names):
                continue
            b = w.get("kCGWindowBounds", {})
            a = float(b.get("Width", 0)) * float(b.get("Height", 0))
            if a > area:
                best, area = int(w["kCGWindowNumber"]), a
        self.wid, self.wid_at = best, time.time()
        return best

    def _grab_cg(self, wid):
        Q = self.Q
        if not hasattr(Q, "CGWindowListCreateImage"):
            return None
        return Q.CGWindowListCreateImage(
            Q.CGRectNull,
            Q.kCGWindowListOptionIncludingWindow,
            wid,
            Q.kCGWindowImageBoundsIgnoreFraming | Q.kCGWindowImageBestResolution,
        )

    def _grab_sck(self, wid):
        """ScreenCaptureKit (macOS 14+), for systems where the older call no longer gives a picture."""
        try:
            import ScreenCaptureKit as SCK
        except ImportError:
            return None
        win = self.sck_win if self.sck_win is not None and time.time() - self.sck_at < 2 else None
        if win is None or win.windowID() != wid:  # asking macOS for the window list is slow: once every 2 s
            box, ev = {}, threading.Event()

            def got_content(content, err):
                box["content"] = content
                ev.set()

            SCK.SCShareableContent.getShareableContentWithCompletionHandler_(got_content)
            if not ev.wait(2) or not box.get("content"):
                return None
            win = next((w for w in box["content"].windows() if w.windowID() == wid), None)
            self.sck_win, self.sck_at = win, time.time()
        if win is None:
            return None
        flt = SCK.SCContentFilter.alloc().initWithDesktopIndependentWindow_(win)
        cfg = SCK.SCStreamConfiguration.alloc().init()
        size = win.frame().size
        cfg.setWidth_(int(size.width * 2))
        cfg.setHeight_(int(size.height * 2))
        cfg.setShowsCursor_(False)
        ev2, out = threading.Event(), {}

        def got_image(img, err):
            out["img"] = img
            ev2.set()

        SCK.SCScreenshotManager.captureImageWithFilter_configuration_completionHandler_(flt, cfg, got_image)
        ev2.wait(2)
        return out.get("img")

    def grab(self):
        wid = self._window()
        if not wid:
            self.why = "WoW window not found"
            return None
        img = None
        if self.sck is not True:
            try:
                img = self._grab_cg(wid)
            except Exception:  # any failure here means "try the other way"
                img = None
            if img is None and self.sck is None:
                self.sck = True
        if img is None:
            img = self._grab_sck(wid)
        self.why = "" if img is not None else "no picture: allow Screen Recording for DruidPad"
        return img

    def frame(self, plan, width, height, aspect, quality=0.72):
        """Crop each planned game rect (screen fractions) and draw it into the frame picture. JPEG bytes or None."""
        Q = self.Q
        img = self.grab()
        if img is None:
            return None
        iw, ih = Q.CGImageGetWidth(img), Q.CGImageGetHeight(img)
        content_h = min(ih, iw / aspect) if aspect else ih
        top = ih - content_h  # windowed mode: the title bar sits above the game
        cs = Q.CGColorSpaceCreateDeviceRGB()
        ctx = Q.CGBitmapContextCreate(None, width, height, 8, 0, cs, Q.kCGImageAlphaNoneSkipLast)
        Q.CGContextSetInterpolationQuality(ctx, Q.kCGInterpolationHigh)
        for p in plan:
            x, y, w, h = p["src"]
            crop = Q.CGImageCreateWithImageInRect(img, Q.CGRectMake(x * iw, top + y * content_h, w * iw, h * content_h))
            if crop is None:
                continue
            dx, dy, dw, dh = p["dst"]
            Q.CGContextDrawImage(ctx, Q.CGRectMake(dx, height - dy - dh, dw, dh), crop)
        out = Q.CGBitmapContextCreateImage(ctx)
        from Foundation import NSMutableData

        data = NSMutableData.data()
        dest = Q.CGImageDestinationCreateWithData(data, "public.jpeg", 1, None)
        Q.CGImageDestinationAddImage(dest, out, {Q.kCGImageDestinationLossyCompressionQuality: quality})
        if not Q.CGImageDestinationFinalize(dest):
            return None
        return bytes(data)


class NoCapture:
    """No pictures (dry run, or Screen Recording not allowed): the phone shows names and keys instead."""

    why = "no picture (dry run)"

    def frame(self, plan, width, height, aspect, quality=0.72):
        return None
