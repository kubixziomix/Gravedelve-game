"""Dźwięki gry. Każda czynność ma kilka nagrań i nie powtarza dwa razy tego samego."""
import random
from math import sin
import unreal as u
G=u.GameplayStatics
TAKES={'Dig':5,'Toss':4,'Stone':5,'Ore':4,'Chop':5,'Fall':3,'Hay':4,'Rake':4,'Swing':4,'Slash':4,'Ready':3,
       'Jump':3,'Land':3,'Rope':4,'Hook':2,'Dodge':3,'Drink':2,'Heart':1,'Hurt':3,'Growl':3,'Flesh':4,
       'Perish':2,'Chest':2,'Portal':1,'Dead':1,'Level':1,'Perk':1,'Boost':1,'Hover':3,'Click':3,'Open':2,
       'Close':2,'Wear':3,'Coins':3,'Page':3,'Pick':3,'Deny':2,'Forge':2}
# Komunikaty, po których gra odmawia wykonania czynności.
REFUSALS=('Za mało','Brak','Najpierw','Przedmiot nie','Wymagany','Lina działa','Poza zasięgiem','Maksymalne','Plecak jest','Skarbiec jest','Nie można')
# Głośność wiatru. 1.0 to poziom sprzed 2027 roku, 0 wyłącza wiatr.
WIND=.34
WINDOWS=('pack','shop','depot','forge','gate','help')
class Sounds:
    def init_sounds(self):
        self.audio={k:[u.load_asset(f'/Game/Sounds/N_{k}_{i}') for i in range(n)] for k,n in TAKES.items()}
        self.played={};self.hovered=None;self.beat=0.;self.fallen=0.;self.drop=0.;self.pulled=0.
        self.beds={k:None for k in ('Wind','Cave')};self.bedlevel={k:0. for k in self.beds}
    def sound(self,name,vol=.3,spread=.05):
        takes=self.audio.get(name)
        if not takes or not self.s.volume:return
        last=self.played.get(name,-1)
        i=random.choice([j for j in range(len(takes)) if j!=last] or [0])
        self.played[name]=i
        if takes[i]:G.play_sound2d(self.pc,takes[i],vol*self.s.volume*.01,random.uniform(1-spread,1+spread))
    def menu_sounds(self,hit,click):
        """Najazd i kliknięcie. Skutek przycisku dopowiada sama czynność."""
        kind=hit[0] if hit else ''
        target=hit if kind and kind!='bag' else None
        if target!=self.hovered and target and not self.drag:self.sound('Hover',.09)
        self.hovered=target
        if not click or not target:return
        if kind in ('tab','page'):self.sound('Page',.24)
        elif kind in ('slot','gear'):self.sound('Pick',.2)
        elif kind in ('action','pagebutton','setting'):self.sound('Click',.2)
    def message_sound(self,msg):
        if msg.startswith('+') and 'złota' in msg:self.sound('Coins',.3)
        elif msg.startswith('Kupiono'):self.sound('Coins',.26);self.sound('Wear',.2)
        elif msg.startswith(('Wykuto','Wzmocniono')):self.sound('Forge',.34)
        elif msg.startswith('Przeniesiono'):self.sound('Wear',.24)
        elif msg.startswith('Zapisano'):self.sound('Page',.26)
        elif msg.startswith(REFUSALS):self.sound('Deny',.24)
    def body_sounds(self,dt):
        """Skok, lądowanie i bicie serca przy małym życiu."""
        move=self.p.character_movement;down=-self.p.get_velocity().z
        if move.movement_mode==u.MovementMode.MOVE_FALLING:
            if self.fallen==0. and down<-250:self.sound('Jump',.17)
            self.fallen+=dt;self.drop=max(self.drop,down)
        elif self.fallen:
            # Drobne osunięcia przy kopaniu nie są lądowaniem.
            if self.fallen>.28 and self.drop>180:self.sound('Land',min(.42,.13+self.drop/3800))
            self.fallen=0.;self.drop=0.
        s=self.s
        if 0<s.hp<s.maxhp*.3:
            self.beat-=dt
            if self.beat<=0:self.beat=.72+1.3*s.hp/s.maxhp;self.sound('Heart',.5,.01)
        else:self.beat=0.
    def ambience(self,dt):
        """Wiatr na powierzchni cichnie w wykopie. W krypcie słychać echo i krople."""
        depth=0.
        if not self.zone:
            p=self.p.get_actor_location();depth=min(1.,max(0.,(self.land.height(p.x,p.y)+60-p.z)/900))
        # Wolne podmuchy. Okresy się nie pokrywają, więc nie słychać powtórzeń.
        gust=WIND*(1+.10*sin(self.clock*.131)+.06*sin(self.clock*.047+1.7))
        want={'Wind':0. if self.zone else .15*gust*(1-.8*depth),'Cave':.2 if self.zone==2 else .1*depth}
        if self.menu in ('home','saves','settings','achievements'):want={'Wind':.07*gust,'Cave':0.}
        for k,c in self.beds.items():
            goal=want[k]*self.s.volume*.01
            now=self.bedlevel[k]+(goal-self.bedlevel[k])*min(1.,dt*.9)
            if abs(now-goal)<.0005:now=goal
            if c is None:
                if goal<=0:continue
                clip=u.load_asset(f'/Game/Sounds/N_{k}_0')
                c=self.beds[k]=(G.spawn_sound2d(self.pc,clip,1.,1.,0.,None,False,False) if clip else None) or False
                if c:c.set_volume_multiplier(.0001)
            if c and now!=self.bedlevel[k]:c.set_volume_multiplier(max(.0001,now))
            self.bedlevel[k]=now
