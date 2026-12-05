"""DruidPad logic that needs no Mac: WoW key names, the pad map Druid Kit saves, page layouts, tap -> key.

The addon (DruidKit_Pad.lua) writes DruidKitDB.pad on every /reload and logout: each button's place on screen
(fractions of the game screen, top-left origin), its key and its spell. This module turns that into what the
phone shows and which key a tap presses.
"""

from __future__ import annotations

import glob
import json
import os
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from save_state import as_list, read_lua  # noqa: E402

# macOS virtual key codes for WoW key names (US layout positions)
KEYCODES = {
    "A": 0, "S": 1, "D": 2, "F": 3, "H": 4, "G": 5, "Z": 6, "X": 7, "C": 8, "V": 9, "B": 11, "Q": 12,
    "W": 13, "E": 14, "R": 15, "Y": 16, "T": 17,
    "O": 31, "U": 32, "I": 34, "P": 35, "L": 37, "J": 38, "K": 40, "N": 45, "M": 46,
    "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28, "0": 29,
    "]": 30, "[": 33, "'": 39, ";": 41, "\\": 42, ",": 43, "/": 44, ".": 47, "`": 50,
    "TAB": 48, "SPACE": 49, "ESCAPE": 53, "ENTER": 36, "BACKSPACE": 51,
    "NUMPADDECIMAL": 65, "NUMPADMULTIPLY": 67, "NUMPADPLUS": 69, "NUMPADDIVIDE": 75, "NUMPADMINUS": 78,
    "NUMPAD0": 82, "NUMPAD1": 83, "NUMPAD2": 84, "NUMPAD3": 85, "NUMPAD4": 86, "NUMPAD5": 87,
    "NUMPAD6": 88, "NUMPAD7": 89, "NUMPAD8": 91, "NUMPAD9": 92,
    "F1": 122, "F2": 120, "F3": 99, "F4": 118, "F5": 96, "F6": 97, "F7": 98, "F8": 100, "F9": 101,
    "F10": 109, "F11": 103, "F12": 111,
}  # fmt: skip
MODS = ("ALT", "CTRL", "SHIFT", "META")
NICE = {"ALT": "Opt", "CTRL": "Ctrl", "SHIFT": "Shift", "META": "Cmd", "ESCAPE": "Esc", "SPACE": "Space"}


def parse_key(name: str | None) -> tuple[tuple[str, ...], str] | None:
    """'CTRL-SHIFT-NUMPAD1' -> (('CTRL', 'SHIFT'), 'NUMPAD1'); 'SHIFT--' -> (('SHIFT',), '-'). None if unusable."""
    if not name:
        return None
    mods, rest = [], name.upper()
    while True:
        for m in MODS:
            if rest.startswith(m + "-") and len(rest) > len(m) + 1:
                mods.append(m)
                rest = rest[len(m) + 1 :]
                break
        else:
            break
    if rest not in KEYCODES:
        return None
    return tuple(mods), rest


def key_text(name: str | None) -> str:
    """Short label for the phone: 'SHIFT-1' -> 'Shift+1', 'CTRL-SHIFT-NUMPAD1' -> 'Ctrl+Shift+Num1'."""
    p = parse_key(name)
    if not p:
        return ""
    mods, key = p
    key = NICE.get(key, key.replace("NUMPADDECIMAL", "Num.").replace("NUMPADPLUS", "Num+"))
    key = key.replace("NUMPADMINUS", "Num-").replace("NUMPADMULTIPLY", "Num*").replace("NUMPADDIVIDE", "Num/")
    key = key.replace("NUMPAD", "Num")
    mac_order = ("CTRL", "ALT", "SHIFT", "META")  # as Mac menus write them: Control, Option, Shift, Command
    return "+".join([NICE[m] for m in sorted(mods, key=mac_order.index)] + [key])


# ---------------------------------------------------------------------------
# Finding and reading the save
# ---------------------------------------------------------------------------
WOW_ROOTS = [
    "/Applications/World of Warcraft",
    "~/Applications/World of Warcraft",
    "~/mnt/World of Warcraft",
]


def find_saved(roots: list[str] | None = None) -> str | None:
    """Newest DruidKit.lua under any WoW install's WTF folder (per-character SavedVariables)."""
    found = []
    for root in roots or WOW_ROOTS:
        pattern = os.path.join(os.path.expanduser(root), "_*_", "WTF", "Account", "*", "*", "*", "SavedVariables")
        found += glob.glob(os.path.join(pattern, "DruidKit.lua"))
    return max(found, key=os.path.getmtime) if found else None


@dataclass
class Item:
    id: str
    kind: str  # bar, card, cardbtn, pet, petbtn, kit, opt, panel
    key: str | None = None
    label: str | None = None
    r: tuple[float, float, float, float] | None = None  # x, y, w, h as screen fractions, top-left origin
    card: int | None = None
    item: int | None = None
    unit: str | None = None
    confirm: bool = False  # Options: the phone asks for a second tap first


@dataclass
class PadMap:
    items: dict[str, Item] = field(default_factory=dict)
    labels: dict[int, str] = field(default_factory=dict)
    aspect: float | None = None
    saved_at: int = 0
    talents: dict = field(default_factory=dict)
    rotation: dict = field(default_factory=dict)

    @classmethod
    def from_db(cls, db: dict) -> PadMap:
        pad = (db or {}).get("pad") or {}
        pm = cls(aspect=pad.get("aspect"), saved_at=int(pad.get("savedAt") or 0))
        for t in as_list(pad.get("items")):
            if not isinstance(t, dict) or "id" not in t:
                continue
            r = as_list(t.get("r"))
            pm.items[t["id"]] = Item(
                id=t["id"],
                kind=t.get("kind", ""),
                key=t.get("key"),
                label=t.get("label"),
                r=tuple(float(v) for v in r) if len(r) == 4 else None,
                card=t.get("card"),
                item=t.get("item"),
                unit=t.get("unit"),
                confirm=t.get("confirm") is True,
            )
        for k, v in (pad.get("labels") or {}).items():
            if isinstance(k, int) and isinstance(v, str):
                pm.labels[k] = v
        if isinstance(pad.get("talents"), dict):
            pm.talents = pad["talents"]
        if isinstance(pad.get("rotation"), dict):
            pm.rotation = pad["rotation"]
        return pm

    @classmethod
    def load(cls, path: str) -> PadMap:
        return cls.from_db(read_lua(path).get("DruidKitDB") or {})

    def cards(self) -> list[Item]:
        return sorted((i for i in self.items.values() if i.kind == "card" and i.r), key=lambda i: int(i.id[5:]))

    def hit(self, card: int, fx: float, fy: float) -> Item | None:
        """The card button under a tap at (fx, fy), fractions of the card. Spell buttons win, then the fixes on
        the portrait, then the card itself (= target that person)."""
        c = self.items.get(f"card:{card}")
        if not c or not c.r:
            return None
        x, y = c.r[0] + fx * c.r[2], c.r[1] + fy * c.r[3]
        inside = [
            i
            for i in self.items.values()
            if i.kind == "cardbtn" and i.card == card and i.r and i.item != 13 and _contains(i.r, x, y)
        ]
        if inside:
            return min(inside, key=lambda i: i.item or 99)
        return self.items.get(f"card:{card}:13")


def _contains(r, x, y, pad=0.002):
    return r[0] - pad <= x <= r[0] + r[2] + pad and r[1] - pad <= y <= r[1] + r[3] + pad


# ---------------------------------------------------------------------------
# Pages: what the phone shows
# ---------------------------------------------------------------------------
def load_layout(path: str | None = None) -> dict:
    with open(path or os.path.join(HERE, "layout.json"), encoding="utf-8") as f:
        return json.load(f)


# A druid's forms swap the main bar (ActionButton1-12) to a page of its own: slot = page offset + button number.
# Travel and Aquatic Form keep the caster bar.
FORM_PAGES = (("", 0), ("Cat", 72), ("Prowl", 84), ("Bear", 96), ("Moonkin", 108))


def main_bar_number(tid: str) -> int | None:
    if not tid.startswith("bar:ACTIONBUTTON"):
        return None
    try:
        return int(tid[len("bar:ACTIONBUTTON") :])
    except ValueError:
        return None


def form_names(pm: PadMap, tid: str) -> list[tuple[str, str]]:
    """What a main bar key casts in each form: [("", "Wrath"), ("Bear", "Maul"), ("Cat", "Claw")].
    Only forms with a spell on that key; [] for other buttons or when every form has the same spell."""
    n = main_bar_number(tid)
    if not n:
        return []
    out = [(form, pm.labels[off + n]) for form, off in FORM_PAGES if pm.labels.get(off + n)]
    return out if len({name for _, name in out}) > 1 else []


def say_pressed(pm: PadMap, it: Item) -> str:
    """Words for what a tap did. A main bar key casts your current form's spell, so it names them all."""
    forms = form_names(pm, it.id)
    if forms:
        return " / ".join(f"{form} {name}" if form else name for form, name in forms)
    n = main_bar_number(it.id)
    return (pm.labels.get(n) if n else None) or it.label or ""


MAC_TILES = {"mac:restart": "Restart DruidPad on the Mac"}  # tiles for DruidPad itself, not WoW keys

# Slash commands the phone can run (player, 1 Dec: typing /reload and /dk ... is annoying). Only these: Druid Kit's
# chat key opens an empty chat box, DruidPad pastes the command and presses Enter. id -> (label, command, confirm)
COMMANDS = {
    "reload": ("Reload UI", "/reload", True),
    "keys": ("Phone keys (after an update)", "/dk pad keys", False),
    "dpad": ("Controller buttons", "/dk pad dpad", False),
    "newspells": ("New spells onto bars", "/dk newspells", False),
    "talent": ("Next talent", "/dk talent", False),
    "bags": ("Bag check", "/dk bags", False),
    "test": ("Phone key test", "/dk pad test", False),
    "mats": ("Bank herbs and mats", "/dk bank mats on", False),
}


# Chat: WoW's own Enter key opens the chat box (Blizzard's binding). An addon opening it taints the chat and, through
# it, the Gamepad UI ("Druid Kit has been blocked from an action only available to the Blizzard UI", 1 Dec).
# DruidPad pastes the channel + text, then presses Enter.
OPEN_CHAT_KEY = "ENTER"
CHANNELS = {
    "here": ("Open box", None),  # paste into the text box that's open, no Enter
    "say": ("Say", "/s "),
    "party": ("Party", "/p "),
    "guild": ("Guild", "/g "),
    "reply": ("Reply", "/r "),
}


def talent_timeline(t: dict, limit: int = 40) -> dict | None:
    """The talent plan as a timeline: which point at which level. From the save's pad.talents (Druid Kit reads your
    tree at /reload): points you can spend now come first, then one per level."""
    if not t:
        return None
    lvl, unspent = int(t.get("level") or 0), int(t.get("unspent") or 0)
    done, rows, k = [], [], 0
    for e in as_list(t.get("plan")):
        if not isinstance(e, dict) or not e.get("name"):
            continue
        have, mx = int(e.get("have") or 0), int(e.get("max") or 0)
        target = min(int(e.get("target") or 0), mx or int(e.get("target") or 0))
        if have >= target:  # one entry per point in the order: a talent shows once, at its current rank
            label = f"{e['name']} {have}/{mx or target}"
            if label not in done:
                done.append(label)
            continue
        for r in range(have + 1, target + 1):
            level = lvl if k < unspent else lvl + (k - unspent + 1)
            if level > 60 or len(rows) >= limit:
                break
            rows.append(
                {
                    "level": level,
                    "name": e["name"],
                    "rank": f"{r}/{mx or target}",
                    "tree": e.get("tab") or "",
                    "now": k < unspent,
                }
            )
            k += 1
    return {"level": lvl, "unspent": unspent, "spent": int(t.get("spent") or 0), "done": done, "rows": rows}


def rotation_view(pm: PadMap) -> dict | None:
    """The Rotation page: per form, before the pull, then the steps in order (spell, key, a short tip), then situational
    tips.
    From the save's pad.rotation (DruidKit_Rotation.lua reads your level, spells, talents and bars at /reload). A step
    on a main bar key is tappable: it presses that key, which casts the step's spell in that form."""
    r = pm.rotation
    if not r:
        return None

    def step(s: dict) -> dict:
        n = s.get("button")
        tid = f"bar:ACTIONBUTTON{int(n)}" if isinstance(n, (int, float)) and s.get("form") != "caster" else None
        it = pm.items.get(tid) if tid else None
        return {
            "spell": s.get("spell") or "",
            "tip": s.get("tip") or s.get("text") or "",
            "key": s.get("key") or "",
            "id": tid if it and parse_key(it.key) else None,
            "have": s.get("have") is not False,
            "finisher": s.get("finisher") is True,
            "alt": s.get("alt") is True,
            "anytime": s.get("anytime") is True,
        }

    forms = []
    for f in as_list(r.get("forms")):
        if not isinstance(f, dict):
            continue
        forms.append(
            {
                "id": f.get("id") or "",
                "title": f.get("title") or "",
                "pre": [step(s) for s in as_list(f.get("pre")) if isinstance(s, dict)],
                "steps": [step(s) for s in as_list(f.get("steps")) if isinstance(s, dict) and s.get("spell")],
                "tips": [step(s) for s in as_list(f.get("tips")) if isinstance(s, dict)],
            }
        )
    return {"level": int(r.get("level") or 0), "forms": forms, "mode": r.get("mode") or "cat"}


def tile(pm: PadMap, tid: str, main: bool = False) -> dict:
    if tid.startswith("cmd:") and tid[4:] in COMMANDS:
        label, _, confirm = COMMANDS[tid[4:]]
        return {
            "id": tid,
            "label": label,
            "forms": [],
            "key": "",
            "live": False,
            "ok": True,
            "main": False,
            "confirm": confirm,
        }
    if tid in MAC_TILES:
        return {
            "id": tid,
            "label": MAC_TILES[tid],
            "forms": [],
            "key": "",
            "live": False,
            "ok": True,
            "main": False,
            "confirm": True,
        }
    it = pm.items.get(tid)
    n = main_bar_number(tid)
    label = (pm.labels.get(n) if n else None) or (it.label if it else None)  # caster spell, whatever form at /reload
    by_form = {str(off): pm.labels.get(off + n) or "" for _, off in FORM_PAGES} if n else None
    return {
        "id": tid,
        "label": label or "",
        "forms": [{"form": form, "name": name} for form, name in form_names(pm, tid) if form],
        "key": key_text(it.key) if it else "",
        "live": bool(it and it.r),
        "ok": bool(it and parse_key(it.key)),
        "main": main,
        "confirm": bool(it and it.confirm),
        # main bar: the spell on this key in each form (page offset -> name); the phone picks one by the form
        # marker in the picture (Druid Kit colours it by the form you're in)
        "byForm": by_form,
    }


MARKER = "marker:form"  # a square on Druid Kit's phone bar whose colour says which form you're in


def page_view(pm: PadMap, layout: dict, page: str) -> dict:
    """The tiles of one page for the phone: zones of rows of tiles."""
    spec = layout["pages"][page]
    main = spec.get("main")
    out = {"page": page, "kind": spec.get("kind", "tiles"), "zones": {}}
    for zone, rows in spec.get("zones", {}).items():
        out["zones"][zone] = [[tile(pm, t, t == main) for t in row] for row in rows]
    if out["kind"] == "talents":
        out["talents"] = talent_timeline(pm.talents)
    if out["kind"] == "rotation":
        out["rotation"] = rotation_view(pm)
    if out["kind"] == "party":
        out["cards"] = [party_row(pm, c) for c in pm.cards() if c.r[2] > 0 and c.r[3] > 0]
    pid = spec.get("panel")  # a Druid Kit panel shown live on this page (Options: the status line)
    panel = pm.items.get(pid) if pid else None
    height = float(spec.get("panelHeight", 0.3))  # share of the page the panel takes (Steps: most of it)
    if panel and panel.r and panel.r[2] > 0 and panel.r[3] > 0:
        out["panel"] = {"id": pid, "aspect": _aspect(pm, panel.r), "height": height, "label": panel.label or ""}
    elif pid:  # not on screen at the last /reload: the phone says so
        out["panel"] = {"id": pid, "aspect": 0, "height": height, "label": "Steps" if pid == "panel:steps" else ""}
    if out["kind"] == "chat":  # the channels (WoW's own Enter opens the chat box: no Druid Kit key needed)
        out["channels"] = [{"id": c, "label": CHANNELS[c][0], "ok": True} for c in CHANNELS]
    if out["kind"] == "kit":
        kit = [i for i in pm.items.values() if i.kind == "kit"]
        order = layout.get("kit_order", [])
        kit.sort(key=lambda i: order.index(i.id) if i.id in order else 99)
        out["zones"] = {"center": [[tile(pm, i.id) for i in kit[n : n + 3]] for n in range(0, len(kit), 3)]}
    return out


SPELL_ITEMS = range(1, 8)  # a card's spell buttons; 8-12 are the fixes on the portrait, 13 = the card itself


def card_header(pm: PadMap, card: int) -> tuple[float, float, float, float] | None:
    """The card without its row of spell buttons: portrait (with the P/C/!/T/R fixes), name, health and mana.
    The phone shows the spells as big tiles of their own beside it."""
    c = pm.items.get(f"card:{card}")
    if not c or not c.r:
        return None
    x, y, w, h = c.r
    tops = [b.r[1] for k in SPELL_ITEMS if (b := pm.items.get(f"card:{card}:{k}")) and b.r and b.r[1] > y]
    if not tops:
        return c.r
    cut = min(tops) - h * 0.02
    return (x, y, w, max(cut - y, h * 0.4))


def _btn(pm: PadMap, it: Item) -> dict:
    return {"id": it.id, "label": it.label or "", "ok": bool(parse_key(it.key)), "live": bool(it.r)}


def pet_src(pm: PadMap, it: Item):
    """A pet heal's picture: the same spell's button on a card (bigger, same cooldown), else the pet's own button."""
    if it.label:
        for c in sorted(pm.cards(), key=lambda c: c.id):
            for k in SPELL_ITEMS:
                b = pm.items.get(f"{c.id}:{k}")
                if b and b.r and b.label == it.label:
                    return b.r
    return it.r


def party_row(pm: PadMap, c: Item) -> dict:
    """One person on the phone: their card's top part, their spells as tiles, and their pet's row if there is one."""
    n = int(c.id[5:])
    hdr = card_header(pm, n)
    spells = [b for k in SPELL_ITEMS if (b := pm.items.get(f"card:{n}:{k}")) and b.label]
    row = {
        "card": n,
        "unit": c.unit,
        "aspect": _aspect(pm, hdr),
        "hdr": round(hdr[3] / c.r[3], 4),  # header height as a fraction of the card: taps map back to the card
        "btns": [_btn(pm, b) for b in spells],
        "pet": None,
    }
    p = pm.items.get(f"pet:{n}")
    if p and p.r and p.r[2] > 0 and p.r[3] > 0:
        heals = [b for k in (4, 3, 2) if (b := pm.items.get(f"pet:{n}:{k}")) and b.label]  # Rejuv, Regrowth, HT
        row["pet"] = {"id": p.id, "aspect": _aspect(pm, p.r), "btns": [_btn(pm, b) for b in heals]}
    return row


def _aspect(pm: PadMap, r) -> float:
    return round((r[2] * (pm.aspect or 16 / 10)) / r[3], 4)


def sprite_plan(pm: PadMap, view: dict, tile_px: int = 112, card_w: int = 520) -> tuple[int, int, list[dict]]:
    """Where each crop goes in the frame picture (one JPEG per frame): tiles in a row, cards below.
    Returns (width, height, [{'id', 'src': game rect, 'dst': (x, y, w, h)}])."""
    plan, x, y, row_h = [], 0, 0, 0
    width = max(card_w, tile_px * 8)
    tiles = [t for rows in view["zones"].values() for row in rows for t in row if t["live"]]
    seen = set()
    for t in tiles:
        if t["id"] in seen:
            continue
        seen.add(t["id"])
        if x + tile_px > width:
            x, y = 0, y + row_h
            row_h = 0
        plan.append({"id": t["id"], "src": pm.items[t["id"]].r, "dst": (x, y, tile_px, tile_px)})
        x += tile_px
        row_h = max(row_h, tile_px)
    y += row_h
    mark = pm.items.get(MARKER)
    if mark and mark.r and any(t.get("byForm") for t in tiles):  # 16 px of it is plenty to read a colour
        plan.append({"id": MARKER, "src": mark.r, "dst": (0, y, 16, 16)})
        y += 16
    panel = view.get("panel")
    if panel and panel.get("aspect"):
        h = int(round(card_w / panel["aspect"]))
        plan.append({"id": panel["id"], "src": pm.items[panel["id"]].r, "dst": (0, y, card_w, h)})
        y += h
    for c in view.get("cards", []):  # party: each card's top part, then its spell tiles, then its pet
        h = int(round(card_w / c["aspect"]))
        plan.append({"id": f"card:{c['card']}", "src": card_header(pm, c["card"]), "dst": (0, y, card_w, h)})
        y += h
        btns = [(b, pm.items[b["id"]].r) for b in c["btns"] if b["live"]]
        pet = c.get("pet")
        if pet:
            ph = int(round(card_w / pet["aspect"]))
            plan.append({"id": pet["id"], "src": pm.items[pet["id"]].r, "dst": (0, y, card_w, ph)})
            y += ph
            btns += [(b, pet_src(pm, pm.items[b["id"]])) for b in pet["btns"] if b["live"]]
        x = 0
        for b, src in btns:
            if x + tile_px > width:
                x, y = 0, y + tile_px
            plan.append({"id": b["id"], "src": src, "dst": (x, y, tile_px, tile_px)})
            x += tile_px
        if btns:
            y += tile_px
    return width, max(y, 1), plan


def press_target(pm: PadMap, req: dict) -> Item | None:
    """What a tap means: {'id': 'bar:ACTIONBUTTON3'}, {'card': 2, 'fx': 0.4, 'fy': 0.8}, or {'card': 2, 'target':
    true} (the phone has no picture of the card, so it only targets: no spell cast blind)."""
    if "card" in req and req.get("target") is True:
        try:
            return pm.items.get(f"card:{int(req['card'])}:13")
        except (TypeError, ValueError):
            return None
    if "card" in req:
        try:
            card, fx, fy = int(req["card"]), float(req["fx"]), float(req["fy"])
        except (KeyError, TypeError, ValueError):
            return None
        if not (0 <= fx <= 1 and 0 <= fy <= 1):
            return None
        return pm.hit(card, fx, fy)
    it = pm.items.get(str(req.get("id", "")))  # a tile: bar key, kit, option, a card's spell, a pet's button
    return it if it and it.kind in ("bar", "kit", "opt", "cardbtn", "petbtn") else None
