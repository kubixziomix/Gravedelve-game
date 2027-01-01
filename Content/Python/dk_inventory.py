"""Inventory and merchant UI. Keep the item selection independent from pointer hover."""
from dk_core import *
TXT='f5ebd7';DIM='c0b9a9';MINT='8bf5c4'
def can_haggle(g):return g.tab==0 and g.s.gift(HAGGLE)>0
class InventoryView:
    def coords(self):
        if not hasattr(self,'k'):return
        pos=self.pc.get_mouse_position()
        if not pos or len(pos)!=2:return
        return ((pos[0]/self.dim[2]-self.ox)/self.k,(pos[1]/self.dim[2]-self.oy)/self.k)
    def pointer(self):
        xy=self.coords()
        if not xy:return
        x,y=xy
        for a,b,w,h,typ,i in reversed(self.hits):
            if a<=x<a+w and b<=y<b+h:return typ,i
    def over(self,x,y,w,h):
        return self.mouse and x<=self.mouse[0]<x+w and y<=self.mouse[1]<y+h
    def outline(self,x,y,w,h,color):
        for yy in (y,y+h-2):self.box(x,yy,w,2,color)
        for xx in (x,x+w-2):self.box(xx,y,2,h,color)
    def wide(self,msg,size):
        # Przybliżona szerokość pogrubionego Roboto, do ustawienia ikony przed tekstem.
        return size*1.03*sum(.26 if c in ' ,.' else .38 if c in '/•' else .57 for c in str(msg))
    def button(self,x,y,w,label,k,sel=False,h=31):
        hot=self.over(x,y,w,h) and not self.g.drag
        self.box(x,y,w,h,self.pick if hot or sel else self.panel)
        if hot or sel:self.outline(x,y,w,h,self.gold if hot else self.edge)
        self.text(x+w/2,y+h/2,label,14 if self.wide(label,14)<w-14 else 12.5,self.gold if hot or sel else TXT,.5)
        self.hit(x,y,w,h,'action',k)
    def head(self,x,y,w,title,note='',purse=True):
        s=self.g.s;T=self.text
        T(x+20,y+25,title,17,self.gold)
        if note:T(x+44+self.wide(title,17),y+26,note,12.5,DIM)
        T(x+w-22,y+25,'×',21,DIM,.5);self.hit(x+w-38,y+9,32,32,'close',0)
        if purse:
            a=kg(s.load)+' / '+kg(s.limit)+' kg';b=num(s.gold)
            r=x+w-50;T(r,y+25,a,14,'ff8272' if s.load>s.cap else TXT,1);r-=self.wide(a,14)+27;self.image(r,y+13,23,'Bag')
            r-=14;T(r,y+25,b,14,'ffd188',1);self.image(r-self.wide(b,14)-27,y+13,23,'Coin')
        self.box(x+18,y+47,w-36,1,self.edge,.55)
    def tabs(self,x,y,w,names):
        ww=w/len(names)
        for i,k in enumerate(names):
            xx=x+i*ww;on=i==self.g.tab;hot=self.over(xx,y-4,ww,32)
            self.text(xx+ww/2,y+11,k,14,self.gold if on or hot else DIM,.5)
            self.box(xx+3,y+25,ww-6,2,self.gold if on else self.edge if hot else self.panel)
            self.hit(xx,y-4,ww,32,'tab',i)
    def pager(self,cx,y,start):
        n=len(self.g.s.items)
        if n<=18:return
        self.text(cx,y,str(start//18+1)+' / '+str((n+17)//18),13,DIM,.5)
        for off,side in [(-1,'‹'),(1,'›')]:
            px=cx+off*46;self.text(px,y-1,side,22,self.gold,.5);self.hit(px-19,y-14,38,28,'page',off)
    def gear_grid(self,x,y,n,step,ghosts=True):
        g=self.g;s=g.s;start=g.sel//18*18
        for j in range(18):
            idx=start+j;xx=x+j%6*step;yy=y+j//6*step
            if idx>=len(s.items):self.cell(xx,yy,n);continue
            it=s.items[idx]
            self.cell(xx,yy,n,gear_icon(it),it[1],idx==g.sel,'◆' if idx in s.equipped else '')
            self.hit(xx,yy,n,n,'slot',idx)
        return start
    def goods(self,x,y,w,it,note=''):
        # Prawa kolumna sklepu: nazwa, ranga i premie z zakresem losowania.
        T=self.text;name=gear_name(it)
        T(x,y,name,16 if self.wide(name,16)<w else 14,TINT[it[1]])
        T(x,y+22,TIERS[it[1]]+'  •  Poziom '+str(ilvl(it))+note,12.5,DIM)
        for j,(k,v,a,b) in enumerate(attributes(it)):
            yy=y+52+j*25
            self.image(x-2,yy-12,24,'Stat'+str(k));T(x+27,yy,STATS[k],13,COLORS[k])
            T(x+w-41,yy,spread(a,b),11,DIM,1,False)
            T(x+w,yy,f'{v:+d}%',14,'82d7bd' if v>0 else 'ff8272',1)
    def drag_icon(self):
        d=self.g.drag
        if not d or not d['active'] or not self.mouse:return
        x,y=self.mouse;it=self.g.s.items[d['item']]
        self.image(x-21,y-22,44,gear_icon(it),a=.94)
    def equipment(self,x,y,n,i):
        g=self.g;s=g.s;j=s.equipped[i]
        key=equipped_icon(s,i)
        self.cell(x,y,n,key,s.items[j][1] if j>=0 else -1,ghost=j<0)
        if g.tab!=0:return
        self.hit(x,y,n,n,'gear',i)
        active=g.drag and g.drag['active']
        hot=self.over(x,y,n,n)
        if active:
            valid=i in slots_for(s.items[g.drag['item']])
            if valid or hot:self.outline(x,y,n,n,(MINT if hot else self.gold) if valid else 'f4766e')
        elif hot:
            self.outline(x,y,n,n,self.gold)
    def shop(self):
        g=self.g;s=g.s;T=self.text;x,y,w,h=433,212,574,356 if can_haggle(g) else 314
        self.frame(x,y,w,h);self.head(x,y,w,'K U P I E C','Poziom '+str(s.level));self.tabs(x+20,y+56,200,('Kup','Sprzedaj'))
        gx=x+20;gy=y+99;dx=x+342;dw=212
        self.box(dx-11,y+62,1,h-80,self.edge,.45)
        if g.tab==1:
            if not s.items:T(gx+150,y+180,'Brak sprzętu do sprzedaży',15,DIM,.5);return
            start=self.gear_grid(gx,gy,46,50.8);self.pager(gx+150,y+275,start)
            it=s.items[g.sel];self.goods(dx,y+72,dw,it,'  •  '+kg(GW[it[1]])+' kg')
            if g.sel in s.equipped:
                self.button(dx,y+h-50,dw,'Zdejmij  •  wart '+num(s.resale(it)),'E',True,33)
            else:self.button(dx,y+h-50,dw,'Sprzedaj  •  '+num(s.resale(it))+' złota','V',True,33)
            return
        if s.gift(HAGGLE):
            n=s.haggle_left();self.button(gx,y+h-44,300,f'R    Wymień ofertę   •   zostało {n}' if n else 'Nowa wymiana na następnym poziomie','R')
        stock=s.stock()
        for j,it in enumerate(stock):
            xx=gx+j%4*78;yy=gy+j//4*102
            if it is None:
                self.box(xx,yy,66,66,'393037');self.box(xx+1,yy+1,64,64,'14151d')
                T(xx+33,yy+80,'Kupiono',13,'9c9587',.5);continue
            self.cell(xx,yy,66,gear_icon(it),it[1],j==g.sel)
            T(xx+33,yy+80,num(s.price(it)),14,'f4c985' if s.gold>=s.price(it) else 'c98578',.5);self.hit(xx,yy,66,90,'slot',j)
        it=stock[g.sel]
        if it is None:
            if not any(stock):
                T(dx+dw/2,y+140,'Wyprzedano',17,self.gold,.5);T(dx+dw/2,y+166,f'Nowa dostawa: poziom {s.level+1}',13,DIM,.5)
            return
        self.goods(dx,y+72,dw,it);self.button(dx,y+h-50,dw,'Kup  •  '+num(s.price(it))+' złota','E',True,33)
