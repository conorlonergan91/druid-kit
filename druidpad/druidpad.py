#!/usr/bin/env python3
"""DruidPad: your WoW buttons on your iPhone, live from the Mac's screen.

Run on the Mac:   python3 druidpad/druidpad.py
Open the link it prints on the iPhone (same Wi-Fi), then Share > Add to Home Screen.  Setup: druidpad/README.md.

Blizzard's rule, kept here: one tap sends one keybind (one action). No sequences, timers or repeats; only keys of
buttons Druid Kit saved can be sent, and only while WoW is the front window.

  --saved PATH   Druid Kit's SavedVariables (default: the newest DruidKit.lua under the WoW folder)
  --joycon       also turn Joy-Con buttons into keys (fallback if WoW's own controller mode doesn't work)
  --dry-run      print keys instead of pressing them, no screen pictures (try the phone page anywhere)
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from macos import DrySender, NoCapture, Presser  # noqa: E402
from padmap import (  # noqa: E402
    COMMANDS,
    PadMap,
    find_saved,
    load_layout,
    page_view,
    press_target,
    say_pressed,
    sprite_plan,
)

MAX_FPS = 12


STARTED = time.time()  # the phone reloads its page when this changes (DruidPad restarted with new code)
WATCHED = ("druidpad.py", "padmap.py", "macos.py", "pad.html", "layout.json", os.path.join("app", "menubar.py"))


def code_stamp():
    """Newest change to DruidPad's own files: a new version on disk means restart."""
    stamps = []
    for name in WATCHED:
        with contextlib.suppress(OSError):
            stamps.append(os.path.getmtime(os.path.join(HERE, name)))
    return max(stamps, default=0.0)


def restart_self():
    """Start DruidPad again in the same process (same program, same parent), so DruidPad.app keeps its
    permissions, and the new code, page and layout are read. Sockets close on exec; the phone reconnects."""
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(sys.executable, [sys.executable, *sys.argv])


def watch_code(every=3.0, restart=restart_self):
    """Restart by itself when DruidPad's files change (a git pull or an update), a moment after the last change."""
    first = code_stamp()

    def loop():
        while True:
            time.sleep(every)
            now = code_stamp()
            if now != first and time.time() - now > 2:  # wait for the update to finish writing
                print("DruidPad: new version on disk, restarting", flush=True)
                restart()
                return

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return t


class State:
    """The pad map, reloaded when the game writes the save again (/reload, logout)."""

    def __init__(self, saved, layout):
        self.saved, self.layout = saved, layout
        self.mtime, self.pm, self.lock = 0.0, PadMap(), threading.Lock()
        self.phone_seen = 0.0  # last time the phone asked for anything (with the right link)
        self.refresh()

    def refresh(self):
        path = self.saved or find_saved()
        if not path or not os.path.exists(path):
            return
        m = os.path.getmtime(path)
        if m == self.mtime:
            return
        try:
            pm = PadMap.load(path)
        except (OSError, ValueError) as e:
            print("can't read", path, e, flush=True)
            return
        with self.lock:
            self.pm, self.mtime, self.saved = pm, m, path
        n = sum(1 for i in pm.items.values() if i.kind == "bar")
        c = len(pm.cards())
        print(f"pad map: {n} bar buttons, {c} party cards ({path})", flush=True)

    def status(self, page=None):
        """What needs doing, in words ("" = nothing). Party cards matter only on the Party page: solo is normal."""
        pm = self.pm
        if not pm.items:
            return "No pad map yet: in game type /dk pad keys, then /reload"
        if page == "party" and not pm.cards():
            return "No party cards yet: join a party (or /dk party test), then /reload"
        return ""

    def summary(self):
        """One line for the Mac's menu: what the save holds and when it was written."""
        pm = self.pm
        if not pm.items:
            return ""
        bars = sum(1 for i in pm.items.values() if i.kind == "bar")
        when = time.strftime("%H:%M", time.localtime(pm.saved_at)) if pm.saved_at else "?"
        return f"Pad map: {bars} bar buttons, {len(pm.cards())} party cards (saved {when})"

    def phone_connected(self, within=10.0):
        return time.time() - self.phone_seen < within


def make_handler(state, presser, capture, token, restart=None):
    with open(os.path.join(HERE, "pad.html"), encoding="utf-8") as f:
        page_html = f.read()
    frame_lock = threading.Lock()
    last_frame = {"t": 0.0}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json", headers=None):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _q(self):
            return parse_qs(urlparse(self.path).query)

        def _token_ok(self):
            ok = secrets.compare_digest(self._q().get("t", [""])[0].encode("utf-8"), token.encode("utf-8"))
            if ok:
                state.phone_seen = time.time()
            return ok

        def do_GET(self):
            path = urlparse(self.path).path
            if not self._token_ok():
                return self._send(403, "Wrong or missing link. Use the link DruidPad printed on the Mac.", "text/plain")
            if path in ("/", "/index.html"):
                return self._send(200, page_html, "text/html; charset=utf-8")
            page = self._q().get("page", ["fight"])[0]
            if page not in state.layout["pages"]:
                return self._send(404, "{}")
            if path == "/view":
                view = page_view(state.pm, state.layout, page)
                view["pages"] = [{"id": k, "title": v.get("title", k)} for k, v in state.layout["pages"].items()]
                return self._send(200, json.dumps(view))
            if path == "/frame.jpg":
                with frame_lock:  # one picture at a time, at most MAX_FPS
                    wait = last_frame["t"] + 1 / MAX_FPS - time.time()
                    if wait > 0:
                        time.sleep(wait)
                    last_frame["t"] = time.time()
                    view = page_view(state.pm, state.layout, page)
                    w, h, plan = sprite_plan(state.pm, view)
                    jpg = capture.frame(plan, w, h, state.pm.aspect) if plan else None
                if not jpg:
                    return self._send(204, b"", headers={"X-Why": getattr(capture, "why", "") or "nothing to show"})
                sprite = {p["id"]: p["dst"] for p in plan}
                return self._send(200, jpg, "image/jpeg", {"X-Sprite": json.dumps(sprite, separators=(",", ":"))})
            if path == "/status":
                body = {
                    "wow": presser.wow_in_front(),
                    "map": state.status(page),
                    "saved": state.pm.saved_at,
                    "pictures": getattr(capture, "why", "") or "",
                    "version": STARTED,
                }
                return self._send(200, json.dumps(body))
            self._send(404, "{}")

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = 0
            if n > 4096:
                self.close_connection = True
                return self._send(413, "{}")
            raw = self.rfile.read(n) if n else b""  # always read the body, so keep-alive stays in step
            path = urlparse(self.path).path
            if path not in ("/press", "/restart", "/chat") or not self._token_ok():
                return self._send(403, "{}")
            if path == "/restart":  # the phone's "Restart DruidPad" button: answer first, then start again
                self._send(200, json.dumps({"ok": True, "what": "Restarting DruidPad on the Mac"}))
                threading.Timer(0.3, restart or restart_self).start()
                return None
            try:
                req = json.loads(raw or b"{}")
                if not isinstance(req, dict):
                    raise ValueError
            except ValueError:
                return self._send(400, "{}")
            if path == "/chat" and req.get("command"):  # a fixed command from the Options page, never free text
                c = COMMANDS.get(str(req.get("command")))
                ch = state.pm.items.get("chat:cmd")
                if not c or not ch or not ch.key:
                    why = "unknown command" if not c else "no command key in game yet: /dk pad keys"
                    return self._send(200, json.dumps({"ok": False, "why": why}))
                ok = presser.say(ch.key, c[1])
                why = "" if ok else "WoW is not the front window"
                return self._send(200, json.dumps({"ok": ok, "what": f"{c[0]} ({c[1]})", "why": why}))
            if path == "/chat":
                ch = state.pm.items.get(f"chat:{req.get('channel', '')}")
                text = clean_chat(req.get("text"))
                if text.startswith("/") and req.get("channel") != "here":  # you typed a command: run it, don't say it
                    ch = state.pm.items.get("chat:cmd") or ch
                if req.get("channel") == "here":  # into the text box that's open, whatever it is: paste only
                    if not text:
                        return self._send(200, json.dumps({"ok": False, "why": "nothing to type"}))
                    ok = presser.paste(text)
                    why = "" if ok else "WoW is not the front window"
                    return self._send(200, json.dumps({"ok": ok, "what": f"Typed: {text}", "why": why}))
                if not ch or not ch.key:
                    return self._send(200, json.dumps({"ok": False, "why": "no chat keys in game yet: /dk pad keys"}))
                if not text:
                    return self._send(200, json.dumps({"ok": False, "why": "nothing to say"}))
                ok = presser.say(ch.key, text)
                why = "" if ok else "WoW is not the front window"
                return self._send(200, json.dumps({"ok": ok, "what": f"{ch.label}: {text}", "why": why}))
            it = press_target(state.pm, req)
            if not it:
                return self._send(200, json.dumps({"ok": False, "why": "nothing there"}))
            if not it.key:
                return self._send(200, json.dumps({"ok": False, "why": f"{it.label or 'that'} has no key in game"}))
            ok = presser.tap(it.key)
            who = state.pm.items.get(f"card:{it.card}") if it.kind == "cardbtn" and it.card else None
            what = say_pressed(state.pm, it) if it.kind == "bar" else (it.label or "")
            if who:  # the cards as the phone shows them: card 1 is you
                what = (what + " " if what else "") + ("on you" if who.unit == "player" else f"on card {it.card}")
            elif it.kind == "petbtn":
                whose = "your pet" if it.card == 1 else f"card {it.card}'s pet"
                what = f"Target {whose}" if it.item == 1 else f"{what} on {whose}"
            self._send(200, json.dumps({"ok": ok, "what": what, "why": "" if ok else "WoW is not the front window"}))

    return Handler


CHAT_MAX = 250  # WoW's chat box takes 255, and the channel ("/p ") goes in front


def clean_chat(text) -> str:
    """What the phone sent, safe to paste: one line, no control characters, at most CHAT_MAX characters."""
    if not isinstance(text, str):
        return ""
    text = "".join(ch if ch.isprintable() else " " for ch in text.replace("\r", " ").replace("\n", " "))
    return " ".join(text.split())[:CHAT_MAX]


def bonjour_name():
    """This Mac's Bonjour name (e.g. 'Your-MacBook.local'): it keeps working when the router gives a new address."""
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        out = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True, timeout=2)
        name = out.stdout.strip()
        if out.returncode == 0 and name:
            return name + ".local"
    return ""


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def run_joycon(layout, presser, list_buttons):
    """Joy-Con buttons -> keys (pygame / SDL game controller). Each key is held while its button is held."""
    os.environ.setdefault("SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS", "1")  # left + right = one controller
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame
    from pygame._sdl2 import controller

    pygame.init()
    controller.init()
    cfg = layout["joycon"]
    btn_map = {
        getattr(pygame, "CONTROLLER_BUTTON_" + k.upper()): (k, v)
        for k, v in cfg["buttons"].items()
        if hasattr(pygame, "CONTROLLER_BUTTON_" + k.upper())
    }
    axes = {
        "leftx": pygame.CONTROLLER_AXIS_LEFTX,
        "lefty": pygame.CONTROLLER_AXIS_LEFTY,
        "rightx": pygame.CONTROLLER_AXIS_RIGHTX,
        "righty": pygame.CONTROLLER_AXIS_RIGHTY,
    }
    trig = {pygame.CONTROLLER_AXIS_TRIGGERLEFT: "lefttrigger", pygame.CONTROLLER_AXIS_TRIGGERRIGHT: "righttrigger"}
    axis_map = {axes[k]: v for k, v in cfg.get("sticks", {}).items() if k in axes}
    dead = float(cfg.get("deadzone", 0.45))
    held, pads = set(), []

    def hold(key, on):
        if on and key not in held and presser.wow_in_front():
            presser.sender.down(key)
            held.add(key)
        elif not on and key in held:
            presser.sender.up(key)
            held.discard(key)

    print("Joy-Cons: waiting for a controller (pair them in Bluetooth settings first)...", flush=True)
    clock = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.CONTROLLERDEVICEADDED:
                pads.append(controller.Controller(e.device_index))
                print("Controller connected:", pads[-1].name, flush=True)
            elif e.type in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP):
                down = e.type == pygame.CONTROLLERBUTTONDOWN
                name, key = btn_map.get(e.button, (f"button {e.button}", None))
                if list_buttons and down:
                    print("pressed:", name, flush=True)
                if key:
                    hold(key, down)
            elif e.type == pygame.CONTROLLERAXISMOTION:
                v = e.value / 32767.0
                if e.axis in trig and cfg["buttons"].get(trig[e.axis]):
                    hold(cfg["buttons"][trig[e.axis]], v > 0.5)
                elif e.axis in axis_map:
                    hold(axis_map[e.axis]["neg"], v < -dead)
                    hold(axis_map[e.axis]["pos"], v > dead)
        if held and not presser.wow_in_front():  # switched away from WoW: let go of everything
            for k in list(held):
                hold(k, False)
        clock.tick(250)


def read_token(token_file):
    """The phone link's password: made once, kept in a file only you can read."""
    if os.path.exists(token_file):
        with contextlib.suppress(OSError):
            os.chmod(token_file, 0o600)
        with open(token_file) as f:
            token = f.read().strip()
        if token:
            return token
    token = secrets.token_urlsafe(12)
    fd = os.open(token_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token)
    return token


def qr_svg(url):
    """The link as an SVG QR code, or "" without the qrcode package."""
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return ""
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=14, border=2)
    svg = img.to_string()
    return svg.decode("utf-8") if isinstance(svg, bytes) else svg


def write_link_page(path, url, alt_url=""):
    """A page on the Mac with the phone link and its QR code. Only you can read it: the link is the password."""
    import html

    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    svg = qr_svg(url)
    alt_html = (
        "<p>Or by name: it keeps working when your router gives the Mac a new address. Use this one for the Home "
        f"Screen if it opens on the phone:<br><code>{html.escape(alt_url)}</code></p>"
        if alt_url
        else ""
    )
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>DruidPad phone link</title>
<style>body{{font:20px -apple-system,Helvetica,sans-serif;max-width:40em;margin:2em auto;padding:0 1em;
background:#16120c;color:#f3ead7}} h1{{font-size:30px}} .qr{{background:#fff;display:inline-block;padding:12px}}
.qr svg{{width:320px;height:320px}} code{{font-size:22px;user-select:all;word-break:break-all;background:#2a2318;
padding:4px 8px}} li{{margin:.4em 0}}</style></head><body>
<h1>DruidPad is on</h1>
{f'<div class="qr">{svg}</div>' if svg else ""}
<p>Phone link:<br><code>{html.escape(url)}</code></p>
{alt_html}
<ol><li>Put the iPhone on the same Wi-Fi as this Mac.</li>
<li>{"Point the iPhone camera at the code and tap the link" if svg else "Type the link into Safari on the iPhone"}.</li>
<li>In Safari: Share, then Add to Home Screen. Open it from there and turn the phone sideways.</li></ol>
<p>Keep this link to yourself: the part after <b>t=</b> is the password that lets a phone press your WoW keys.</p>
</body></html>
"""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(page)
    with contextlib.suppress(OSError):
        os.chmod(path, 0o600)


def start(saved=None, layout_path=None, port=8765, dry_run=False, any_app=False, link_file=None, token_file=None):
    """Set DruidPad up without serving yet. Returns (server, url, state, presser, capture, layout).

    Used by main() (Terminal) and by app/menubar.py (DruidPad.app)."""
    layout = load_layout(layout_path)
    names = layout.get("wow_app_names", ["World of Warcraft"])
    if dry_run:
        sender, capture = DrySender(), NoCapture()
    else:
        try:
            from macos import MacCapture, MacSender

            sender, capture = MacSender(), MacCapture(names)
        except ImportError as e:
            raise SystemExit(
                "Missing packages. Run druidpad/app/install.sh, or:\n  python3 -m pip install "
                "pyobjc-framework-Quartz pyobjc-framework-Cocoa pyobjc-framework-ScreenCaptureKit"
            ) from e
    presser = Presser(sender, names, any_app)
    state = State(saved, layout)
    token = read_token(token_file or os.path.join(HERE, ".druidpad_token"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), make_handler(state, presser, capture, token))
    port = srv.server_address[1]
    url = f"http://{lan_ip()}:{port}/?t={token}"
    name = bonjour_name()
    alt = f"http://{name}:{port}/?t={token}" if name else ""
    if link_file:
        write_link_page(link_file, url, alt)
    return srv, url, state, presser, capture, layout


def watch_save(state, every=2.0):
    """Reload the pad map whenever the game writes the save (/reload, logout)."""

    def loop():
        while True:
            time.sleep(every)
            state.refresh()

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return t


def main():
    ap = argparse.ArgumentParser(description="DruidPad: your WoW buttons on your iPhone")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--saved", help="path to DruidKit.lua in WTF/.../SavedVariables")
    ap.add_argument("--layout", help="phone layout JSON (default druidpad/layout.json)")
    ap.add_argument("--joycon", action="store_true")
    ap.add_argument("--list-buttons", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--any-app", action="store_true", help="send keys even when WoW is not in front")
    ap.add_argument("--link-file", help="also write the phone link and its QR code to this HTML page")
    args = ap.parse_args()

    srv, url, state, presser, _capture, layout = start(
        args.saved, args.layout, args.port, args.dry_run, args.any_app, args.link_file
    )
    if state.status():
        print(state.status(), flush=True)
    print(f"DruidPad ready. On your iPhone open:\n\n    {url}\n", flush=True)
    name = bonjour_name()
    if name:
        print(f"or by name (keeps working when the Mac gets a new address):\n\n    {url.replace(lan_ip(), name)}\n")
    try:
        import qrcode  # optional: python3 -m pip install qrcode

        q = qrcode.QRCode(border=1)
        q.add_data(url)
        q.print_ascii(invert=True)
    except ImportError:
        pass

    watch_save(state)
    watch_code()
    if args.joycon or args.list_buttons:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            run_joycon(layout, presser, args.list_buttons)  # SDL wants the main thread on macOS
        except ImportError:
            sys.exit("Missing pygame. Run:  python3 -m pip install pygame")
        except KeyboardInterrupt:
            pass
    else:
        with contextlib.suppress(KeyboardInterrupt):
            srv.serve_forever()


if __name__ == "__main__":
    main()
