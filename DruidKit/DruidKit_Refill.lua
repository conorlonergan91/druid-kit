-- Druid Kit: refill potion and food buttons (player, 4 Dec: "it's annoying I keep having to re-populate the potion
-- and XP food slots manually each time I run out").
--
-- When the last of an item on any action button (keyboard bars, form bars and the Gamepad UI's own slots) is used
-- up, the button gets the best item of the same kind still in your bags: healing potion -> healing potion, mana
-- potion -> mana potion, bandage -> bandage, otherwise the same use effect (Food, Drink, Refreshment, a buff food's
-- buff). Best = the highest level you can use. Out of combat only (WoW forbids moving buttons in combat): a button
-- that ran out in a fight is refilled when the fight ends.
--   /dk refill [on|off]   on by default; blank = refill now and say what changed

local function try(fn, ...)
  if type(fn) ~= "function" then return nil end
  local ok, a, b, c, d, e = pcall(fn, ...)
  if ok then return a, b, c, d, e end
end
local function say(msg) print("|cff7fd35bDruid Kit:|r " .. msg) end

local MAX_SLOT = 300   -- 1-120 keyboard bars, 121+ the Gamepad UI's slots (181-288 in Forever)

local function actionItem(slot)
  local kind, id
  if C_ActionBar and C_ActionBar.GetActionInfo then kind, id = try(C_ActionBar.GetActionInfo, slot) end
  if not kind and GetActionInfo then kind, id = try(GetActionInfo, slot) end
  if kind == "item" and type(id) == "number" then return id end
  return nil, kind
end

local function count(id)
  local n = C_Item and C_Item.GetItemCount and try(C_Item.GetItemCount, id)
  if type(n) ~= "number" and GetItemCount then n = try(GetItemCount, id) end
  return type(n) == "number" and n or 0
end

local function info(id)
  local name, _, _, ilvl, minLvl
  if C_Item and C_Item.GetItemInfo then name, _, _, ilvl, minLvl = try(C_Item.GetItemInfo, id) end
  if not name and GetItemInfo then name, _, _, ilvl, minLvl = try(GetItemInfo, id) end
  local spell = (C_Item and C_Item.GetItemSpell and try(C_Item.GetItemSpell, id)) or (GetItemSpell and try(GetItemSpell, id))
  return name, ilvl or 0, minLvl or 0, spell
end

-- The kind of an item: what may replace it.
local function kindOf(id)
  local name, _, _, spell = info(id)
  if not name then return nil end
  for _, k in ipairs({ "Healing Potion", "Mana Potion", "Bandage", "Rejuvenation Potion" }) do
    if name:find(k, 1, true) then return k end
  end
  if spell then return "spell:" .. spell end
end

local function bagItems()
  local out, seen = {}, {}
  local C = C_Container
  for bag = 0, 4 do
    local n = (C and C.GetContainerNumSlots and try(C.GetContainerNumSlots, bag)) or (GetContainerNumSlots and try(GetContainerNumSlots, bag)) or 0
    for s = 1, n do
      local id = (C and C.GetContainerItemID and try(C.GetContainerItemID, bag, s)) or (GetContainerItemID and try(GetContainerItemID, bag, s))
      if id and not seen[id] then seen[id] = true; out[#out + 1] = id end
    end
  end
  return out
end

local function best(kind, except)
  local me = try(UnitLevel, "player") or 60
  local pick, pMin, pIlvl
  for _, id in ipairs(bagItems()) do
    if id ~= except and kindOf(id) == kind then
      local _, ilvl, minLvl = info(id)
      if minLvl <= me and (not pick or minLvl > pMin or (minLvl == pMin and ilvl > pIlvl)) then
        pick, pMin, pIlvl = id, minLvl, ilvl
      end
    end
  end
  return pick
end

local function db()
  DruidKitDB = DruidKitDB or {}
  DruidKitDB.refill = DruidKitDB.refill or {}
  return DruidKitDB.refill
end

local function slotName(slot)
  if slot >= 1 and slot <= 12 then return "key " .. slot end
  if slot >= 73 and slot <= 84 then return "cat key " .. (slot - 72) end
  if slot >= 97 and slot <= 108 then return "bear key " .. (slot - 96) end
  if slot == 61 then return "R" end
  if slot >= 62 and slot <= 72 then return "Shift+" .. (slot - 62) end
  if slot >= 181 then return "controller slot " .. slot end
  return "slot " .. slot
end

local pending = false
local function refill(verbose)
  local d = db()
  if d.off then return 0 end
  if (InCombatLockdown and InCombatLockdown()) or not (PickupItem and PlaceAction) then pending = true return 0 end
  pending = false
  local seen = d.seen or {}
  d.seen = seen
  local changed = {}
  for slot = 1, MAX_SLOT do
    local id, kind = actionItem(slot)
    local want   -- the kind to refill with, and what ran out
    if id then
      if count(id) == 0 then want = seen[slot] and seen[slot].kind or kindOf(id) end
    elseif not kind and seen[slot] and seen[slot].last then
      -- the button went empty right after its last item was used (a client that clears it): refill it once
      want, id = seen[slot].kind, seen[slot].id
    end
    if want then
      local new = best(want, id)
      if new then
        if ClearCursor then ClearCursor() end
        try(PickupItem, new)
        if GetCursorInfo and try(GetCursorInfo) then
          PlaceAction(slot)
          if ClearCursor then ClearCursor() end
          local oldName = id and info(id) or "empty"
          changed[#changed + 1] = ("%s: %s -> %s"):format(slotName(slot), oldName or "?", (info(new)) or "?")
          id = new
        end
      end
      seen[slot] = nil
    end
    id = actionItem(slot)
    if id then
      local n = count(id)
      seen[slot] = { id = id, kind = (seen[slot] and seen[slot].id == id and seen[slot].kind) or kindOf(id), last = n <= 1 }
    elseif seen[slot] and not seen[slot].last then
      seen[slot] = nil   -- you emptied it yourself: leave it alone
    end
  end
  if #changed > 0 then say("refilled " .. table.concat(changed, ", ") .. ".")
  elseif verbose then say("refill: nothing ran out (buttons with items: " .. (function()
    local n = 0 for _ in pairs(seen) do n = n + 1 end return n end)() .. ").") end
  return #changed
end
DruidKit_Refill = refill

function DruidKit_RefillCommand(arg)
  local d = db()
  if arg == "off" then d.off = true; say("refill off: potion and food buttons stay as they are. /dk refill on to turn it back on.")
  elseif arg == "on" then d.off = nil; say("refill on: a potion or food button that runs out gets the next best one from your bags."); refill(true)
  else refill(true) end
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("BAG_UPDATE_DELAYED")
f:RegisterEvent("PLAYER_REGEN_ENABLED")
f:RegisterEvent("ACTIONBAR_SLOT_CHANGED")
local busy = false
f:SetScript("OnEvent", function(_, e)
  if e == "PLAYER_REGEN_ENABLED" and not pending then return end
  if e == "ACTIONBAR_SLOT_CHANGED" then   -- you put an item on a button: remember its kind (no refill here)
    if busy then return end
    busy = true
    if C_Timer and C_Timer.After then C_Timer.After(0.5, function() busy = false; pcall(refill) end) else busy = false end
    return
  end
  if e == "PLAYER_LOGIN" and C_Timer and C_Timer.After then C_Timer.After(5, function() pcall(refill) end) return end
  pcall(refill)
end)
