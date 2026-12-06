"""A spell in the spellbook counts as known even when the ID check says no (22 Nov: the poison cure and Feral Charge
were known but never placed). Forever names: Abolish Poison; Feral Charge is one spell for Bear and Cat (6 Dec spellbook): cat key 0, bear key 9. /dk newspells names
spellbook spells on no bar."""

from expect import check, done
from wowenv import runtime, source

L = runtime("ui")
L.execute(r"""
local b=CreateFrame
CreateFrame=function(k,n,p,t) local f=b(); f.GetFrameLevel=function() return 1 end; f.GetWidth=function() return 400 end; f.GetVerticalScroll=function() return 0 end; f.GetPoint=function() return "CENTER",nil,"CENTER",0,0 end; return f end
UISpecialFrames={}; SlashCmdList={}; DruidKitDB={barMode="heal"}
GetTime=function() return 1 end
C_Timer={After=function(d,f) f() end, NewTicker=function() end}
IDS={Rejuvenation=1,["Abolish Poison"]=5,["Feral Charge"]=9,Hurricane=11,["Faerie Fire"]=12}
NAMES={} for n,i in pairs(IDS) do NAMES[i]=n end
-- the ID check says "not known" for everything (the bug): only the spellbook knows
C_Spell={GetSpellInfo=function(n) return IDS[n] and {spellID=IDS[n]} end, PickupSpell=function(id) CUR=id end,
  GetSpellName=function(id) return NAMES[id] end}
C_SpellBook={IsSpellKnown=function() return false end}
BOOK={"Rejuvenation","Abolish Poison","Feral Charge","Faerie Fire","Hurricane","Ravage"}
-- Ravage: by name WoW gives no ID, only the spellbook can pick it up (6 Dec: it never reached the prowl bar)
function PickupSpellBookItem(i) CUR=1000+i end
function GetNumSpellTabs() return 1 end
function GetSpellTabInfo(t) return "Druid", nil, 0, #BOOK end
function GetSpellBookItemName(i) return BOOK[i] end
function IsPassiveSpell() return false end
function GetCursorInfo() return CUR end
function ClearCursor() CUR=nil end
PLACED={}
ONBAR={[3]=1}   -- Rejuvenation already on key 3
C_ActionBar={PlaceAction=function(slot) PLACED[slot]=CUR; ONBAR[slot]=CUR end,
  HasAction=function(slot) return ONBAR[slot]~=nil end,
  GetActionInfo=function(slot) if ONBAR[slot] then return "spell", ONBAR[slot] end end}
function InCombatLockdown() return false end
StaticPopupDialogs = StaticPopupDialogs or {}; StaticPopup_Show = function() end; ReloadUI = function() end
GetShapeshiftForm = function() return 0 end
function UnitIsDeadOrGhost() return false end
""")
L.execute(source("DruidKit/DruidKit_Guide.lua"))
L.execute(source("DruidKit/DruidKit.lua"))
L.execute(r"""
local ev
for _,f in ipairs(frames) do if f.on_OnEvent then ev=f break end end
ev.on_OnEvent(ev,"ADDON_LOADED","DruidKit")
SlashCmdList.DRUIDKIT("newspells")
""")
g = L.globals()
placed = dict(g.PLACED)
said = [p for p in g.printed.values()]
check(placed.get(6) == 5, "Abolish Poison (in the spellbook) goes on healing key 6", placed)
check(placed.get(82) == 9 and placed.get(105) == 9, "Feral Charge goes on cat key 0 and bear key 9", placed)
check(placed.get(87) == 1006, "Ravage (no ID by name) is picked up from the spellbook onto the prowl bar", placed)
L.execute(r"""
PLACED = {}; ONBAR[82] = nil; ONBAR[105] = nil; IDS["Feral Charge"] = 13; IDS.Cower = 14; NAMES[13] = "Feral Charge"; NAMES[14] = "Cower"
BOOK = {"Feral Charge", "Cower"}
SlashCmdList.DRUIDKIT("newspells")
""")
placed2 = dict(L.globals().PLACED)
check(placed2.get(105) == 13, "the bear Feral Charge (as the 23 Nov spellbook names it) goes on bear key 9", placed2)
check(placed2.get(83) == 14, "Cower (level 28) goes on cat key 11", placed2)
check(
    any("known but on no bar" in p and "Hurricane" in p for p in said),
    "newspells names spellbook spells on no bar",
    said,
)
check(not any("known but on no bar" in p and "Rejuvenation" in p for p in said), "not spells already on a bar", said)
done("spellbook_known_test")
