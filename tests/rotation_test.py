"""Rotations for DruidPad's Rotation page and /dk rotation: steps follow your spells, talents and bars."""

from wowenv import runtime, source

L = runtime("ui")
L.execute(r"""
BOOK={}
function DruidKit_SpellbookNames() return BOOK, {} end
SLOTS={}   -- slot -> spell name on that button
IDS={} NAMES={} local n=0
local function id(name) if not IDS[name] then n=n+1; IDS[name]=n; NAMES[n]=name end return IDS[name] end
C_ActionBar={GetActionInfo=function(s) local sp=SLOTS[s] if sp then return "spell", id(sp) end end}
C_Spell={GetSpellName=function(i) return NAMES[i] end, GetSpellInfo=function() return nil end}
BINDS={ACTIONBUTTON1="1",ACTIONBUTTON2="2",ACTIONBUTTON3="3",ACTIONBUTTON4="4",ACTIONBUTTON5="5",ACTIONBUTTON6="6",
       ACTIONBUTTON9="9",ACTIONBUTTON12="="}
function GetBindingKey(a) return BINDS[a] end
function GetBindingText(k) return k end
TAL={}
function GetNumTalentTabs() return 1 end
function GetNumTalents() return #TAL end
function GetTalentInfo(t,i) return TAL[i][1], nil, nil, nil, TAL[i][2] end
LEVEL=31
function UnitLevel() return LEVEL end
""")
L.execute(source("DruidKit/DruidKit_Rotation.lua"))
L.execute(r"""
for _,s in ipairs({"Cat Form","Bear Form","Claw","Rake","Rip","Ferocious Bite","Shred","Faerie Fire","Prowl","Pounce",
  "Ravage","Dash","Rejuvenation","Regrowth","Healing Touch","Abolish Poison","Rebirth","Maul","Swipe","Demoralizing Roar","Enrage","Bash","Growl","Feral Charge","Entangling Roots","Nature's Grasp"}) do BOOK[s]=true end
SLOTS={[1]="Rejuvenation",[2]="Regrowth",[4]="Healing Touch",[74]="Rake",[75]="Claw",[76]="Rip",[77]="Ferocious Bite",[78]="Shred",[81]="Faerie Fire",[84]="Nature's Grasp",
       [97]="Enrage",[98]="Swipe",[99]="Maul",[101]="Demoralizing Roar",[105]="Feral Charge"}
r=DruidKit_Rotation()
function names(f) local t={} for _,s in ipairs(f.steps) do t[#t+1]=s.spell.."="..(s.key or "") end return table.concat(t,",") end
cat=names(r.forms[1]); bear=names(r.forms[2]); pre=""; for _,s in ipairs(r.forms[1].pre) do pre=pre..s.spell.."="..s.key.."," end
heal=names(r.forms[3]); healTips=#r.forms[3].tips
roots="" for _,t in ipairs(r.forms[1].tips) do if t.spell=="Nature's Grasp" then roots=t.key end end
-- level 40: Shifting Power known and talented Rend and Tear
BOOK["Shifting Power"]=true; SLOTS[73]="Shifting Power"; TAL={{"Rend and Tear",5}}; LEVEL=40
r2=DruidKit_Rotation(); cat2=names(r2.forms[1])
rakeTip=r2.forms[1].steps[1].tip
printed={}; DruidKit_RotationCommand("cat"); said=printed[1]
""")
g = L.globals()
print("cat", g.cat)
print("bear", g.bear)
print("cat40", g.cat2)
print("said", g.said)
from expect import check, done

check(
    g.cat == "Rake=2,Claw=3,Shred=6,Rip=4,Ferocious Bite=5",
    "cat at 31: Rake, Claw (or Shred), Rip / Bite, each with its key",
    g.cat,
)
check(
    g.bear == "Demoralizing Roar=5,Maul=3,Swipe=2",
    "bear: Demoralizing Roar, Maul, or Swipe (Enrage and Feral Charge are before the pull)",
    g.bear,
)
check(
    g.heal == "Rejuvenation=1,Regrowth=2,Healing Touch=4" and g.healTips == 4,
    "healer card: Rejuvenation, Regrowth, Healing Touch with their keys, cure/Rebirth and party-card tips",
    (g.heal, g.healTips),
)
check(g.roots == "=", "Nature's Grasp tip carries its cat key (usable in forms)", g.roots)
check(
    g.pre == "Prowl=,Faerie Fire=9,Feral Charge=,",
    "cat before the pull: Prowl, Faerie Fire, Feral Charge (one spell in Forever)",
    g.pre,
)
check(g.cat2.endswith("Shifting Power=1"), "level 40: Shifting Power joins on key 1", g.cat2)
check("Rend and Tear" in g.rakeTip, "talented Rend and Tear shows in the Rake tip", g.rakeTip)
check(
    "Rake [2]" in g.said and "Shifting Power [1]" in g.said and "before the pull Prowl" in g.said,
    "/dk rotation cat prints before the pull, the steps and keys",
    g.said,
)
done("rotation_test")
