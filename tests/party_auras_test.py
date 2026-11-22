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
done("party_auras_test")
