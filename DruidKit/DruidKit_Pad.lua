-- Druid Kit: DruidPad bridge (iPhone action pad, see druidpad/README.md).
-- The phone mirrors your real buttons (icons, cooldowns, range) from the Mac's screen and presses their keys.
-- This file gives the party view's buttons keys of their own and writes where every button sits on screen.
--
--   /dk pad keys    bind the party pad keys (numpad keys a MacBook has no use for), out of combat, free keys only
--   /dk pad save    note where every button is now (written to disk at the next /reload or logout)
--   /dk pad         status
--   /dk pad status on|off|reset   the Druid Kit status line (mode, gear set worn, party view, auto-Greed)
--   /dk pad corner on|off|reset   phone bar, status line and steps window in one small block (on by default)
--   /dk pad bar on|off|reset      the phone bar (a copy of your bars for the phone while the Gamepad UI hides them)
--   /dk pad gamepad [off]         how to turn on WoW Forever's controller interface; off = remove old DruidPad pad bindings
--
-- Keys: one keypress = one click on one of your buttons = one spell. Nothing here casts by itself.
-- Party keys: person 1 (you) plain, 2 Shift, 3 Ctrl, 4 Alt, 5 Ctrl+Shift, on
--   Numpad 1-7 the card's spell buttons, 8 Cure Poison (P), 9 Remove Curse (C), 0 Mark of the Wild (!),
--   . Thorns (T), + Revive/Rebirth (R), - target that person.
-- Pet keys: Opt+Shift + Numpad, then Ctrl+Opt+Shift + Numpad 1-7 (target the pet, its three heals).
-- Options keys (the phone's Options page): Ctrl+Opt (CTRL-ALT) + Numpad 1-0, one Druid Kit command each (OPTIONS).
-- Steps keys (the phone's Steps page): Ctrl+Opt+Shift + Numpad 8 9 0 . + - / (Back, Done, Skip, Prev, Now, Next, Go).
-- Taint: keys change only on /dk pad keys, out of combat, never at login, and end with the reload popup.
-- Proxy buttons copy the card buttons' attributes out of combat; in combat they keep the last copy (the cards
-- can't change in combat either). A spot the game wouldn't click (hidden fix, empty spell button) targets instead.

local CARDS, BTNS = 5, 7
local KEYS = { "NUMPAD1", "NUMPAD2", "NUMPAD3", "NUMPAD4", "NUMPAD5", "NUMPAD6", "NUMPAD7",
               "NUMPAD8", "NUMPAD9", "NUMPAD0", "NUMPADDECIMAL", "NUMPADPLUS", "NUMPADMINUS" }
local UNIT_MODS = { "", "SHIFT-", "CTRL-", "ALT-", "CTRL-SHIFT-" }
-- items after the spell buttons: card field, label
local FIXES = { { "cureP", "Cure Poison" }, { "cureC", "Remove Curse" }, { "motw", "Mark of the Wild" },
                { "thorns", "Thorns" }, { "res", "Revive / Rebirth" } }
local TARGET = BTNS + #FIXES + 1   -- 13
-- Pets (hunter, warlock): the party view's pet bar under its owner's card. Item 1 = target the pet, 2-4 = its heal
-- buttons. Keys: Opt+Shift + Numpad 1-0 . + -, then Ctrl+Opt+Shift + Numpad 1-7 (pet 1 items 1-4, pet 2 items 1-4, ...).
local PET_ITEMS = 4
local COPY = { "type", "action", "spell", "macrotext", "unit" }

-- The phone's Options page: one hidden macro button per Druid Kit command, each with its own key.
-- confirm = the phone asks for a second tap first (it undoes something or reloads).
local OPT_MOD = "ALT-CTRL-"
local OPTIONS = {
  { "heal", "Healer mode", "/dk heal" },
  { "bear", "Cat mode", "/dk cat" },
  { "healset", "Save worn gear: healer set", "/dk healset", true },
  { "bearset", "Save worn gear: Cat set", "/dk catset", true },
  { "partyon", "Party view on", "/dk party on" },
  { "partyoff", "Party view off", "/dk party off" },
  { "partytest", "Party preview on/off", "/dk party test" },
  { "rollon", "Auto-Greed on", "/dk autoroll on" },
  { "rolloff", "Auto-Greed off", "/dk autoroll off" },
  { "reload", "Reload the UI", "/reload", true },
}
local function optName(n) return "DruidKitPadOpt_" .. OPTIONS[n][1] end
local function optBinding(n) return "CLICK " .. optName(n) .. ":LeftButton" end
local function optKey(n) return OPT_MOD .. KEYS[n] end
DruidKit_PadOptions = OPTIONS

-- The phone's Steps page: the steps window's buttons, one key each (Ctrl+Opt+Shift + Numpad 8 9 0 . + - /).
local STEP_KEYS = { "NUMPAD8", "NUMPAD9", "NUMPAD0", "NUMPADDECIMAL", "NUMPADPLUS", "NUMPADMINUS", "NUMPADDIVIDE" }
local STEP_BUTTONS = {
  { "back", "Back", function() if DruidKit_StepBack then DruidKit_StepBack() end end },
  { "done", "Done", function() if DruidKit_StepDone then DruidKit_StepDone() end end },
  { "skip", "Skip", function() if DruidKit_StepSkip then DruidKit_StepSkip() end end },
  { "prev", "< Prev", function() if DruidKit_StepView then DruidKit_StepView(-1) end end },
  { "now", "Now", function() if DruidKit_StepView then DruidKit_StepView(0) end end },
  { "next", "Next >", function() if DruidKit_StepView then DruidKit_StepView(1) end end },
  { "go", "Go", function() if DruidKit_StepGo then DruidKit_StepGo() end end },
}
local function stepName(n) return "DruidKitPadStep_" .. STEP_BUTTONS[n][1] end
local function stepBinding(n) return "CLICK " .. stepName(n) .. ":LeftButton" end
local function stepKey(n) return "ALT-CTRL-SHIFT-" .. STEP_KEYS[n] end
DruidKit_PadStepKey = stepKey

-- Chat from the phone (the player asked for it: dictate on the iPhone, DruidPad types it in). These keys only open
-- the chat box with a channel ("/p " etc.); DruidPad then pastes the text and presses Enter. Plain buttons: opening
-- the chat box isn't protected, so it works in combat too.
-- No chat buttons any more: an addon opening the chat box (ChatFrame_OpenChat) taints the chat and, through it, the
-- Gamepad UI ("Druid Kit has been blocked from an action only available to the Blizzard UI", 1 Dec). DruidPad presses
-- WoW's own Enter instead. Empty lists: nothing is made, bound or exported.
local CHAT = {}
local CHAT_KEYS = {}
local function chatName(n) return "DruidKitPadChatF_" .. CHAT[n][1] end
local function chatBinding(n) return "CLICK " .. chatName(n) .. ":LeftButton" end

-- The main bar for the phone: 12 secure buttons that cast the slot of the form you're in (Cat 73+, Prowl 85+,
-- Bear 97+), like Blizzard's own bar. With the Gamepad UI on, the hidden Blizzard bar stops following forms, so
-- its keys (1-=) cast caster spells in Bear and Cat; the phone presses these instead. A state driver swaps the
-- slots, so it works in combat too. Keys: Numpad * with each modifier, then Numpad / with modifiers (plain / is autorun).
local BAR_KEYS = { "NUMPADMULTIPLY", "SHIFT-NUMPADMULTIPLY", "CTRL-NUMPADMULTIPLY", "ALT-NUMPADMULTIPLY",
                   "CTRL-SHIFT-NUMPADMULTIPLY", "ALT-SHIFT-NUMPADMULTIPLY", "ALT-CTRL-NUMPADMULTIPLY",
                   "ALT-CTRL-SHIFT-NUMPADMULTIPLY", "CTRL-SHIFT-NUMPADDIVIDE", "SHIFT-NUMPADDIVIDE", "CTRL-NUMPADDIVIDE",
                   "ALT-NUMPADDIVIDE" }
local function barName(n) return "DruidKitPadBar" .. n end
local function barBinding(n) return "CLICK " .. barName(n) .. ":LeftButton" end
DruidKit_PadBarKeys = BAR_KEYS
-- Blizzard bars the phone mirrors: button name prefix, binding prefix, count, kind
local BARS = {
  { "ActionButton", "ACTIONBUTTON", 12 },
  { "MultiBarBottomLeftButton", "MULTIACTIONBAR1BUTTON", 12 },
  { "MultiBarBottomRightButton", "MULTIACTIONBAR2BUTTON", 12 },
  { "StanceButton", "SHAPESHIFTBUTTON", 10 },
}
-- Druid Kit's own keys (and autorun) for the phone's Kit page
local KIT = { "DRUIDKIT_TOGGLEGUIDE", "DRUIDKIT_STEPS", "DRUIDKIT_BAGS", "DRUIDKIT_GOTO", "DRUIDKIT_TOGGLEMODE",
              "TOGGLEAUTORUN", "DRUIDKIT_TAB1", "DRUIDKIT_TAB2", "DRUIDKIT_TAB8" }
local KIT_LABEL = { DRUIDKIT_TOGGLEGUIDE = "Guide", DRUIDKIT_STEPS = "Steps + arrow", DRUIDKIT_BAGS = "Bag check",
                    DRUIDKIT_GOTO = "Go to", DRUIDKIT_TOGGLEMODE = "Heal / Quest mode", TOGGLEAUTORUN = "Autorun",
                    DRUIDKIT_TAB1 = "Guide: Now", DRUIDKIT_TAB2 = "Guide: Quests", DRUIDKIT_TAB8 = "Guide: Dungeons" }

local function say(msg) print("|cff7fd35bDruid Kit:|r " .. msg) end
local function plain(v) if v == nil then return nil end if issecretvalue and issecretvalue(v) then return nil end return v end
local function try(fn, ...) if not fn then return end local ok, a, b, c, d = pcall(fn, ...) if ok then return a, b, c, d end end

local proxies = {}      -- proxies[card][item] = button
local petProxies = {}   -- petProxies[card][item] = button
local syncPending = false

local function proxyName(i, k) return "DruidKitPad" .. i .. "_" .. k end
local function petProxyName(i, k) return "DruidKitPadPet" .. i .. "_" .. k end
local function petBinding(i, k) return "CLICK " .. petProxyName(i, k) .. ":LeftButton" end
local function petKey(i, k)
  local n = (i - 1) * PET_ITEMS + k
  if n <= #KEYS then return "ALT-SHIFT-" .. KEYS[n] end
  return "ALT-CTRL-SHIFT-" .. KEYS[n - #KEYS]
end
DruidKit_PadPetKey = petKey
local function clickBinding(i, k) return "CLICK " .. proxyName(i, k) .. ":LeftButton" end
local function wantKey(i, k) return UNIT_MODS[i] .. KEYS[k] end
DruidKit_PadKey = wantKey

local function card(i) return _G["DruidKitPartyCard" .. i] end
local function pet(i) return _G["DruidKitPartyPet" .. i] end
local function petSource(p, k)   -- k = 2..4: the pet's heal buttons, in the order the party view made them
  return p and p.heals and p.heals[k - 1]
end
local function source(c, k)
  if not c then return nil end
  if k <= BTNS then return c.btns and c.btns[k] end
  local fix = FIXES[k - BTNS]
  return fix and c[fix[1]]
end

-- Build ---------------------------------------------------------------------------------
local function build()
  for i = 1, CARDS do
    proxies[i] = {}
    for k = 1, TARGET do
      local b = CreateFrame("Button", proxyName(i, k), UIParent, "SecureActionButtonTemplate")
      b:RegisterForClicks("AnyUp", "AnyDown")   -- same as the card buttons: one cast per press
      b:Hide()
      proxies[i][k] = b
    end
  end
  petProxies = {}
  for i = 1, CARDS do
    petProxies[i] = {}
    for k = 1, PET_ITEMS do
      local b = CreateFrame("Button", petProxyName(i, k), UIParent, "SecureActionButtonTemplate")
      b:RegisterForClicks("AnyUp", "AnyDown")
      b:Hide()
      petProxies[i][k] = b
    end
  end
  for n, o in ipairs(OPTIONS) do   -- set once at login (out of combat); a macro works in combat too
    local b = CreateFrame("Button", optName(n), UIParent, "SecureActionButtonTemplate")
    b:RegisterForClicks("AnyUp", "AnyDown")
    b:SetAttribute("type", "macro"); b:SetAttribute("macrotext", o[3])
    b:Hide()
  end
end

-- Copy the cards' buttons (spell slot, person) onto the proxies. Out of combat only.
-- A proxy does what a click on that spot of the card does in game: a hidden fix (! T, or P C R out of combat) or an
-- empty spell button takes no clicks there, so the click falls through to the card and targets the person.
local function cardUnit(i, c)   -- the attribute first: the party view sets it a moment before c.unit
  return c and ((c.GetAttribute and c:GetAttribute("unit")) or c.unit) or (i == 1 and "player" or ("party" .. (i - 1)))
end
local function clickable(s)
  if not (s and s.GetAttribute) then return false end
  if s.IsMouseEnabled and s:IsMouseEnabled() == false then return false end
  return true
end
local function syncOne(i, k)
  if InCombatLockdown() then syncPending = true; return end
  local p = proxies[i] and proxies[i][k]
  if not p then return end
  local c = card(i)
  local s = (k ~= TARGET) and source(c, k) or nil
  if s and clickable(s) then
    for _, a in ipairs(COPY) do p:SetAttribute(a, s:GetAttribute(a)) end
  else
    for _, a in ipairs(COPY) do p:SetAttribute(a, nil) end
    p:SetAttribute("type", "target"); p:SetAttribute("unit", cardUnit(i, c))
  end
end

local function petUnit(i, p)
  return p and ((p.GetAttribute and p:GetAttribute("unit")) or p.unit) or (i == 1 and "pet" or ("partypet" .. (i - 1)))
end
local function syncPet(i, k)
  if InCombatLockdown() then syncPending = true; return end
  local b = petProxies[i] and petProxies[i][k]
  if not b then return end
  local p = pet(i)
  local s = (k > 1) and petSource(p, k) or nil
  if s and clickable(s) then
    for _, a in ipairs(COPY) do b:SetAttribute(a, s:GetAttribute(a)) end
  else
    for _, a in ipairs(COPY) do b:SetAttribute(a, nil) end
    b:SetAttribute("type", "target"); b:SetAttribute("unit", petUnit(i, p))
  end
end

-- Follow the party view the moment it changes a button (spell, person, shown or hidden): no waiting, no guessing.
local hooked = {}
local function follow(f, i, k, fn)
  if not f or hooked[f] or not hooksecurefunc then return end
  hooked[f] = true
  fn = fn or syncOne
  pcall(hooksecurefunc, f, "SetAttribute", function() fn(i, k) end)
  pcall(hooksecurefunc, f, "EnableMouse", function() fn(i, k) end)
end

local function sync()
  if InCombatLockdown() then syncPending = true; return end
  syncPending = false
  for i = 1, CARDS do
    local c = card(i)
    if c then
      follow(c, i, TARGET)
      for k = 1, TARGET - 1 do follow(source(c, k), i, k) end
    end
    for k = 1, TARGET do syncOne(i, k) end
    local p = pet(i)
    if p then
      follow(p, i, 1, syncPet)
      for k = 2, PET_ITEMS do follow(petSource(p, k), i, k, syncPet) end
    end
    for k = 1, PET_ITEMS do syncPet(i, k) end
  end
end
DruidKit_PadSync = sync

local syncSoon = false
local function scheduleSync()   -- many events come at once (a form change fires one per bar slot): sync once
  if syncSoon then return end
  syncSoon = true
  local function run() syncSoon = false; sync() end
  if C_Timer and C_Timer.After then C_Timer.After(0.5, run) else run() end
end

-- Status line ---------------------------------------------------------------------------
-- A small panel that says in words what Druid Kit is set to right now: the mode, whether you wear that mode's
-- gear set, the party view and auto-Greed. The phone's Options page shows it live (a picture, like the buttons).
-- Shift+drag moves it; /dk pad status off hides it. A plain frame: safe to change and move in combat.
local GEAR_SLOTS = { 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 }
local MODE_WORD = { heal = "healing", quest = "Cat" }
local function itemID(link) return type(link) == "string" and link:match("item:(%d+)") or nil end

-- how many pieces of a mode's saved set you wear now: have, total (nil = no set saved)
local function setWorn(mode)
  local set = DruidKitDB and DruidKitDB.gearSets and DruidKitDB.gearSets[mode]
  if type(set) ~= "table" or not GetInventoryItemLink then return nil end
  local have, total = 0, 0
  for _, slot in ipairs(GEAR_SLOTS) do
    local want = itemID(set[slot])
    if want then
      total = total + 1
      if want == itemID(try(GetInventoryItemLink, "player", slot)) then have = have + 1 end
    end
  end
  if total == 0 then return nil end
  return have, total
end

-- Talents: the next point to spend, read live from your tree (player, 1 Dec: "I always need to know easily what
-- to spend my talent point on next"). Feral levelling, Cat first, then Restoration. Names that don't exist in
-- Forever's tree are skipped; a talent counts only once its row is open and its prerequisite is met.
-- The player's chosen order (3 Dec, Method's WoW Forever druid levelling build, one point per level 10-60): Feral
-- for levelling with Furor and Restoration's late points. The page shows names cut short, so each talent is a name
-- start ("Natur" is four different talents), resolved against your real tree: right tree first, enough ranks, the
-- earliest row, and a talent one group takes is never given to another.
-- { group, name starts (any), tree ("Feral"/"Resto"/nil), rank to reach }
local TALENT_ORDER = {
  { "ferocity", { "Ferocity" }, "Feral", 1 }, { "ferocity", nil, nil, 2 }, { "ferocity", nil, nil, 3 },
  { "ferocity", nil, nil, 4 }, { "ferocity", nil, nil, 5 },                                         -- 10-14
  { "furor", { "Furor" }, "Resto", 1 }, { "furor", nil, nil, 2 }, { "furor", nil, nil, 3 },          -- 15-17
  { "swift", { "Feral Swiftness", "Feline Swiftness" }, "Feral", 1 }, { "swift", nil, nil, 2 },      -- 18-19
  { "claws", { "Sharp" }, "Feral", 1 }, { "claws", nil, nil, 2 },                                    -- 20-21
  { "savage", { "Savage" }, "Feral", 1 }, { "savage", nil, nil, 2 },                                 -- 22-23
  { "charge", { "Feral Charge" }, "Feral", 1 },                                                      -- 24
  { "blood", { "Blood" }, "Feral", 1 }, { "blood", nil, nil, 2 },                                    -- 25-26
  { "strikes", { "Predatory Strikes" }, "Feral", 1 }, { "strikes", nil, nil, 2 }, { "strikes", nil, nil, 3 }, -- 27-29
  { "lotp", { "Leader" }, "Feral", 1 },                                                              -- 30
  { "pred2", { "Predato" }, "Feral", 1 },                                                            -- 31
  { "nat1", { "Natur" }, "Feral", 1 }, { "nat1", nil, nil, 2 },                                      -- 32-33
  { "furor", nil, nil, 4 },                                                                          -- 34
  { "rend", { "Rend" }, "Feral", 1 }, { "rend", nil, nil, 2 }, { "rend", nil, nil, 3 }, { "rend", nil, nil, 4 },
  { "rend", nil, nil, 5 },                                                                           -- 35-39
  { "shift", { "Shifting" }, nil, 1 },                                                               -- 40
  { "furor", nil, nil, 5 },                                                                          -- 41
  { "gene", { "Gene" }, nil, 1 }, { "gene", nil, nil, 2 }, { "gene", nil, nil, 3 }, { "gene", nil, nil, 4 },
  { "gene", nil, nil, 5 },                                                                           -- 42-46
  { "nat2", { "Natur" }, "Resto", 1 }, { "nat2", nil, nil, 2 },                                      -- 47-48
  { "nat3", { "Natur" }, "Resto", 1 }, { "nat3", nil, nil, 2 },                                      -- 49-50
  { "hotw", { "Heart" }, "Feral", 1 }, { "hotw", nil, nil, 2 }, { "hotw", nil, nil, 3 }, { "hotw", nil, nil, 4 },
  { "hotw", nil, nil, 5 },                                                                           -- 51-55
  { "nat4", { "Natur" }, "Resto", 1 }, { "nat4", nil, nil, 2 }, { "nat4", nil, nil, 3 }, { "nat4", nil, nil, 4 },
  { "nat4", nil, nil, 5 },                                                                           -- 56-60
}
-- each group: its name starts, tree and the most ranks it needs (from the order above)
local TALENT_GROUPS, GROUP_ORDER = {}, {}
for _, e in ipairs(TALENT_ORDER) do
  local g = TALENT_GROUPS[e[1]]
  if not g then g = { starts = e[2], tree = e[3], need = 0 }; TALENT_GROUPS[e[1]] = g; GROUP_ORDER[#GROUP_ORDER + 1] = e[1] end
  if e[4] > g.need then g.need = e[4] end
end
local function unspentTalents()
  local ok, n = pcall(UnitCharacterPoints or function() end, "player")
  if not (ok and type(n) == "number") and GetUnspentTalentPoints then ok, n = pcall(GetUnspentTalentPoints) end
  n = ok and plain(n) or 0
  return type(n) == "number" and n or 0
end
local function talentTree()
  local tree, spentIn, tabName = {}, {}, {}
  local ok, tabs = pcall(GetNumTalentTabs or function() return 0 end)
  for t = 1, (ok and plain(tabs) or 0) do
    spentIn[t] = 0
    local okN, nm = pcall(GetTalentTabInfo, t)
    tabName[t] = okN and type(nm) == "string" and nm or ({ "Balance", "Feral", "Restoration" })[t]
    local okC, num = pcall(GetNumTalents, t)
    for i = 1, (okC and plain(num) or 0) do
      local r = { pcall(GetTalentInfo, t, i) }
      local name, tier, rank, maxRank, avail = plain(r[2]), plain(r[4]), plain(r[6]), plain(r[7]), plain(r[9])
      if r[1] and type(name) == "string" then
        tree[name] = { tab = t, tier = tier or 1, rank = rank or 0, max = maxRank or 0, avail = avail, idx = i }
        spentIn[t] = spentIn[t] + (rank or 0)
      end
    end
  end
  return tree, spentIn, tabName
end
-- group -> the talent in your tree (name), by the rules above
local function resolveTalents(tree, tabName)
  local taken, names = {}, {}
  -- the pickiest first: a group needing 5 ranks claims its 5-rank talent before a 2-rank group with the same start
  local order = {}
  for n, gid in ipairs(GROUP_ORDER) do order[n] = gid end
  local pos = {}
  for n, gid in ipairs(GROUP_ORDER) do pos[gid] = n end
  table.sort(order, function(a, b)
    local na, nb = TALENT_GROUPS[a].need, TALENT_GROUPS[b].need
    if na ~= nb then return na > nb end
    return pos[a] < pos[b]
  end)
  for _, gid in ipairs(order) do
    local g = TALENT_GROUPS[gid]
    local best, bestT
    for pass = 1, 2 do   -- pass 1: in the named tree; pass 2: any tree
      for name, t in pairs(tree) do
        local starts = false
        for _, st in ipairs(g.starts or {}) do if name:sub(1, #st) == st then starts = true break end end
        local treeOk = pass == 2 or not g.tree or (tabName[t.tab] or ""):find(g.tree, 1, true)
        if starts and treeOk and not taken[name] and (t.max or 0) >= g.need then
          if not bestT or t.tier < bestT.tier or (t.tier == bestT.tier and (t.idx or 0) < (bestT.idx or 0)) then
            best, bestT = name, t
          end
        end
      end
      if best then break end
    end
    if best then taken[best] = true; names[gid] = best end
  end
  return names
end
-- the order with your tree's names: { name, rank to reach, talent } (steps whose talent isn't in your tree drop out)
local function talentSteps()
  local tree, spentIn, tabName = talentTree()
  local names = resolveTalents(tree, tabName)
  local steps = {}
  for _, e in ipairs(TALENT_ORDER) do
    local name = names[e[1]]
    if name then steps[#steps + 1] = { name = name, rank = e[4], t = tree[name] } end
  end
  return steps, spentIn, tabName
end
function DruidKit_NextTalent()
  local steps, spentIn, tabName = talentSteps()
  for _, st in ipairs(steps) do
    local t = st.t
    if t.rank < math.min(st.rank, t.max) and (spentIn[t.tab] or 0) >= (t.tier - 1) * 5 and t.avail ~= false then
      return st.name, t.rank + 1, t.max, tabName[t.tab], t.tier
    end
  end
end
local function talentLine()
  local n = unspentTalents()
  if n <= 0 then return nil end
  local name, rank, max, tab, tier = DruidKit_NextTalent()
  if not name then return ("Talent point%s to spend: %d (N opens talents)"):format(n == 1 and "" or "s", n) end
  return ("Talent point: %s %d/%d (%s, row %d)%s"):format(name, rank, max, tab or "?", tier or 0,
    n > 1 and (" +" .. (n - 1) .. " more") or "")
end
DruidKit_TalentLine = talentLine
local lastTalentSaid = -1
local function sayTalent(force)
  local n = unspentTalents()
  if n > 0 and (force or n ~= lastTalentSaid) then
    local l = talentLine()
    if l then say(l .. ". Press N, click it, Accept.") end
  elseif force then
    say("no talent points to spend. Next one at your next level: " .. (select(1, DruidKit_NextTalent()) or "see the Talents tab") .. ".")
  end
  lastTalentSaid = n
end

-- the three lines, in words; ok = false when you're not wearing your mode's whole set
function DruidKit_PadStatusLines()
  local db = DruidKitDB or {}
  local mode = db.barMode == "heal" and "heal" or "quest"
  local l1 = "Mode: " .. (mode == "heal" and "HEALING" or "CAT")
  local have, total = setWorn(mode)
  local l2, ok
  if not have then
    l2, ok = ("! Gear: no %s set saved (/dk %s)"):format(MODE_WORD[mode], mode == "heal" and "healset" or "bearset"), false
  elseif have == total then
    l2, ok = ("Gear: %s set on (all %d pieces)"):format(MODE_WORD[mode], total), true
  else
    local oh, ot = setWorn(mode == "heal" and "quest" or "heal")
    l2 = ("! Gear: only %d of %d %s pieces on"):format(have, total, MODE_WORD[mode])
    if oh and oh == ot then l2 = l2 .. (" (you wear the %s set)"):format(mode == "heal" and "Cat" or "healing") end
    ok = false
  end
  local l3 = ("Party view: %s   \194\183   Auto-Greed: %s"):format(db.partyOn == false and "off" or "on",
    db.autoRoll == true and "on" or "off")
  local okT, tl = pcall(talentLine)   -- an unspent point matters more than the party line: it takes its place
  if okT and tl then l3 = "! " .. tl; ok = false end
  return l1, l2, l3, ok
end

local statusFrame
local function statusPos()
  DruidKitDB = DruidKitDB or {}
  DruidKitDB.padStatus = DruidKitDB.padStatus or {}
  return DruidKitDB.padStatus
end
local function updateStatus()
  if not (statusFrame and statusFrame:IsShown()) then return end
  local l1, l2, l3, ok = DruidKit_PadStatusLines()
  statusFrame.l1:SetText(l1); statusFrame.l2:SetText(l2); statusFrame.l3:SetText(l3)
  if ok then statusFrame.l2:SetTextColor(1, 1, 1) else statusFrame.l2:SetTextColor(1, 0.49, 0.04) end   -- + the "!"
end
DruidKit_PadStatusUpdate = updateStatus

local function line(f, size, y)
  local t = f:CreateFontString(nil, "OVERLAY")
  t:SetFont("Fonts\\FRIZQT__.TTF", size, "OUTLINE")
  t:SetPoint("TOPLEFT", 12, y); t:SetPoint("RIGHT", -10, 0); t:SetJustifyH("LEFT")
  return t
end
-- Default spots live in DruidKitPos.DEFAULT (DruidKit.lua), like every other Druid Kit window.
local function homeSpot(f, name)
  local d = DruidKitPos and DruidKitPos.DEFAULT and DruidKitPos.DEFAULT[name]
  f:ClearAllPoints()
  if d then f:SetPoint(d[1], UIParent, d[2], d[3], d[4]) else f:SetPoint("CENTER") end
end
local function buildStatus()
  local f = CreateFrame("Frame", "DruidKitStatus", UIParent, "BackdropTemplate")
  f:SetSize(340, 80); f:SetFrameStrata("MEDIUM"); f:SetClampedToScreen(true)
  local pos = statusPos()
  if pos.point then f:SetPoint(pos.point, UIParent, pos.point, pos.x or 0, pos.y or 0)
  else homeSpot(f, "padstatus") end
  if DruidKitStyle and DruidKitStyle.druidPanel then pcall(DruidKitStyle.druidPanel, f, 28) end   -- Druid Kit's look
  f.l1 = line(f, 16, -8); f.l1:SetPoint("TOPLEFT", 32, -8); f.l1:SetTextColor(0.85, 0.68, 0.3)   -- beside the crest
  f.l2 = line(f, 14, -34)
  f.l3 = line(f, 13, -56); f.l3:SetTextColor(0.79, 0.82, 0.77)
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", function(s) if IsShiftKeyDown and IsShiftKeyDown() then s:StartMoving() end end)
  f:SetScript("OnDragStop", function(s)
    s:StopMovingOrSizing()
    local point, _, _, x, y = s:GetPoint(1)
    local p = statusPos(); p.point, p.x, p.y = point, x, y
  end)
  f:SetScript("OnEnter", function(s)
    GameTooltip:SetOwner(s, "ANCHOR_LEFT")
    GameTooltip:AddLine("Druid Kit status", 1, 1, 1)
    GameTooltip:AddLine("Alt+H switches healing / Cat mode and wears that set.", 0.8, 0.8, 0.8)
    GameTooltip:AddLine("Shift+drag to move. /dk pad status off to hide.", 0.8, 0.8, 0.8)
    GameTooltip:Show()
  end)
  f:SetScript("OnLeave", function() GameTooltip:Hide() end)
  if statusPos().hidden then f:Hide() end
  statusFrame = f
  if C_Timer and C_Timer.NewTicker then C_Timer.NewTicker(1, updateStatus) end   -- mode and gear change by many routes
  updateStatus()
end

local function statusCommand(arg)
  local p = statusPos()
  if arg == "off" then p.hidden = true; if statusFrame then statusFrame:Hide() end; say("status line hidden. /dk pad status on to show it.")
  elseif arg == "on" then p.hidden = nil; if statusFrame then statusFrame:Show(); updateStatus() end; say("status line on (Shift+drag to move).")
  elseif arg == "reset" then
    p.point, p.x, p.y = nil, nil, nil
    if statusFrame then homeSpot(statusFrame, "padstatus") end
    say("status line back in its place.")
  else
    local l1, l2, l3 = DruidKit_PadStatusLines()
    say(l1 .. ". " .. l2 .. ". " .. l3 .. ".")
  end
end

-- Keys ----------------------------------------------------------------------------------
local function bindKeys()
  if InCombatLockdown() then say("can't change keys in combat. Try again after the fight.") return end
  if not SetBindingClick then say("this client can't bind buttons to keys.") return end
  local bound, kept, taken = 0, 0, {}
  -- Spare keys for a wanted key that's taken (your own card's Numpad 5, 0, + and -: jump, minimap...). The old
  -- chat keys are free again (their buttons are gone), so "CLICK DruidKitPadChat..." counts as free.
  local SPARE = { "ALT-CTRL-F8", "ALT-CTRL-F9", "ALT-CTRL-F10", "ALT-CTRL-F11", "ALT-CTRL-F12",
                  "ALT-CTRL-NUMPADDECIMAL", "ALT-CTRL-NUMPADPLUS", "ALT-CTRL-NUMPADMINUS", "ALT-SHIFT-NUMPADDIVIDE",
                  "ALT-CTRL-NUMPADDIVIDE" }
  local function free(key, action)
    local current = GetBindingAction and GetBindingAction(key) or ""
    return current == nil or current == "" or current == action or tostring(current):find("^CLICK DruidKitPadChat") ~= nil
  end
  local function bindOne(want, action, button)
    local have = GetBindingKey and GetBindingKey(action)
    if have then
      kept = kept + 1                           -- you (or an earlier /dk pad keys) chose one: leave it
    elseif free(want, action) then
      if SetBindingClick(want, button, "LeftButton") ~= false then bound = bound + 1 end
    else
      local spare
      for _, k in ipairs(SPARE) do if free(k, action) then spare = k break end end
      if spare and SetBindingClick(spare, button, "LeftButton") ~= false then
        bound = bound + 1
        table.insert(taken, want .. " (" .. tostring(GetBindingAction(want)) .. ", used " .. spare .. ")")
      else
        table.insert(taken, want .. " (" .. tostring(GetBindingAction(want)) .. ")")
      end
    end
  end
  for i = 1, CARDS do
    for k = 1, TARGET do bindOne(wantKey(i, k), clickBinding(i, k), proxyName(i, k)) end
  end
  for i = 1, CARDS do
    for k = 1, PET_ITEMS do bindOne(petKey(i, k), petBinding(i, k), petProxyName(i, k)) end
  end
  for n = 1, #OPTIONS do bindOne(optKey(n), optBinding(n), optName(n)) end
  for n = 1, #STEP_BUTTONS do bindOne(stepKey(n), stepBinding(n), stepName(n)) end
  for n = 1, #BAR_KEYS do bindOne(BAR_KEYS[n], barBinding(n), barName(n)) end
  for n = 1, #CHAT do bindOne(CHAT_KEYS[n], chatBinding(n), chatName(n)) end
  if bound > 0 and SaveBindings then try(SaveBindings, GetCurrentBindingSet and GetCurrentBindingSet() or 1) end
  say(("pad keys: %d bound, %d already set."):format(bound, kept))
  if #taken > 0 then say("these keys are used by something else (a spare key took over where it says used): " .. table.concat(taken, ", ")) end
  sync()
  if bound > 0 and DruidKit_AskReload then DruidKit_AskReload() end
end

-- Controller (Joy-Cons) -----------------------------------------------------------------
-- WoW Forever has its own controller interface (Options > Gameplay > Gamepad > Enable Gamepad UI):
-- interact, loot, bags, vendors, quests, menus and targeting, with fixed buttons. Spells stay on the phone.
-- An earlier DruidPad bound the buttons itself (/dk pad gamepad); /dk pad gamepad off takes exactly those away again
-- and gives ZL and L back their default Shift and Ctrl roles.
local OLD_GAMEPAD = {
  PAD2 = "ACTIONBUTTON3", PAD1 = "ACTIONBUTTON2", PAD4 = "ACTIONBUTTON4", PAD3 = "ACTIONBUTTON1",
  PADDUP = "ACTIONBUTTON5", PADDRIGHT = "ACTIONBUTTON6", PADDDOWN = "ACTIONBUTTON7", PADDLEFT = "ACTIONBUTTON8",
  PADLSHOULDER = "SHAPESHIFTBUTTON1", PADRSHOULDER = "SHAPESHIFTBUTTON3", PADLTRIGGER = "JUMP",
  PADRTRIGGER = "TARGETNEARESTENEMY", PADFORWARD = "TOGGLEAUTORUN", PADLSTICK = "TOGGLEWORLDMAP",
  PADRSTICK = "INTERACTTARGET",
}
DruidKit_PadOldGamepad = OLD_GAMEPAD
local GAMEPAD_DEFAULT_CVARS = { GamePadEmulateShift = "PADLTRIGGER", GamePadEmulateCtrl = "PADLSHOULDER" }

local function oldGamepadLeft()
  local n = 0
  for button, action in pairs(OLD_GAMEPAD) do
    if GetBindingAction and GetBindingAction(button) == action then n = n + 1 end
  end
  return n
end

-- "off" unbound those buttons, and an unbound button stays unbound: with the Gamepad UI on it then never gets the
-- Gamepad UI's own default (the d-pad and trigger layers cast its slots 181+ through those bindings), so the d-pad
-- only moves menus. "fix" gives each such button its default back: it reads the game's defaults (LoadBindings
-- DEFAULT), loads your own set again (everything else as it was), and binds only the ones left unbound.
local function gamepadFix()
  if InCombatLockdown() then say("can't change buttons in combat. Try again after the fight.") return end
  if not (LoadBindings and GetBindingAction and SetBinding and SaveBindings) then say("this client can't read default bindings.") return end
  local set = GetCurrentBindingSet and GetCurrentBindingSet() or 1
  local probe = barBinding(1)
  local before = GetBindingKey and GetBindingKey(probe)
  local defaults = {}
  local ok = pcall(LoadBindings, DEFAULT_BINDINGS or 0)
  if ok then for button in pairs(OLD_GAMEPAD) do defaults[button] = GetBindingAction(button) or "" end end
  pcall(LoadBindings, set)   -- your bindings back, whatever happened above
  if not ok then say("couldn't read the default bindings; nothing changed.") return end
  if before and GetBindingKey and GetBindingKey(probe) ~= before then
    say("your key bindings didn't come back as they were: nothing changed. /reload and tell Claude.") return
  end
  local fixed, list = 0, {}
  for button in pairs(OLD_GAMEPAD) do
    local now, def = GetBindingAction(button) or "", defaults[button]
    if now == "" and def and def ~= "" and try(SetBinding, button, def) then
      fixed = fixed + 1; list[#list + 1] = button .. " " .. def
    end
  end
  table.sort(list)
  DruidKitDB.padGamepadDefaults = defaults
  if fixed > 0 then
    try(SaveBindings, set)
    say(("controller: %d buttons have their Gamepad UI defaults back (%s)."):format(fixed, table.concat(list, ", ")))
    if DruidKit_AskReload then DruidKit_AskReload() end
  else
    say("controller: no unbound buttons with a default to give back (the game's defaults for them are empty).")
  end
end

-- "+" as Escape: the Gamepad UI keeps its own buttons, but a spare one (paddle 1) takes a normal binding. The
-- controller file (WTF/GamePadConfig_DruidKit.json) sends "+" as paddle 1; this binds paddle 1 to the game menu
-- (which, like Escape, closes open windows first).
local function gamepadMenu()
  if InCombatLockdown() then say("can't change buttons in combat. Try again after the fight.") return end
  if not (SetBinding and SaveBindings) then return end
  local now = GetBindingAction and GetBindingAction("PADPADDLE1") or ""
  if now ~= "" and now ~= "TOGGLEGAMEMENU" then say("paddle 1 already does " .. now .. ": left as it is.") return end
  if try(SetBinding, "PADPADDLE1", "TOGGLEGAMEMENU") then
    try(SaveBindings, GetCurrentBindingSet and GetCurrentBindingSet() or 1)
    say("controller: + (paddle 1) now opens the game menu, like Escape.")
  end
end

local function gamepadCommand(arg)
  if arg == "fix" then return gamepadFix() end
  if arg == "menu" then return gamepadMenu() end
  if arg ~= "off" then
    say("controller: use WoW Forever's own controller interface. Esc > Options > Gameplay > Gamepad > tick "
      .. "Enable Gamepad UI. X talks to people, B goes back, LB+RB+B opens your bags; spells stay on the phone.")
    local n = oldGamepadLeft()
    if n > 0 then say(("%d controller buttons still have DruidPad's old bindings: /dk pad gamepad off removes them."):format(n)) end
    say("d-pad only moves menus, no spells? /dk pad gamepad fix gives the buttons their Gamepad UI defaults back.")
    return
  end
  if InCombatLockdown() then say("can't change buttons in combat. Try again after the fight.") return end
  if not (SetBinding and GetBindingAction) then return end
  local removed = 0
  for button, action in pairs(OLD_GAMEPAD) do
    if GetBindingAction(button) == action and try(SetBinding, button) then removed = removed + 1 end   -- only ours
  end
  local get = (C_CVar and C_CVar.GetCVar) or GetCVar
  local set = (C_CVar and C_CVar.SetCVar) or SetCVar
  local restored = 0
  if get and set then
    for cvar, value in pairs(GAMEPAD_DEFAULT_CVARS) do
      if tostring(try(get, cvar)) == "NONE" then try(set, cvar, value); restored = restored + 1 end   -- we set NONE
    end
  end
  if removed > 0 and SaveBindings then try(SaveBindings, GetCurrentBindingSet and GetCurrentBindingSet() or 1) end
  say(("controller: removed %d old DruidPad button bindings%s. Now tick Enable Gamepad UI in Options > Gameplay > Gamepad."):format(
    removed, restored > 0 and ", ZL and L are Shift and Ctrl again" or ""))
  if removed > 0 and DruidKit_AskReload then DruidKit_AskReload() end
end

-- Screen map ----------------------------------------------------------------------------
-- Rects are fractions of the game screen (0-1, top-left origin), so the Mac can crop any resolution.
local function round(x) return math.floor(x * 100000 + 0.5) / 100000 end
local function rect(f)
  if not (f and f.GetRect and UIParent) then return nil end
  local l, b, w, h = try(f.GetRect, f)
  l, b, w, h = plain(l), plain(b), plain(w), plain(h)
  if not (l and b and w and h) or w <= 0 or h <= 0 then return nil end
  local s = try(f.GetEffectiveScale, f) or 1
  local us = try(UIParent.GetEffectiveScale, UIParent) or 1
  local W, H = (try(UIParent.GetWidth, UIParent) or 0) * us, (try(UIParent.GetHeight, UIParent) or 0) * us
  if W <= 0 or H <= 0 then return nil end
  return { round(l * s / W), round(1 - (b + h) * s / H), round(w * s / W), round(h * s / H) }
end

local function spellName(id)
  if C_Spell and C_Spell.GetSpellName then local n = try(C_Spell.GetSpellName, id); if n then return n end end
  if GetSpellInfo then return (try(GetSpellInfo, id)) end
end
local function actionLabel(slot)
  if not slot then return nil end
  local kind, id
  if C_ActionBar and C_ActionBar.GetActionInfo then kind, id = try(C_ActionBar.GetActionInfo, slot)
  elseif GetActionInfo then kind, id = try(GetActionInfo, slot) end
  kind, id = plain(kind), plain(id)
  if kind == "spell" and id then return spellName(id) end
  if kind == "macro" and id and GetMacroInfo then return (try(GetMacroInfo, id)) end
  if kind == "item" and id and GetItemInfo then return (try(GetItemInfo, id)) end
end

local function formName(i)
  if not GetShapeshiftFormInfo then return nil end
  local _, b, _, d = try(GetShapeshiftFormInfo, i)
  if type(b) == "string" then return b end   -- classic: icon, name, active, castable
  if d then return spellName(d) end          -- modern: icon, active, castable, spellID
end

local function shown(f) return f and f.IsVisible and try(f.IsVisible, f) and true or false end

-- Which page of slots the form you're in uses: 0 caster, 72 Cat, 84 Prowl, 96 Bear, 108 Moonkin. From the form
-- itself (its name), not the bonus bar: with the Gamepad UI on, the bonus bar can't be trusted to follow forms.
local FORM_PAGE = { ["Cat Form"] = 72, ["Bear Form"] = 96, ["Dire Bear Form"] = 96, ["Moonkin Form"] = 108 }
local function formPageOf(name, stealthed)
  local p = name and FORM_PAGE[name]
  if p == 72 and stealthed then return 84 end
  return p or 0
end
local function formPage()
  local i = plain(try(GetShapeshiftForm))
  if type(i) == "number" and i > 0 then
    local name = formName(i)
    if name then return formPageOf(name, plain(try(IsStealthed)) == true) end
  end
  local bonus = plain(try(GetBonusBarOffset)) or 0
  if type(bonus) == "number" and bonus > 0 then return (5 + bonus) * 12 end
  return 0
end
DruidKit_PadFormPage = formPage
-- The same for the secure buttons, as a state driver: one clause per form you know (stance index -> page), then
-- the bonus bar as a fallback. Pages count from 1: page 7 = slots 73-84.
local function barDriver()
  local parts = {}
  local n = plain(try(GetNumShapeshiftForms)) or 0
  for i = 1, (type(n) == "number" and n or 0) do
    local p = formPageOf(formName(i))
    if p == 72 then parts[#parts + 1] = ("[stance:%d,stealth]8;[stance:%d]7"):format(i, i)
    elseif p > 0 then parts[#parts + 1] = ("[stance:%d]%d"):format(i, p / 12 + 1) end
  end
  parts[#parts + 1] = "[bonusbar:1]7;[bonusbar:2]8;[bonusbar:3]9;[bonusbar:4]10;1"
  return table.concat(parts, ";")
end
DruidKit_PadBarDriver = barDriver

-- Phone bar ---------------------------------------------------------------------------
-- With WoW Forever's Gamepad UI on, Blizzard's action bars are hidden but their keys still cast. The phone's pictures
-- come from the screen, so Druid Kit shows a slim copy for it to crop: the main bar (it follows Bear, Cat and Prowl),
-- the Shift row, the bottom-right bar and the forms, with cooldowns, range and mana. Display only: no clicks, no keys,
-- nothing secure (no taint). It shows by itself only while the Blizzard bars are hidden; Shift+drag moves it;
-- /dk pad bar off|on|reset.
local PB_SIZE, PB_GAP = 26, 2
local PB_ROWS = { { "ACTIONBUTTON", 12 }, { "MULTIACTIONBAR1BUTTON", 12 }, { "MULTIACTIONBAR2BUTTON", 12 },
                  { "SHAPESHIFTBUTTON", 10 } }
local PB_BASE = { MULTIACTIONBAR1BUTTON = 60, MULTIACTIONBAR2BUTTON = 48 }   -- their action slots: 61-72, 49-60
local phoneBar

-- the action slot behind main bar key n right now: a druid form swaps in its own page (Cat 73+, Prowl 85+, Bear 97+)
local function mainSlot(n)
  local page = plain(try(GetActionBarPage)) or 1
  if page == 1 then return formPage() + n end   -- Cat 1: 73+
  return ((type(page) == "number" and page or 1) - 1) * 12 + n
end
DruidKit_PadMainSlot = mainSlot
local function pbSlot(bind, i) return bind == "ACTIONBUTTON" and mainSlot(i) or (PB_BASE[bind] + i) end

local function pbSettings()
  DruidKitDB = DruidKitDB or {}
  DruidKitDB.padBar = DruidKitDB.padBar or {}
  return DruidKitDB.padBar
end
local function blizzardBarsHidden() return not shown(_G.ActionButton1) end

local function pbUpdateButton(b)
  local tex, on
  if b.bind == "SHAPESHIFTBUTTON" then
    local icon, active = try(GetShapeshiftFormInfo, b.i)
    tex, on = plain(icon), plain(active)
    b.ring:SetShown(on == true)   -- the form you're in: a white frame round it (a shape, not only a colour)
    local start, dur = try(GetShapeshiftFormCooldown, b.i)
    if start then pcall(b.cd.SetCooldown, b.cd, start, dur) end
  else
    local slot = pbSlot(b.bind, b.i)
    tex = plain(try(GetActionTexture, slot))
    local cd = (C_ActionBar and C_ActionBar.GetActionCooldown) and try(C_ActionBar.GetActionCooldown, slot)
    if type(cd) == "table" then pcall(b.cd.SetCooldown, b.cd, cd.startTime, cd.duration)
    else local start, dur = try(GetActionCooldown, slot); if start then pcall(b.cd.SetCooldown, b.cd, start, dur) end end
    local usable, noMana = try(IsUsableAction, slot)
    local inRange = try(IsActionInRange, slot)
    usable, noMana, inRange = plain(usable), plain(noMana), plain(inRange)
    if inRange == false then b.icon:SetVertexColor(0.9, 0.25, 0.25)        -- out of range (as Blizzard shows it)
    elseif noMana == true then b.icon:SetVertexColor(0.35, 0.45, 1)        -- not enough mana
    elseif usable == false then b.icon:SetVertexColor(0.4, 0.4, 0.4)       -- can't use now
    else b.icon:SetVertexColor(1, 1, 1) end
  end
  b.has = tex ~= nil
  b.icon:SetTexture(tex)
  b:SetAlpha(b.has and 1 or 0.25)
end

-- The form you're in, as a colour the phone reads from its picture (so its names follow Bear, Cat and Prowl)
local MARK_COLOR = { [0] = { 1, 1, 1 }, [72] = { 0, 1, 0 }, [84] = { 0, 0, 1 }, [96] = { 1, 0, 0 }, [108] = { 1, 0, 1 } }
local function pbUpdate()
  if not phoneBar then return end
  local want = blizzardBarsHidden() and not pbSettings().off
  if want ~= phoneBar:IsShown() then phoneBar:SetShown(want) end
  if not want then return end
  for _, b in ipairs(phoneBar.all) do pbUpdateButton(b) end
  local c = MARK_COLOR[formPage()] or MARK_COLOR[0]
  phoneBar.mark.tex:SetColorTexture(c[1], c[2], c[3], 1)
end
DruidKit_PadBarUpdate = pbUpdate

local function pbHome(f) homeSpot(f, "phonebar") end
local function buildPhoneBar()
  local rows = #PB_ROWS
  local f = CreateFrame("Frame", "DruidKitPhoneBar", UIParent)
  f:SetSize(12 * (PB_SIZE + PB_GAP) + PB_GAP + 8, rows * (PB_SIZE + PB_GAP) + PB_GAP + 8)
  f:SetFrameStrata("LOW"); f:SetClampedToScreen(true)
  local pos = pbSettings()
  if pos.point then f:SetPoint(pos.point, UIParent, pos.point, pos.x or 0, pos.y or 0) else pbHome(f) end
  f.bg = f:CreateTexture(nil, "BACKGROUND"); f.bg:SetAllPoints(); f.bg:SetColorTexture(0, 0, 0, 0.75)   -- plain: icons only
  f.all, f.btn = {}, {}
  local m = CreateFrame("Frame", nil, f)   -- bottom right corner, beside the forms row (a frame: it has a scale)
  m:SetSize(PB_SIZE - 6, PB_SIZE - 6)
  m:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -(4 + PB_GAP + 3), 4 + PB_GAP + 3)
  m.tex = m:CreateTexture(nil, "ARTWORK"); m.tex:SetAllPoints(); m.tex:SetColorTexture(1, 1, 1, 1)
  f.mark = m
  for r, row in ipairs(PB_ROWS) do
    local bind, n = row[1], row[2]
    f.btn[bind] = {}
    for i = 1, n do
      local b = CreateFrame("Frame", nil, f)
      b:SetSize(PB_SIZE, PB_SIZE)
      b:SetPoint("TOPLEFT", 4 + PB_GAP + (i - 1) * (PB_SIZE + PB_GAP), -(4 + PB_GAP + (r - 1) * (PB_SIZE + PB_GAP)))
      b.icon = b:CreateTexture(nil, "ARTWORK"); b.icon:SetAllPoints(); b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
      b.cd = CreateFrame("Cooldown", nil, b, "CooldownFrameTemplate"); b.cd:SetAllPoints()
      if b.cd.SetHideCountdownNumbers then b.cd:SetHideCountdownNumbers(false) end
      b.ring = b:CreateTexture(nil, "OVERLAY"); b.ring:SetPoint("TOPLEFT", -2, 2); b.ring:SetPoint("BOTTOMRIGHT", 2, -2)
      b.ring:SetColorTexture(1, 1, 1, 0.9); b.ring:SetDrawLayer("BACKGROUND"); b.ring:Hide()
      b.bind, b.i = bind, i
      f.btn[bind][i] = b
      f.all[#f.all + 1] = b
    end
  end
  f:EnableMouse(true); f:SetMovable(true); f:RegisterForDrag("LeftButton")
  f:SetScript("OnDragStart", function(s) if IsShiftKeyDown and IsShiftKeyDown() then s:StartMoving() end end)
  f:SetScript("OnDragStop", function(s)
    s:StopMovingOrSizing()
    local point, _, _, x, y = s:GetPoint(1)
    local p = pbSettings(); p.point, p.x, p.y = point, x, y
  end)
  f:SetScript("OnEnter", function(s)
    GameTooltip:SetOwner(s, "ANCHOR_RIGHT")
    GameTooltip:AddLine("Druid Kit phone bar", 1, 1, 1)
    GameTooltip:AddLine("Your bars for DruidPad's pictures while the Gamepad UI hides Blizzard's. Use your keys or the phone.", 0.8, 0.8, 0.8, true)
    GameTooltip:AddLine("Shift+drag to move. /dk pad bar off to hide.", 0.8, 0.8, 0.8)
    GameTooltip:Show()
  end)
  f:SetScript("OnLeave", function() GameTooltip:Hide() end)
  f:Hide()
  phoneBar = f
  if C_Timer and C_Timer.NewTicker then C_Timer.NewTicker(0.2, pbUpdate) end
  pbUpdate()
end

local function barCommand(arg)
  local p = pbSettings()
  if arg == "off" then p.off = true; say("phone bar off: the phone shows spell names without pictures while the Gamepad UI is on.")
  elseif arg == "on" then p.off = nil; say("phone bar on: it shows while the Gamepad UI hides Blizzard's bars (Shift+drag to move). /reload so the phone finds it.")
  elseif arg == "reset" then p.point, p.x, p.y = nil, nil, nil; if phoneBar then pbHome(phoneBar) end; say("phone bar back in its place. /reload so the phone finds it.")
  else say("phone bar: " .. (p.off and "off" or (phoneBar and phoneBar:IsShown() and "on screen" or "waiting (Blizzard's bars are showing)")) .. ". /dk pad bar on|off|reset") end
  pbUpdate()
end


-- Phone corner ------------------------------------------------------------------------
-- Everything the phone needs from the laptop screen in one small block: the phone bar (only while the Gamepad UI
-- hides Blizzard's bars), the status line and the steps window, shrunk and stacked in one corner. The phone shows
-- them big. Shift+drag the phone bar or the status line to move the block; /dk pad corner off gives every panel its
-- own place and size back.
local CORNER_SCALE = 0.7
local corner
local function cornerSettings()
  DruidKitDB = DruidKitDB or {}
  DruidKitDB.padCorner = DruidKitDB.padCorner or {}
  return DruidKitDB.padCorner
end
local function cornerOn() return not cornerSettings().off end
local function cornerHome(f) homeSpot(f, "padcorner") end

local stepsTaken = false
local rightAnchor
local function cornerLayout()
  if not corner then return end
  local steps = _G.DruidKitSteps
  -- The steps window joins the corner (small, buttons on the phone) only while the Gamepad UI is on. With mouse and
  -- keyboard it keeps its own place, full size and its buttons (player, 6 Dec).
  local stepsInCorner = cornerOn() and blizzardBarsHidden()
  if not stepsInCorner and stepsTaken and steps then
    stepsTaken = false
    steps:SetScale(1)
    if DruidKit_StepsCompact then pcall(DruidKit_StepsCompact, false) end
    if DruidKitPos and DruidKitPos.place then pcall(DruidKitPos.place, steps, "steps") end
  end
  if not cornerOn() then
    if stepsTaken and steps then   -- give the steps window its own place and size back
      stepsTaken = false
      steps:SetScale(1)
      if DruidKit_StepsCompact then pcall(DruidKit_StepsCompact, false) end
      if DruidKitPos and DruidKitPos.place then pcall(DruidKitPos.place, steps, "steps") end
    end
    return
  end
  local below = corner   -- stack: phone bar, status line, steps window (whichever are showing)
  -- With the party view on (top left too), the block goes under it: anything on top of a card spoils the phone's
  -- picture of it (1 Dec: the phone bar and steps window sat over the cards).
  -- With the party view on (it takes the top left), the block goes to the right edge, under the quest tracker:
  -- on top of a card it spoils the phone's picture, and under the cards it covered the chat (1 Dec).
  local party = _G.DruidKitParty
  local right = party and party:IsShown()
  local edge = right and "TOPRIGHT" or "TOPLEFT"
  local function stack(f)
    if not (f and f:IsShown()) then return end
    if f:GetScale() ~= CORNER_SCALE then f:SetScale(CORNER_SCALE) end
    local p, rel = f:GetPoint(1)
    if rel ~= below or p ~= edge or f:GetNumPoints() ~= 1 then
      f:ClearAllPoints()
      if below == rightAnchor or below == corner then f:SetPoint(edge, below, edge, 0, 0)
      else f:SetPoint(edge, below, right and "BOTTOMRIGHT" or "BOTTOMLEFT", 0, -4) end
    end
    below = f
  end
  if right then
    if not rightAnchor then rightAnchor = CreateFrame("Frame", "DruidKitPhoneCornerRight", UIParent); rightAnchor:SetSize(1, 1) end
    local h = UIParent:GetHeight() or 768
    rightAnchor:ClearAllPoints(); local d = DruidKitPos and DruidKitPos.DEFAULT and DruidKitPos.DEFAULT.padcorner
    rightAnchor:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -(d and d[3] or 12), -math.floor(h * 0.6))
    below = rightAnchor
  end
  stack(phoneBar)
  stack(statusFrame)
  if steps and stepsInCorner then
    stepsTaken = true
    if DruidKit_StepsCompact then pcall(DruidKit_StepsCompact, true) end   -- the phone has its buttons
    stack(steps)
  end
end
DruidKit_PadCornerLayout = cornerLayout

local function buildCorner()
  local f = CreateFrame("Frame", "DruidKitPhoneCorner", UIParent)
  f:SetSize(1, 1); f:SetMovable(true); f:SetClampedToScreen(true)
  local pos = cornerSettings()
  if pos.point then f:SetPoint(pos.point, UIParent, pos.point, pos.x or 0, pos.y or 0) else cornerHome(f) end
  corner = f
  -- Shift+drag the phone bar or the status line: the whole block moves
  local function grab(panel)
    if not panel then return end
    panel:SetScript("OnDragStart", function(s)
      if not (IsShiftKeyDown and IsShiftKeyDown()) then return end
      if cornerOn() then corner:StartMoving() else s:StartMoving() end
    end)
    local stop = panel:GetScript("OnDragStop")
    panel:SetScript("OnDragStop", function(s)
      if cornerOn() then
        corner:StopMovingOrSizing()
        local point, _, _, x, y = corner:GetPoint(1)
        local p = cornerSettings(); p.point, p.x, p.y = point, x, y
      elseif stop then stop(s) end
    end)
  end
  grab(phoneBar); grab(statusFrame)
  if C_Timer and C_Timer.NewTicker then C_Timer.NewTicker(1, cornerLayout) end   -- panels come and go
  cornerLayout()
end

local function cornerCommand(arg)
  local p = cornerSettings()
  if arg == "off" then p.off = true; cornerLayout(); say("phone corner off: the panels have their own places again. /reload so the phone finds them.")
  elseif arg == "on" then p.off = nil; cornerLayout(); say("phone corner on: phone bar, status line and steps in one small block (Shift+drag to move). /reload so the phone finds them.")
  elseif arg == "reset" then p.point, p.x, p.y = nil, nil, nil; if corner then cornerHome(corner) end; cornerLayout(); say("phone corner back top left. /reload so the phone finds it.")
  else say("phone corner " .. (cornerOn() and "on" or "off") .. ". /dk pad corner on|off|reset") end
end

local function buildBar()   -- the phone's form-following main bar (see BAR_KEYS)
  local head = CreateFrame("Frame", "DruidKitPadBarHeader", UIParent, "SecureHandlerStateTemplate")
  for n = 1, #BAR_KEYS do
    local b = CreateFrame("Button", barName(n), UIParent, "SecureActionButtonTemplate")
    b:RegisterForClicks("AnyUp", "AnyDown")
    b:SetAttribute("type", "action"); b:SetAttribute("action", n)
    b:Hide()
    head:SetFrameRef("b" .. n, b)
  end
  head:SetAttribute("_onstate-page", [[
    for n = 1, 12 do
      local b = self:GetFrameRef("b" .. n)
      if b then b:SetAttribute("action", ((tonumber(newstate) or 1) - 1) * 12 + n) end
    end
  ]])
  RegisterStateDriver(head, "page", barDriver())
  head.driver = barDriver()
end
-- A form learned (or the client late with its forms at login): the driver again, out of combat.
local function rebuildBarDriver()
  local head = _G.DruidKitPadBarHeader
  if not head or InCombatLockdown() then return end
  local d = barDriver()
  if d ~= head.driver then head.driver = d; RegisterStateDriver(head, "page", d) end
end

local function buildStepButtons()   -- plain buttons (not secure): the steps window is Druid Kit's own, not protected
  for n, b in ipairs(STEP_BUTTONS) do
    local f = CreateFrame("Button", stepName(n), UIParent)
    f:Hide(); f:RegisterForClicks("AnyUp")
    f:SetScript("OnClick", function() pcall(b[3]) end)
  end
  for n, c in ipairs(CHAT) do
    local f = CreateFrame("Button", chatName(n), UIParent)
    f:Hide(); f:RegisterForClicks("AnyUp")
    f:SetScript("OnClick", function()
      if ChatFrame_OpenChat then pcall(ChatFrame_OpenChat, c[3]) end
      -- the key that pressed this is on the numpad "/" (or "." "+" "-"): that character can land in the box too
      -- ("//reload", 1 Dec). Put back exactly the channel a moment later, before DruidPad pastes.
      if C_Timer then C_Timer.After(0.05, function()
        local eb = (ChatEdit_GetActiveWindow and ChatEdit_GetActiveWindow()) or (ChatFrame1EditBox and ChatFrame1EditBox:IsShown() and ChatFrame1EditBox)
        if eb and eb.SetText then pcall(eb.SetText, eb, c[3]) end
      end) end
    end)
  end
end


-- What the Gamepad UI's own buttons are (its d-pad and trigger layers sit on action slots): every button with an
-- action slot that isn't a Blizzard bar or Druid Kit's, with its name, slot, place and any field naming a pad
-- button. Read from the save to place the forms on the d-pad. Read only.
local OWN = { "^ActionButton%d", "^MultiBar", "^StanceButton", "^PetActionButton", "^DruidKit", "^BonusActionButton" }
function DruidKit_PadHudProbe()
  local out = {}
  local f = EnumerateFrames and EnumerateFrames()
  local guard = 0
  while f and guard < 20000 do
    guard = guard + 1
    pcall(function()
    local ok, name = pcall(f.GetName, f)
    name = ok and plain(name) or nil
    local a = plain(rawget(f, "action")) or (f.GetAttribute and plain(try(f.GetAttribute, f, "action")))
    local own = false
    for _, pat in ipairs(OWN) do if name and name:find(pat) then own = true break end end
    if a and not own and #out < 200 then
      local x, y = try(f.GetCenter, f)
      local parent = f.GetParent and try(f.GetParent, f)
      local t = { name = name, action = a, id = try(f.GetID, f), shown = shown(f) or nil,
                  x = x and math.floor(x) or nil, y = y and math.floor(y) or nil,
                  parent = parent and plain(try(parent.GetName, parent)) or nil, label = actionLabel(tonumber(a)) }
      for k, v in pairs(f) do
        if type(k) == "string" and (type(v) == "string" or type(v) == "number") and #k < 40 then
          local sv = tostring(v)
          if k:lower():find("pad") or k:lower():find("bind") or k:lower():find("dir") or k:lower():find("layer")
            or k:lower():find("index") or sv:find("PAD") then t["f_" .. k] = sv end
        end
      end
      out[#out + 1] = t
    end
    end)
    f = EnumerateFrames(f)
  end
  return out
end

local function export()
  DruidKitDB = DruidKitDB or {}
  local items = {}
  local function add(t) items[#items + 1] = t end
  for _, bar in ipairs(BARS) do
    local prefix, bind, n = bar[1], bar[2], bar[3]
    for i = 1, n do
      local f = _G[prefix .. i]
      local r = shown(f) and rect(f)
      local pb = not r and phoneBar and phoneBar:IsShown() and phoneBar.btn[bind] and phoneBar.btn[bind][i]
      if pb and (pb.has or bind == "ACTIONBUTTON") then r = rect(pb) end   -- main bar: other forms may use it   -- Gamepad UI on: Druid Kit's phone bar stands in for the hidden bar
      if r then
        local key = GetBindingKey and GetBindingKey(bind .. i)
        if bind == "ACTIONBUTTON" and GetBindingKey then   -- the form-following copy, when /dk pad keys set it
          key = GetBindingKey(barBinding(i)) or key
        end
        local label
        if bind == "SHAPESHIFTBUTTON" then
          label = formName(i)
          if not key and label and GetBindingKey then key = GetBindingKey("SPELL " .. label) end
        elseif pb then
          label = actionLabel(bind == "ACTIONBUTTON" and i or pbSlot(bind, i))   -- caster spell for the main bar
        else
          label = actionLabel(f.action or (f.GetAttribute and f:GetAttribute("action")) or (bind == "ACTIONBUTTON" and i) or nil)
        end
        add({ id = "bar:" .. bind .. i, kind = "bar", key = key, label = label, r = r })
      end
    end
  end
  for i = 1, CARDS do
    local c = card(i)
    local cr = shown(c) and rect(c)
    if cr then
      local unit = c.unit or (c.GetAttribute and c:GetAttribute("unit"))
      add({ id = "card:" .. i, kind = "card", unit = unit, r = cr })
      for k = 1, TARGET do
        local f = (k == TARGET) and c or source(c, k)
        local r = rect(f)
        if r then
          local label = (k == TARGET and "Target") or (k > BTNS and FIXES[k - BTNS][2]) or f.spell or nil
          add({ id = ("card:%d:%d"):format(i, k), kind = "cardbtn", card = i, item = k,
                key = GetBindingKey and GetBindingKey(clickBinding(i, k)), label = label, r = r })
        end
      end
    end
  end
  for i = 1, CARDS do   -- pets: only while there (they come and go)
    local p = pet(i)
    local pr = shown(p) and rect(p)
    if pr then
      add({ id = "pet:" .. i, kind = "pet", card = i, unit = petUnit(i, p), r = pr })
      for k = 1, PET_ITEMS do
        local f = (k == 1) and p or petSource(p, k)
        local r = rect(f)
        if r then
          local label = (k == 1) and "Target pet" or (f.GetAttribute and f:GetAttribute("spell")) or nil
          add({ id = ("pet:%d:%d"):format(i, k), kind = "petbtn", card = i, item = k,
                key = GetBindingKey and GetBindingKey(petBinding(i, k)), label = label, r = r })
        end
      end
    end
  end
  -- Solo (cards hidden): keep the card places from the last save, with today's keys.
  local anyCard = false
  for _, t in ipairs(items) do if t.kind == "card" then anyCard = true break end end
  local old = DruidKitDB.pad and DruidKitDB.pad.items
  if not anyCard and type(old) == "table" then
    for _, t in ipairs(old) do
      if t.kind == "card" then add(t)
      elseif t.kind == "cardbtn" and t.card and t.item then
        t.key = GetBindingKey and GetBindingKey(clickBinding(t.card, t.item)) or t.key
        add(t)
      end
    end
  end
  if phoneBar and phoneBar.mark and shown(phoneBar) then
    local mr = rect(phoneBar.mark)
    if mr then add({ id = "marker:form", kind = "marker", r = mr }) end
  end
  local sr = shown(statusFrame) and rect(statusFrame)
  if sr then add({ id = "panel:status", kind = "panel", label = "Druid Kit status", r = sr }) end
  local steps = _G.DruidKitSteps
  local tr = shown(steps) and rect(steps)
  if tr then add({ id = "panel:steps", kind = "panel", label = "Steps", r = tr }) end
  for n, b in ipairs(STEP_BUTTONS) do
    add({ id = "opt:step_" .. b[1], kind = "opt", key = GetBindingKey and GetBindingKey(stepBinding(n)), label = b[2] })
  end
  for n, c in ipairs(CHAT) do
    add({ id = "chat:" .. c[1], kind = "chat", key = GetBindingKey and GetBindingKey(chatBinding(n)), label = c[2] })
  end
  for n, o in ipairs(OPTIONS) do
    local key = GetBindingKey and GetBindingKey(optBinding(n))
    add({ id = "opt:" .. o[1], kind = "opt", key = key, label = o[2], confirm = o[4] or nil })
  end
  for _, b in ipairs(KIT) do
    local key = GetBindingKey and GetBindingKey(b)
    if key then add({ id = "kit:" .. b, kind = "kit", key = key, label = KIT_LABEL[b] or b }) end
  end
  -- every action slot, so the phone can name each key in every form (caster 1-12, Cat 73-84, Prowl 85-96,
  -- Bear 97-108, Moonkin 109-120) even without a picture, whatever form you were in at /reload
  local labels = {}
  for s = 1, 120 do local l = actionLabel(s); if l then labels[s] = l end end
  -- Quitting the game (not /reload) can log out with the bars already unloaded: keep the last names then
  local oldLabels = DruidKitDB.pad and DruidKitDB.pad.labels
  if next(labels) == nil and type(oldLabels) == "table" and next(oldLabels) ~= nil then
    labels = oldLabels
    local oldItem = {}
    for _, t in ipairs(DruidKitDB.pad.items or {}) do if t.id and t.label then oldItem[t.id] = t.label end end
    for _, t in ipairs(items) do
      if t.kind == "bar" and not t.label then
        local n = tonumber((t.id or ""):match("^bar:ACTIONBUTTON(%d+)$"))
        t.label = (n and labels[n]) or oldItem[t.id]   -- forms too (their names are gone as well)
      end
    end
  end
  local us = UIParent and (try(UIParent.GetEffectiveScale, UIParent) or 1) or 1
  local talents
  pcall(function()   -- the talent plan against your tree, for the phone's Talents page
    local tree, spentIn, tabName = talentTree()
    local spent = 0
    for _, n in pairs(spentIn) do spent = spent + n end
    if spent == 0 and next(tree) == nil then return end   -- not loaded at logout: keep the last one
    local plan = {}
    local steps = talentSteps()
    for _, st in ipairs(steps) do   -- one entry per point, in the order you take them
      plan[#plan + 1] = { name = st.name, have = st.t.rank, target = st.rank, max = st.t.max, tab = tabName[st.t.tab], tier = st.t.tier }
    end
    talents = { level = plain(try(UnitLevel, "player")) or 0, unspent = unspentTalents(), spent = spent, plan = plan }
  end)
  if not talents and DruidKitDB.pad then talents = DruidKitDB.pad.talents end
  local hud = {}
  pcall(function() hud = DruidKit_PadHudProbe() end)
  local rotation   -- DruidPad's Rotation page: steps, keys and tips for your level, spells and talents
  if DruidKit_Rotation then pcall(function() rotation = DruidKit_Rotation() end) end
  DruidKitDB.pad = {
    talents = talents,
    rotation = rotation,
    hud = hud,
    v = 1,
    savedAt = time and time() or 0,
    aspect = UIParent and round(((try(UIParent.GetWidth, UIParent) or 4) * us) / ((try(UIParent.GetHeight, UIParent) or 3) * us)) or nil,
    items = items, labels = labels,
  }
  return #items
end
DruidKit_PadExport = export

-- Gamepad d-pad -----------------------------------------------------------------------------
-- WoW Forever's Gamepad UI keeps its own action slots: d-pad alone = its top bar (181-184 in set 1), holding the
-- right trigger (ZR) = its right bar (193-196). /dk pad dpad puts the forms on the d-pad (up Bear, right Cat, left
-- Aquatic; the form you're in again takes you back to caster) and Healing Touch, a healing potion, a bandage and
-- a drink on ZR + d-pad. What was there moves to a free slot on the Shift row (or goes, if it's on a bar already).
-- Out of combat only; it touches no key bindings.
local GP = "GamepadMainActionBarFramePageUnit"
local DIRS = { "left", "up", "right", "down" }   -- the Gamepad UI's buttons 1-4 (from their places on screen)
local function gpAction(b)
  local a = b and (plain(rawget(b, "action")) or (b.GetAttribute and plain(try(b.GetAttribute, b, "action"))))
  return (type(a) == "number" and a > 0) and a or nil
end
-- The Gamepad UI pages its bars by form (like the normal bar), so the slots are read from its buttons as they are
-- now. first = the caster slots, used only when its buttons can't be read (never in auto mode).
local function gpSlots(bars, first)
  local out = {}
  local bar = bars[1]
  for _, name in ipairs(bars) do   -- the variant that's showing (in forms the top row can be a stance bar)
    local b1 = _G[GP .. name .. "ActionButton1"]
    if b1 and shown(b1) then bar = name break end
  end
  for i, d in ipairs(DIRS) do
    out[d] = gpAction(_G[GP .. bar .. "ActionButton" .. i]) or (first and (first + i - 1))
  end
  out.x = gpAction(_G[GP .. bar .. "ActionButton6"]) or (first and (first + 5))   -- top face button (X on a Joy-Con)
  out.b = gpAction(_G[GP .. bar .. "ActionButton8"]) or (first and (first + 7))   -- bottom face button (B on a Joy-Con)
  return out
end
local function spellIdOnBars(name)   -- the rank you use: the one already on a bar
  for slot = 1, 120 do
    if actionLabel(slot) == name then
      local kind, id
      if C_ActionBar and C_ActionBar.GetActionInfo then kind, id = try(C_ActionBar.GetActionInfo, slot)
      else kind, id = try(GetActionInfo, slot) end
      if plain(kind) == "spell" then return plain(id) end
    end
  end
end
local function cursorHas() return GetCursorInfo and (try(GetCursorInfo)) ~= nil end
local function pickSpell(name, id)
  if ClearCursor then ClearCursor() end
  if id then try(C_Spell and C_Spell.PickupSpell or PickupSpell, id) end
  if not cursorHas() then try(C_Spell and C_Spell.PickupSpell, name) end
  if not cursorHas() then try(PickupSpell, name) end
  return cursorHas()
end
local function bagItems()
  local out = {}
  local C = C_Container
  for bag = 0, 4 do
    local n = C and try(C.GetContainerNumSlots, bag) or try(GetContainerNumSlots, bag) or 0
    for slot = 1, n do
      local id
      if C and C.GetContainerItemID then id = try(C.GetContainerItemID, bag, slot)
      elseif GetContainerItemID then id = try(GetContainerItemID, bag, slot) end
      if id then out[#out + 1] = plain(id) end
    end
  end
  return out
end
local function bestItem(test)   -- the highest-level item in your bags that passes test(name, itemID)
  local me = plain(try(UnitLevel, "player")) or 60
  local best, bestLvl
  for _, id in ipairs(bagItems()) do
    local ok, name, _, _, _, minLvl = pcall(GetItemInfo, id)   -- try() keeps only 4 values
    if not ok then name = nil end
    name, minLvl = plain(name), plain(minLvl)
    if name and test(name, id) and (minLvl or 0) <= me and (not bestLvl or (minLvl or 0) > bestLvl) then
      best, bestLvl = id, minLvl or 0
    end
  end
  return best
end
local function isDrink(name, id)
  local sp = GetItemSpell and try(GetItemSpell, id)
  return sp == "Drink" or sp == "Refreshment"
end
local ITEM_TESTS = {
  potion = function(name) return name:find("Healing Potion") ~= nil end,
  bandage = function(name) return name:find("Bandage") ~= nil end,
  drink = isDrink,
}

local function freeSlot(taken)
  for _, range in ipairs({ { 61, 72 }, { 49, 60 } }) do
    for s = range[1], range[2] do
      if not taken[s] and not (try(HasAction, s)) then taken[s] = true return s end
    end
  end
end

-- auto: called when you change form (after /dk pad dpad once): fills this form's empty slots only, moves nothing.
function DruidKit_PadDpad(auto)
  if InCombatLockdown() then if not auto then say("can't move spells in combat. Try again after the fight.") end return end
  if not (PlaceAction and PickupAction) then if not auto then say("this client can't place spells on bars.") end return end
  if not auto then DruidKitDB.padDpadOn = true end
  local top = gpSlots({ "TopCenteredAnchorTopBar", "TopCenteredAnchorStanceBar" }, not auto and 181)
  local zr = gpSlots({ "RightCenteredAnchorRightBar" }, not auto and 193)
  local forms = {}
  for i = 1, (plain(try(GetNumShapeshiftForms)) or 0) do
    local n = formName(i)
    if n then forms[n] = true end
  end
  local plan = {
    { top.up, "spell", "Bear Form", forms["Bear Form"] and "Bear Form" or (forms["Dire Bear Form"] and "Dire Bear Form") },
    { top.right, "spell", "Cat Form", forms["Cat Form"] and "Cat Form" },
    { top.left, "spell", "Aquatic Form", forms["Aquatic Form"] and "Aquatic Form" },
    { top.down, "spell", "Travel Form", forms["Travel Form"] and "Travel Form" },   -- level 30
    { zr.up, "spell", "Healing Touch", "Healing Touch" },
    { zr.left, "item", "a healing potion", bestItem(ITEM_TESTS.potion) },
    { zr.right, "item", "a bandage", bestItem(ITEM_TESTS.bandage) },
    { zr.down, "item", "a drink", bestItem(ITEM_TESTS.drink) },
  }
  local taken, done, missing, moved = {}, {}, {}, {}
  if ClearCursor then ClearCursor() end
  for _, p in ipairs(plan) do
    local slot, kind, what, thing = p[1], p[2], p[3], p[4]
    if not thing then
      missing[#missing + 1] = what
    elseif slot then
      local have = actionLabel(slot)
      local want = kind == "spell" and thing or (try(GetItemInfo, thing))
      if have ~= want and not (auto and try(HasAction, slot)) then   -- auto never moves what's there
        if try(HasAction, slot) then   -- make room: keep it on a free Shift-row slot unless it's on a bar already
          local onBar = false
          if have then for s = 1, 120 do if s ~= slot and actionLabel(s) == have then onBar = true break end end end
          PickupAction(slot)
          local to = not onBar and freeSlot(taken)
          if to then PlaceAction(to); moved[#moved + 1] = (have or "an item") .. " to slot " .. to end
          if ClearCursor then ClearCursor() end
        end
        local ok
        if kind == "spell" then ok = pickSpell(thing, spellIdOnBars(thing))
        else if ClearCursor then ClearCursor() end; try(PickupItem, thing); ok = cursorHas() end
        if ok then PlaceAction(slot); done[#done + 1] = what end
        if ClearCursor then ClearCursor() end
      end
    end
  end
  -- Macros on ZR + face buttons (the Gamepad UI's radial menu can't take addon entries):
  -- ZR + X (top) = Druid Kit's bag check, ZR + B (bottom) = sit (player, 1 Dec).
  local notes = {}
  local function placeMacro(slot, mname, icons, body, what)
    if not slot then return end
    if not (GetMacroIndexByName and CreateMacro and PickupMacro) then notes[#notes + 1] = what .. ": this client can't make macros" return end
    local idx = try(GetMacroIndexByName, mname) or 0
    if idx == 0 then
      for _, icon in ipairs(icons) do
        idx = try(CreateMacro, mname, icon, body, nil) or try(GetMacroIndexByName, mname) or 0
        if idx == 0 then idx = try(CreateMacro, mname, icon, body, true) or try(GetMacroIndexByName, mname) or 0 end
        if idx > 0 then break end
      end
    end
    if idx == 0 then
      notes[#notes + 1] = what .. ": couldn't make the macro (macro list full? Esc > Macros, delete one, then /dk pad dpad)"
      return
    end
    local kind, id
    if C_ActionBar and C_ActionBar.GetActionInfo then kind, id = try(C_ActionBar.GetActionInfo, slot)
    else kind, id = try(GetActionInfo, slot) end
    if plain(kind) == "macro" and plain(id) == idx then return end   -- already there
    if auto and try(HasAction, slot) then return end                  -- auto never moves what's there
    if ClearCursor then ClearCursor() end
    if try(HasAction, slot) then   -- make room, as for the d-pad
      local have = actionLabel(slot)
      PickupAction(slot)
      local to = freeSlot(taken)
      if to then PlaceAction(to); moved[#moved + 1] = (have or "something") .. " to slot " .. to end
      if ClearCursor then ClearCursor() end
    end
    try(PickupMacro, idx)
    if cursorHas() then PlaceAction(slot); done[#done + 1] = what
    else notes[#notes + 1] = what .. ": couldn't pick up the " .. mname .. " macro" end
    if ClearCursor then ClearCursor() end
  end
  placeMacro(zr.x, "DK Bags", { "INV_Misc_Bag_08", 134400 }, "/dk bags", "bag check (ZR + X)")
  placeMacro(zr.b, "DK Sit", { "Spell_Nature_Sleep", "INV_Misc_QuestionMark", 134400 }, "/sit", "sit (ZR + B)")
  local bagNote = #notes > 0 and table.concat(notes, "; ") or nil
  if auto then   -- quiet: one line only when this form's buttons got something
    if #done > 0 then say("controller, this form: " .. table.concat(done, ", ") .. ".") end
    return
  end
  say(("d-pad: up Bear, right Cat, left Aquatic, down Travel; ZR + d-pad: up Healing Touch, left potion, right bandage, down drink; ZR + X: bag check; ZR + B: sit. "
    .. "Placed %d%s. Each form has its own controller buttons: they fill in as you shift."):format(#done, #done > 0 and (": " .. table.concat(done, ", ")) or " (all were there already)"))
  if #moved > 0 then say("moved: " .. table.concat(moved, "; ") .. ".") end
  if bagNote then say(bagNote .. ".") end
  if #missing > 0 then say("not placed (none known or in your bags): " .. table.concat(missing, ", ") .. ". /dk pad dpad again once you have them.") end
end

-- /dk pad test: what the phone's main bar keys cast right now (form, page, slot, spell), and for the next 10 minutes
-- one chat line per phone tap on them. For checking taps like Dash in Cat Form.
local traceUntil = 0
local function padTest()
  local head = _G.DruidKitPadBarHeader
  local fp = formPage()
  say(("form page %d (%s); bar driver page %s."):format(fp, ({ [0] = "caster", [72] = "Cat", [84] = "Prowl", [96] = "Bear", [108] = "Moonkin" })[fp] or "?",
    tostring(head and head:GetAttribute("state-page") or "none")))
  local parts = {}
  for n = 1, #BAR_KEYS do
    local b = _G[barName(n)]
    local a = b and tonumber(b:GetAttribute("action"))
    local key = GetBindingKey and GetBindingKey(barBinding(n))
    parts[#parts + 1] = ("%d:%s%s"):format(n, a and (tostring(a) .. " " .. (actionLabel(a) or "empty")) or "?", key and "" or " (no key)")
  end
  say("phone keys: " .. table.concat(parts, ", ") .. ".")
  traceUntil = (GetTime and GetTime() or 0) + 600
  if not head or not head.traced then
    for n = 1, #BAR_KEYS do
      local b = _G[barName(n)]
      if b and b.HookScript then
        b:HookScript("PostClick", function(self, button, down)
          if (GetTime and GetTime() or 0) > traceUntil then return end
          local a = tonumber(self:GetAttribute("action"))
          say(("phone key %d %s: slot %s, %s."):format(n, down and "down" or "up", tostring(a), a and (actionLabel(a) or "empty") or "?"))
        end)
      end
    end
    if head then head.traced = true end
  end
  say("tap keys on the phone now: each tap shows here for 10 minutes.")
end

-- Command ---------------------------------------------------------------------------------
function DruidKit_PadCommand(arg)
  local a = ((arg or ""):match("^(%S*)") or ""):lower()
  if a == "keys" then bindKeys()
  elseif a == "status" then statusCommand(((arg or ""):match("^%S*%s+(%S*)") or ""):lower())
  elseif a == "bar" then barCommand(((arg or ""):match("^%S*%s+(%S*)") or ""):lower())
  elseif a == "dpad" then DruidKit_PadDpad()
  elseif a == "test" then padTest()
  elseif a == "talent" or a == "talents" then sayTalent(true)
  elseif a == "corner" then cornerCommand(((arg or ""):match("^%S*%s+(%S*)") or ""):lower())
  elseif a == "gamepad" or a == "joycon" then gamepadCommand(((arg or ""):match("^%S*%s+(%S*)") or ""):lower())
  elseif a == "save" then
    local n = export()
    say(("pad map: %d buttons noted. Type /reload to write it for the phone."):format(n))
  else
    local have, opts = 0, 0
    for i = 1, CARDS do for k = 1, TARGET do if GetBindingKey and GetBindingKey(clickBinding(i, k)) then have = have + 1 end end end
    for n = 1, #OPTIONS do if GetBindingKey and GetBindingKey(optBinding(n)) then opts = opts + 1 end end
    local pets = 0
    for i = 1, CARDS do for k = 1, PET_ITEMS do if GetBindingKey and GetBindingKey(petBinding(i, k)) then pets = pets + 1 end end end
    local pad = DruidKitDB and DruidKitDB.pad
    say(("DruidPad: %d of %d party keys, %d of %d pet keys and %d of %d option keys set, pad map %s."):format(have,
      CARDS * TARGET, pets, CARDS * PET_ITEMS, opts, #OPTIONS, pad and ("has " .. #(pad.items or {}) .. " buttons") or "not saved yet"))
    say("/dk pad keys (bind the party and Options keys) · /dk pad save (note button places, then /reload) · /dk pad status on|off|reset · /dk pad corner on|off|reset · /dk pad bar on|off|reset · /dk pad gamepad (controller help) · /dk pad dpad (forms on the controller's d-pad)")
  end
end

-- /dk pad: added to Druid Kit's /dk without changing it.
if SlashCmdList and SlashCmdList.DRUIDKIT then
  local orig = SlashCmdList.DRUIDKIT
  SlashCmdList.DRUIDKIT = function(msg)
    local cmd, rest = (msg or ""):match("^%s*(%S*)%s*(.-)%s*$")
    if cmd and cmd:lower() == "pad" then return DruidKit_PadCommand(rest) end
    return orig(msg)
  end
end

-- Events ----------------------------------------------------------------------------------
local ev = CreateFrame("Frame")
for _, e in ipairs({ "PLAYER_LOGIN", "PLAYER_LOGOUT", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED",
                     "PLAYER_REGEN_DISABLED", "GROUP_ROSTER_UPDATE", "ACTIONBAR_SLOT_CHANGED",
                     "PLAYER_EQUIPMENT_CHANGED", "UPDATE_SHAPESHIFT_FORMS", "UPDATE_SHAPESHIFT_FORM",
                     "CHARACTER_POINTS_CHANGED" }) do
  pcall(ev.RegisterEvent, ev, e)
end
ev:SetScript("OnEvent", function(_, e)
  if e == "PLAYER_LOGIN" then
    -- Diagnosis (1 Dec, "blocked from an action only available to the Blizzard UI"): WoW writes Logs/taint.log,
    -- which names the addon line that tainted what. Read-only; set back with /console taintLog 0.
    pcall(function() (C_CVar and C_CVar.SetCVar or SetCVar)("taintLog", "1") end)
    local ok, err = pcall(build)
    if not ok then say("DruidPad keys failed to load: " .. tostring(err)) end
    ok, err = pcall(buildStatus)
    if not ok then say("status line failed to load: " .. tostring(err)) end
    ok, err = pcall(buildPhoneBar)
    if not ok then say("phone bar failed to load: " .. tostring(err)) end
    ok, err = pcall(buildBar)
    if not ok then say("phone main bar failed to load: " .. tostring(err)) end
    ok, err = pcall(buildStepButtons)
    if not ok then say("step keys failed to load: " .. tostring(err)) end
    ok, err = pcall(buildCorner)
    if not ok then say("phone corner failed to load: " .. tostring(err)) end
    return
  end
  if e == "PLAYER_EQUIPMENT_CHANGED" then pcall(updateStatus) return end
  if e == "CHARACTER_POINTS_CHANGED" then pcall(updateStatus); pcall(sayTalent) return end
  if e == "PLAYER_ENTERING_WORLD" and C_Timer then C_Timer.After(5, function() pcall(sayTalent) end) end
  if e == "UPDATE_SHAPESHIFT_FORMS" or e == "PLAYER_ENTERING_WORLD" then pcall(rebuildBarDriver) end
  if e == "UPDATE_SHAPESHIFT_FORM" then   -- the Gamepad UI repages after the same event: look a moment later
    if DruidKitDB.padDpadOn and C_Timer then C_Timer.After(0.6, function() pcall(DruidKit_PadDpad, true) end) end
    return
  end
  if e == "UPDATE_SHAPESHIFT_FORMS" then return end
  if e == "PLAYER_LOGOUT" then pcall(export) return end   -- also runs on /reload: the map is always fresh
  if e == "PLAYER_REGEN_DISABLED" then sync() return end   -- last moment before combat: P, C and R now take clicks
  if e == "PLAYER_REGEN_ENABLED" and not syncPending then return end
  scheduleSync()   -- after the party view has placed its spells (it does so on the same events)
end)

-- /dk talent: the next talent point, also outside /dk pad
do
  local prev = DruidKit_HelperCommand
  DruidKit_HelperCommand = function(cmd, rest)
    if cmd == "talent" or cmd == "talents" then pcall(sayTalent, true) return true end
    return prev and prev(cmd, rest)
  end
end
