import unreal as u
from dk_soil import Soil
from dk_view import View
from dk_stroke import Stroke
from dk_debris import Debris
from dk_minerals import Minerals
from dk_grass import Grass
from dk_hay import Hay
from dk_border import Border
from dk_systems import Systems,PAGES
from dk_boons import Boons
from math import cos,sin
import math, random, json, os, traceback
from pathlib import Path
from dk_core import *
from dk_hud import HUD
from dk_controls import Controls
from dk_steps import Footsteps
from dk_sound import Sounds,WINDOWS
from dk_stroke import CONTACT
from dk_saves import Saves
V=u.Vector;R=u.Rotator;G=u.GameplayStatics
ROOT=Path(__file__).resolve().parents[2]
META=json.loads((Path(__file__).parent/'world.json').read_text(encoding='utf-8'))
FLOORS=[0,0,-12600]
LABELS={'depot':'Depozyt','shop':'Kupiec','forge':'Kuźnia','gate':'Brama','rift':'Krypta','escape':'Powrót'}

LANDS=['KOTLINA POPIOŁU','SZKARŁATNA MARCHIA','MGLISTE MOCZARY','DOLINA BEZ GWIAZD']
NKEYS=['One','Two','Three','Four','Five','Six']
def pos(a):
    p=a.get_actor_location();return (p.x,p.y,p.z)
def loc(a,xyz): a.set_actor_location(V(*xyz),False,True)
def distance(p,q):return math.hypot(q[0]-p[0],q[1]-p[1])
def turn(a,angle):a.set_actor_rotation(R(yaw=angle),True)
def bearing(p,q):return math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))
def wrap(a):return (a+180)%360-180
def key(n):
    k=u.Key();k.set_editor_property('key_name',n);return k
def load_art():
    return {n:u.load_asset('/Game/Art/'+n) for n in ['Clod','StrikeChip','StrikeSoil','StrikeShard','StrikeDust','StrikeStraw']+['Lode'+str(i) for i in range(3,10)]+['Ice','Pale','CoalFire','Wisp','Flame','Timber','Wine','Gravel','BlackFir','SilverFir','WindBirch','CopperOak']}
class Game(Systems,Controls,Footsteps,Sounds,Boons):
    def __init__(self,w,art,testing=False):
        self.w=w;self.pc=G.get_player_controller(w,0);self.p=self.pc.get_controlled_pawn()
        self.testing=testing;self.art=art
        if '-DKExtraHigh' in u.SystemLibrary.get_command_line().split():
            # Session only. Match the local engine's cinematic shadow and AA settings.
            for cmd in ('r.ShadowQuality 5','r.Shadow.CSM.MaxCascades 10','r.Shadow.MaxResolution 4096',
                        'r.Shadow.MaxCSMResolution 4096','r.Shadow.RadiusThreshold 0','r.TemporalAA.Quality 2',
                        'r.MaxAnisotropy 16','r.MotionBlurQuality 0','r.AmbientOcclusionMaxQuality 100',
                        'r.AmbientOcclusionLevels -1','r.ScreenPercentage 120'):
                u.SystemLibrary.execute_console_command(self.pc,cmd,self.pc)
            u.log('DK_QUALITY Extra High')
        self.saves=Saves(None if testing else ROOT/'Saved'/'SaveGames')
        self.s=self.saves.start()
        self.objects={}
        for cls in [u.StaticMeshActor,u.CameraActor,u.PointLight,u.DirectionalLight,u.ExponentialHeightFog]:
            for a in G.get_all_actors_of_class(w,cls):
                for tag in a.tags:
                    if str(tag).startswith('DK_'):self.objects[str(tag)[3:]]=a
        self.keys={n:key(n) for n in NKEYS+['LeftMouseButton','RightMouseButton','Tab','E','F','I','Q','M','A','D','W','S','H','G','X','V','Left','Right','Up','Down','MouseScrollUp','MouseScrollDown','LeftShift','RightShift','LeftControl','RightControl','P','R','Enter','SpaceBar','BackSpace']}
        self.init_sounds()
        self.past=set();self.held=set();self.pressed=set()
        self.menu='';self.sel=0;self.tab=0;self.rank=0
        self.zone=0;self.clock=0;self.swing=0;self.cd=0;self.immune=0;self.dodge=0;self.hurt=0
        self.focus='';self.threat=None;self.msg='';self.note=0;self.progress=0;self.label='';self.hint='';self.direction=''
        self.meta={k:dict(m) for k,m in META.items()};self.last_mouse=None;self.point=None;self.nodes={};self.enemies=[];self.rift=None;self.delay=0;self.drawtime=0;self.rot=0
        self.last_level=0;self.last_tool=-1;self.last_speed=0
        self.tool=self.objects['tool']
        self.camera=self.p.get_component_by_class(u.CameraComponent)
        self.pc.player_camera_manager.set_editor_property('view_pitch_min',-89.5)
        rule=u.AttachmentRule.KEEP_RELATIVE
        if self.camera:self.tool.attach_to_component(self.camera,'None',rule,rule,rule,False)
        for a in self.p.get_components_by_class(u.SkeletalMeshComponent):
            a.set_visibility(False,False)
        self.tool.set_actor_hidden_in_game(False)
        self.tool.static_mesh_component.set_visibility(True,True)
        for k in sorted(self.objects):
            if k.startswith('flora') and k[5:].isdigit():
                self.meta[k]=dict(kind='wood' if int(k[5:])<8 else 'grass',mesh='',zone=0)
        self.drag=None;self.init_steps();self.reset_boons();self.flash=0.
        self.veins=Minerals(self)
        capsule=self.p.get_component_by_class(u.CapsuleComponent)
        if capsule and capsule.get_scaled_capsule_radius()>32:capsule.set_capsule_radius(32,True)
        self.stroke=Stroke();self.debris=Debris(self)
        self.grass=Grass(self);self.hay=Hay(self);self.border=Border(self)
        self.soil=Soil(self)
        self.view=View(self)
        self.shaft();self.crypt();self.worldlevel();self.equip(self.s.tool,False)
        self.hud=HUD(self)
        if self.s.cuts and not self.s.checkpoint:self.travel(0,557,-524,-12)
        self.setup();self.start_menu()
        u.log('DK_READY  '+str(len(self.objects))+'  '+str(self.s.level))
    def say(self,msg,t=2.4):
        self.msg=msg;self.note=t;self.drawtime=0
        self.message_sound(msg)
    def hide(self,k,hide=True,physical=False):
        a=self.objects[k];a.set_actor_hidden_in_game(hide)
        if physical:a.set_actor_enable_collision(not hide)
    def mesh(self,k,n):
        c=self.objects[k].static_mesh_component
        if c.static_mesh!=self.art[n]:c.set_static_mesh(self.art[n])
    def size_hay(self,k,t):
        self.hay.show(k,t['hits'])
    def shaft(self):
        self.rift=self.s.rift
        if self.rift:loc(self.objects['rift'],self.rift)
        self.hide('rift',not self.rift)
    def crypt(self):
        self.enemies=[]
        for i in range(4):
            k='mob'+str(i);self.hide(k,False);self.hide('loot'+str(i));self.hide('signal'+str(i))
            x,y,z=META[k]['pos'];loc(self.objects[k],(x,y,z))
            total=round([64,85,110,271][i]*self.s.danger*(1+.043*(self.s.depth-1)))
            self.enemies.append(dict(id=i,hp=total,max=total,p=[x,y,z],wind=0,cd=.75,opened=False,dead=False,aggro=False))
    def worldlevel(self,gained=False):
        s=self.s
        self.last_level=s.level
        self.pc.reset_ignore_move_input()
        for i in range(9):self.hide('sigil'+str(i),i>=s.level-1)
        biome=(s.stage-1)%4
        for j,(k,t) in enumerate(self.nodes.items()):
            if t['kind']=='wood':
                # Occasional seasonal change; trees retain their positions within a run.
                variant=(j+s.level//4+biome)%8
                self.mesh(k,['CopperOak','BlackFir','WindBirch','SilverFir'][biome] if variant==1 else self.meta[k]['mesh'])
        if hasattr(self,'sunlight'):self.daylight()
        # Awans przyspiesza odrastanie. Wczytanie zapisu nie może go skracać.
        for k,t in self.nodes.items():
            if gained and t['zone']==0 and t['cool']>0 and t['kind']=='wood':
                t['cool']=s.trees[k]=max(1,t['cool']*.45)
        for e in self.enemies:
            if e['hp']>0:
                q=round([64,85,110,271][e['id']]*s.danger*(1+.043*(s.depth-1)))
                e['hp']=math.ceil(e['hp']*q/e['max']);e['max']=q
    def grip(self,i):
        return 'Pilgrim'+('Fist' if i else 'Palm')+str(1+equipped_style(self.s,0))
    def equip(self,i,remember=True):
        s=self.s
        if i and not s.tools[i]:
            if remember:self.say('Brak narzędzia   •   '+TOOLS[i],1.2)
            return
        if self.stroke.tool!=i or not self.stroke.hit:
            self.stroke.clear();self.debris.drop()
        s.tool=i
        self.held_model=self.grip(i)
        self.view.refresh()
        self.view.phase=0.
        if remember and self.last_tool!=i:self.sound('Ready',.2)
        self.last_tool=i;self.progress=0;self.grab=None;self.swing=.17
        if remember:s.save()
    def open(self,menu):
        self.drag=None;self.reset_steps()
        self.release_cursor();self.grab=None
        if menu=='level':self.level_time=self.clock
        self.sel=0;self.tab=0;self.rank=0;self.note=0;self.drawtime=0
        if menu in WINDOWS:self.sound('Open',.26)
        elif not menu and self.menu in WINDOWS:self.sound('Close',.24)
        self.hovered=None
        self.menu=menu;self.progress=0
        if not self.stroke.hit:self.stroke.clear()
        if menu=='shop':self.sel=self.first_offer()
        if menu:self.veins.highlight()
        self.last_mouse=None
        self.pc.show_mouse_cursor=bool(menu)
        if menu:
            u.WidgetLibrary.set_input_mode_game_and_ui_ex(self.pc,hide_cursor_during_capture=False)
        else:
            u.WidgetLibrary.set_input_mode_game_only(self.pc)
        if self.last_tool!=self.s.tool or self.held_model!=self.grip(self.s.tool):self.equip(self.s.tool,False)
        self.pc.reset_ignore_move_input();self.pc.reset_ignore_look_input()
        if menu:
            if menu=='level':self.sound('Level',.34,0.)
            if menu=='dead':self.sound('Dead',.45,0.)
            self.pc.set_ignore_move_input(True);self.pc.set_ignore_look_input(True)
            self.p.character_movement.stop_movement_immediately()
            self.hurt=0
            if menu=='depot':
                self.s.flasks=3 if self.s.tools[5] else 0;self.s.hp=self.s.maxhp;self.s.save()
    def travel(self,zone,x=0,y=0,yaw=0):
        self.reset_steps()
        self.sound('Portal',.3,.02)
        self.pulling.clear();self.zone=zone;self.focus='';self.progress=0;self.threat=None;self.immune=1.3
        self.stroke.clear();self.debris.clear()
        self.p.character_movement.stop_movement_immediately()
        loc(self.p,(x,y,(self.land.height(x,y) if zone==0 else FLOORS[zone])+114));self.pc.set_control_rotation(R(yaw=yaw))
        self.pc.reset_ignore_move_input();self.pc.reset_ignore_look_input()
        if zone==2:self.equip(5,False)
        self.daylight()
        self.note=0
    def events(self):
        h={k for k,v in self.keys.items() if self.pc.is_input_key_down(v)}
        self.pressed=(h-self.past)|{k for k,v in self.keys.items() if self.pc.was_input_key_just_pressed(v)}
        self.past=h;self.held=h
    def menus(self):
        s=self.s;keys=self.pressed;m=self.menu
        click='LeftMouseButton' in keys
        hit=self.hud.pointer()
        self.menu_sounds(hit,click)
        if self.drag_update(hit):return
        if hit:
            typ,i=hit
            if typ=='pagebutton' and (click or self.last_mouse!=self.hud.coords()):self.sel=i
            if click:
                if typ in ('slot','gear'):self.select_item(typ,i)
                if typ=='close':keys.add('X')
                if typ=='pagebutton':keys.add('E')
                if typ=='setting':self.sel,cmd=i;keys.add(cmd)
                if typ=='action':keys.add(i)
                if typ=='page' and s.items and ((m=='pack' and self.tab==0) or (m=='shop' and self.tab==1)):
                    pages=(len(s.items)+17)//18
                    self.sel=((self.sel//18+i)%pages)*18
                if typ=='perk':keys.add(NKEYS[i])
                if typ=='tab':
                    self.tab=i;self.sel=0;self.note=0
                    if m=='shop' and not i:self.sel=self.first_offer()
        self.last_mouse=self.hud.coords()
        if m in PAGES:self.page_input(keys);return
        if m=='level':
            for j,k in enumerate(NKEYS[:3]):
                if k in keys:
                    self.sound('Perk',.3,0.)
                    bonus=s.pick(j);self.worldlevel(True);self.open('level' if s.pending else '')
                    self.say(f'Poziom {s.level}     •     '+bonus)
                    break
            return
        if m=='dead':
            if 'E' in keys:self.open('');self.travel(0,557,-524,-12)
            return
        if 'X' in keys or 'M' in keys or 'I' in keys:self.open('');return
        dx=int(bool(keys&{'D','Right'}))-int(bool(keys&{'A','Left'}))
        dy=int(bool(keys&{'S','Down'}))-int(bool(keys&{'W','Up'}))
        if 'MouseScrollDown' in keys:dy=1
        if 'MouseScrollUp' in keys:dy=-1
        if m=='pack':
            if 'Tab' in keys or 'Q' in keys:self.tab=(self.tab+1)%4;self.sel=0;self.sound('Page',.24)
            if self.tab==0 and s.items:
                self.sel=(self.sel+6*dy+dx)%len(s.items)
                if 'E' in keys:
                    if s.wear(self.sel):self.sound('Wear',.3)
                elif 'V' in keys:self.sale()
            elif self.tab==1:self.sel=(self.sel+6*dy+dx)%11
            elif self.tab==3:self.sel=(self.sel+6*dy+dx)%len(GIFTS)
        elif m=='depot':
            self.sel=(self.sel+dy+dx)%11
            for i,k in enumerate(['One','Two','Three','E','V']):
                if k in keys:self.say(s.deposit(i,self.sel));break
        elif m=='shop':self.merchant(keys,dx,dy)
        elif m=='forge':
            if 'Q' in keys:self.tab=1-self.tab;self.sel=0;self.sound('Page',.24)
            self.sel=(self.sel+dy)%13;self.rank=(self.rank+dx)%7
            if 'E' in keys:self.say(s.craft(self.sel,self.rank,self.tab==1))
        elif m=='gate' and 'E' in keys:
            if s.ascend():
                self.open('');self.soil.restore();self.shaft();self.crypt();self.worldlevel();self.travel(0)
                for k,t in self.nodes.items():
                    t['hits']=0;t['cool']=0;self.hide(k,False,True)
                    if t['k']==0:self.size_hay(k,t)
                self.say('Etap '+str(s.stage)+'    •    '+LANDS[(s.stage-1)%4],4)
            else:self.say('Brakuje ofiary lub zwycięstwa nad królem')
    def target(self,p,yaw):
        found='';best=1e5
        def tryit(k,q,range_,cone=36):
            nonlocal found,best
            d=distance(p,q)
            if d>range_ or abs(q[2]+95-p[2])>174:return
            ang=abs(wrap(bearing(p,q)-yaw))
            if ang>cone and d>84:return
            score=d*.27+ang*3.1
            if score<best:found=k;best=score
        aimed=''
        if not self.zone:
            self.veins.update(p)
            aimed=self.veins.aim()
        for k in LABELS:
            if k=='rift':
                if self.rift and self.zone==0 and math.dist(p,self.rift)<330 and (self.s.tool not in (1,2) or 'E' in self.pressed or 'LeftMouseButton' not in self.held):
                    found='rift';best=-1
            elif META[k]['zone']==self.zone:tryit(k,META[k]['pos'],327)
        if self.zone==2:
            for e in self.enemies:
                if e['dead'] and not e['opened']:tryit('loot'+str(e['id']),e['p'],280)
        elif aimed and not (found=='rift' and 'E' in self.pressed):
            found=aimed
        elif self.s.tool in (1,2) or 'F' in self.pressed:
            self.point=self.soil.trace()
            if self.point and (not found or wrap(self.pc.get_control_rotation().pitch)< -45) and found!='rift':
                found='dirt' if self.point[2]>self.land.height(*self.point[:2])-285 else 'stone'
        self.veins.highlight(aimed if aimed==found else '')
        if self.focus!=found:self.progress=0;self.grab=None
        self.focus=found
        return found
    def interact(self,k):
        if k in ('shop','forge','depot','gate'):self.open(k)
        elif k=='escape':self.travel(0,557,-524,-12)
        elif k=='rift':
            if not self.s.tools[5]:self.say('Wymagany miecz');return
            self.crypt();self.rift=None;self.s.rift=None;self.hide('rift');self.s.dug=0;self.s.save();self.travel(2)
        elif k.startswith('loot'):
            i=int(k[-1]);e=self.enemies[i]
            if not e['opened']:
                e['opened']=True;self.hide(k)
                self.sound('Chest',.4)
                self.say(self.s.treasure(i==3),4);self.s.hp=min(self.s.maxhp,self.s.hp+20);self.s.save()
    def cancel_windup(self):
        if not self.stroke.hit:self.stroke.clear()
    def take(self,k,dt):
        s=self.s;t=self.nodes.get(k)
        mineral=self.veins.active.get(k)
        i=mineral[1] if mineral else t['k'] if t else 2 if k=='dirt' else 10
        need=2 if mineral else {0:4 if s.tools[4] else 0,1:3,2:1,10:2}[i]
        if 'F' in self.pressed:self.equip(need)
        valid=s.tool==need or (i==0 and s.tool==0)
        self.label=NAMES[i] if i else 'Siano   '+str(100-t['hits'])+'/100'
        self.hint='' if valid else ('F  ' if s.tools[need] else '')+TOOLS[need]
        if k in self.pulling:self.progress=0;self.cancel_windup();return
        if s.load+WT[i]>s.limit:
            self.hint='Pełny plecak';self.progress=0;self.cancel_windup();return
        bare=i==0 and s.tool==0
        if bare and 'LeftMouseButton' in self.pressed:self.grab=k
        active=self.grab==k if bare else 'LeftMouseButton' in (self.held|self.pressed)
        if not active or not valid or (t and t['cool']>0):
            self.progress=0;self.grab=None;self.cancel_windup();return
        if self.stroke.hit:return
        if i==0:
            self.cancel_windup()
            self.progress+=dt/s.duration(i)
            phase=min(1.,self.progress)
            self.swing=math.sin(phase*math.pi)**2 if bare else phase*phase*(3-2*phase)
            if self.progress<1:return
            self.progress=0;self.grab=None;self.swing=0. if bare else 1.
        else:
            self.swing=0.
            before=self.stroke.t if (self.stroke.target,self.stroke.tool)==(k,need) else 0.
            landed=self.stroke.advance(k,need,dt,s.duration(i)/(3 if i==1 else self.pace(i)))
            # Świst słychać tuż przed trafieniem, gdy narzędzie nabiera prędkości.
            if before<CONTACT[need]*.62<=self.stroke.t:self.sound('Swing',.13)
            if not landed:return
        impact=self.point;times=1
        if mineral:
            x,y,z=pos(self.objects[k])
            uid=mineral[0];pieces=self.veins.mine(k)
            if not pieces:return
            self.vein(i,uid,(x,y,z))
            if self.rush:self.rush_left=2.5
        elif t:
            x,y,z=t['p']
            if i==0:
                t['hits']+=1;times=self.reap(t);s.hay[k]=t['hits'];self.hay.harvest(k,t['hits'],impact or (x,y,z+70))
                if t['hits']>=100:t['cool']=75;self.hide(k,True,True)
            else:
                t['hits']+=1
                self.debris.impact(i,impact or (x,y,z+96))
                self.sound('Chop',.38)
                if t['hits']<3:return
                t['cool']=s.trees[k]=self.regrowth()
                self.debris.fell(k);self.topple(k)
        else:
            x,y,z=self.point
            self.blast=bool(s.gifts[BLAST]) and self.digs%5==4
            if not self.soil.cut(self.point):return
            times=self.dug(i,self.point);self.blast=False
            self.stroke.loaded=i==2
            s.depth=max(1,int((self.land.height(x,y)-z)/185)+1);s.high=max(s.high,s.depth)
        got,msg=(pieces,NAMES[i]) if mineral else s.harvest(i,times)
        self.popup(i,got,s.last_gain)
        if "•" in msg:self.say(msg,3.8)
        if i!=1:
            self.sound(('Hay' if bare else 'Rake') if i==0 else 'Dig' if i==2 else 'Ore' if mineral else 'Stone',.24 if i==0 else .36)
            self.debris.impact(i,impact or (x,y,z+70))
        if i==10 and (random.random()<.085 or s.dug>=16):
            self.rift=[x,y,z-150];s.rift=self.rift;s.dug=0
            loc(self.objects['rift'],self.rift);self.hide('rift',False);s.save()
            self.say(msg+'   •   Krypta',3.2)
        if s.pending:
            self.open('level')
            if '•' in msg:self.say(msg,3.8)
    def combat(self,p,yaw,dt):
        s=self.s;self.threat=None;nearest=99999
        if 'RightMouseButton' in self.pressed and self.dodge<=0:
            self.dodge=.91;self.immune=.39;self.dodged=.45;self.sound('Dodge',.26)
            angle=yaw+(90 if 'D' in self.held else -90 if 'A' in self.held else 180)
            t=math.radians(angle)
            self.p.launch_character(V(680*cos(t),680*sin(t),132),True,True)
        attack='LeftMouseButton' in self.held and self.cd<=0 and s.tools[5]>0
        if attack:
            self.sound('Slash',.3)
            if s.tool!=5:self.equip(5,False)
            self.cd=max(.21,.49/(s.factor(9)));self.swing=1
        for e in self.enemies:
            if e['dead']:continue
            i=e['id'];boss=i==3;m=self.objects['mob'+str(i)];q=e['p'];d=distance(p,q)
            if boss and not all(j['dead'] for j in self.enemies[:3]):
                if d<650:self.say('Króla chroni pieczęć. Zabij pozostałych pokutników.',1)
                continue
            reach=[220,276,237,309][i]
            if d<nearest and d<676:nearest=d;self.threat=e
            if d<750:e['aggro']=True
            if not e['aggro']:continue
            turn(m,bearing(q,p))
            if attack and d<(310 if boss else 271) and (d<91 or abs(wrap(bearing(p,q)-yaw))<57):
                dmg=s.attack
                if random.random()<s.crit:dmg=int(dmg*1.75*s.factor(19))
                self.sound('Flesh',.36);self.debris.impact(10,(q[0],q[1],q[2]+143))
                if self.wound(e,dmg):continue
            e['cd']-=dt
            cue='signal'+str(i)
            if e['wind']>0:
                e['wind']-=dt
                loc(self.objects[cue],(q[0],q[1],q[2]+(436 if boss else 239)+27*math.sin(11*self.clock)))
                if e['wind']<=0:
                    self.hide(cue);e['cd']=[1.49,1.66,1.78,1.17][i]
                    if d<reach and self.immune>0:
                        self.spikes(p)
                        if e['dead']:continue
                    elif d<reach:
                        loss=max(3,round([16,18,21,29][i]*s.danger**.70*(1-s.guard)))
                        s.hp-=loss;self.hurt=.68;self.immune=.23;self.sound('Hurt',.48)
                        if s.hp<=0 and s.rescue():
                            self.immune=2.2;self.sound('Boost',.4,0.);self.say('Druga szansa   •   wstajesz, ale plecak przepadł',3.4)
                        elif s.hp<=0:
                            s.die();self.soil.restore();self.worldlevel();self.shaft();self.crypt()
                            self.open('dead');return
                        s.save()
            elif d<[155,202,162,207][i]:
                if e['cd']<=0:e['wind']=[.65,.71,.85,.78][i];self.hide(cue,False);self.sound('Growl',.3,.1)
            else:
                stride=dt*[139,130,116,161][i]*min(1.7,1+.013*s.level)
                q[0]+=(p[0]-q[0])/d*stride;q[1]+=(p[1]-q[1])/d*stride
            stagger=9*math.sin(self.clock*8+i) if d>180 else 0
            pitch=15 if e['wind']>.15 else -21 if e['cd']>1.07 and d<245 else 0
            m.set_actor_rotation(R(pitch=pitch,roll=stagger*.46,yaw=bearing(q,p)),True)
            loc(m,[q[0],q[1],q[2]+abs(stagger)])
    def update_tool(self,dt):
        if self.held_model!=self.grip(self.s.tool):self.equip(self.s.tool,False)
        self.swing=max(0,self.swing-dt*3.1)
        self.view.update(dt)
    def tick(self,dt):
        dt=max(.001,min(dt,.081))
        self.clock+=dt;self.note-=dt;self.hurt=max(0,self.hurt-dt)
        self.flash=max(0.,self.flash-dt);self.cd-=dt;self.dodge-=dt;self.immune-=dt;self.drawtime-=dt
        self.events();self.ambience(dt);self.grass.step()
        s=self.s;keys=self.pressed
        if self.menu:
            if self.menu in PAGES:self.title_motion()
            self.menus()
            self.soil.cache.step()
        else:
            self.gameplay_time(dt)
            if 'R' in keys:self.climb()
            if self.rope:
                self.rope_step(dt)
                self.view.update(dt)
                if self.drawtime<=0:self.hud.render();self.drawtime=.035
                return
            for j,k in enumerate(NKEYS):
                if k in keys:
                    self.equip(j)
                    break
            else:
                step=int('MouseScrollDown' in keys)-int('MouseScrollUp' in keys)
                if step and not self.xpcursor:self.scroll_tool(step)
            if 'P' in keys:self.record();self.start_menu()
            elif 'I' in keys or 'Tab' in keys:self.open('pack')
            elif 'M' in keys:self.open('help')
            elif 'G' in keys:
                p=pos(self.p)
                if not self.zone and p[2]<=self.land.height(*p[:2])+70:self.climb()
                else:self.travel(0,557,-524,-12)
            elif 'H' in keys and s.flasks and s.hp<s.maxhp:
                s.flasks-=1;s.hp=min(s.maxhp,s.hp+int(s.maxhp*.45));s.save()
                self.sound('Drink',.34);self.say('Żar przywraca siły')
            if not self.menu and not self.rope:self.play(dt)
        if self.drawtime<=0 or keys or self.drag:
            self.hud.render();self.drawtime=.032 if self.menu in ('','level') else .056
    def play(self,dt):
        p=pos(self.p);yaw=self.pc.get_control_rotation().yaw
        if (self.zone==0 and (abs(p[0])>8030 or abs(p[1])>8030 or p[2]<-9450)) or p[2]<-12950:
            self.travel(0,557,-524,-12);return
        for k,t in self.nodes.items():
            if t['cool']>0:
                t['cool']-=dt
                if t['kind']=='wood':
                    if t['cool']>0:self.s.trees[k]=t['cool']
                    else:self.s.trees.pop(k,None)
                if t['cool']<=0 and k not in self.soil.removed:
                    self.hide(k,False,True)
                    t['hits']=0
                    if t['k']==0:self.s.hay[k]=0;self.s.hay_side.pop(k,None);self.size_hay(k,t);self.s.save()
        self.debris.step(dt);self.hay.step(dt);self.boons(dt,p)
        if self.menu:return
        self.stroke.recover(dt)
        self.walk_sound(p,dt);self.body_sounds(dt)

        loc(self.objects['lantern'],(p[0],p[1],p[2]+109))
        self.hint="";self.label="";self.threat=None
        k=self.target(p,yaw)
        if self.xpcursor or not k or (k not in self.nodes and k not in self.veins.active and k not in ('stone','dirt')):
            self.cancel_windup()
        if self.xpcursor:self.grab=None;self.progress=0
        elif k in self.nodes or k in self.veins.active or k in ('stone','dirt'):self.take(k,dt)
        elif k:
            self.label='Skrzynia' if k.startswith('loot') else LABELS.get(k,'Odkopane przejście')
            self.hint='E'
            if 'E' in self.pressed:self.interact(k)
        if self.zone==2 and not self.menu:self.combat(pos(self.p),yaw,dt)
        self.update_tool(dt)
        self.debris.scoop()

