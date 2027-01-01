import unreal as u
from dk_core import *
from collections import Counter
import math
V=u.Vector2D
INK='10121b'; INSET='1d202b'; EDGE='655338'; OR='eabc71'; TXT='f5ebd7'; DIM='c0b9a9'; JADE='82d7bd'; RED='ff8272';BLUE='96d4fb'
def col(h,a=1):return u.LinearColor(*[(int(h[k:k+2],16)/255)**2.2 for k in (0,2,4)],a)
def statstring(g):
    return '   '.join(f'{STATS[i]} {v:+d}%' for i,v in mods(g))
from dk_overlay import Overlay
from dk_inventory import InventoryView,MINT
class HUD(Overlay,InventoryView):
    def __init__(self,game):
        self.g=game;self.pc=game.pc
        self.host=u.get_engine_subsystem(u.GameViewportSubsystem)
        self.root=u.new_object(u.CanvasPanel,outer=self.pc)
        self.root.set_visibility(u.SlateVisibility.HIT_TEST_INVISIBLE)
        assert self.host.add_widget(self.root,u.GameViewportWidgetSlot())
        self.pool=[[],[],[]];self.used=[0,0,0];self.dim=(0,0)
        self.hits=[];self.cache={};self.low=640
        paths=['Mat'+str(i) for i in range(11)]+['Gear'+str(i) for i in range(13)]+['Coin','Flask','Empty','Bag']
        paths+=['Stat'+str(i) for i in range(len(STATS))]+['Depot','Forge','Market','Crypt','Gate','Rope']
        paths+=['Gift'+str(i) for i in range(len(GIFTS))]
        self.images={k:u.load_asset('/Game/Pixel/'+k) for k in paths}
        self.images['Title']=u.load_asset('/Game/Heraldry/Title')
    def row(self,i):
        n=self.used[i];self.used[i]+=1
        if n>=len(self.pool[i]):
            b=u.new_object([u.Border,u.TextBlock,u.Image][i],outer=self.root)
            s=self.root.add_child_to_canvas(b)
            if i==1:
                s.set_auto_size(True);b.set_shadow_offset(V(1,1));b.set_shadow_color_and_opacity(col('040508',.86))
            self.pool[i].append([b,s,None])
        v=self.pool[i][n]
        if v[2] is None:v[0].set_visibility(u.SlateVisibility.HIT_TEST_INVISIBLE)
        v[1].set_z_order(self.z)
        self.z+=1
        return v
    def box(self,x,y,w,h,t=INK,a=1,angle=0):
        v=self.row(0);b,s,prev=v
        sig=(x,y,w,h,t,a,angle,self.dim)
        if sig==prev:return
        v[2]=sig
        s.set_position(V(self.ox+x*self.k,self.oy+y*self.k));s.set_size(V(max(1,w*self.k),max(1,h*self.k)))
        b.set_brush_color(col(t,a));b.set_render_angle(angle)
    def text(self,x,y,msg,size=17,t=TXT,align=0,bold=True):
        v=self.row(1);b,s,prev=v
        sig=(x,y,str(msg),size,t,align,bold,self.dim)
        if sig==prev:return
        v[2]=sig
        s.set_alignment(V(align,.5));s.set_position(V(self.ox+x*self.k,self.oy+y*self.k))
        b.set_text(str(msg))
        if not prev or prev[3:]!=sig[3:]:
            f=b.font;f.size=max(8,round(size*self.k*.77,1));f.typeface_font_name='Bold' if bold else 'Regular';b.set_font(f)
            c=u.SlateColor();c.set_editor_property('specified_color',col(t));b.set_color_and_opacity(c)
    def image(self,x,y,w,key,h=None,a=1):
        h=h or w
        v=self.row(2);b,s,prev=v
        sig=(x,y,w,h,key,a,self.dim)
        if sig==prev:return
        v[2]=sig;s.set_position(V(self.ox+x*self.k,self.oy+y*self.k));s.set_size(V(w*self.k,h*self.k))
        if key not in self.images:
            self.images[key]=u.load_asset('/Game/Kit/'+key)
        b.set_brush_from_texture(self.images[key],False);b.set_color_and_opacity(u.LinearColor(1,1,1,a))
    def hit(self,x,y,w,h,typ,i):
        self.hits.append((x,y,w,h,typ,i))
        if typ in ('slot','close','page') and self.over(x,y,w,h) and not self.g.drag:
            self.outline(x,y,w,h,self.gold)
    def meter(self,x,y,w,h,val,shade):
        self.box(x,y,w,h,'383031')
        if val>0:self.box(x,y,w*min(1,val),h,shade)
    def frame(self,x,y,w,h):
        B=self.box;self.low=y+h
        B(x-1,y-1,w+2,h+2,self.edge,.93);B(x,y,w,h,self.bg,.99)
        for i in [x+1,x+w-1]:
            for j in [y,y+h]:B(i-3,j-3,6,6,self.gold,1,45)
    def cell(self,x,y,n,key='',tier=-1,sel=False,qty='',ghost=False):
        B=self.box;T=self.text
        hue=TINT[tier] if tier>=0 else self.edge
        frame=self.gold if sel else hue if tier>=0 else self.edge
        B(x,y,n,n,frame,.99 if sel else .72 if tier>=0 else .42)
        pad=3 if sel else 1
        B(x+pad,y+pad,n-2*pad,n-2*pad,self.panel if not sel else self.pick)
        if tier>=0:B(x+4,y+n-4,n-8,2,hue,.82)
        inner=5 if n>60 else 3
        if key:self.image(x+inner,y+inner,n-2*inner,key,a=(.31 if key.startswith('Mat') else .19) if ghost else 1)
        if qty!='':T(x+n-4,y+n-(10 if n>60 else 9),qty,15 if n>60 else 12,TXT,1)
        if sel:B(x+n*.5-4,y-4,8,8,self.gold,1,45)
    def render(self):
        w,h=self.pc.get_viewport_size()
        if w<100 or h<100:w,h=1440,810
        dpi=max(.1,u.WidgetLayoutLibrary.get_viewport_scale(self.pc))
        self.dim=(w,h,dpi);self.k=min(w/1440,h/810)/dpi
        self.ox=(w/dpi-1440*self.k)/2;self.oy=(h/dpi-810*self.k)/2
        self.used=[0,0,0];self.z=0;self.hits=[]
        g=self.g
        self.mouse=self.coords() if g.menu else None
        self.bg,self.panel,self.pick,self.gold,self.edge='111116','212128','4c3826','ebc589','907044'
        if g.flash>0:self.box(0,0,1440,810,'ff9a3c',g.flash*.9)
        if g.hurt>0:self.box(0,0,1440,810,'b81826',g.hurt*.32)
        if g.menu in ('home','settings','achievements','saves'):
            self.title()
        else:
            if g.menu:
                self.box(-1100,-400,3640,1610,'06070c',.66)
                if g.menu=='level':self.shower()
                self.menu()
            else:self.hud()
            if g.menu in ('','level'):self.popups()
            self.xpbar()
        self.drag_icon()
        if g.msg and g.note>0:
            y=709 if g.menu=='home' else min(765,self.low+28) if g.menu else 628
            self.text(320 if g.menu=='home' else 314 if g.menu=='saves' else 720,y,g.msg,17,self.gold,.5)
        for i,pool in enumerate(self.pool):
            for v in pool[self.used[i]:]:
                if v[2] is not None:v[0].set_visibility(u.SlateVisibility.COLLAPSED);v[2]=None
    def detail(self,x,y,w,g):
        # Panel wybranego przedmiotu: do pięciu premii w dwóch kolumnach, waga w ostatnim polu.
        T=self.text;self.box(x,y,w,104,self.panel)
        if g is None:
            T(x+w/2,y+52,'Pusty plecak',15,DIM,.5,False);return
        name=gear_name(g);tier=TIERS[g[1]]+' • '+str(ilvl(g));room=w-34-self.wide(tier,12)
        T(x+12,y+18,name,next((n for n in (16,15,14,13) if self.wide(name,n)<room),12),TINT[g[1]])
        T(x+w-12,y+18,tier,12,TINT[g[1]],1)
        rows=attributes(g);half=(w-16)/2
        for i,(k,v,a,b) in enumerate(rows):
            xx=x+8+(i%2)*(half+4);yy=y+43+22*(i//2);hover=self.over(xx,yy-11,half-4,22)
            self.image(xx,yy-11,22,'Stat'+str(k))
            T(xx+25,yy,spread(a,b) if hover else STATS[k],12,DIM if hover else COLORS[k])
            T(xx+half-7,yy,f'{v:+d}%',12,JADE if v>0 else RED,1)
        T(x+w-12,y+88,kg(GW[g[1]])+' kg',12,DIM,1,False)
        s=self.g.s
        if self.g.menu=='pack' and g[0] in (8,9) and self.g.sel in s.equipped and len(rows)<5:
            T(x+12,y+88,'Głębokość  '+str(s.dig_size(g[0]==9)[1])+' cm',12,DIM)
    def hero(self,x,cx,top,h,size,left):
        s=self.g.s;I=self.image;B=self.box;q=h/436
        B(cx-123*q,top+69*q,246*q,331*q,'211d20');B(cx-103*q,top+34*q,206*q,384*q,'211d20')
        for n in range(2):
            d=(170-9*n)*q;B(cx-d/2,top+90*q-d/2,d,d,'49372b' if n==0 else '261f21',1,45)
        # Registered layers share one orthographic camera in Blender.
        def wear(slot,empty=''):
            v=equipped_style(s,slot)
            return f'Wear_{slot}_{v}' if v>=0 else empty
        for layer in ('Doll',wear(2),wear(1),wear(7),wear(3,'Cowl'),'Scarf',
                      wear(6),wear(12),wear(0,'Hands')):
            if layer:I(cx-h*2/7,top,h*4/7,layer,h)
        gap=(h-4*size)/3.6
        for n,i in enumerate([3,1,0,2,6,4,5,7]):
            self.equipment(x if n<4 else x+left-size,top+(n%4)*(size+gap)+gap*.3,size,i)
        for j in range(5):self.equipment(cx+(j-2)*44-19,top+h+11,38,8+j)
    def pack(self):
        g=self.g;s=g.s;T=self.text;B=self.box;I=self.image
        fx,fy,fw,fh=394,184,651,440
        self.frame(fx,fy,fw,fh)
        self.head(fx,fy,fw,'P I E L G R Z Y M',f'Poziom {s.level}  •  Etap {s.stage}')
        self.hero(fx+20,fx+163,fy+60,308,44,286)
        x=fx+330;w=301;n=46;step=51
        self.tabs(x,fy+58,w,['Plecak','Surowce','Atrybuty','Premie'])
        if g.tab==2:self.stats(x,fy+107,w);return
        if g.tab==3:self.boons(x,fy+96,w,n,step);return
        y=fy+96
        if g.tab==0:
            self.hit(x,y,w,step*3,'bag',0)
            if g.drag and g.drag['active'] and g.drag['source']=='gear':self.outline(x-4,y-4,w+8,step*3+3,MINT)
            start=self.gear_grid(x,y,n,step)
            y+=step*3+5
            gear=s.items[g.sel] if s.items else None
            self.detail(x,y,w,gear)
            if gear:
                on=g.sel in s.equipped
                self.button(x,y+111,147,'Zdejmij' if on else 'Załóż','E',True)
                if on:T(x+227,y+126,'Założono',13,DIM,.5,False)
                else:self.button(x+154,y+111,147,'Sprzedaj  •  '+num(s.resale(gear)),'V')
            self.pager(x+w/2,y+161,start)
            return
        for j in range(18):
            xx=x+j%6*step;yy=y+j//6*step
            if j>=11:self.cell(xx,yy,n);continue
            self.cell(xx,yy,n,'Mat'+str(j),-1,j==g.sel,s.bag[j],not s.bag[j]);self.hit(xx,yy,n,n,'slot',j)
        y+=step*3+5;i=g.sel
        B(x,y,w,88,self.panel);I(x+12,y+14,60,'Mat'+str(i))
        T(x+86,y+21,NAMES[i],16,self.gold);T(x+w-12,y+21,kg(WT[i])+' kg',12.5,DIM,1)
        T(x+86,y+45,num(s.worth(i))+' złota / szt.',13.5,TXT);T(x+86,y+67,'Skarbiec  '+num(s.vault[i]),13,DIM)
    def stats(self,x,y,w):
        s=self.g.s;T=self.text
        values={3:f'{s.hp} / {s.maxhp}',4:s.attack,10:f'{s.crit:.0%}',9:(str(round(min(4.76,s.factor(9)/.49),2)).replace('.',',')+'/s' if s.attack else '–'),
            1:s.speed,2:kg(s.limit)+' kg',8:f'{s.guard:.0%}'}
        half=w/2
        for i,k in enumerate([3,4,10,9,1,2,8,6,5,0,7,11,12,13,14,15,16,17,18,19,20]):
            xx=x+i%2*(half+5);yy=y+i//2*22
            self.image(xx-2,yy-11,22,'Stat'+str(k))
            T(xx+24,yy,{9:'Ataki',3:'Życie'}.get(k,STATS[k]),13,COLORS[k])
            T(xx+half-7,yy,values.get(k,f'{s.stats[k]:+d}%'),13,TXT,1)
        self.box(x,y+236,w,1,self.edge,.55)
        for j,(i,n) in enumerate(Counter(s.perks).items()):
            k=perkstat(i)
            T(x+(j%3)*w/3,y+252+18*(j//3),str(n)+' × '+STATS[k],12.5,COLORS[k])
    def wrap(self,msg,size,room):
        lines=['']
        for word in msg.split():
            new=(lines[-1]+' '+word).strip()
            if self.wide(new,size)>room and lines[-1]:lines.append(word)
            else:lines[-1]=new
        return lines
    def boons(self,x,y,w,n,step):
        """Zakładka premii specjalnych: posiadane jasne, reszta przygaszona."""
        g=self.g;s=g.s;T=self.text
        for i,r in enumerate(s.gifts):
            xx=x+i%6*step;yy=y+i//6*step
            self.cell(xx,yy,n,'Gift'+str(i),-1,i==g.sel,ghost=not r);self.hit(xx,yy,n,n,'slot',i)
            for j in range(r):self.box(xx+n/2-4*r+8*j+1,yy+n-8,6,4,self.gold)
        y+=step*4+3;i=g.sel;r=s.gifts[i]
        self.box(x,y,w,100,self.panel);self.image(x+10,y+11,44,'Gift'+str(i),a=1 if r else .5)
        T(x+64,y+18,gift_name(i),15,self.gold if r else TXT)
        T(x+w-10,y+18,f'Stopień {r} / {RANKS}' if r else 'Jeszcze nie masz',12,DIM,1)
        for j,line in enumerate(self.wrap(gift_text(i,r),12.5,w-76)):T(x+64,y+40+18*j,line,12.5,TXT if r else DIM,0,False)
    def gift_cards(self):
        """Wybór premii specjalnej co trzeci poziom."""
        s=self.g.s;T=self.text
        T(720,232,'P O Z I O M    '+str(s.level),21,self.gold,.5);T(720,262,'Premia specjalna'+(f'   •   jeszcze {s.owed}' if s.owed else ''),15,TXT,.5)
        for i,k in enumerate(s.pending):
            k-=GIFT;r=s.gifts[k];w,h=232,250;x=720-1.5*w-14+(w+14)*i;y=286;hot=self.over(x,y,w,h)
            self.frame(x,y,w,h)
            if hot:self.box(x,y,w,h,self.pick,.55);self.outline(x,y,w,h,self.gold)
            self.image(x+w/2-40,y+16,80,'Gift'+str(k));T(x+w/2,y+112,gift_name(k),17,self.gold,.5)
            for j in range(RANKS):self.box(x+w/2-26+18*j,y+129,16,4,self.gold if j<=r else '4a4038')
            for j,line in enumerate(self.wrap(gift_text(k,r+1),13.5,w-24)):T(x+w/2,y+154+19*j,line,13.5,TXT,.5,False)
            T(x+w/2,y+h-16,'[ '+str(i+1)+' ]',13,self.gold,.5);self.hit(x,y,w,h,'perk',i)
    def menu(self):
        g=self.g;s=g.s;m=g.menu;T=self.text
        if m in ('pack','shop','depot','forge','help'):getattr(self,m)();return
        if m=='level' and s.pending and s.pending[0]>=GIFT:self.gift_cards();return
        if m=='level':
            T(720,262,'P O Z I O M    '+str(s.level),21,self.gold,.5)
            for i,k in enumerate(s.pending):
                x=416+206*i;y=292;w=196;h=196
                self.frame(x,y,w,h)
                if self.over(x,y,w,h):self.box(x,y,w,h,self.pick,.55);self.outline(x,y,w,h,self.gold)
                self.image(x+62,y+20,72,'Stat'+str(perkstat(k)))
                T(x+w/2,y+113,PERKS[k],15,TXT,.5)
                T(x+w/2,y+138,perks_txt(k),14 if len(perks_txt(k))<20 else 12.5,COLORS[perkstat(k)],.5)
                T(x+w/2,y+171,'[ '+str(i+1)+' ]',13,self.gold,.5);self.hit(x,y,w,h,'perk',i)
            return
        # Brama świtu i ekran śmierci.
        x,y,w,h=510,280,420,226
        self.frame(x,y,w,h)
        T(720,y+42,'Brama świtu' if m=='gate' else 'Proch i pamięć',23,self.gold,.5)
        if m=='gate':
            T(720,y+91,num(s.gold)+' / '+num(s.goal)+' złota',17,TXT,.5)
            T(720,y+122,'Król Cierni   •   '+('pokonany' if s.boss else 'żyje'),15,JADE if s.boss else RED,.5)
        else:
            for i,k in enumerate(s.carryover):T(720,y+82+i*25,boon_name(k)+('    premia specjalna' if k>=GIFT else '    '+perks_txt(k)),14.5,self.gold if k>=GIFT else TXT,.5)
        self.button(620,y+h-54,200,'E    '+('Przejdź dalej' if m=='gate' else 'Powstań'),'E',True,34)
    def depot(self):
        g=self.g;s=g.s;T=self.text;x,y,w,h=433,204,574,348
        self.frame(x,y,w,h);self.head(x,y,w,'D E P O Z Y T')
        for j in range(11):
            xx=x+38+(j%6)*89;yy=y+64+(j//6)*84
            self.cell(xx,yy,54,'Mat'+str(j),-1,g.sel==j,s.bag[j],not s.bag[j] and not s.vault[j])
            T(xx+27,yy+66,NAMES[j],12.5,DIM,.5);self.hit(xx,yy,54,74,'slot',j)
        i=g.sel
        T(x+20,y+244,NAMES[i]+'   •   '+num(s.worth(i))+' złota',15,self.gold)
        T(x+w-20,y+244,'Plecak  '+num(s.bag[i])+'     Skarbiec  '+num(s.vault[i]),13.5,TXT,1)
        self.button(x+20,y+264,263,'E   Sprzedaj wybrany z plecaka','E')
        self.button(x+291,y+264,263,'V   Sprzedaj wybrany ze skarbca','V')
        self.button(x+20,y+302,222,'1   Sprzedaj wszystko  '+num(s.bag_value()),'One',True)
        self.button(x+250,y+302,126,'2   Przechowaj','Two')
        self.button(x+384,y+302,170,'3   Sprzedaj skarbiec','Three')
    def forge(self):
        g=self.g;s=g.s;T=self.text;x,y,w,h=421,202,598,356
        self.frame(x,y,w,h);self.head(x,y,w,'K U Ź N I A')
        for i in range(13):
            xx=x+20+i%4*57;yy=y+62+i//4*57
            preview=equipped_icon(s,i) if g.tab else gear_icon(s.offer(i,g.rank))
            j=s.equipped[i]
            self.cell(xx,yy,52,preview,s.items[j][1] if g.tab and j>=0 else -1,i==g.sel,ghost=g.tab==1 and j<0)
            self.hit(xx,yy,52,52,'slot',i)
        self.button(x+20,y+h-52,223,'Q    '+('Wykucie' if g.tab==1 else 'Ulepszanie'),'Q',False,33)
        i=g.sel;idx=s.equipped[i];rx=x+265;rw=w-285
        self.box(rx-11,y+62,1,h-80,self.edge,.45)
        if g.tab and idx<0:T(rx+rw/2,y+150,'Puste miejsce',15,DIM,.5);return
        gear=s.items[idx] if g.tab else s.offer(i,g.rank);r=gear[1]
        if g.tab:T(rx+rw/2,y+77,'Ulepszanie',15,self.gold,.5)
        else:
            self.button(rx,y+62,36,'‹','Left');self.button(rx+rw-36,y+62,36,'›','Right')
            T(rx+rw/2,y+77,'Wykuj  •  '+TIERS[r],15,TINT[r],.5)
        self.detail(rx,y+103,rw,gear)
        mats=recipe(r,bool(g.tab));step=rw/max(3,len(mats))
        for j,(k,v) in enumerate(mats.items()):
            xx=rx+4+j*step;self.image(xx,y+226,36,'Mat'+str(k))
            T(xx+42,y+237,f'{num(s.available(k))}/{v}',14,JADE if s.available(k)>=v else RED)
            T(xx+42,y+255,NAMES[k],12,DIM)
        fee=FEE[r]//2 if g.tab else FEE[r]
        self.button(rx,y+h-52,rw,'E    '+('Ulepsz' if g.tab else 'Wykuj')+'   •   '+num(fee)+' złota','E',True,33)
    def help(self):
        T=self.text;x,y,w,h=450,204,540,382
        self.frame(x,y,w,h);self.head(x,y,w,'S T E R O W A N I E','',False)
        actions=[('W A S D    /    Spacja','Ruch i skok'),('LPM','Kliknij stóg lub przytrzymaj narzędzie'),('1 – 6  /  Rolka  /  F','Wybierz lub dopasuj narzędzie'),('E','Interakcja'),('I    /    Q','Plecak i zakładki'),('Shift    /    R','Sprint i lina w wykopie'),('G','Powrót do depozytu na powierzchni'),('Ctrl    /    P','Kursor paska XP i menu główne'),('PPM    /    H','Unik i mikstura'),('LPM w plecaku','Wybierz lub przeciągnij sprzęt'),('X    /    M','Zamknij')]
        for j,(k,v) in enumerate(actions):
            T(x+24,y+72+j*28,k,14,self.gold);T(x+230,y+72+j*28,v,14,TXT,0,False)
