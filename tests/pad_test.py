"""DruidPad bridge: party pad keys (free keys only, out of combat), proxies copy the cards, screen map export."""

from lupa.lua51 import LuaRuntime

from expect import check, done
from wowenv import mock, source

L = LuaRuntime(unpack_returned_tuples=True)
base = mock("ui").replace('if k=="GetStringHeight" then return function() return 10 end end\n      ', "")
base = base.replace('if k=="GetFrameLevel"', "x")
base = base.replace(
    'if k=="CreateTexture" or k=="CreateFontString"',
    'if k=="CreateAnimationGroup" or k=="CreateAnimation" or k=="CreateMaskTexture" then return function() return mkobj() end end\n      if k=="GetFrameLevel" then return function() return 1 end end\n      if k=="CreateTexture" or k=="CreateFontString"',
)
base = base.replace(
    "function CreateFrame() local f=mkobj(); frames[#frames+1]=f; return f end",
    "function CreateFrame(k,n) local f=mkobj(); frames[#frames+1]=f; if n then _G[n]=f end; return f end",
)
L.execute(base)
L.execute(
    "local cf=CreateFrame; CreateFrame=function(...) local f=cf(...); f.SetAttribute=function(s,k,v) s.attrs=s.attrs or {}; s.attrs[k]=v end; f.GetAttribute=function(s,k) return s.attrs and s.attrs[k] end; f.EnableMouse=function(s,on) s.mouse=on and true or false end; f.IsMouseEnabled=function(s) return s.mouse ~= false end; return f end"
)
L.execute(
    "function hooksecurefunc(t,name,fn) local orig=t[name]; t[name]=function(...) local a,b,c=orig(...); fn(...); return a,b,c end end"
)
L.execute(r"""
DruidKitDB={}
function GetTime() return 100 end function RegisterUnitWatch() end function UnregisterUnitWatch() end
function RegisterStateDriver() end function UnregisterStateDriver() end
function issecretvalue() return false end
function UnitExists(u) return u=="player" or u=="party1" end
function UnitName(u) return u=="player" and "Me" or "Tank" end
function UnitClass() return "Druid","DRUID" end
function UnitIsVisible() return true end
function SetPortraitTexture() end
RAID_CLASS_COLORS={DRUID={r=1,g=0.49,b=0.04}}
function UnitHealth() return 50 end function UnitHealthMax() return 100 end
function UnitPower() return 50 end function UnitPowerMax() return 100 end function UnitLevel() return 16 end function UnitPowerType() return 0 end
function UnitIsDeadOrGhost() return false end function UnitInRange() return true end
function UnitThreatSituation() return 0 end function UnitGroupRolesAssigned() return "NONE" end function UnitIsUnit() return false end
SLOTS={[3]=8921,[4]=774,[5]=8936,[99]=6807,[75]=1822}
NAMES={[774]="Rejuvenation",[8936]="Regrowth",[8921]="Moonfire",[6807]="Maul",[1822]="Rake"}
C_ActionBar={GetActionInfo=function(s) if SLOTS[s] then return "spell",SLOTS[s] end end,
  GetActionTexture=function(s) return "tex"..s end,
  GetActionCooldown=function() return {startTime=0,duration=0} end}
function IsUsableAction() return true, false end
C_UnitAuras={GetAuraDataBySpellName=function() end, GetAuraDataByIndex=function() end}
C_Spell={GetSpellInfo=function(n) return {spellID=1} end, GetSpellName=function(id) return NAMES[id] end}
LASTDK=nil
SlashCmdList={DRUIDKIT=function(msg) LASTDK=msg end}
COMBAT=false
function InCombatLockdown() return COMBAT end
BIND={ ACTIONBUTTON3="3", MULTIACTIONBAR1BUTTON1="R", DRUIDKIT_STEPS="ALT-N", ["SPELL Cat Form"]="G" }
ACTION={ NUMPAD1="CAMERAZOOMIN" }
SETS={}
function GetBindingKey(b) return BIND[b] end
function GetBindingAction(k) return ACTION[k] or "" end
function SetBindingClick(k, name, btn) SETS[#SETS+1]=k.."="..name..":"..btn; BIND["CLICK "..name..":"..btn]=k; ACTION[k]="CLICK "..name..":"..btn; return true end
SAVED=0 function SaveBindings() SAVED=SAVED+1 end function GetCurrentBindingSet() return 2 end
RELOADS=0 function DruidKit_AskReload() RELOADS=RELOADS+1 end
function GetShapeshiftFormInfo(i) if i==2 then return "icon", false, true, 768 end end
NAMES[768]="Cat Form"
function time() return 1234 end
UIParent.GetWidth=function() return 1000 end
UIParent.GetHeight=function() return 500 end
UIParent.GetEffectiveScale=function() return 2 end
""")
L.execute(source("DruidKit/DruidKit_Party.lua"))
L.execute(source("DruidKit/DruidKit_Pad.lua"))
L.execute(r"""
for _,f in ipairs(frames) do if f.on_OnEvent then f.on_OnEvent(f,"PLAYER_LOGIN") end end
DruidKit_PartyCommand("test")
c2=_G.DruidKitPartyCard2
c2.unit="party1"; c2:SetAttribute("unit","party1")
c2.btns[1]:SetAttribute("type","action"); c2.btns[1]:SetAttribute("action",4); c2.btns[1]:SetAttribute("unit","party1"); c2.btns[1].spell="Rejuvenation"
c2.btns[1]:EnableMouse(true)
c2.cureP:SetAttribute("unit","party1"); c2.cureP:EnableMouse(true)   -- P shown: they're poisoned
DruidKit_PadSync()
p=_G.DruidKitPad2_1
t=_G.DruidKitPad2_13
fix=_G.DruidKitPad2_8
sync={p.attrs.type, tostring(p.attrs.action), p.attrs.unit, t.attrs.type, t.attrs.unit, tostring(fix.attrs.spell), tostring(fix.attrs.unit)}
""")
s = list(L.globals().sync.values())
print("sync", s)
check(s[:3] == ["action", "4", "party1"], "proxy copies the card button (spell slot and person)", s)
check(s[3:5] == ["target", "party1"], "last proxy targets that person", s)
check(
    s[5:] == ["Abolish Poison", "party1"],
    "fix proxy copies the poison cure (Forever: Abolish Poison) on that person",
    s,
)
L.execute(r"""
c2.cureP:EnableMouse(false)   -- the party view hides P (poison gone): a click there targets the person
hid={fix.attrs.type, tostring(fix.attrs.unit), tostring(fix.attrs.spell)}
c2.cureP:EnableMouse(true)
back={fix.attrs.type, tostring(fix.attrs.spell)}
c2.btns[3]:EnableMouse(false)
empty={_G.DruidKitPad2_3.attrs.type, tostring(_G.DruidKitPad2_3.attrs.unit)}
c2.btns[1]:SetAttribute("action", 5)
moved=tostring(p.attrs.action)
""")
check(list(L.globals().hid.values()) == ["target", "party1", "nil"], "hidden fix: a tap there targets, as in game")
check(list(L.globals().back.values()) == ["spell", "Abolish Poison"], "shown again: the proxy casts it again")
check(list(L.globals().empty.values()) == ["target", "party1"], "empty spell button: a tap there targets")
check(L.eval("moved") == "5", "a card button's new spell reaches the proxy at once (no /reload, no wait)")
L.execute("COMBAT=true; ok=pcall(function() c2.cureP:EnableMouse(false) end); COMBAT=false")
check(L.eval("ok") and L.eval("fix.attrs.type") == "spell", "in combat the proxy keeps its copy (no SetAttribute)")
check(
    L.eval("DruidKit_PadKey(2,1)") == "SHIFT-NUMPAD1" and L.eval("DruidKit_PadKey(5,13)") == "CTRL-SHIFT-NUMPADMINUS",
    "keys: person by modifier, button by numpad key",
)

# keys: refused in combat
L.execute('COMBAT=true; printed={}; SlashCmdList.DRUIDKIT("pad keys"); COMBAT=false')
check(L.eval("#SETS") == 0 and "combat" in " ".join(L.globals().printed.values()), "no key changes in combat")
L.execute("printed={}; SlashCmdList.DRUIDKIT('pad keys')")
out = " ".join(L.globals().printed.values())
print(out)
check(
    L.eval("#SETS") == 114,
    "65 party keys (a spare for the taken one) + 20 pet + 10 option + 7 step + 12 main bar (no chat keys: chat uses Enter)",
    L.eval("#SETS"),
)
check(L.eval("BIND['CLICK DruidKitPadStep_done:LeftButton']") == "ALT-CTRL-SHIFT-NUMPAD9", "Steps: Done key")
check(L.eval("BIND['CLICK DruidKitPadPet2_4:LeftButton']") == "ALT-SHIFT-NUMPAD8", "pet 2's Rejuvenation key")
check(L.eval("DruidKitPadPet2_4.attrs.spell") == "Rejuvenation", "pet proxy copies the pet's Rejuvenation button")
check(L.eval("DruidKitPadPet2_1.attrs.type") == "target", "pet proxy 1 targets the pet")
check(L.eval("BIND['CLICK DruidKitPadOpt_reload:LeftButton']") == "ALT-CTRL-NUMPAD0", "Reload on Ctrl+Opt+Numpad 0")
check(L.eval("DruidKitPadOpt_heal.attrs.macrotext") == "/dk heal", "Options: Healer mode runs /dk heal")
check(L.eval("DruidKitPadOpt_reload.attrs.type") == "macro", "Options are macro buttons (they work in combat)")
check(
    "NUMPAD1 (CAMERAZOOMIN, used ALT-CTRL-F8)" in out,
    "a key used by something else is left alone, named, and a spare takes over",
    out,
)
check(L.eval("BIND['CLICK DruidKitPad3_2:LeftButton']") == "CTRL-NUMPAD2", "person 3, button 2 = Ctrl+Numpad 2")
check(L.eval("SAVED") == 1 and L.eval("RELOADS") == 1, "keys saved once, then the reload popup")
L.execute("SETS={}; SlashCmdList.DRUIDKIT('pad keys')")
check(L.eval("#SETS") == 0 and L.eval("RELOADS") == 1, "running it again changes nothing")
L.execute("SlashCmdList.DRUIDKIT('bars')")
check(L.eval("LASTDK") == "bars", "other /dk commands still reach Druid Kit")

# screen map
L.execute(r"""
local function place(f, l, b, w, h, sc) f.GetRect=function() return l,b,w,h end; f.GetEffectiveScale=function() return sc or 2 end; f.IsVisible=function() return true end end
ActionButton3=CreateFrame("Button"); ActionButton3.action=3; place(ActionButton3, 100, 0, 20, 20)
StanceButton2=CreateFrame("Button"); place(StanceButton2, 0, 450, 25, 25)
place(c2, 10, 200, 200, 60)
place(c2.btns[1], 60, 205, 17, 17)
n=DruidKit_PadExport()
pad=DruidKitDB.pad
byid={} for _,t in ipairs(pad.items) do byid[t.id]=t end
ab=byid["bar:ACTIONBUTTON3"]; st=byid["bar:SHAPESHIFTBUTTON2"]; cb=byid["card:2:1"]; kit=byid["kit:DRUIDKIT_STEPS"]
opt={byid["opt:reload"].key, byid["opt:reload"].label, tostring(byid["opt:reload"].confirm), tostring(byid["opt:heal"].confirm)}
res={ab.key, ab.label, ab.r[1], ab.r[2], ab.r[3], ab.r[4], st.key, st.label, byid["card:2"].unit, cb.key, cb.label, kit.key, pad.aspect, pad.labels[4], pad.labels[99], pad.labels[75]}
""")
r = list(L.globals().res.values())
print("map", r)
check(r[0:2] == ["CTRL-NUMPADMULTIPLY", "Moonfire"], "bar button: its proxy key (main bar slot 3) and spell", r)
check(r[2:6] == [0.1, 0.96, 0.02, 0.04], "rect as screen fractions from the top-left", r[2:6])
check(r[6:8] == ["G", "Cat Form"], "form without a bar key uses its spell key", r[6:8])
check(r[8] == "party1" and r[9] == "SHIFT-NUMPAD1" and r[10] == "Rejuvenation", "card button: person, key, spell", r)
check(r[11] == "ALT-N" and r[12] == 2 and r[13] == "Rejuvenation", "kit keys, screen shape, every form's bar names", r)
o = list(L.globals().opt.values())
check(o == ["ALT-CTRL-NUMPAD0", "Reload the UI", "true", "nil"], "Options saved with key, words, confirm", o)
check(r[14:16] == ["Maul", "Rake"], "Bear (97-108) and Cat (73-84) bars saved too, so the phone follows forms", r)

L.execute(r"""
local function link(id) return "|cffffffff|Hitem:" .. id .. "::::|h[x]|h|r" end
DruidKitDB.barMode="heal"; DruidKitDB.gearSets={ heal={ [1]=link(1), [5]=link(5) }, quest={ [1]=link(101), [5]=link(105) } }
WORN={ [1]=link(101), [5]=link(105) }
GetInventoryItemLink=function(_, slot) return WORN[slot] end
local a,b,c,ok=DruidKit_PadStatusLines(); st1={a,b,tostring(ok)}
WORN={ [1]=link(1), [5]=link(5) }
a,b,c,ok=DruidKit_PadStatusLines(); st2={b,tostring(ok),c}
""")
s1 = list(L.globals().st1.values())
check(s1 == ["Mode: HEALING", "! Gear: only 0 of 2 healing pieces on (you wear the Cat set)", "false"], "status", s1)
s2 = list(L.globals().st2.values())
check(s2[0] == "Gear: healing set on (all 2 pieces)" and s2[1] == "true", "status: the mode's whole set is on", s2)
check("Party view: on" in s2[2] and "Auto-Greed: off" in s2[2], "status: party view and auto-Greed in words", s2)

L.execute(r"""
c2.IsVisible=function() return false end
DruidKit_PadExport()
local k=0 for _,t in ipairs(DruidKitDB.pad.items) do if t.kind=="card" or t.kind=="cardbtn" then k=k+1 end end
kept=k
""")
check(L.eval("kept") >= 2, "solo save keeps the card places from the last party save", L.eval("kept"))
# controller: Forever's own Gamepad UI; /dk pad gamepad off removes only DruidPad's old pad bindings
L.execute(r"""
CV={ GamePadEmulateShift="NONE", GamePadEmulateCtrl="NONE" }
GetCVar=function(k) return CV[k] end; SetCVar=function(k,v) CV[k]=v end
ACTION.PAD2="ACTIONBUTTON3"; ACTION.PADLTRIGGER="JUMP"; ACTION.PAD3="MYOWNTHING"
SetBinding=function(k,a) ACTION[k]=a; return true end
printed={}; SlashCmdList.DRUIDKIT("pad gamepad"); help=table.concat(printed, " ")
printed={}; SlashCmdList.DRUIDKIT("pad gamepad off")
gp={tostring(ACTION.PAD2), tostring(ACTION.PADLTRIGGER), ACTION.PAD3, CV.GamePadEmulateShift, CV.GamePadEmulateCtrl}
""")
check("Enable Gamepad UI" in L.globals().help, "controller: points to Forever's own Gamepad UI")
gp = list(L.globals().gp.values())
check(gp == ["nil", "nil", "MYOWNTHING", "PADLTRIGGER", "PADLSHOULDER"], "gamepad off: ours removed, yours kept", gp)
# phone bar (Gamepad UI hides Blizzard's bars): which action slot a main bar key shows in each form
L.execute("GetActionBarPage=function() return 1 end; BONUS=0; GetBonusBarOffset=function() return BONUS end")
slots = [L.execute(f"BONUS={b}; return DruidKit_PadMainSlot(3)") for b in (0, 1, 2, 3)]
check(slots == [3, 75, 87, 99], "main bar key 3: caster 3, Cat 75, Prowl 87, Bear 99", slots)
check(L.eval("DruidKitPhoneBar ~= nil"), "the phone bar exists (it shows only while Blizzard's bars are hidden)")
# phone corner: status line (and steps window) stacked and shrunk in one block; off gives them back
L.execute("DruidKit_PadCornerLayout()")
check(L.eval("DruidKitPhoneCorner ~= nil"), "the phone corner exists")
done("pad_test")
