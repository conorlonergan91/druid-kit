"""A potion or food button that runs out gets the best one of the same kind from the bags (out of combat)."""

from wowenv import runtime, source

L = runtime("ui")
L.execute(r"""
INFO={[1]={"Minor Healing Potion",5,1,"Healing Potion"},[2]={"Lesser Healing Potion",13,3,"Healing Potion"},
      [3]={"Healing Potion",21,12,"Healing Potion"},[4]={"Superior Healing Potion",45,35,"Healing Potion"},
      [5]={"Roasted Boar Meat",10,5,"Food"},[6]={"Spiced Wolf Meat",15,10,"Food"},[7]={"Ice Cold Milk",15,5,"Drink"},
      [8]={"Minor Mana Potion",5,1,"Restore Mana"}}
C_Item={GetItemInfo=function(id) local i=INFO[id] if i then return i[1],nil,nil,i[2],i[3] end end,
        GetItemSpell=function(id) return INFO[id] and INFO[id][4] end,
        GetItemCount=function(id) return COUNT[id] or 0 end}
BAGS={}
C_Container={GetContainerNumSlots=function(b) return b==0 and #BAGS or 0 end,
             GetContainerItemID=function(b,s) return BAGS[s] end}
ACT={}
C_ActionBar={GetActionInfo=function(s) if ACT[s] then return "item", ACT[s] end end}
CURSOR=nil
function ClearCursor() CURSOR=nil end
function PickupItem(id) CURSOR=id end
function GetCursorInfo() return CURSOR and "item" or nil end
function PlaceAction(s) ACT[s]=CURSOR; CURSOR=nil end
COMBAT=false
function InCombatLockdown() return COMBAT end
""")
L.execute(source("DruidKit/DruidKit_Refill.lua"))
L.execute(r"""
ACT={[68]=1,[65]=5,[71]=7,[200]=8}
COUNT={[1]=2,[5]=3,[7]=4,[2]=5,[3]=2,[4]=1,[6]=6,[8]=1}
BAGS={1,2,3,4,5,6,7,8}
DruidKit_Refill()                       -- remembers what is on each button
COUNT[1]=0; COUNT[5]=0                  -- the last potion and the last boar meat are used up
COMBAT=true; inFight=DruidKit_Refill(); stillOld=ACT[68]
COMBAT=false; frames[1].on_OnEvent(frames[1],"PLAYER_REGEN_ENABLED")
potion=ACT[68]; food=ACT[65]; milk=ACT[71]; mana=ACT[200]
said=printed[#printed]
ACT[200]=nil; COUNT[8]=5; DruidKit_Refill(); emptied=ACT[200]   -- you took it off yourself: left alone
""")
g = L.globals()
print(g.said)
from expect import check, done

check(g.inFight == 0 and g.stillOld == 1, "nothing moves in combat", (g.inFight, g.stillOld))
check(g.potion == 3, "potion button: the best usable healing potion (Healing Potion, not the level 35 one)", g.potion)
check(g.food == 6, "food button: the next food (Spiced Wolf Meat)", g.food)
check(g.milk == 7 and g.mana == 8, "buttons that still have items stay", (g.milk, g.mana))
check(g.said and "Shift+6: Minor Healing Potion -> Healing Potion" in g.said, "it says what it refilled", g.said)
check(g.emptied is None, "a button you emptied yourself stays empty", g.emptied)
done("refill_test")
