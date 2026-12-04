"""Party view auras (22 Nov): HoT icons keep a countdown and don't flicker through short read gaps; the ! (Mark of
the Wild) and T (Thorns) fix buttons only show when the buff is really missing, never when it can't be read."""

from lupa.lua51 import LuaRuntime

from expect import check, done
from wowenv import mock, source

L = LuaRuntime(unpack_returned_tuples=True)
L.execute(
    mock("ui").replace(
        'if k=="CreateTexture" or k=="CreateFontString"',
        'if k=="CreateAnimationGroup" or k=="CreateAnimation" or k=="CreateMaskTexture" then return function() return mkobj() end end\n'
        '      if k=="CreateTexture" or k=="CreateFontString"',
    )
)
L.execute(r"""
DruidKitDB={}
NOW=100; function GetTime() return NOW end
function InCombatLockdown() return false end
function RegisterUnitWatch() end function UnregisterUnitWatch() end
function RegisterStateDriver() end function UnregisterStateDriver() end
function UnitExists(u) return u=="player" end
C_ActionBar={GetActionInfo=function() end}
C_Spell={GetSpellInfo=function() end}
SECRET={}
function issecretvalue(v) return v==SECRET end
VISIBLE=true; function UnitIsVisible() return VISIBLE end
BUFFS={}        -- index list of {name=...}
BYNAME={}       -- name -> aura table (what GetAuraDataBySpellName returns)
C_UnitAuras={
  GetAuraDataByIndex=function(u,i,f) return BUFFS[i] end,
  GetAuraDataBySpellName=function(u,n,f) return BYNAME[n] end,
}
""")
L.execute(source("DruidKit/DruidKit_Party.lua"))
L.execute(r"""
API=DruidKitPartyAPI
function hotIcon()
  local f={shown=false}
  function f:Show() self.shown=true end function f:Hide() self.shown=false end
  f.tex={SetTexture=function() end}
  f.txt={t="", SetText=function(self,v) self.t=tostring(v) end}
  f.cd={set=nil, SetCooldown=function(self,s,d) self.set={s,d} end}
  return f
end
function missing(state, key, list)
  local names, readable = API.buffNames("party1")
  return API.buffMissing(state, key, "party1", list, names, readable)
end
""")
g = L.globals()

# --- HoT icon -----------------------------------------------------------------------------
L.execute(r"""
ic=hotIcon()
BYNAME.Rejuvenation={name="Rejuvenation", icon=1, expirationTime=112, duration=12}
API.updateHot(ic,"party1","Rejuvenation"); t1=ic.txt.t; s1=ic.shown; cd1=ic.cd.set and ic.cd.set[2]
BYNAME.Rejuvenation=nil; NOW=101; API.updateHot(ic,"party1","Rejuvenation"); gap=ic.shown
NOW=113; API.updateHot(ic,"party1","Rejuvenation"); ended=ic.shown
""")
check(g.s1 and g.t1 == "12", "a HoT shows its seconds left", g.t1)
check(g.cd1 == 12, "and a cooldown swipe for its duration", g.cd1)
check(g.gap, "a missed read while it still runs doesn't hide it (no flicker)", g.gap)
check(not g.ended, "it goes when it has run out", g.ended)

L.execute(r"""
ic=hotIcon(); NOW=200
BYNAME.Rejuvenation={name="Rejuvenation", icon=1, expirationTime=SECRET, duration=SECRET, auraInstanceID=7}
C_UnitAuras.GetAuraDuration=function(u,id) return id==7 and {obj=true} end
ic.cd.SetCooldownFromDurationObject=function(self,d) self.obj=d end
API.updateHot(ic,"party1","Rejuvenation"); secretShown=ic.shown; usedObj=ic.cd.obj~=nil
""")
check(
    g.secretShown and g.usedObj,
    "in combat (hidden numbers) the countdown comes from the aura's duration object",
    g.usedObj,
)

L.execute(r"""
ic=hotIcon(); NOW=250
ic.cd.SetCooldownFromDurationObject=function(self,d) self.obj=d end
function ic.txt:SetFormattedText(fmt, v) self.t = string.format(fmt, v) end
BYNAME.Rejuvenation={name="Rejuvenation", icon=1, expirationTime=262, duration=12, auraInstanceID=7}
function GetCVarBool(k) return false end
API.updateHot(ic,"party1","Rejuvenation"); offText=ic.txt.t
BYNAME.Rejuvenation={name="Rejuvenation", icon=1, expirationTime=SECRET, duration=SECRET, auraInstanceID=7}
C_UnitAuras.GetAuraDuration=function(u,id) return {GetRemainingDuration=function() return 7.2 end} end
API.updateHot(ic,"party1","Rejuvenation"); secretText=ic.txt.t
function GetCVarBool(k) return true end
API.updateHot(ic,"party1","Rejuvenation"); onText=ic.txt.t
""")
check(g.offText == "12", "cooldown numbers off in the options: the icon still shows the seconds (23 Nov)", g.offText)
check(g.secretText == "7", "hidden numbers: the seconds come from the duration object", g.secretText)
check(g.onText == "", "cooldown numbers on: the game draws them, no second number", g.onText)

# --- who is tanking (T) ----------------------------------------------------------------------
L.execute(r"""
NOW=500
THREAT={}; function UnitThreatSituation(u) return THREAT[u] end
function UnitGroupRolesAssigned() return "NONE" end
A={}; B={}
THREAT.party1=3; t1=API.isTank(A,"party1")
NOW=502.5; t2=API.isTank(A,"party1")
THREAT.party1=0; NOW=503; t3=API.isTank(A,"party1")
""")
check(not g.t1, "a moment of threat doesn't make someone the tank", g.t1)
check(g.t2, "being hit for 2 s does", g.t2)
check(g.t3, "and it sticks when threat drops for a moment (T doesn't blink)", g.t3)

# --- ! and T ------------------------------------------------------------------------------
L.execute(r"""
st={}; NOW=300
BUFFS={{name="Mark of the Wild"}}; BYNAME={}
m1=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
BUFFS={{name=SECRET}}; NOW=310
m2=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
BUFFS={}; VISIBLE=false; NOW=320
m3=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
VISIBLE=true; NOW=330
m4=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
NOW=332
m5=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
BYNAME["Gift of the Wild"]={name="Gift of the Wild"}; NOW=334
m6=missing(st,"motw",{"Mark of the Wild","Gift of the Wild"})
""")
check(not g.m1, "buffed: no !", g.m1)
check(not g.m2, "hidden (secret) buff names in combat: no !", g.m2)
check(not g.m3, "out of sight: no !", g.m3)
check(not g.m4, "really missing: not at once (one read can be wrong)", g.m4)
check(g.m5, "missing for 1.5 s or more: ! shows", g.m5)
check(not g.m6, "Gift of the Wild counts as buffed", g.m6)
# --- known spells come from the spellbook by name ---------------------------------------------
L.execute(r"""
C_Spell = {GetSpellInfo=function(n) return {spellID=1126} end}
C_SpellBook = {IsSpellKnown=function() return false end}     -- the ID check says no (the 22 Nov bug)
DruidKit_SpellbookNames = function() return {["Mark of the Wild"]=true} end
k1 = API.knownSpell("Mark of the Wild"); k2 = API.knownSpell("Thorns")
""")
check(g.k1, "Mark of the Wild in the spellbook counts as known, so ! can show", g.k1)
check(not g.k2, "a spell not in the spellbook is not known", g.k2)
done("party_auras_test")
