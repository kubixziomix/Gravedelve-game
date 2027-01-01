"""Input for the equipment panel and merchant. Selection survives the walk to a button."""
from dk_core import *
import math
class Controls:
    def scroll_tool(self,step):
        s=self.s
        for offset in range(1,len(s.tools)):
            i=(s.tool+step*offset)%len(s.tools)
            if i==0 or s.tools[i]:
                self.equip(i)
                break
    def drag_update(self,hit):
        drag=self.drag
        if not drag:return False
        xy=self.hud.coords()
        if not xy or self.menu!='pack' or self.tab!=0 or self.pressed&{'X','Tab','Q','I','M','RightMouseButton'}:
            self.drag=None;self.drawtime=0
            return False
        if math.dist(xy,drag['origin'])>6:drag['active']=True
        self.drawtime=0
        if 'LeftMouseButton' in self.held:return True
        self.drag=None
        if not drag['active'] or not hit:return True
        s=self.s;j=drag['item'];kind,dest=hit
        if kind=='gear':
            if s.wear_at(j,dest):self.sound('Wear',.3)
            else:self.say('Przedmiot nie pasuje do tego miejsca',1.25)
        elif kind in ('bag','slot') and drag['source']=='gear' and j in s.equipped:
            s.wear(j);self.sound('Wear',.26)
        return True
    def select_item(self,typ,i):
        if self.menu=='pack' and self.tab==0 and typ in ('slot','gear'):
            j=self.s.equipped[i] if typ=='gear' else i
            if j<0 or j>=len(self.s.items):return
            self.sel=j
            if 'LeftMouseButton' in self.held:
                self.drag=dict(item=j,source=typ,origin=self.hud.coords(),active=False)
        elif typ=='slot':self.sel=i
    def sale(self):
        if not self.s.items:return
        j=self.sel
        self.say(self.s.sell_item(j))
        self.sel=min(j,max(0,len(self.s.items)-1))
    def first_offer(self):
        return next((i for i,it in enumerate(self.s.stock()) if it is not None),0)
    def merchant(self,keys,dx,dy):
        s=self.s
        if keys&{'Q','Tab'}:
            self.tab=1-self.tab
            self.sel=0 if self.tab else self.first_offer();self.sound('Page',.24)
        if self.tab==0:
            stock=s.stock()
            # Keep focus on an emptied shelf until the player deliberately moves.
            if dx or dy:
                start=(self.sel+4*dy+dx)%8
                step=dx or dy
                for delta in range(8):
                    target=(start+step*delta)%8
                    if stock[target] is not None:
                        self.sel=target
                        break
            if 'R' in keys and s.gift(HAGGLE):
                self.say(s.haggle());self.sel=self.first_offer();stock=s.stock();self.sound('Page',.24)
            if 'E' in keys and stock[self.sel] is not None:self.say(s.buy(self.sel))
        elif s.items:
            self.sel=(self.sel+6*dy+dx)%len(s.items)
            if 'V' in keys:self.sale()
            elif 'E' in keys and self.sel in s.equipped:s.wear(self.sel);self.sound('Wear',.26)
