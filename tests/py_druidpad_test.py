"""DruidPad server: WoW key names, the saved pad map, tap -> key on party cards, pages, and a dry-run round trip."""

import json
import os
import sys
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from expect import check, done

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "druidpad"))

import druidpad  # noqa: E402
from macos import DrySender, NoCapture, Presser  # noqa: E402
from padmap import PadMap, key_text, load_layout, page_view, parse_key, press_target, sprite_plan  # noqa: E402

check(parse_key("CTRL-SHIFT-NUMPAD1") == (("CTRL", "SHIFT"), "NUMPAD1"), "modifiers + numpad key")
check(parse_key("SHIFT--") == (("SHIFT",), "-"), "Shift+minus")
check(parse_key("3") == ((), "3") and parse_key("META-F") == (("META",), "F"), "plain key, Cmd key")
check(parse_key("BUTTON4") is None and parse_key(None) is None, "keys a phone can't press are refused")
check(key_text("SHIFT-NUMPAD1") == "Shift+Num1" and key_text("ALT-N") == "Opt+N", "short key labels", key_text("ALT-N"))
check(
    key_text("ALT-CTRL-SHIFT-NUMPADMULTIPLY") == "Ctrl+Opt+Shift+Num*" and key_text("NUMPADDIVIDE") == "Num/",
    "numpad * and / labels (the phone main bar keys)",
    key_text("NUMPADDIVIDE"),
)

SAVE = r"""
DruidKitDB = {
  ["pad"] = {
    ["v"] = 1, ["savedAt"] = 1234, ["aspect"] = 1.6,
    ["items"] = {
      { ["id"] = "bar:ACTIONBUTTON3", ["kind"] = "bar", ["key"] = "3", ["label"] = "Moonfire",
        ["r"] = { 0.40, 0.90, 0.03, 0.048 } },
      { ["id"] = "bar:ACTIONBUTTON1", ["kind"] = "bar", ["key"] = "1", ["r"] = { 0.34, 0.90, 0.03, 0.048 } },
      { ["id"] = "bar:MULTIACTIONBAR1BUTTON2", ["kind"] = "bar", ["label"] = "Cure Poison",
        ["r"] = { 0.40, 0.84, 0.03, 0.048 } },
      { ["id"] = "card:2", ["kind"] = "card", ["unit"] = "party1", ["r"] = { 0.0, 0.2, 0.3, 0.15 } },
      { ["id"] = "card:2:1", ["kind"] = "cardbtn", ["card"] = 2, ["item"] = 1, ["key"] = "SHIFT-NUMPAD1",
        ["label"] = "Rejuvenation", ["r"] = { 0.10, 0.30, 0.02, 0.04 } },
      { ["id"] = "card:2:8", ["kind"] = "cardbtn", ["card"] = 2, ["item"] = 8, ["key"] = "SHIFT-NUMPAD8",
        ["label"] = "Cure Poison", ["r"] = { 0.01, 0.31, 0.02, 0.03 } },
      { ["id"] = "card:2:13", ["kind"] = "cardbtn", ["card"] = 2, ["item"] = 13, ["key"] = "SHIFT-NUMPADMINUS",
        ["label"] = "Target", ["r"] = { 0.0, 0.2, 0.3, 0.15 } },
      { ["id"] = "pet:2", ["kind"] = "pet", ["card"] = 2, ["unit"] = "partypet1", ["r"] = { 0.08, 0.351, 0.22, 0.015 } },
      { ["id"] = "pet:2:1", ["kind"] = "petbtn", ["card"] = 2, ["item"] = 1, ["key"] = "ALT-SHIFT-NUMPAD5",
        ["label"] = "Target pet", ["r"] = { 0.08, 0.351, 0.22, 0.015 } },
      { ["id"] = "pet:2:4", ["kind"] = "petbtn", ["card"] = 2, ["item"] = 4, ["key"] = "ALT-SHIFT-NUMPAD8",
        ["label"] = "Rejuvenation", ["r"] = { 0.29, 0.352, 0.01, 0.013 } },
      { ["id"] = "kit:DRUIDKIT_STEPS", ["kind"] = "kit", ["key"] = "ALT-N", ["label"] = "Steps + arrow" },
      { ["id"] = "panel:status", ["kind"] = "panel", ["label"] = "Druid Kit status", ["r"] = { 0.7, 0.3, 0.27, 0.1 } },
      { ["id"] = "panel:steps", ["kind"] = "panel", ["label"] = "Steps", ["r"] = { 0.7, 0.7, 0.23, 0.2 } },
      { ["id"] = "opt:step_back", ["kind"] = "opt", ["key"] = "ALT-CTRL-SHIFT-NUMPAD8", ["label"] = "Back" },
      { ["id"] = "opt:step_done", ["kind"] = "opt", ["key"] = "ALT-CTRL-SHIFT-NUMPAD9", ["label"] = "Done" },
      { ["id"] = "opt:heal", ["kind"] = "opt", ["key"] = "ALT-CTRL-NUMPAD1", ["label"] = "Healer mode" },
      { ["id"] = "opt:reload", ["kind"] = "opt", ["key"] = "ALT-CTRL-NUMPAD0", ["label"] = "Reload the UI",
        ["confirm"] = true },
    },
    ["labels"] = { [2] = "Wrath", [3] = "Moonfire" },
  },
}
"""
with tempfile.NamedTemporaryFile("w", suffix=".lua", delete=False) as tmp:
    tmp.write(SAVE)
pm = PadMap.load(tmp.name)
check(len(pm.items) == 17 and pm.aspect == 1.6 and pm.labels[2] == "Wrath", "save read", len(pm.items))

# taps on a card: fractions of the card picture
hit = pm.hit(2, (0.105 - 0.0) / 0.3, (0.31 - 0.2) / 0.15)
check(hit and hit.label == "Rejuvenation", "tap on a spell button = that spell", hit and hit.label)
hit = pm.hit(2, 0.02 / 0.3, 0.32 / 0.15 - 0.2 / 0.15)
check(hit and hit.label == "Cure Poison", "tap on the portrait's P = Cure Poison", hit and hit.label)
hit = pm.hit(2, 0.8, 0.5)
check(hit and hit.label == "Target", "tap anywhere else on the card = target that person", hit and hit.label)
check(pm.hit(5, 0.5, 0.5) is None, "no card, nothing pressed")
check(press_target(pm, {"card": 2, "fx": 1.5, "fy": 0.2}) is None, "taps outside the card are ignored")
check(press_target(pm, {"id": "card:2:1"}).key == "SHIFT-NUMPAD1", "a card's spell tile is pressed by id")
check(press_target(pm, {"id": "pet:2:1"}).key == "ALT-SHIFT-NUMPAD5", "a pet's tile is pressed by id")
check(press_target(pm, {"id": "card:2"}) is None, "the card picture itself only by place (fixes, target)")
check(press_target(pm, {"id": "bar:ACTIONBUTTON3"}).key == "3", "bar tile by id")
t = press_target(pm, {"card": 2, "target": True, "fx": 0.35, "fy": 0.73})
check(t and t.item == 13, "no picture on the phone: a card tap only targets, never a spell", t)

layout = load_layout()
fight = page_view(pm, layout, "fight")
left = fight["zones"]["left"]
check(left[1][0]["id"] == "bar:ACTIONBUTTON3" and left[1][0]["main"], "key 3 sits at the left edge, marked MAIN")
check(left[0][0]["label"] == "Wrath" and not left[0][0]["live"], "a button not on screen is named from the save")
check(fight["zones"]["right"][0][1]["id"] == "bar:ACTIONBUTTON4", "key 4 at the right edge")
ids = [t["id"] for z in fight["zones"].values() for row in z for t in row]
check(len(ids) == len(set(ids)), "no button twice on the Fight page", ids)
util = page_view(pm, layout, "utility")
cure = [t for z in util["zones"].values() for r in z for t in r if t["id"] == "bar:MULTIACTIONBAR1BUTTON2"][0]
check(cure["live"] and not cure["ok"] and cure["key"] == "", "a button with no key says so", cure)
party = page_view(pm, layout, "party")
row = party["cards"][0]
check(row["card"] == 2 and row["hdr"] < 0.7 and [b["label"] for b in row["btns"]] == ["Rejuvenation"], "party row", row)
check(row["pet"]["id"] == "pet:2" and [b["label"] for b in row["pet"]["btns"]] == ["Rejuvenation"], "pet row", row)
check(party["zones"] == {}, "Party page: no extra tiles, the spells are on each person's row")
kit = page_view(pm, layout, "kit")
check(kit["zones"]["center"][0][0]["key"] == "Opt+N", "kit page: Druid Kit's own keys", kit["zones"])
opts = page_view(pm, layout, "options")
row = opts["zones"]["center"][0]
check(row[0]["label"] == "Healer mode" and row[0]["key"] == "Ctrl+Opt+Num1" and not row[0]["confirm"], "Options", row)
rl = [t for r in opts["zones"]["center"] for t in r if t["id"] == "opt:reload"][0]
check(rl["confirm"] and rl["ok"], "Reload asks for a second tap on the phone", rl)
mr = [t for r in opts["zones"]["center"] for t in r if t["id"] == "mac:restart"][0]
check(mr["confirm"] and "Restart DruidPad" in mr["label"], "Options: Restart DruidPad on the Mac (asks first)", mr)
check(press_target(pm, {"id": "opt:heal"}).key == "ALT-CTRL-NUMPAD1", "an option is pressed by id")
check(opts["panel"]["id"] == "panel:status" and opts["panel"]["aspect"] == 4.32, "Options: status line keeps its shape")
check(opts["panel"]["height"] == 0.3, "Options: the status line takes a third of the page", opts["panel"])
st = page_view(pm, layout, "steps")
check(
    st["panel"]["id"] == "panel:steps" and st["panel"]["height"] == 0.66,
    "Steps page: the steps window, big",
    st["panel"],
)
srow = [t["id"] for r in st["zones"]["center"] for t in r]
check(srow[:3] == ["opt:step_back", "opt:step_done", "opt:step_skip"], "Steps page: Back, Done, Skip first", srow)
check(press_target(pm, {"id": "opt:step_done"}).key == "ALT-CTRL-SHIFT-NUMPAD9", "Done is pressed by its key")
check([p["id"] for p in sprite_plan(pm, opts)[2]] == ["panel:status"], "Options: only the status line is cut out")
gone = PadMap.from_db({"pad": {"items": [{"id": "opt:heal", "kind": "opt", "key": "ALT-CTRL-NUMPAD1"}]}})
nov = page_view(gone, layout, "options")
check(
    nov["panel"]["aspect"] == 0 and sprite_plan(gone, nov)[2] == [], "status line hidden: the phone says how to show it"
)
w, h, plan = sprite_plan(pm, party)
by = {p["id"]: p for p in plan}
check(by["card:2"]["src"][3] < 0.15 * 0.7, "the card picture stops above its spell row", by["card:2"])
check(by["card:2:1"]["dst"][2:] == (112, 112), "spells are big square tiles", by["card:2:1"])
check(by["pet:2:4"]["src"] == by["card:2:1"]["src"], "pet's Rejuvenation uses the card's big Rejuvenation picture")
check(h >= max(p["dst"][1] + p["dst"][3] for p in plan), "everything fits in the frame")

# round trip: tap a card on the phone -> the key on the Mac
sender = DrySender()
state = druidpad.State(tmp.name, layout)
srv = ThreadingHTTPServer(
    ("127.0.0.1", 0), druidpad.make_handler(state, Presser(sender, ["wow"], True), NoCapture(), "tok")
)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"


def post(path, body):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST")
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        return {"status": e.code}


r = post("/chat?t=tok", {"channel": "party", "text": "hi"})
check(r.get("ok") and r.get("what") == "Party: hi", "chat needs no Druid Kit key (WoW's Enter opens it)", r)
check(
    sender.log[:2] == ["down ENTER", "up ENTER"] and "clip '/p hi'" in sender.log,
    "Enter, then the channel + text",
    sender.log,
)
r = post("/chat?t=tok", {"channel": "here", "text": "hello"})
check(r.get("ok") and r.get("what") == "Typed: hello", "open box works without Druid Kit keys", r)
sender.log.clear()
r = post("/press?t=tok", {"card": 2, "fx": 0.35, "fy": 0.73})
check(
    r.get("ok") and sender.log == ["down SHIFT-NUMPAD1", "up SHIFT-NUMPAD1"], "one tap = one keypress", (r, sender.log)
)
check(r.get("what") == "Rejuvenation on card 2", "the phone is told what was cast, on which card", r)
r = post("/press?t=tok", {"id": "pet:2:4"})
check(r.get("what") == "Rejuvenation on card 2's pet", "pet heal: says whose pet", r)
r = post("/press?t=tok", {"id": "pet:2:1"})
check(r.get("what") == "Target card 2's pet", "pet tap: targets it", r)
check(state.phone_connected(), "the Mac knows the phone is there")
check(post("/press?t=bad", {"id": "bar:ACTIONBUTTON3"}).get("status") == 403, "wrong link can't press keys")
r = post("/press?t=tok", {"id": "bar:MULTIACTIONBAR1BUTTON2"})
check(not r.get("ok") and "no key" in r.get("why", ""), "a button without a key isn't pressed", r)
v = json.loads(urllib.request.urlopen(base + "/view?t=tok&page=fight").read())
check(
    [p["id"] for p in v["pages"]]
    == ["fight", "rotation", "party", "steps", "talents", "utility", "kit", "chat", "options"],
    "pages for the tabs",
    v["pages"],
)
fr = urllib.request.urlopen(base + "/frame.jpg?t=tok&page=fight")
check(fr.status == 204 and fr.headers.get("X-Why"), "no picture: says why, the phone shows names and keys")

# forms: the main bar keys follow Bear, Cat and Prowl (their own bar pages), even if the save was made in Bear
pm.labels.update({73: "Claw", 75: "Rake", 97: "Maul", 99: "Demoralizing Roar", 87: "Ravage"})
pm.items["bar:ACTIONBUTTON3"].label = "Demoralizing Roar"  # /reload in Bear: the button showed the Bear spell
t3 = page_view(pm, layout, "fight")["zones"]["left"][1][0]
check(t3["label"] == "Moonfire", "key 3 is named by its caster spell, not the form at /reload", t3)
want = [
    {"form": "Cat", "name": "Rake"},
    {"form": "Prowl", "name": "Ravage"},
    {"form": "Bear", "name": "Demoralizing Roar"},
]
check(t3["forms"] == want, "and by what it casts in each form", t3)
t1 = page_view(pm, layout, "fight")["zones"]["left"][2][0]
check(
    t1["label"] == "" and t1["forms"] == [{"form": "Cat", "name": "Claw"}, {"form": "Bear", "name": "Maul"}],
    "a key empty in caster form still shows its Cat and Bear spells",
    t1,
)
t2 = page_view(pm, layout, "fight")["zones"]["left"][0][0]
check(t2["forms"] == [], "a key with the same spell in every form has no form names", t2)
check(
    t3["byForm"] == {"0": "Moonfire", "72": "Rake", "84": "Ravage", "96": "Demoralizing Roar", "108": ""}, "byForm", t3
)
# the form marker: cut into the picture (16 px) when the page has main bar keys, so the phone can name them by form
from padmap import Item  # noqa: E402

pm.items["marker:form"] = Item(id="marker:form", kind="marker", r=(0.13, 0.17, 0.01, 0.015))
fight = page_view(pm, layout, "fight")
mk = [p for p in sprite_plan(pm, fight)[2] if p["id"] == "marker:form"]
check(len(mk) == 1 and mk[0]["dst"][2:] == (16, 16), "form marker in the picture", mk)
del pm.items["marker:form"]
cure = [t for z in util["zones"].values() for r in z for t in r if t["id"] == "bar:MULTIACTIONBAR1BUTTON2"][0]
check(cure["forms"] == [], "Shift row keys don't change with forms")
state.pm = pm
sender.log.clear()
r = post("/press?t=tok", {"id": "bar:ACTIONBUTTON3"})
check(sender.log == ["down 3", "up 3"], "in any form the tap presses the same key 3 (the game picks the spell)")
check(r.get("what") == "Moonfire / Cat Rake / Prowl Ravage / Bear Demoralizing Roar", "tap message names each form", r)

# solo: no party cards is normal, only the Party page asks for them
solo = PadMap.from_db({"pad": {"items": [{"id": "bar:ACTIONBUTTON3", "kind": "bar", "key": "3"}]}})
state.pm = solo
check(state.status() == "" and state.status("fight") == "", "solo: no 'join a party' nag on the Fight page")
check("join a party" in state.status("party"), "the Party page says how to get the cards")
s = json.loads(urllib.request.urlopen(base + "/status?t=tok&page=fight").read())
check(s["map"] == "" and s["pictures"], "status: per page, and why there are no pictures", s)
check("1 party cards" not in state.summary() and state.summary().startswith("Pad map: 1 bar buttons"), "summary")

# two taps at the same moment never mix their modifier keys
import time as _t  # noqa: E402


class SlowSender(DrySender):
    def down(self, key):
        super().down(key)
        _t.sleep(0.02)


slow = SlowSender()
pr = Presser(slow, ["wow"], True)
ts = [threading.Thread(target=pr.tap, args=(k,)) for k in ("SHIFT-NUMPAD1", "3")]
[t.start() for t in ts]
[t.join() for t in ts]
pairs = [slow.log[i : i + 2] for i in range(0, 4, 2)]
check(all(p[0].split()[1] == p[1].split()[1] for p in pairs), "each tap is down+up before the next one", slow.log)
srv.shutdown()
os.unlink(tmp.name)
# chat from the phone: one clean line, pasted (never typed), clipboard put back
from druidpad import clean_chat  # noqa: E402
from macos import DrySender, Presser  # noqa: E402

check(
    clean_chat("hi\nthere\t\x07 friend ") == "hi there friend" and len(clean_chat("x" * 400)) == 250,
    "chat text cleaned",
)
check(clean_chat(None) == "" and clean_chat("   ") == "", "nothing to say")
ds = DrySender()
ds.clip = "your clipboard"
pr = Presser(ds, ["World of Warcraft"])
check(pr.say("ALT-CTRL-NUMPADMINUS", "need heals?"), "chat sent")
check(
    ds.log[:2] == ["down ALT-CTRL-NUMPADMINUS", "up ALT-CTRL-NUMPADMINUS"]
    and "clip 'need heals?'" in ds.log
    and ds.log.index("down META-V") > ds.log.index("clip 'need heals?'")
    and ds.log[-3:] == ["down ENTER", "up ENTER", "clip 'your clipboard'"],
    "open the chat box, paste, Enter, clipboard back",
    ds.log,
)
ds.log.clear()
check(
    pr.paste("LF tank for SFK") and ds.log[-3:] == ["down META-V", "up META-V", "clip 'your clipboard'"],
    "open box: paste only, no Enter",
    ds.log,
)
# talents timeline: points to spend now first, then one per level; the plan's done entries listed apart
from padmap import COMMANDS, talent_timeline  # noqa: E402

tl = talent_timeline(
    {
        "level": 30,
        "unspent": 1,
        "spent": 20,
        "plan": [
            {"name": "Ferocity", "have": 5, "target": 5, "max": 5, "tab": "Feral"},
            {"name": "Blood Frenzy", "have": 0, "target": 2, "max": 2, "tab": "Feral"},
            {"name": "Leader of the Pack", "have": 0, "target": 1, "max": 1, "tab": "Feral"},
        ],
    }
)
check(
    [(r["level"], r["name"], r["rank"], r["now"]) for r in tl["rows"]]
    == [(30, "Blood Frenzy", "1/2", True), (31, "Blood Frenzy", "2/2", False), (32, "Leader of the Pack", "1/1", False)]
    and tl["done"] == ["Ferocity 5/5"],
    "talent timeline",
    tl,
)
check(talent_timeline({}) is None, "no talent data: none")
tl2 = talent_timeline(
    {
        "level": 30,
        "unspent": 0,
        "spent": 21,
        "plan": [
            {"name": "Furor", "have": 3, "target": 1, "max": 5},
            {"name": "Furor", "have": 3, "target": 3, "max": 5},
            {"name": "Furor", "have": 3, "target": 4, "max": 5},
        ],
    }
)
check(
    tl2["done"] == ["Furor 3/5"] and [r["rank"] for r in tl2["rows"]] == ["4/5"], "one point per entry: done once", tl2
)
check(
    COMMANDS["reload"][1] == "/reload" and all(c[1].startswith("/") for c in COMMANDS.values()),
    "commands are slash commands",
)
from pathlib import Path  # noqa: E402

# rotation page: steps with keys, a tap presses the step's main bar key; caster-bar spells (Roots) only show their key
rot = PadMap.from_db(
    {
        "pad": {
            "items": [{"id": "bar:ACTIONBUTTON2", "kind": "bar", "key": "2"}],
            "rotation": {
                "level": 31,
                "forms": [
                    {
                        "id": "cat",
                        "title": "Cat",
                        "steps": [
                            {"spell": "Rake", "key": "2", "button": 2, "form": "cat", "tip": "Bleed first"},
                            {"spell": "Rip", "key": "4", "button": 4, "form": "cat", "finisher": True},
                        ],
                        "pre": [{"spell": "Prowl", "key": "7", "tip": "Sneak in"}],
                        "tips": [{"spell": "Entangling Roots", "key": "6", "text": "Shifts you out"}],
                    }
                ],
            },
        }
    }
)
rv = page_view(rot, load_layout(), "rotation")["rotation"]
check(
    [(s["spell"], s["key"], s["id"]) for s in rv["forms"][0]["steps"]]
    == [("Rake", "2", "bar:ACTIONBUTTON2"), ("Rip", "4", None)]
    and rv["forms"][0]["steps"][1]["finisher"]
    and rv["forms"][0]["tips"][0]["tip"] == "Shifts you out"
    and rv["forms"][0]["pre"][0]["spell"] == "Prowl"
    and "next" not in rv,
    "rotation page: before the pull, steps with keys, taps only where a key is saved, tips",
    rv,
)
check(page_view(PadMap(), load_layout(), "rotation")["rotation"] is None, "no rotation saved yet: none")

import druidpad as _dp  # noqa: E402

check('not text.startswith("/")' in Path(_dp.__file__).read_text(), "a typed /command runs as a command")
done("py_druidpad_test")
