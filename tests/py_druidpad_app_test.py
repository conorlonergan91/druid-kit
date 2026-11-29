"""DruidPad.app: the launcher stays the parent of everything it starts (so macOS permissions belong to the app,
not Terminal), run.sh finds its Python and logs, the phone link page and token are private, and the menu bar
says in words what works."""

import os
import plistlib
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

from expect import check, done

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
APPDIR = os.path.join(ROOT, "druidpad", "app")
sys.path.insert(0, os.path.join(ROOT, "druidpad"))
sys.path.insert(0, APPDIR)

import menubar  # noqa: E402  (AppKit is only imported when the app runs)

import druidpad  # noqa: E402

tmp = tempfile.mkdtemp()

# Info.plist: a menu bar app (no Dock icon) whose main program is the launcher
with open(os.path.join(APPDIR, "Info.plist"), "rb") as f:
    info = plistlib.load(f)
check(info["CFBundleExecutable"] == "DruidPad" and info["CFBundlePackageType"] == "APPL", "app bundle basics", info)
check(info.get("LSUIElement") is True, "menu bar only, no Dock icon")
check(info["CFBundleIdentifier"] == "io.github.druidkit.druidpad", "neutral bundle id (public repo)")

# launcher: starts Resources/run.sh as its child, waits, passes on its exit code and Stop signals
cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
if not cc:
    print("  skip  launcher build: no C compiler here")
else:
    app = os.path.join(tmp, "DruidPad.app", "Contents")
    os.makedirs(os.path.join(app, "MacOS"))
    os.makedirs(os.path.join(app, "Resources"))
    exe = os.path.join(app, "MacOS", "DruidPad")
    r = subprocess.run([cc, "-O2", "-Wall", "-Wextra", "-Werror", "-o", exe, os.path.join(APPDIR, "launcher.c")])
    check(r.returncode == 0, "launcher builds without warnings")
    script = os.path.join(app, "Resources", "run.sh")
    marker = os.path.join(tmp, "ran")
    with open(script, "w") as f:
        f.write(f'#!/bin/bash\necho "$PPID" > "{marker}"\nexit 7\n')
    p = subprocess.Popen([exe])
    code = p.wait(10)
    check(code == 7, "launcher returns run.sh's exit code", code)
    with open(marker) as f:
        check(int(f.read()) == p.pid, "run.sh's parent is the app's own program (permissions stay with the app)")
    with open(script, "w") as f:
        f.write(f'#!/bin/bash\ntrap "echo stopped > {marker}; exit 0" TERM\nwhile true; do sleep 0.1; done\n')
    p = subprocess.Popen([exe])
    time.sleep(0.5)
    p.send_signal(signal.SIGTERM)
    code = p.wait(10)
    with open(marker) as f:
        check(f.read().strip() == "stopped" and code == 0, "quitting the app stops what it started", code)

# run.sh: runs menubar.py with install.sh's Python, logs to the log file; says so when its files are missing
res = os.path.join(tmp, "res")
repo = os.path.join(tmp, "repo")
os.makedirs(res)
os.makedirs(os.path.join(repo, "druidpad", "app"))
shutil.copy(os.path.join(APPDIR, "run.sh"), res)
with open(os.path.join(repo, "druidpad", "app", "menubar.py"), "w") as f:
    f.write("import sys\nprint('menubar ran with', sys.executable)\n")
with open(os.path.join(res, "repo"), "w") as f:
    f.write(repo + "\n")
with open(os.path.join(res, "python"), "w") as f:
    f.write(sys.executable + "\n")
log = os.path.join(tmp, "logs", "DruidPad.log")
env = dict(os.environ, DRUIDPAD_LOG=log)
r = subprocess.run(["bash", os.path.join(res, "run.sh")], env=env)
with open(log) as f:
    text = f.read()
check(r.returncode == 0 and "menubar ran with " + sys.executable in text, "run.sh starts the menu bar app", text)
os.unlink(os.path.join(res, "python"))
r = subprocess.run(["bash", os.path.join(res, "run.sh")], env=env)
with open(log) as f:
    text = f.read()
check(r.returncode == 1 and "can't find its files" in text, "missing Python: says to run install.sh again", text)
for sh in ("run.sh", "install.sh"):
    check(subprocess.run(["bash", "-n", os.path.join(APPDIR, sh)]).returncode == 0, f"{sh} parses")
if sys.platform != "darwin":
    r = subprocess.run(["bash", os.path.join(APPDIR, "install.sh")], capture_output=True, text=True)
    check(r.returncode == 1 and "for macOS" in r.stdout, "install.sh only runs on a Mac", r.stdout)

# the phone link's password: only you can read it
tok = os.path.join(tmp, "token")
t1 = druidpad.read_token(tok)
check(len(t1) >= 16 and stat.S_IMODE(os.stat(tok).st_mode) == 0o600, "new token file is private")
os.chmod(tok, 0o644)
check(druidpad.read_token(tok) == t1 and stat.S_IMODE(os.stat(tok).st_mode) == 0o600, "old token kept, made private")

# start(): what the app calls; it writes the link page (private) and doesn't serve yet
page = os.path.join(tmp, "support", "link.html")
srv, url, state, presser, capture, layout = druidpad.start(
    port=0, dry_run=True, link_file=page, token_file=tok, saved=os.path.join(tmp, "none.lua")
)
check(url.endswith(f":{srv.server_address[1]}/?t={t1}"), "link has the real port and the token", url)
with open(page, encoding="utf-8") as f:
    html = f.read()
check(url.replace("&", "&amp;") in html and "Add to Home Screen" in html, "link page: the link and what to do")
check("password" in html, "link page says to keep the link private")
check(stat.S_IMODE(os.stat(page).st_mode) == 0o600, "link page is private")
check(("<svg" in html) == bool(druidpad.qr_svg(url)), "QR code when the qrcode package is there")
check(state.status().startswith("No pad map yet"), "no save yet: the app says what to do", state.status())
check(not state.phone_connected() and state.summary() == "", "no phone yet, nothing saved yet")
srv.server_close()

# restart: the phone's button (token needed), the version the phone compares, and restarting after an update
import json  # noqa: E402
import threading  # noqa: E402
import urllib.request  # noqa: E402

srv, url, state, presser, capture, layout = druidpad.start(
    port=0, dry_run=True, token_file=tok, saved=os.path.join(tmp, "none.lua")
)
restarts = []
srv.RequestHandlerClass = druidpad.make_handler(state, presser, capture, t1, restart=lambda: restarts.append(1))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"


def post(path):
    req = urllib.request.Request(base + path, data=b"{}", method="POST")
    try:
        return urllib.request.urlopen(req).status
    except urllib.error.HTTPError as e:
        return e.code


check(post("/restart?t=wrong") == 403 and not restarts, "restart needs the phone link's password")
check(post(f"/restart?t={t1}") == 200, "the phone's Restart button is answered first")
time.sleep(0.6)
check(restarts == [1], "then DruidPad starts again")
st = json.loads(urllib.request.urlopen(f"{base}/status?t={t1}").read())
check(st["version"] == druidpad.STARTED, "the phone sees which DruidPad it talks to (reloads when it changes)")
srv.shutdown()

code = os.path.join(tmp, "code")
os.makedirs(code)
for name in ("druidpad.py", "pad.html"):
    with open(os.path.join(code, name), "w") as f:
        f.write("v1")
for name in ("druidpad.py", "pad.html"):  # the running version: written a while ago
    os.utime(os.path.join(code, name), (time.time() - 60, time.time() - 60))
old_here, druidpad.HERE = druidpad.HERE, code
updates = []
druidpad.watch_code(every=0.2, restart=lambda: updates.append(1))
time.sleep(0.5)
check(not updates, "no change: no restart")
os.utime(os.path.join(code, "pad.html"), (time.time() - 3, time.time() - 3))  # an update, written 3 s ago
time.sleep(0.8)
check(updates == [1], "a new version on disk: DruidPad restarts by itself", updates)
druidpad.HERE = old_here

# the menu bar's words (no colour-only signals)
lines, needs = menubar.status_lines(True, True, "", True, "Pad map: 30 bar buttons, 5 party cards (saved 18:40)", True)
check(lines[0] == "Keys: allowed" and lines[1] == "Pictures: allowed" and not needs, "all fine", lines)
check(lines[2].startswith("Pad map: 30") and lines[3] == "Phone: connected", "what the save holds, phone there")
lines, needs = menubar.status_lines(False, False, "No pad map yet: in game type /dk pad keys, then /reload", False)
check(needs and "Allow keys" in lines[0] and "reopen" in lines[1] and "/dk pad keys" in lines[2], "says what to do")
check("Show phone link" in lines[3] and "not in front" in lines[4], "says when the phone or WoW isn't there")
lines, _ = menubar.status_lines(None, None, "", True)
check("can't say" in lines[0] and "can't say" in lines[1], "unknown permission state is said, not guessed")

shutil.rmtree(tmp)
done("py_druidpad_app_test")
