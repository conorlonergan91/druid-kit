# DruidPad: your WoW buttons on your iPhone

The iPhone sits between your Joy-Cons in a 3D-printed grip. The Mac copies your real in-game buttons onto the phone
live: the same icons, cooldown sweeps, range and mana colouring. Tapping one presses that button's key in WoW.

```
 [Joy-Con L] [ iPhone: Fight / Party / Utility / Kit ] [Joy-Con R]   ~~ Wi-Fi ~~>   Mac: druidpad.py  ->  WoW
                       ^ pictures of your buttons <-------------------------------- screen
```

- **Fight:** your real buttons, big, with the spell's name underneath (★ marks MAIN). Keys 2, 3 (MAIN) and 1 down the left edge (6, 7, 8 next to them); 4, 5 and Attack down the right edge
  (9, -, = next to them); forms, Nature's Grasp, potion, food and Mark of the Wild in the middle. The main bar
  changes with your form in game, so the phone follows Bear, Cat, Prowl and Moonkin by itself: the pictures are
  your real bar, and a tap on key 3 casts whatever 3 is in your current form. Without pictures, each key lists
  its spell per form ("Moonfire, Bear: Maul, Cat: Claw"), and so does the message after a tap. Travel and
  Aquatic Form use your caster bar.
- **Party:** one row per person: the top of their Druid Kit party card (portrait, name, health, LOW / !! / DEAD in
  words, HoT timers) and their spells as big tiles beside it. Tap a spell tile to cast it on that person, tap
  P / C / ! / T / R on the portrait for the fixes, or anywhere else on the card to target them. A hunter's or
  warlock's pet gets its own row just under them, almost as big: tap the pet's bar to target it, or its
  Rejuvenation / Regrowth / Healing Touch tiles to heal it.
- **Steps:** Druid Kit's steps window, big and live, with big Back / Done / Skip and < Prev / Now / Next > / Go
  buttons under it (the same as the window's own buttons).
- **Utility:** the Shift row (Mark of the Wild, Thorns, food, hearthstone, herbs, potion, Revive, Moonglade) and forms.
- **Kit:** Druid Kit's windows and modes (steps, heal/quest mode, autorun, bag check, Go to, guide).
- **Options:** Healer mode and Bear / quest mode (bars and that mode's gear), save the gear you wear as your healer
  or bear set, party view on / off / preview, auto-Greed on / off, and Reload. Reload and the two "save gear"
  buttons ask first: the button says "Tap again", and only the second tap within 3 seconds sends the key. Mode
  changes in combat happen when the fight ends (Druid Kit queues them). At the top, the page shows Druid Kit's
  status line live from your screen (see below), so you can see what's on before and after a tap.

## The status line (in game)

A small panel (top right, under the minimap) says in words what Druid Kit is set to right now:

```
Mode: HEALING
Gear: healing set on (all 14 pieces)
Party view: on   ·   Auto-Greed: off
```

If you're not wearing your mode's whole set, the gear line starts with **!** and says how many pieces are on, and
"(you wear the questing set)" when it's the other set. Alt+H (or Options > Healer / Bear mode) wears the right one.
Shift+drag moves it. `/dk pad status off` hides it (the Options page then can't show it), `/dk pad status on`
shows it, `/dk pad status reset` puts it back, and `/dk pad status` prints the three lines in chat.

The top-right box says in words what happened: "Rejuvenation on card 2" (card 1 is you), "WoW not in front", "Mac not reachable".

## 1. In game (once)

1. Quit WoW completely (Cmd+Q) and start it again, because DruidPad adds a new addon file.
2. Type `/dk pad keys`. This gives every party card button, and every Options button, a key on the numpad. A MacBook has no numpad, so these
   keys are free. The phone sends them for you. It also gives the main bar its own copy on Numpad * and / (with
   modifiers) that follows Bear, Cat and Prowl: with the Gamepad UI on, the hidden Blizzard bar stops following
   forms, so its keys 1-= would cast caster spells (and shift you out) in Bear or Cat.
   The names under those keys follow your form too: Druid Kit colours a small square on its phone bar by the
   form you're in, and the phone reads it from the picture.
   Controller d-pad: `/dk pad dpad` (out of combat) puts Bear (up), Cat (right) and Aquatic (left) on the Gamepad
   UI's d-pad, and Healing Touch, your best healing potion, a bandage and a drink on ZR + d-pad (up, left, right,
   down). What was there moves to a free Shift-row slot. Run it again when you have new potions or drinks.
3. Join a party, or type `/dk party test` to preview the cards, then `/reload`. This saves where every button is
   on your screen.

Moved the party view or a bar later? Type `/reload` and the phone picks it up within 2 seconds.

## 2. On the Mac (once)

DruidPad runs as its own small app, **DruidPad.app**, so macOS gives its two permissions to DruidPad only, never to
Terminal (anything you run in Terminal would get them too).

1. In Terminal, run the installer. It needs no permissions itself:

   ```bash
   cd ~/projects/druid-kit
   sh druidpad/app/install.sh
   ```

   It puts DruidPad's Python packages in a folder of its own (`~/Library/Application Support/DruidPad`), builds
   `/Applications/DruidPad.app` (with the leaf-paw icon from `app/icon.svg`) with Apple's compiler (`xcode-select --install` if it asks) and signs it for this
   Mac only.
2. Open **DruidPad** (Spotlight: DruidPad). "DruidPad" appears in the menu bar at the top right and the phone link
   page opens, with a QR code.
3. macOS asks to let DruidPad control the computer: choose **Open System Settings** and turn **DruidPad** on under
   **Accessibility** (to press keys). Then choose **Allow pictures…** in DruidPad's menu and turn DruidPad on under
   **Screen & System Audio Recording** (to see your buttons).
4. In DruidPad's menu choose **Stop DruidPad**, then open it again so macOS uses both.

The menu says in words what works: `Keys: allowed`, `Pictures: allowed`, what the pad map holds, whether the phone
is connected and whether WoW is in front. The menu bar reads **DruidPad !** when something needs you. **Show phone
link** (or opening DruidPad again) shows the link page.

- The link looks like `http://192.168.1.20:8765/?t=...`. The `t=` part is a password, so only your phone can press
  keys. It stays the same every time. Use DruidPad on your home Wi-Fi, not on public Wi-Fi.
- The page also shows a link by the Mac's name (`http://Your-Mac.local:8765/...`). It keeps working when the
  router gives the Mac a new address, so use that one for the Home Screen if it opens on the phone.
- The phone stays awake while DruidPad is open on it, from your first tap. Safari's screen lock needs https and
  DruidPad is plain http on your Wi-Fi, so it plays a tiny silent video on a loop instead. If your phone still
  sleeps, set Settings > Display & Brightness > Auto-Lock to Never while you play.
- The app finds Druid Kit's save in your WoW folder by itself.
- No pictures yet (no Screen Recording permission, or WoW minimised)? The phone still works and shows spell names
  and keys instead.
- **Restarting:** DruidPad restarts by itself a few seconds after its files change (a `git pull` or an update), and
  the phone reloads its page by itself when it notices. To restart by hand: **Restart DruidPad** in its menu bar
  menu, or Options > **Restart DruidPad on the Mac** on the phone (asks for a second tap). A restart keeps the
  same program, so the permissions stay.
- Running `install.sh` again (after moving the folder or updating DruidPad) may mean allowing DruidPad again.
- Uninstall: drag DruidPad from Applications to the Bin, remove it from both Privacy lists, and delete
  `~/Library/Application Support/DruidPad`.
- Terminal instead (for changes and Joy-Cons): `python3 druidpad/druidpad.py` works too, but then Terminal needs
  both permissions. Turn them off again when you're done.

## 3. On the iPhone (once)

Join the same Wi-Fi, open the link in **Safari**, then Share > **Add to Home Screen**. Open it from there, full
screen, and turn the phone sideways.

## Joy-Cons

Spells are on the phone; the Joy-Cons do everything else through WoW Forever's own controller interface:
moving, the camera, talking to NPCs, looting, bags, merchants, trainers, quest windows, menus and targeting.

1. Pair them in System Settings > Bluetooth: hold the small sync button on each Joy-Con's rail until the lights
   run, then Connect. Paired together, they should act as one controller; holding Capture and Home for a few
   seconds switches between one combined controller and two (Apple's way on iPhone and iPad; recent macOS should
   match).
2. In WoW: Esc > Options > Gameplay > **Gamepad** > tick **Enable Gamepad UI**. Keyboard and mouse
   (and so the phone) keep working next to it.
3. Its buttons are fixed. Forever's own button prompts on screen show what each one does in a window. Leave the
   controller's own action bars empty (Edit Mode's Compact Action Bar keeps them small), since spells come from
   the phone.
4. **Phone corner.** Everything the phone copies from your screen sits in one small block, top left (on by default):
   the phone bar, Druid Kit's status line and the steps window, stacked and shrunk to 70%. The phone shows them
   big. In the corner the steps window drops Back, Done, Skip, < Prev, Now, Next > and Go (the phone's Steps
   page has them); Lore, Keys, Vendor, Buff and Hide stay. Shift+drag the phone bar or the status line to move the block (then `/reload` so the phone finds it);
   `/dk pad corner off` gives each panel its own place and size back. Hiding them completely isn't possible: the
   phone only sees what's on the screen. Other Druid Kit panels you can hide or move yourself: `/dk tracker off`
   (catch-up), `/dk hud off` (the battle-ready bar; `/dk unlock` to drag it, `/dk lock` after).
5. The Gamepad UI hides Blizzard's action bars, but their keys still cast, so the phone keeps working. For its
   pictures, Druid Kit then shows a slim **phone bar** (top left): your main bar (it follows Bear, Cat and Prowl),
   the Shift row, the bottom-right bar and your forms, with cooldowns, range and mana. It's only a picture for the
   phone (no clicks) and hides by itself when Blizzard's bars are back. Shift+drag moves it (then `/reload` so the
   phone finds it again); `/dk pad bar off` hides it (the phone then shows names only).
6. Typing (chat, whispers, names) still needs a keyboard.

Druid Kit's own windows (bag check, steps, guide) aren't controller windows: use the phone's Kit and Options pages
for those. `/dk pad gamepad` prints these steps in game.

An earlier DruidPad bound the controller's buttons to keys itself. If you ran that `/dk pad gamepad`, type
`/dk pad gamepad off` once: it removes exactly those bindings (buttons you set yourself stay) and gives ZL and L
back their default roles.

The Terminal fallback `python3 druidpad/druidpad.py --joycon` (buttons as keys) is only for a controller WoW
doesn't see; it needs Accessibility for Terminal.

## The grip for iPhone 16

- **Recommended:** Self clamping phone Joycon grip controller, https://makerworld.com/models/926619.
  It has printed rails (no Nintendo parts) and clamps any phone up to 20 cm with a rubber band, so it works with or
  without a case. About 4 h at 0.2 mm, 2 walls, 15% infill. Lightly sand where the band sits.
- **Alternative:** iPhone to Handheld (MagSafe), https://makerworld.com/models/484974. Print the *iPhone* version,
  not Plus. It needs a MagSafe magnet ring (54.6 mm outer, 45.8 mm inner, under 2.5 mm thick) dropped in at a print
  pause. Makers reported weak magnet hold and fragile rails.

## Changing the pages

Edit `layout.json`. Each tile is `bar:<WoW binding>`, for example `bar:ACTIONBUTTON3` (main bar key 3),
`bar:MULTIACTIONBAR1BUTTON5` (Shift+3) or `bar:SHAPESHIFTBUTTON1` (first form). In `left`, the first tile of each
row sits at the edge; in `right`, the last one does. Restart the script after a change.

## Blizzard's rules

One tap sends one keybind, which is one action. Nothing repeats, chains or runs on a timer. The Mac only presses keys
that Druid Kit saved for a button, and only while WoW is the front window. The pictures are a copy of what's already
on your screen (like a second display): nothing is read out of the game. Keep it this way, because hardware or
software that does several actions from one press can get an account actioned.

## How it works (for changes)

- `DruidKit/DruidKit_Pad.lua`: hidden secure buttons that copy each party card button (spell slot, person) out of
  combat and get the numpad keys. On every /reload and logout it writes `DruidKitDB.pad`: each button's place
  (fractions of the screen), key and spell.
- `padmap.py`: reads that save, builds the pages, works out which button a tap on a card means.
- `macos.py`: presses keys (Quartz events) and pictures the WoW window (Quartz, or ScreenCaptureKit on newer macOS),
  cropping the buttons into one JPEG per frame (up to 12 a second).
- `druidpad.py`: the small web server the phone talks to. `pad.html`: the phone page.
- `app/`: DruidPad.app. `launcher.c` is the app's own program: it starts `run.sh` (and so Python) as its child and
  stays its parent, which is how macOS knows the permissions belong to DruidPad. `menubar.py` is the menu bar
  item, `install.sh` builds the app.
- Tests: `tests/pad_test.py` (addon), `tests/py_druidpad_test.py` (server, dry run) and
  `tests/py_druidpad_app_test.py` (the app). Try the phone page on any
  computer with `python3 druidpad/druidpad.py --dry-run` (keys are printed, no pictures).

## Chat page (typing from the phone)

The player asked for this one, so it goes beyond "one tap = one keypress": the Chat page sends a whole line of text.
Type it, or tap the microphone on the iPhone keyboard and speak, then Send.

- **Open box** pastes the text into whatever text box is open in WoW (the group finder's note, a search box, an open
  chat line). No Enter, so nothing is submitted for you.
- **Say, Party, Guild, Reply** open the chat box on that channel (Druid Kit keys, from `/dk pad keys`), paste the text
  and press Enter. Reply answers the last whisper.
- The text is pasted (Cmd+V), never typed key by key, so it can't fire your key bindings; your clipboard is put back
  afterwards. One line, at most 250 characters, and only while WoW is the front window.
