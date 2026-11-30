-- Druid Kit: bank helper. Opens beside the bank and suggests what to put in and take out.
-- It learns which herbs, vials and cloth you need when you open your Alchemy, First Aid and
-- Cooking windows (recipes that still give skill-ups: orange, yellow or green).

local GREEN, ORANGE, GREY, YELLOW = "|cff7fd35b", "|cffff7c0a", "|cff9d9d9d", "|cffffd100"
local API

-- Learn reagents from profession windows ------------------------------------------------
local USEFUL = { optimal = true, medium = true, easy = true }

local function rememberReagents()
  DruidKitDB.reagents = DruidKitDB.reagents or {}
  DruidKitDB.reagentsAll = DruidKitDB.reagentsAll or {}
  local prof, need, all, known = nil, {}, {}, {}
  if GetNumTradeSkills and GetTradeSkillInfo and GetTradeSkillLine then
    prof = GetTradeSkillLine()
    for i = 1, (GetNumTradeSkills() or 0) do
      local recipe, kind = GetTradeSkillInfo(i)
      if recipe and kind ~= "header" then
        known[recipe] = true
        for j = 1, (GetTradeSkillNumReagents(i) or 0) do
          local name = GetTradeSkillReagentInfo(i, j)
          if name then
            all[name] = recipe
            if USEFUL[kind] then need[name] = recipe end
          end
        end
      end
    end
  elseif C_TradeSkillUI and C_TradeSkillUI.GetAllRecipeIDs then
    local info = C_TradeSkillUI.GetBaseProfessionInfo and C_TradeSkillUI.GetBaseProfessionInfo()
    prof = info and info.professionName
    for _, id in ipairs(C_TradeSkillUI.GetAllRecipeIDs() or {}) do
      local r = C_TradeSkillUI.GetRecipeInfo(id)
      if r and r.learned then
        known[r.name] = true
        local sch = C_TradeSkillUI.GetRecipeSchematic(id, false)
        for _, slot in ipairs(sch and sch.reagentSlotSchematics or {}) do
          local item = slot.reagents and slot.reagents[1] and slot.reagents[1].itemID
          local name = item and API.getInfo(item)
          if name then
            all[name] = r.name
            if r.relativeDifficulty and r.relativeDifficulty <= 2 then need[name] = r.name end
          end
        end
      end
    end
  end
  return prof, need, all, known
end
local GATHER = { Herbalism = true, Fishing = true, Mining = true, Skinning = true }
local function learnReagents()
  -- Read twice: just after switching windows the recipe list can still be the last profession's.
  local p1 = rememberReagents()
  if not p1 or p1 == "UNKNOWN" or GATHER[p1] then return end
  C_Timer.After(0.6, function()
    local ok, prof, need, all, known = pcall(rememberReagents)
    if ok and prof == p1 and next(all) then DruidKitDB.reagents[prof] = need; DruidKitDB.reagentsAll[prof] = all end
    if ok and prof == p1 then
      -- recipes are never unlearned: add to the list, never replace it
      DruidKitDB.recipesKnown = DruidKitDB.recipesKnown or {}
      DruidKitDB.recipesKnown[prof] = DruidKitDB.recipesKnown[prof] or {}
      for r in pairs(known) do DruidKitDB.recipesKnown[prof][r] = true end
    end
  end)
end

local function neededFor(name)
  for _, list in pairs(DruidKitDB.reagents or {}) do
    if list[name] then return list[name] end
  end
end
local function usedFor(name)
  for _, list in pairs(DruidKitDB.reagentsAll or {}) do
    if list[name] then return list[name] end
  end
end
local function haveReagentData() return next(DruidKitDB.reagentsAll or {}) ~= nil end
local function haveAlchemy() return (DruidKitDB.reagentsAll or {})["Alchemy"] ~= nil end
-- need = gives skill-ups now; used = any recipe you know uses it.
DruidKit_NeededFor = function(name) return neededFor(name), haveReagentData(), usedFor(name) end

-- Bank bag IDs -----------------------------------------------------------------------------
local function bankBags()
  local list = { (Enum and Enum.BagIndex and Enum.BagIndex.Bank) or BANK_CONTAINER or -1 }
  if Enum and Enum.BagIndex and Enum.BagIndex.CharacterBankTab_1 then
    -- Newer bank (tabs): add every tab, then the old bank bags too if they exist.
    for i = 0, 5 do local id = Enum.BagIndex.CharacterBankTab_1 + i; if id then table.insert(list, id) end end
  end
  if Enum and Enum.BagIndex and Enum.BagIndex.BankBag_1 then
    for i = 0, 6 do table.insert(list, Enum.BagIndex.BankBag_1 + i) end
  else
    local first = (NUM_BAG_SLOTS or 4) + 1
    for i = 0, (NUM_BANKBAGSLOTS or 7) - 1 do table.insert(list, first + i) end
  end
  local seen, out = {}, {}
  for _, b in ipairs(list) do if not seen[b] then seen[b] = true; table.insert(out, b) end end
  return out
end
local PLAYER_BAGS = { 0, 1, 2, 3, 4 }

-- Dungeon packing (player, 20 Nov: "only keep what's essential for the dungeon"). On while the route's current step
-- says pack, or after /dk pack. Kept in the bags: hearthstone, quest items, food, drink, potions, elixirs, flasks,
-- scrolls, bandages, and wearable gear (you may swap roles inside). Everything else is offered to the bank.
local ESSENTIAL_CONSUMABLE = { [1] = true, [2] = true, [3] = true, [4] = true, [5] = true, [7] = true }
local function packing() return DruidKitDB and (DruidKitDB.packDungeon or (DruidKit_StepWants and DruidKit_StepWants("pack"))) end
local function essential(link, bag, slot)
  local name, _, _, _, _, _, _, _, equipLoc, _, _, classID, subID = API.getInfo(link)
  if name and name:find("Hearthstone") then return true end
  if name and name:find("Waylaid") then return false end   -- crates are no use in a dungeon: bank them
  if API.questInfo(bag, slot) then return true end
  if DruidKit_Protected and DruidKit_Protected(link, bag, slot) then return true end
  if classID == 0 then return true end   -- every consumable (Classic data files many under subclass 0)
  if equipLoc and equipLoc ~= "" then return not (classID == 2 and subID == 20) end   -- gear, but not fishing poles
  return false
end
DruidKit_PackEssential = function(link, bag, slot) local ok, r = pcall(essential, link, bag, slot); return ok and r end

-- Decide ---------------------------------------------------------------------------------------
-- "needs First Aid 50 (you're 40)": Bag check banks it till you reach the rank.
local function rankLocked(link)
  local why = DruidKit_ItemRestriction and DruidKit_ItemRestriction(link)
  return why and why:find("(you're", 1, true) and why
end

local function classify()
  local deposit, take = {}, {}
  local freeBags = 0
  for _, bag in ipairs(PLAYER_BAGS) do
    for slot = 1, (API.numSlots(bag) or 0) do
      local link, count = API.slotInfo(bag, slot)
      if not link then
        freeBags = freeBags + 1
      else
        local name, _, q, _, _, _, _, _, _, icon, _, classID = API.getInfo(link)
        local isQuest = API.questInfo(bag, slot)
        if name and DruidKit_IsLibraryBook and DruidKit_IsLibraryBook(name) then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
            why = "library book: safe here until you visit the Stormwind library" })
          name = nil
        end
        local later = name and DruidKit_BankLater and DruidKit_BankLater(name)
        if later then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1, why = later })
          name = nil
        end
        if name and DruidKit_Protected and DruidKit_Protected(link, bag, slot) then name = nil end  -- quest needs it: keep in bags
        if name and classID == 9 and DruidKit_RecipeCheck then
          local verdict, skill, need, have = DruidKit_RecipeCheck(link)
          if verdict == "later" then
            table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
              why = ("recipe for %s %d (you're %d)"):format(skill, need, have) })
            name = nil
          end
        end
        local why = name and rankLocked(link)
        if why then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1, why = why })
          name = nil
        end
        local minLevel = select(5, API.getInfo(link)) or 0
        if name and minLevel > (UnitLevel("player") or 0) and API.upgradeFor then
          local later, laterSlot = API.upgradeFor(link, nil, true)
          if later then
            table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
              why = ("for your %s at level %d"):format(laterSlot:lower(), minLevel) })
            name = nil
          end
        end
        -- Gear for your other role: store it while you're not using it.
        local keepWhy, role = DruidKit_GearKeep and DruidKit_GearKeep(link)
        local mode = DruidKitDB.barMode == "heal" and "heal" or "quest"
        if name and keepWhy and role ~= mode and not packing() then   -- in a dungeon you may switch roles: keep both sets
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
            why = (role == "heal" and "healing gear: store while you quest" or "bear gear: store while you heal") })
          name = nil
        end
        if name and packing() and not essential(link, bag, slot) then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
            why = "not needed in the dungeon: store it, take it back after" })
          name = nil
        end
        local subID = select(13, API.getInfo(link))
        local isHerb = classID == 7 and subID == 9
        -- Player, 30 Nov: "loads of herbs but no recipes that help me level, same with cooking": trade goods
        -- (herbs, meat, ore...) go to the bank even if a recipe of yours uses them. Cloth stays (bandages).
        -- On with /dk bank mats on (off goes back to keeping what your recipes use).
        if name and not isQuest and classID == 7 and subID ~= 5 and q ~= 0 and DruidKitDB.bankMats == true then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
            why = isHerb and "herb: banked while you level (/dk bank mats off keeps them)"
              or "trade goods: banked while you level (/dk bank mats off keeps them)" })
          name = nil
        end
        if name and not isQuest and (classID == 7 or classID == 5) and q ~= 0 and haveReagentData()
           and not usedFor(name) and (not isHerb or haveAlchemy()) and not (DruidKit_CookKeep and DruidKit_CookKeep(name)) then
          table.insert(deposit, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1,
            why = isHerb and "for recipes you haven't learned yet" or "none of your recipes use this" })
        end
      end
    end
  end
  for _, bag in ipairs(bankBags()) do
    for slot = 1, (API.numSlots(bag) or 0) do
      local link, count = API.slotInfo(bag, slot)
      local name = link and API.getInfo(link)
      local stored = name and ((DruidKit_IsLibraryBook and DruidKit_IsLibraryBook(name))
        or (DruidKit_BankLater and DruidKit_BankLater(name)) or rankLocked(link))
      if link and not stored then
        local _, _, q, _, _, _, _, _, _, icon, _, classID = API.getInfo(link)
        local isQuest, questID, active = API.questInfo(bag, slot)
        local why
        local recipe = name and neededFor(name)
        local keepWhy, role = DruidKit_GearKeep and DruidKit_GearKeep(link)
        local mode = DruidKitDB.barMode == "heal" and "heal" or "quest"
        if name and DruidKit_QuestItems and DruidKit_QuestItems()[name] then why = "your quest needs this"
        elseif keepWhy and role == mode then why = (mode == "heal" and "healing set: you're in healing mode" or "questing set: you're questing")
        elseif recipe then why = "for " .. recipe
        elseif isQuest and (active or not questID) then why = "quest item"
        elseif classID == 0 then why = "potion, food or bandage: handy while questing"
        else
          local gain, slotName = API.upgradeFor(link)
          if gain then why = ("upgrade for your %s"):format(slotName:lower()) end
        end
        if why and packing() and not essential(link, bag, slot) then why = nil end   -- packing: leave it in the bank
        if why then
          table.insert(take, { bag = bag, slot = slot, link = link, icon = icon, count = count or 1, why = why })
        end
      end
    end
  end
  return deposit, take, freeBags
end
-- What the bank check would store, for the bag check to show anywhere (not only at a banker).
DruidKit_BankPlan = function()
  if not API then return {} end
  local ok, deposit = pcall(classify)
  return ok and deposit or {}
end

-- Panel --------------------------------------------------------------------------------------
local panel
local refresh
local S

local function move(e)
  if API.slotInfo(e.bag, e.slot) ~= e.link then return false end
  API.useSlot(e.bag, e.slot)
  return true
end
local function moveOne(e)
  if not move(e) then print("|cff7fd35bDruid Kit:|r not moved: that bag slot has changed. Bank check has the new list.") end
  C_Timer.After(0.4, refresh)
end

local function build()
  S = DruidKitStyle
  panel = S.window("DruidKitBankCheck", "Bank check", "Interface\\Icons\\INV_Misc_Bag_10_Green", 400, 470)
end

local function title(e)
  local name, _, q = API.getInfo(e.link)
  return (name or "?") .. (e.count > 1 and ("  |cffffffffx" .. e.count .. "|r") or ""), q or 1
end

refresh = function()
  if not panel or not panel:IsShown() then return end
  local deposit, take, free = classify()
  panel.sub:SetText(("%d bag slot%s free"):format(free, free == 1 and "" or "s"))
  local function doAll(list) return function()
    for _, e in ipairs(list) do move(e) end
    C_Timer.After(0.6, refresh)
  end end
  S.begin(panel)

  S.header(panel, "Take out", "Interface\\Icons\\INV_Misc_Herb_10", #take, #take > 0 and "Take all" or nil, doAll(take))
  if #take == 0 then S.note(panel, "Nothing in the bank you need right now.") end
  for _, e in ipairs(take) do
    local t, q = title(e)
    S.item(panel, e.link, e.icon, q, t, (e.why:gsub("^%l", string.upper)), "Take", function() moveOne(e) end)
  end

  S.header(panel, packing() and "Put in the bank (packing for the dungeon)" or "Put in the bank", "Interface\\Icons\\INV_Box_02",
    #deposit, #deposit > 0 and "Store all" or nil, doAll(deposit))
  if not haveReagentData() then
    S.note(panel, "Open your Alchemy, First Aid and Cooking windows once so I know which herbs and cloth you use.")
  elseif #deposit == 0 then
    S.note(panel, "Your bags only hold what you're using.")
  end
  for _, e in ipairs(deposit) do
    local t, q = title(e)
    S.item(panel, e.link, e.icon, q, t, (e.why:gsub("^%l", string.upper)), "Store", function() moveOne(e) end)
  end

  S.finish(panel)
  panel.footer:SetText("Gear to sell or equip: /dk bags")
end

-- Events -------------------------------------------------------------------------------------
local ev = CreateFrame("Frame")
for _, e in ipairs({ "PLAYER_LOGIN", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", "PLAYER_INTERACTION_MANAGER_FRAME_HIDE", "BANKFRAME_OPENED", "BANKFRAME_CLOSED", "PLAYERBANKSLOTS_CHANGED", "BAG_UPDATE_DELAYED", "TRADE_SKILL_SHOW", "TRADE_SKILL_UPDATE" }) do
  pcall(ev.RegisterEvent, ev, e)
end
local pending
ev:SetScript("OnEvent", function(_, e, a1)
  if e == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" or e == "PLAYER_INTERACTION_MANAGER_FRAME_HIDE" then
    local BANKER = Enum and Enum.PlayerInteractionType and Enum.PlayerInteractionType.Banker or 8
    if a1 ~= BANKER then return end
    e = (e == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW") and "BANKFRAME_OPENED" or "BANKFRAME_CLOSED"
  end
  if e == "PLAYER_LOGIN" then
    API = DruidKitBagsAPI
    DruidKitDB = DruidKitDB or {}
    -- Drop the mixed-up lists saved before v-prof fix (Herbalism/Fishing have no recipes; First Aid had Alchemy's).
    if not DruidKitDB.reagentsFixed then
      DruidKitDB.reagents, DruidKitDB.reagentsAll, DruidKitDB.reagentsFixed = {}, {}, true
    end
    return
  end
  if not API then return end
  if e == "TRADE_SKILL_SHOW" or e == "TRADE_SKILL_UPDATE" then
    pcall(learnReagents)
  elseif e == "BANKFRAME_OPENED" then
    if not panel then build() end
    panel:Show()
    pcall(refresh)
  elseif e == "BANKFRAME_CLOSED" then
    if panel then panel:Hide() end
  elseif panel and panel:IsShown() and not pending then
    pending = true
    C_Timer.After(0.5, function() pending = false; pcall(refresh) end)
  end
end)

-- /dk pack [on|off]: keep only what the dungeon needs (the route's packing step turns it on by itself).
do
  local prev = DruidKit_HelperCommand
  DruidKit_HelperCommand = function(cmd, rest)
    if cmd == "bank" and (rest or ""):lower():match("^mats") then
      local off = (rest or ""):lower():find("off")
      DruidKitDB.bankMats = not off
      print("|cff7fd35bDruid Kit:|r trade goods (herbs, meat, ore) " .. (off
        and "stay in your bags when a recipe of yours uses them." or "go to the bank while you level. /dk bank mats off to keep them."))
      if refresh then pcall(refresh) end
      return true
    end
    if cmd == "pack" then
      rest = (rest or ""):lower()
      DruidKitDB.packDungeon = not (rest == "off")
      print("|cff7fd35bDruid Kit:|r dungeon packing " .. (DruidKitDB.packDungeon and "ON: the bank check stores everything a dungeon doesn't need. /dk pack off after the run." or "OFF."))
      if refresh then pcall(refresh) end
      return true
    end
    return prev and prev(cmd, rest)
  end
end
