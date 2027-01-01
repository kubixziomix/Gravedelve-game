import unreal as u
import math
from math import sin,cos,pi
import dk_light
from dk_sky import Sky
from dk_core import *
V=u.Vector;R=u.Rotator
PAGES=('home','settings','achievements','saves')
def point(a):
    p=a.get_actor_location()
    return [p.x,p.y,p.z]
def move(a,p):a.set_actor_location(V(*p),False,True)
def sat(f):return min(1,max(0,f))
class Systems:
    def setup(self):
        self.pop=[];self.xpcursor=False;self.grab=None;self.sprint=False;self.sprint_lock=False
        self.rope=[];self.ropecount=0;self.tide=0;self.savein=5;self.level_time=-10
        self.lightin=0;self.cine=self.objects['cine3'];self.settings_from='home'
        self.cine.get_component_by_class(u.CameraComponent).set_mobility(u.ComponentMobility.MOVABLE)
        self.sky=Sky(self)
        self.sunlight=self.objects['sun'].get_component_by_class(u.DirectionalLightComponent)
        self.mist=self.objects['fog'].get_component_by_class(u.ExponentialHeightFogComponent)
        self.embers=[self.objects['ember'+str(i)].get_component_by_class(u.PointLightComponent) for i in range(4)]
        move(self.objects['BGHero'],(38445,-224,15))
        self.objects['BGHero'].set_actor_rotation(R(yaw=-6),True)
        for j,q in enumerate(((38480,-84,146),(38540,-447,148),(38656,-231,303),(38890,-315,187))):move(self.objects['ember'+str(j)],q)
        # Księżyc w menu: ta sama miękka smuga co na niebie. Środek siatki leży poza aktorem.
        moon=self.objects['BGVotiveMoon'];f=1.9;moon.set_actor_scale3d(V(f,f,f))
        move(moon,(38000+1750*(1-f),-546*(1-f),652*(1-f)));moon.static_mesh_component.set_material(0,u.load_asset('/Game/Kraina/M_Ksiezyc'))
        dk_light.configure(self)
        self.daylight()
        self.restore_position()
    def restore_position(self):
        if self.s.checkpoint:
            x,y,z,yaw,pitch=self.s.checkpoint
            if max(abs(x),abs(y))<8020 and z>-9400:
                move(self.p,(x,y,z+6));self.pc.set_control_rotation(R(yaw=yaw,pitch=pitch))
    def record(self):
        s=self.s
        if not self.zone and not self.rope:
            r=self.pc.get_control_rotation()
            s.checkpoint=point(self.p)+[r.yaw,r.pitch]
        s.save()
    def start_menu(self):
        self.grab=None;self.release_cursor()
        self.open('home');self.pc.set_view_target_with_blend(self.cine,0)
        self.view.visibility(menu=True)
        # Scena tytułowa ma własne tło i mgłę.
        self.hide('dome');self.border.visible(False);self.mist.set_editor_property('fog_cutoff_distance',0.)
        self.mist.set_start_distance(260);self.mist.set_fog_density(.092)
        self.mist.set_fog_inscattering_color(u.LinearColor(.08,.11,.235,1))
        self.sunlight.set_light_color(u.LinearColor(.24,.39,.86,1))
        self.sunlight.set_intensity(1.45)
        self.title_motion()
    def title_motion(self):
        t=self.clock
        move(self.cine,(37940+32*sin(.24*t),-236+34*sin(.21*t),123+8*cos(.29*t)))
        self.cine.set_actor_rotation(R(pitch=5.5+.7*sin(.22*t),yaw=-1.85*sin(.21*t)-21),True)
        for i,c in enumerate(self.embers):
            c.set_intensity([133,175,231,141][i]*(1+.17*sin(7*t+i)+.1*sin(17*t+i)))
        move(self.objects['BGDust'],(38000,28*cos(.32*t),48*sin(.29*t)))
    def resume(self):
        self.pc.set_view_target_with_blend(self.p,0)
        self.view.update(0.)
        self.open('level' if self.s.pending else '')
        self.daylight()
    def load_character(self,state):
        # Keep the existing lights, HUD and component pool. Drop all transient effects.
        self.s=state
        self.zone=0;self.immune=1.3;self.hurt=0;self.cd=0;self.dodge=0
        self.focus='';self.label='';self.hint='';self.threat=None;self.point=None
        self.swing=0;self.progress=0;self.rope=[];self.ropecount=0
        self.sprint=False;self.sprint_lock=False;self.last_speed=0;self.savein=5
        self.pop.clear();self.note=0;self.msg='';self.rank=0
        self.stroke.clear();self.debris.clear(trees=True)
        for n in range(68):self.hide('line'+str(n))
        self.p.character_movement.stop_movement_immediately()
        self.p.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
        self.reset_boons()
        self.soil.restore();self.shaft();self.crypt();self.worldlevel()
        self.equip(state.tool,False)
        move(self.p,(0,0,110));self.pc.set_control_rotation(R(yaw=0))
        self.restore_position()
        self.camera.set_field_of_view(float(state.fov))
        self.resume()
    def choose_save(self,keys):
        db=self.saves
        if keys&{'X','P','BackSpace'}:self.open('home');return
        flip=int(bool(keys&{'Right','D','MouseScrollDown'}))-int(bool(keys&{'Left','A','MouseScrollUp'}))
        if flip:
            db.page=(db.page+flip)%db.pages;self.sel=0
        rows=db.visible
        if not rows:return
        self.sel=(self.sel+int(bool(keys&{'S','Down'}))-int(bool(keys&{'W','Up'})))%len(rows)
        if keys&{'Enter','E','SpaceBar'}:
            try:state=db.switch(rows[self.sel][0])
            except (OSError,ValueError,TypeError,KeyError,IndexError):
                self.say('Nie można wczytać zapisu');return
            self.load_character(state)
    def page_input(self,keys):
        s=self.s;m=self.menu
        if m=='saves':self.choose_save(keys);return
        if m=='achievements':
            if keys&{'E','Enter','X','P','BackSpace'}:self.open('home')
            return
        if keys&{'X','P','BackSpace'}:
            if m=='settings':self.open('home')
            else:self.resume()
            return
        count=6
        step=int(bool(keys&{'S','Down'}))-int(bool(keys&{'W','Up'}))
        self.sel=(self.sel+step)%count
        accept=bool(keys&{'E','Enter','SpaceBar'})
        if m=='home':
            if not accept:return
            if self.sel==0:self.resume()
            elif self.sel==1:
                try:state=self.saves.fresh(s)
                except OSError:self.say('Nie można utworzyć zapisu');return
                self.load_character(state)
            elif self.sel==2:
                s.save();self.saves.select(self.saves.slot);self.say('Zapisano grę',2)
            elif self.sel==3:
                self.saves.scan();self.open('saves')
            else:self.open('settings' if self.sel==4 else 'achievements')
        else:
            d=1 if accept or keys&{'Right','D'} else -1 if keys&{'Left','A'} else 0
            if not d:return
            i=self.sel
            if i==0:s.volume=(s.volume+10*d)%110
            if i==1:
                s.foot_volume=max(0,min(100,s.foot_volume+10*d))
                if s.foot_volume and s.volume:u.GameplayStatics.play_sound2d(self.pc,self.steps[0][0][0],.2*s.volume*s.foot_volume*.0001,.98)
            if i==2:s.fov=75+((s.fov-75+5*d)%40)
            if i==3:s.sprint_toggle=not s.sprint_toggle;self.sprint_lock=False
            if i==4:s.compass=not s.compass
            if i==5:self.open('home')
            s.save()
            if i!=1:self.sound('Click',.2)
    def daylight(self):
        s=self.s;self.lightin=.25
        angle=(s.day-6)*pi/12
        h=sin(angle);sun=sat((h+.12)*3.1)
        dusk=sat(1-abs(h)*4);out=not self.zone
        suncol=(.51+.49*sun,.65+.29*sun-.43*dusk,1-.21*sun-.52*dusk)
        self.sunlight.set_intensity(1.63+sun*4.57)
        self.sunlight.set_light_color(u.LinearColor(*suncol,1))
        self.objects['sun'].set_actor_rotation(R(pitch=-18-47*abs(h),yaw=(s.day*15+7*s.level)%360),True)
        light=u.MathLibrary.get_forward_vector(self.objects['sun'].get_actor_rotation())
        hor,glow=self.sky.update(h,sun,light)
        self.hide('dome',not out);self.border.visible(out);self.border.light(.10+.82*sun+.12*glow)
        # Kopuła nieba leży za zasięgiem mgły, góry przed nim.
        self.mist.set_editor_property('fog_cutoff_distance',34000. if out else 0.)
        self.mist.set_fog_density(.015+.0006*(s.level%5)+.004*(1-sun) if out else .055)
        self.mist.set_start_distance(3000 if out else 300)
        self.mist.set_fog_height_falloff(.27)
        tint=[(.07,.1,.18),(.22,.07,.045),(.035,.18,.13),(.143,.055,.24)][(s.stage-1)%4]
        k=.9-.55*glow
        self.mist.set_fog_inscattering_color(u.LinearColor(*[q*k*.88+t*.12*(.35+.65*sun) for q,t in zip(hor,tint)],1) if out else
            u.LinearColor(tint[0]+.43*sun+.17*dusk,tint[1]+.51*sun,tint[2]+.55*sun,1))
    def release_cursor(self):
        if self.xpcursor:
            self.pc.show_mouse_cursor=False
            u.WidgetLibrary.set_input_mode_game_only(self.pc)
            self.pc.reset_ignore_look_input();self.xpcursor=False
    def gameplay_time(self,dt):
        s=self.s
        if self.held&{'LeftControl','RightControl'}:
            if not self.xpcursor:
                self.xpcursor=True;self.pc.show_mouse_cursor=True
                u.WidgetLibrary.set_input_mode_game_and_ui_ex(self.pc);self.pc.set_ignore_look_input(True)
        else:self.release_cursor()
        label=s.tick_time(dt)
        if label:
            self.say(label+'   +'+str(round((s.boostmult(s.boost)-1)*100))+'%   /   '+str(int(s.remaining))+' s')
            self.sound('Boost',.32,0.)
        self.lightin-=dt;self.savein-=dt
        if self.lightin<=0:self.daylight()
        if self.savein<=0 and self.progress<.72:self.record();self.savein=5
        if self.pressed&{'LeftShift','RightShift'}:self.sprint_lock=not self.sprint_lock
        self.sprint=self.sprint_lock if s.sprint_toggle else bool(self.held&{'LeftShift','RightShift'})
        speed=round(s.speed*(1.68 if self.sprint else 1)*s.boostmult(2)*s.slowdown)
        if self.last_speed!=speed:
            self.p.character_movement.max_walk_speed=speed;self.last_speed=speed
        if self.camera:
            fov=s.fov+(6 if self.sprint and self.p.get_velocity().length()>s.speed*.7 else 0)
            self.camera.set_field_of_view(self.camera.field_of_view+(fov-self.camera.field_of_view)*min(1,dt*9))
    def popup(self,k,n,xp):
        self.pop.append((self.clock,k,n,xp));self.pop=self.pop[-4:]
    def setline(self,index,a,b):
        x,y,z=[t-f for f,t in zip(a,b)]
        l=math.dist(a,b)
        ob=self.objects['line'+str(index)]
        move(ob,a);ob.set_actor_scale3d(V(l/100,1,1))
        ob.set_actor_rotation(R(pitch=math.degrees(math.atan2(z,math.hypot(x,y))),yaw=math.degrees(math.atan2(y,x))),True)
        ob.set_actor_hidden_in_game(False)
    def climb(self):
        if self.rope:self.stoprope(False);return
        here=point(self.p)
        if self.zone or here[2]>self.land.height(*here[:2])+70:
            self.say('Lina działa w wykopie',1.4);return
        path=self.soil.path(here)
        if not path:self.say('Brak punktu zaczepienia',1.5);return
        self.stroke.clear();self.debris.clear()
        self.rope=path;self.grab=None;self.pulled=.3;self.sound('Hook',.34)
        self.p.character_movement.stop_movement_immediately()
        self.p.character_movement.set_movement_mode(u.MovementMode.MOVE_FLYING)
        self.pc.set_ignore_move_input(True)
        self.view.visibility(rope=True)
        self.ropeyaw=self.pc.get_control_rotation().yaw
        # Kierunek liny jest niezależny od swobodnego rozglądania się.
        self.rope_step(.001)
    def stoprope(self,success):
        self.rope=[]
        for i in range(self.ropecount):self.hide('line'+str(i))
        self.ropecount=0
        self.p.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
        self.pc.reset_ignore_move_input();self.view.visibility()
        if success:self.s.climbs+=1;self.record();self.sound('Ready',.24)
    def rope_step(self,dt):
        a=point(self.p);remain=dt*495;self.pulled-=dt
        if self.pulled<=0:self.pulled=.46;self.sound('Rope',.26)
        while self.rope and remain>0:
            b=self.rope[0];d=math.dist(a,b)
            if d<=remain:a=self.rope.pop(0);remain-=d
            else:a=[x+(y-x)*remain/d for x,y in zip(a,b)];remain=0
        move(self.p,a)
        if not self.rope:self.stoprope(True);return
        t=math.radians(self.ropeyaw)
        pts=[a]+self.rope[:68]
        pts=[[x+43*cos(t)-14*sin(t),y+43*sin(t)+14*cos(t),z+15] for x,y,z in pts]
        for j in range(len(pts)-1):self.setline(j,pts[j],pts[j+1])
        for j in range(len(pts)-1,self.ropecount):self.hide('line'+str(j))
        self.ropecount=len(pts)-1
        move(self.objects['lantern'],(a[0],a[1],a[2]+119))
