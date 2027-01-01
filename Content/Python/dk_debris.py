"""Odpryski i przewracanie drzew. Stała pula obiektów mapy, bez kolizji."""
import math,random
import unreal as u
from dk_stroke import RELEASE
V=u.Vector
R=u.Rotator
class Debris:
    def __init__(self,g):
        self.g=g
        self.rng=random.Random()
        self.pool=['fx'+str(i) for i in range(14)]
        self.live={}
        self.falling={}
        self.carry=[]
        for k in self.pool:
            a=g.objects[k];a.set_actor_enable_collision(False)
            a.static_mesh_component.set_cast_shadow(False)
            g.hide(k)
    def drop(self):
        for k in self.carry:self.g.hide(k)
        self.carry.clear()
    def clear(self,trees=False):
        self.drop()
        for k in self.live:self.g.hide(k)
        self.live.clear()
        if trees:
            for k,(_,rot,_) in self.falling.items():
                self.g.objects[k].set_actor_rotation(rot,True)
            self.falling.clear()
    def particle(self,k,model,p,velocity,size,life):
        g=self.g;a=g.objects[k]
        g.mesh(k,'Strike'+model)
        a.set_actor_location(p,False,True)
        a.set_actor_scale3d(V(size,size,size))
        spin=self.rng.uniform(-560,560)
        a.set_actor_rotation(R(pitch=spin,yaw=spin*.7),True)
        g.hide(k,False)
        self.live[k]=(p,velocity,size,life,spin,model=='Dust',0.)
    def impact(self,i,point):
        g=self.g
        self.clear()
        rand=self.rng.uniform
        origin=V(*point)
        aim=g.pc.get_control_rotation()
        forward=u.MathLibrary.get_forward_vector(aim)
        side=u.MathLibrary.get_right_vector(aim)
        model={0:'Straw',1:'Chip',2:'Soil'}.get(i,'Shard')
        for n,k in enumerate(self.pool):
            if i==0 and n>=8:break
            if i==2 and n>=10:break
            if n>=10 and model=='Shard' or i==0 and n>=5:
                v=side*rand(-75,75)-forward*rand(20,65)+V(0,0,rand(24,56))
                self.particle(k,'Dust',origin-forward*5,v,rand(.85,1.3),rand(.29,.5))
                continue
            if i==1:
                v=side*rand(-207,207)-forward*rand(39,112)+V(0,0,rand(18,166))
            else:
                v=V(rand(-130,130),rand(-130,130),rand(62,173))-forward*rand(13,66)
            self.particle(k,model,origin-forward*4+v*.025,v,rand(.38,.94),rand(.25,.46))
    def scoop(self):
        g=self.g;s=g.stroke
        if not s.loaded:
            if self.carry:self.drop()
            return
        a=g.view.parts['Haft']
        f=a.get_actor_forward_vector();r=a.get_actor_right_vector();up=a.get_actor_up_vector()
        base=a.get_actor_location()
        launch=s.t>=RELEASE
        if launch:
            side=u.MathLibrary.get_right_vector(g.pc.get_control_rotation())
            ahead=u.MathLibrary.get_forward_vector(g.pc.get_control_rotation())
        for j,(x,y,z,scale) in enumerate(((24,-3,42,1.52),(25,-8,44,1.07),(25,2,43,.93),(23,-3,37,1.14))):
            k=self.pool[10+j];ob=g.objects[k]
            pos=base+(f*x+r*y+up*z)*.925
            if launch:
                v=side*(243+j*26)+ahead*(70+j*25)+V(0,0,125+j*19)
                self.particle(k,'Soil',pos,v,scale,.41+j*.03)
            else:
                if k not in self.carry:
                    self.carry.append(k);g.mesh(k,'StrikeSoil');g.hide(k,False)
                growth=min(1.,max(.01,(s.t-.39)/.13))*scale
                ob.set_actor_scale3d(V(growth,growth,growth))
                ob.set_actor_location(pos,False,True)
                ob.set_actor_rotation(a.get_actor_rotation(),True)
        if launch:self.carry.clear();s.loaded=False;g.sound('Toss',.2)
    def fell(self,k):
        g=self.g;a=g.objects[k]
        a.set_actor_enable_collision(False)
        p=g.p.get_actor_location();q=a.get_actor_location()
        yaw=math.degrees(math.atan2(q.y-p.y,q.x-p.x))
        self.falling[k]=(0.,a.get_actor_rotation(),yaw);g.sound('Fall',.5,.02)
    def step(self,dt):
        g=self.g
        for k,(time,initial,yaw) in tuple(self.falling.items()):
            time+=dt
            obj=g.objects[k]
            if time>=1.12:
                g.hide(k,True,True)
                obj.set_actor_rotation(initial,True)
                del self.falling[k]
                continue
            t=min(1.,time/.89)
            angle=87*t*t-4*math.sin(math.pi*t)
            if time>.89:angle-=4*math.sin((time-.89)*math.pi/.23)
            # Pochylenie wokół podstawy pnia w stronę przeciwną do gracza.
            local=R(yaw=initial.yaw-yaw)
            tilt=u.MathLibrary.compose_rotators(local,R(pitch=-angle,yaw=yaw))
            obj.set_actor_rotation(tilt,True)
            self.falling[k]=(time,initial,yaw)
        for k,(p,v,size,life,spin,dust,age) in tuple(self.live.items()):
            age+=dt
            if age>=life:
                g.hide(k);del self.live[k];continue
            t=age/life
            ob=g.objects[k]
            if dust:
                scale=size*(.35+4.4*t)*(1-t**3)
            else:
                v=v-V(0,0,850*dt)
                scale=size*min(1.,(1-t)*4)
                ob.set_actor_rotation(R(pitch=spin*(1+age),yaw=spin*(.7-age),roll=age*310),True)
            p=p+v*dt
            ob.set_actor_location(p,False,True);ob.set_actor_scale3d(V(scale,scale,scale))
            self.live[k]=(p,v,size,life,spin,dust,age)
