"""Ruchome menu, kompas, pasek narzędzi i nagrody."""
from dk_core import *
from math import sin,cos,pi
TXT='fff3de';DIM='ccbfa7';NIGHT='0c0a10';GOLD='f7cf80'
def clamp(f):return min(1,max(0,f))
class Overlay:
    def title(self):
        g=self.g;s=g.s;B=self.box;I=self.image;T=self.text
        # The abbey is a live second camera in the level, lit by four moving flames.
        B(-1400,-500,1450,1900,'050509',.88)
        for i in range(32):B(50+22*i,-500,22.2,1900,'050509',.88*(1-i/32)**1.35)
        if g.menu=='home':
            I(70,102,554,'Title',100)
            for x in [133,372]:B(x,221,190,1,'cd965a',.73)
            B(343,217,8,8,GOLD,1,45)
            for i,label in enumerate(['Play','New Game','Save','Saves','Settings','Achievements']):
                y=280+60*i;sel=i==g.sel
                if sel:
                    for j in range(14):B(115+j*30,y-25,30,51,'936329',.29*(1-j/14))
                    B(115,y-26,305,1,'946736',.72);B(115,y+26,305,1,'946736',.72)
                    B(138,y-7,14,14,GOLD,1,45);B(141,y-4,8,8,'493521',1,45)
                else:B(142,y-3,6,6,'8c7255',1,45)
                T(182,y,label,27 if sel else 24,GOLD if sel else 'f2e7d4',0,sel)
                self.hit(115,y-27,420,53,'pagebutton',i)
            B(117,633,368,1,'7b633d',.56)
            T(133,661,f'Poziom {s.level}     /     Etap {s.stage}',16,DIM)
            I(336,647,28,'Coin');T(372,661,num(s.gold),18,GOLD)
            return
        if g.menu=='saves':
            db=g.saves;x,y,w=84,150,460
            self.frame(x,y,w,464)
            T(x+24,y+36,'Saves',23,GOLD)
            T(x+w-24,y+37,str(db.page+1)+' / '+str(db.pages),14,DIM,1)
            B(x+22,y+62,w-44,1,self.edge)
            for i,(slot,lv,stage,gold,stamp,_) in enumerate(db.visible):
                yy=y+76+65*i;selected=g.sel==i
                B(x+22,yy,w-44,59,self.pick if selected else self.panel)
                if selected:B(x+22,yy,3,59,GOLD)
                T(x+38,yy+18,'Pielgrzym '+str(slot),16,GOLD if selected else TXT)
                if db.slot==slot:T(x+178,yy+18,'Aktywny',12.5,'9cdcb4')
                T(x+w-34,yy+18,stamp,12.5,DIM,1)
                T(x+38,yy+41,f'Poziom {lv}   •   Etap {stage}',13,DIM)
                T(x+w-34,yy+41,num(gold),14,GOLD,1);I(x+w-62-self.wide(num(gold),14),yy+30,22,'Coin')
                self.hit(x+22,yy,w-44,59,'slot',i)
            if not db.visible:T(x+w/2,y+210,'Brak zapisów',16,DIM,.5)
            self.button(x+22,y+412,110,'Powrót','X')
            if db.pages>1:
                self.button(x+144,y+412,38,'‹','Left');self.button(x+188,y+412,38,'›','Right')
            if db.visible:self.button(x+w-212,y+412,190,'Wczytaj','E',True)
            return
        settings=g.menu=='settings';x,y,w=84,150,430;h=426 if settings else 484
        self.frame(x,y,w,h)
        T(x+24,y+36,'Settings' if settings else 'Achievements',23,GOLD)
        B(x+22,y+62,w-44,1,self.edge)
        if settings:
            opts=[('Głośność',str(s.volume)+'%'),('Kroki',str(s.foot_volume)+'%'),('Pole widzenia',str(s.fov)+'°'),
                  ('Sprint','Przełącz' if s.sprint_toggle else 'Przytrzymaj'),
                  ('Kompas','Tak' if s.compass else 'Nie'),
                  ('Powrót','')]
            for j,(label,val) in enumerate(opts):
                yy=y+96+58*j
                if j==g.sel:B(x+14,yy-21,w-28,42,self.pick);B(x+14,yy-21,3,42,self.gold)
                T(x+32,yy,label,16,GOLD if j==g.sel else TXT)
                if val:
                    T(x+305,yy,val,14.5,TXT,.5)
                    for xx,arrow in [(x+212,'‹'),(x+398,'›')]:T(xx,yy-1,arrow,24,self.gold,.5)
                self.hit(x+14,yy-21,w-28,42,'pagebutton',j)
                if val:
                    for xx,cmd in [(x+212,'Left'),(x+398,'Right')]:self.hit(xx-18,yy-20,36,40,'setting',(j,cmd))
        else:
            entries=s.achievements()
            T(x+w-24,y+37,f'{sum(cur>=goal for n,img,cur,goal in entries)} / {len(entries)}',16,GOLD,1)
            for j,(label,img,cur,goal) in enumerate(entries):
                yy=y+84+j*34;done=cur>=goal
                I(x+22,yy-13,26,img,a=1 if done else .5)
                T(x+60,yy,label,14,TXT if done else DIM)
                T(x+w-24,yy,'Zdobyto' if done else f'{num(cur)} / {num(goal)}',12.5,GOLD if done else DIM,1)
                if not done:self.meter(x+60,yy+13,w-84,2,cur/goal,self.gold)
            self.button(x+22,y+h-48,w-44,'Powrót','X',True)
    def xpbar(self):
        g=self.g;s=g.s;T=self.text;B=self.box
        x=-self.ox/self.k;y=810+self.oy/self.k;w=1440-2*x
        B(x,y-15,w,15,'09080b',.97)
        B(x,y-14,w,1,'a38756');B(x+5,y-11,w-10,8,'35291d')
        n=(w-10)*clamp(s.xp/s.needed)
        if n>0:
            B(x+5,y-11,n,8,'c88125');B(x+5,y-11,n,3,'ffdc73')
            B(x+4+n,y-12,3,10,'fff0ad')
        for j in range(1,20):
            xx=x+5+j*(w-10)/20
            B(xx-2,y-13,4,12,'131114');B(xx,y-13,1,11,'8f7447')
        if not (g.menu or g.xpcursor):return
        pos=self.pc.get_mouse_position()
        if not pos or len(pos)!=2:return
        xx=(pos[0]/self.dim[2]-self.ox)/self.k
        yy=(pos[1]/self.dim[2]-self.oy)/self.k
        if not y-25<=yy<=y or not x<=xx<=x+w:return
        left=min(max(x+10,xx-145),x+w-303)
        self.frame(left,y-88,290,60)
        T(left+14,y-71,f'Poziom {s.level}    ({int(100*s.xp/s.needed)}%)',14.5,self.gold)
        T(left+14,y-45,f'{num(s.xp)} / {num(s.needed)} XP',13,TXT)
        T(left+276,y-45,f'Brakuje {num(max(0,s.needed-s.xp))}',13,DIM,1)
    def compass(self):
        g=self.g;B=self.box;T=self.text;I=self.image
        yaw=g.pc.get_control_rotation().yaw
        B(484,13,472,39,NIGHT,.46)
        B(484,51,472,1,'c0a463',.44)
        for j in range(36):
            d=(j*10-yaw+180)%360-180
            if abs(d)>71:continue
            x=720+d*3.2
            if j%9==0:T(x,29,'NESW'[j//9],18,GOLD if j==0 else TXT,.5)
            else:B(x,33 if j%3 else 28,1,6 if j%3 else 11,DIM,.8)
        B(716,44,8,8,GOLD,1,45)
        p=g.p.get_actor_location()
        marks=[('escape','Gate')] if g.zone else [('shop','Market'),('depot','Depot'),('forge','Forge'),('gate','Gate')]
        if g.rift and not g.zone:marks.append(('rift','Crypt'))
        queue=[];used=[]
        for k,img in marks:
            a,b,_=g.rift if k=='rift' else g.meta[k]['pos']
            d=(math.degrees(math.atan2(b-p.y,a-p.x))-yaw+180)%360-180
            if abs(d)<71:queue.append((math.hypot(b-p.y,a-p.x),720+d*3.2,img))
        for _,xx,img in sorted(queue):
            y=52
            while any(y==oy and abs(xx-ox)<29 for ox,oy in used):y+=28
            used.append((xx,y));I(xx-13,y+5,26,img)
    def hud(self):
        g=self.g;s=g.s;T=self.text;B=self.box;I=self.image
        if s.compass:self.compass()
        B(30,26,206,62,NIGHT,.65);B(30,26,3,62,self.gold)
        T(47,45,'POZIOM   '+str(s.level),18,self.gold)
        T(218,45,f'{int(s.day):02}:{int(s.day*60)%60:02}',15,DIM,1)
        I(43,57,23,'Stat3');self.meter(75,65,143,7,s.hp/s.maxhp,'ed394f')
        gold=num(s.gold)
        B(1410-141-13*len(gold),26,141+13*len(gold),44,NIGHT,.71)
        I(1277-13*len(gold),33,30,'Coin')
        T(1320,48,gold,22,GOLD,1);T(1392,48,'ZŁOTO',15,TXT,1)
        if g.rope:
            I(701,446,38,'Rope');T(720,504,'R    Puść linę',17,TXT,.5)
        else:
            B(716,401,8,8,'100f13',.65,45);B(718,403,4,4,'fff6df',1,45)
            if g.focus and g.label:
                label_y=523 if g.focus in g.veins.active else 460
                T(720,label_y,g.label+('    '+g.hint if g.hint else ''),17,TXT,.5)

        if g.threat:
            e=g.threat;T(720,523,['Pokutnik','Włócznik','Wasal','Król Cierni'][e['id']],18,TXT,.5)
            self.meter(590,543,260,5,e['hp']/e['max'],'bf463c')
        for j in range(7):
            x=720+(j-3)*64-29;y=716
            key='Rope' if j==6 else 'Empty' if not j else equipped_icon(s,j+7)
            lock=0<j<6 and not s.tools[j]
            active=bool(g.rope) if j==6 else s.tool==j and not g.rope
            self.cell(x,y,58,key,-1,active,ghost=lock)
            B(x+1,y+1,17,18,'100d0b',.9)
            T(x+9,y+10,'R' if j==6 else str(j+1),14,GOLD if active else DIM,.5)
        I(38,737,34,'Bag');T(83,754,kg(s.load)+' / '+kg(s.limit)+' kg',17,'ffb066' if s.load>s.cap else TXT)
        if g.sprint:I(40,702,29,'Stat1');T(80,716,'Sprint',16,COLORS[1])
        row=702-36*bool(g.sprint)
        if g.rush and s.gifts[RUSH]:I(40,row,29,'Gift14');T(80,row+14,f'Rozpęd   +{round((g.pace(2)-1)*100)}%',16,GOLD);row-=36
        if s.courier>0:I(40,row,29,'Gift9');T(80,row+14,f'Kurier   {int(s.courier)//60}:{int(s.courier)%60:02}',15,DIM)
        if g.zone==2:
            I(690,665,32,'Flask');T(724,682,s.flasks,18)
        if s.remaining>0:
            k=BOOST_ICONS[s.boost];I(1182,737,34,'Stat'+str(k))
            T(1222,754,BOOSTS[s.boost]+'   '+str(math.ceil(s.remaining))+' s',17,COLORS[k])
        else:
            t=math.ceil(s.nextboost)
            I(1304,740,29,'Stat20');T(1341,754,f'{t//60}:{t%60:02}',17,DIM)
    def popups(self):
        g=self.g;T=self.text;I=self.image
        g.pop=[p for p in g.pop if g.clock-p[0]<1.65]
        for j,(when,k,n,xp) in enumerate(reversed(g.pop)):
            t=(g.clock-when)/1.65;y=(655 if g.menu else 366)-j*37-54*t
            x=720 if g.menu else 792
            I(x-60,y-16,32,'Mat'+str(k));T(x-21,y,'+'+str(n),18,TXT)
            T(x+31,y,'+'+str(xp)+' XP',20,GOLD)
    def shower(self):
        t=self.g.clock-self.g.level_time
        B=self.box
        fade=clamp(1-t/2.5)
        for j in range(26):
            angle=j*360/26+t*3.8;r=math.radians(angle)
            h=340+115*sin(35*j)+135*fade;w=11+(j*17)%37
            x=720+sin(r)*(.5*h+130);y=410-cos(r)*(.5*h+130)
            B(x-w/2,y-h/2,w,h,'ffcf38',(.055+.33*fade)*(.78+.18*sin(j*3)),angle)
        for j in range(39):
            a=math.tau*j/39+t*.1;d=135+((j*37)%360)+170*(1-fade)
            x=720+1.4*d*cos(a);y=406+.86*d*sin(a)+12*sin(j+3*t)
            n=4+j%6
            B(x,y,n,n,'ffdb66' if j%3 else 'ffac29',.42+.5*fade,j*7+t*120)
