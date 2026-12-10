-- Druid Kit: rotations for your level, spells and talents (player, 4 Dec: "a page in the app that shows these
-- rotations visually with short tips geared for my current level and abilities / talents, updated as I go").
--
--   /dk rotation [cat|bear|heal]   prints the steps with their keys in chat
--   DruidKit_Rotation()       the same as data: DruidPad's Rotation page draws it (saved with the phone keys)
--
-- WoW Forever facts behind the steps (sources in docs/FEATURES.md, Rotations):
--   * Tiger's Fury is gone; Shifting Power (Feral talent, level 40 in the plan) gives 40 Energy for Mana on a
--     16 s cooldown (8 s with Improved Shifting Power). Method's level 60 priority: Shifting Power at <= 55 Energy.
--   * Bleeds are the core: Rake on everything, Rip at 5 combo points on targets that live long enough;
--     Rend and Tear adds damage against bleeding targets.
--   * Faerie Fire is baseline and castable in Cat and Bear Form for no cost (6 s cooldown).
--   * Nature's Grasp works in Cat and Bear Form (player, 5 Dec): it sits on cat = and bear 0.
-- Read only: it never moves a spell or presses anything.

local function try(fn, ...)
  if type(fn) ~= "function" then return nil end
  local ok, a, b, c, d, e = pcall(fn, ...)
  if ok then return a, b, c, d, e end
end

local function spellName(id)
  if C_Spell and C_Spell.GetSpellName then
    local n = try(C_Spell.GetSpellName, id)
    if n then return n end
  end
  return (try(GetSpellInfo, id))
end

-- what an action slot casts (a /startattack macro counts as its spell)
local function slotSpell(slot)
  local kind, id, sub
  if C_ActionBar and C_ActionBar.GetActionInfo then kind, id, sub = try(C_ActionBar.GetActionInfo, slot) end
  if not kind and GetActionInfo then kind, id, sub = try(GetActionInfo, slot) end
  if kind == "spell" and id then return spellName(id) end
  if kind == "macro" and id then
    -- newer clients give the macro's spell ID here (subtype "spell"); older ones the macro's index
    if sub == "spell" then return spellName(id) end
    local sid = GetMacroSpell and try(GetMacroSpell, id)
    if sid then return spellName(sid) end
    local name = GetMacroInfo and try(GetMacroInfo, id)
    return type(name) == "string" and (name:match("^DK (.+)$") or name) or nil   -- "DK Rake": Druid Kit's melee macro
  end
  if kind == "item" and id and GetItemInfo then return (try(GetItemInfo, id)) end
end

local PAGES = { cat = 72, prowl = 84, bear = 96, caster = 0 }
local SHIFT_ROW = { [61] = "R", [63] = "Shift+1", [64] = "Shift+2", [65] = "Shift+3", [66] = "Shift+4", [67] = "Shift+5",
                    [68] = "Shift+6", [69] = "Shift+7", [70] = "Shift+8", [49] = "Shift+F" }

local function keyOfButton(n)   -- the key bound to main bar button n (1-12), as WoW writes it
  local k = GetBindingKey and try(GetBindingKey, "ACTIONBUTTON" .. n)
  if not k then return nil end
  return (GetBindingText and try(GetBindingText, k, "KEY_")) or k
end

-- Where a spell sits for a form: the main bar key (that form's page) first, then the Shift row (same in every form).
local function findKey(spell, form)
  local off = PAGES[form] or 0
  for n = 1, 12 do
    if slotSpell(off + n) == spell then return keyOfButton(n) or tostring(n), n end
  end
  for slot, key in pairs(SHIFT_ROW) do
    if slotSpell(slot) == spell then return key, nil end
  end
  if form ~= "caster" then   -- caster spells pressed in a form shift you out first
    for n = 1, 12 do
      if slotSpell(n) == spell then return keyOfButton(n) or tostring(n), nil, "caster" end
    end
  end
end

local function known(book, name)
  if book and book[name] then return true end
  if C_Spell and C_Spell.GetSpellInfo then
    local info = try(C_Spell.GetSpellInfo, name)
    local id = type(info) == "table" and info.spellID
    if id and IsPlayerSpell then return try(IsPlayerSpell, id) and true or false end
  end
  return false
end

local function talentRanks()
  local out = {}
  if not (GetNumTalentTabs and GetNumTalents and GetTalentInfo) then return out end
  for t = 1, (try(GetNumTalentTabs) or 0) do
    for i = 1, (try(GetNumTalents, t) or 0) do
      local name, _, _, _, rank = try(GetTalentInfo, t, i)
      if type(name) == "string" and type(rank) == "number" then out[name] = rank end
    end
  end
  return out
end

-- Each form: pre = before the pull, steps = the rotation in order, tips = situational. An entry is
-- { spell, tip, key, button (main bar key 1-12 on that form's page), form, have, finisher, alt, anytime }.
local function build()
  local book = DruidKit_SpellbookNames and select(1, try(DruidKit_SpellbookNames)) or {}
  local tal = talentRanks()
  local level = try(UnitLevel, "player") or 1
  local has = function(n) return known(book, n) end
  local forms = {}
  local function card(id, title, page)
    local c = { id = id, title = title, pre = {}, steps = {}, tips = {} }
    function c.add(list, spell, tip, extra)
      if spell and not has(spell) and list ~= c.steps then return end
      local key, n, from
      if spell then key, n, from = findKey(spell, page) end
      local s = { spell = spell, tip = tip, key = key or "", button = n, form = from or page, have = not spell or has(spell) }
      for k, v in pairs(extra or {}) do s[k] = v end
      c[list][#c[list] + 1] = s
    end
    forms[#forms + 1] = c
    return c
  end

  -- Cat ---------------------------------------------------------------------------------------
  if has("Cat Form") then
    local c = card("cat", "Cat", "cat")
    if has("Prowl") then
      c.add("pre", "Prowl", has("Ravage") and "Sneak behind: Ravage, or Pounce to stun"
        or (has("Pounce") and "Sneak in: Pounce to stun") or "Sneak up for the first hit")
    end
    c.add("pre", "Faerie Fire", "Free: less armour on the target")
    c.add("pre", "Feral Charge", "Leap in behind the target")
    c.add("steps", "Rake", (tal["Rend and Tear"] or 0) > 0 and "Bleed first: Rend and Tear adds damage"
      or "Bleed first: ticks while you build")
    c.add("steps", "Claw", "Build combo points")
    if has("Shred") then c.add("steps", "Shred", "from behind, hits harder", { alt = true }) end
    if has("Rip") then c.add("steps", "Rip", "5 points, target lives 10 s+", { finisher = true }) end
    if has("Ferocious Bite") then
      c.add("steps", "Ferocious Bite", has("Rip") and "target nearly dead" or "4-5 combo points", { finisher = true, alt = has("Rip") })
    end
    if has("Shifting Power") then c.add("steps", "Shifting Power", "Energy 55 or less: Mana into 40 Energy", { anytime = true }) end
    c.add("tips", nil, "Two mobs: Bear Form, Swipe hits both")
    c.add("tips", "Nature's Grasp", "The next mob that hits you is rooted: for adds")
    c.add("tips", "Dash", "Escape or catch a runner")
    c.add("tips", "Cower", "Groups: the mob turns on you")
    c.add("tips", "Track Humanoids", "Cat only: humanoids on the minimap")
    if not has("Shifting Power") then c.add("tips", nil, "Out of Energy: wait a tick (2 s) or finish now") end
  end

  -- Bear --------------------------------------------------------------------------------------
  if has("Bear Form") or has("Dire Bear Form") then
    local c = card("bear", "Bear", "bear")
    c.add("pre", "Enrage", "Rage before the pull")
    c.add("pre", "Feral Charge", "Charge in, stops a cast")
    c.add("pre", "Faerie Fire", "Free: pull from range")
    if has("Demoralizing Roar") then c.add("steps", "Demoralizing Roar", "Weaker hits from all near you") end
    if has("Lacerate") then c.add("steps", "Lacerate", "Bleed and threat on the target") end
    c.add("steps", "Maul", "Spare rage: every swing")
    if has("Swipe") then c.add("steps", "Swipe", "2+ mobs: hits all", { alt = true }) end
    c.add("tips", "Bash", "Stun a healer or a caster")
    c.add("tips", "Growl", "A mob left you: taunt it back")
    c.add("tips", "Challenging Roar", "Several mobs on a friend: taunt them all")
    c.add("tips", "Frenzied Regeneration", "Low health: rage into health")
    c.add("tips", "Nature's Grasp", "Root the next mob that hits you")
  end

  -- Healer (dungeons; healing mode, Alt+H) ------------------------------------------------------
  if has("Rejuvenation") then
    local c = card("heal", "Healer", "caster")
    c.add("pre", "Mark of the Wild", "Everyone")
    c.add("pre", "Thorns", "On the tank")
    c.add("pre", "Rejuvenation", "Tank, just before the pull")
    c.add("steps", "Rejuvenation", "Keep it on whoever takes damage")
    if has("Regrowth") then c.add("steps", "Regrowth", "Below about 60%") end
    if has("Swiftmend") then c.add("steps", "Swiftmend", "instant, uses up a HoT", { alt = true }) end
    if has("Healing Touch") then c.add("steps", "Healing Touch", "Big and slow: start early", { finisher = true }) end
    if has("Wild Growth") then c.add("steps", "Wild Growth", "several people hurt", { finisher = true, alt = true }) end
    if has("Innervate") then c.add("steps", "Innervate", "You at 30% mana", { anytime = true }) end
    c.add("tips", "Abolish Poison", "P on a card: Alt+right-click it")
    c.add("tips", "Remove Curse", "C on a card")
    c.add("tips", "Nature's Swiftness", "Emergency: instant Healing Touch next")
    c.add("tips", "Rebirth", "A dead player, in combat")
    c.add("tips", "Barkskin", "A mob is hitting you")
    c.add("tips", nil, "Cards: right-click Rejuv, Shift Regrowth, Ctrl Healing Touch")
    c.add("tips", nil, "Drink between pulls; spare mana: Moonfire, Wrath")
  end
  for _, c in ipairs(forms) do c.add = nil end
  return { level = level, forms = forms, mode = DruidKitDB and DruidKitDB.barMode == "heal" and "heal" or "cat" }
end

-- At logout WoW no longer answers what is on the bars, so every key would come out empty: keep the last rotation
-- built while the bars could be read (refreshed on login, bar changes, new spells, levels and talents).
local function anyKey(r)
  for _, f in ipairs(r.forms or {}) do
    for _, list in ipairs({ f.pre, f.steps, f.tips }) do
      for _, s in ipairs(list or {}) do if s.key and s.key ~= "" then return true end end
    end
  end
end

function DruidKit_Rotation()
  local ok, r = pcall(build)
  if not ok then r = { level = 0, forms = {}, error = tostring(r) } end
  if anyKey(r) then
    if DruidKitDB then DruidKitDB.rotation = r end
    return r
  end
  return (DruidKitDB and DruidKitDB.rotation) or r
end

do
  local f = CreateFrame("Frame")
  for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "ACTIONBAR_SLOT_CHANGED", "LEARNED_SPELL_IN_TAB", "SPELLS_CHANGED",
    "PLAYER_LEVEL_UP", "CHARACTER_POINTS_CHANGED", "UPDATE_BINDINGS" }) do pcall(f.RegisterEvent, f, e) end
  local queued = false
  f:SetScript("OnEvent", function()
    if queued or not (C_Timer and C_Timer.After) then return end
    queued = true
    C_Timer.After(2, function() queued = false; DruidKit_Rotation() end)
  end)
end

function DruidKit_RotationCommand(arg)
  local r = DruidKit_Rotation()
  local p = "|cff7fd35bDruid Kit:|r "
  for _, f in ipairs(r.forms) do
    if not arg or arg == "" or arg == f.id then
      local function list(t, sep)
        local parts = {}
        for _, s in ipairs(t) do
          if s.spell and s.have ~= false then parts[#parts + 1] = s.spell .. (s.key ~= "" and (" [" .. s.key .. "]") or " [no key]") end
        end
        return table.concat(parts, sep)
      end
      local pre = list(f.pre, ", ")
      print(p .. f.title .. ": " .. (pre ~= "" and ("before the pull " .. pre .. " | ") or "") .. list(f.steps, " > "))
    end
  end
  if #r.forms == 0 then print(p .. "no rotation yet (Cat Form at level 20).") end
end
