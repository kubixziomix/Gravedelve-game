"""Pierwsza osoba. Części są wyłącznie wizualne, bez kolizji z terenem i liną."""
from math import sin,cos,pi,radians,degrees,atan2,hypot
import unreal as u
from dk_core import equipped_style
from dk_pose import arm,solve,sub,grasp
V=u.Vector
R=u.Rotator

def pose(obj,point,pitch=0.,yaw=0.,roll=0.):
    obj.set_actor_relative_location(V(*point),False,True)
    obj.set_actor_relative_rotation(R(pitch=pitch,yaw=yaw,roll=roll),False,True)

def bone(obj,start,end):
    x,y,z=sub(end,start)
    angles=degrees(atan2(z,hypot(x,y))),degrees(atan2(y,x))
    pose(obj,start,*angles)
    return angles

def grip_center(angles):
    # Punkt chwytu trzonka w układzie dłoni, w cm.
    pitch,yaw,roll=map(radians,angles)
    f=9.*cos(pitch)-3.*sin(pitch)*sin(roll)
    r=-3.*cos(roll)
    return (.925*(f*cos(yaw)-r*sin(yaw)),.925*(f*sin(yaw)+r*cos(yaw)),
            .925*(9.*sin(pitch)+3.*cos(pitch)*sin(roll)))

class View:
    def __init__(self,g):
        self.g=g
        self.parts={name[4:]:a for name,a in g.objects.items() if name.startswith('view')}
        self.parts['Hand']=g.tool
        self.style=None
        self.hidden=None
        self.walk=0.
        self.blend=0.
        self.phase=0.
        rule=u.AttachmentRule.KEEP_RELATIVE
        for key,obj in self.parts.items():
            if obj!=g.tool:obj.attach_to_component(g.camera,'None',rule,rule,rule,False)
            obj.set_actor_enable_collision(False)
            scale=.925 if key in ('Hand','Haft') else 1.
            obj.set_actor_relative_scale3d(V(scale,-scale,scale))
            obj.static_mesh_component.set_visibility(True,True)
        self.refresh()
        self.visibility(menu=True)
    def asset(self,part,name):
        g=self.g
        name='Pilgrim'+name
        if name not in g.art:g.art[name]=u.load_asset('/Game/Art/'+name)
        c=self.parts[part].static_mesh_component
        if c.static_mesh!=g.art[name]:c.set_static_mesh(g.art[name])
    def refresh(self):
        g=self.g;s=g.s;i=s.tool
        glove,coat,boots,belt=[str(equipped_style(s,k)+1) for k in (0,1,2,7)]
        style=max(0,equipped_style(s,7+i)) if i else 0
        key=(glove,coat,boots,belt,i,style)
        if key==self.style:return
        self.style=key
        self.asset('Hand',('Fist' if i else 'Palm')+glove)
        self.asset('Cuff','Cuff'+glove)
        self.asset('Coat','Coat'+coat)
        self.asset('Belt','Belt'+belt)
        for side in 'LR':
            self.asset('Boot'+side,'Boot'+boots)
            self.asset('Shin'+side,'Shin'+boots)
        if i:self.asset('Haft',f'Tool{i}_{style}')
        self.hidden=None
    def visibility(self,menu=False,rope=False):
        key=menu,rope,bool(self.g.s.tool)
        if self.hidden==key:return
        self.hidden=key
        for name,obj in self.parts.items():
            obj.set_actor_hidden_in_game(menu or (rope and name in ('Hand','Haft','Upper','Cuff')) or (name=='Haft' and not self.g.s.tool))
    def update(self,dt):
        g=self.g
        self.refresh()
        self.visibility(rope=bool(g.rope))
        pitch=(g.pc.get_control_rotation().pitch+180)%360-180
        v=g.p.get_velocity()
        speed=hypot(v.x,v.y)
        airborne=g.p.character_movement.is_falling() or bool(g.rope)
        target=0 if airborne else min(1.,speed/330.)
        self.blend+=(target-self.blend)*min(1.,dt*13.)
        self.walk+=min(16.,speed*.019)*dt
        bob=self.blend*sin(self.walk*2)*(1.14 if g.sprint else .83)
        c=cos(radians(pitch));s=sin(radians(pitch))
        def local(pt):
            x,y,z=pt
            return (x*c+z*s,y,z*c-x*s)
        base=(-26.,0.,-71.+bob*.55)
        for part in ('Coat','Belt'):pose(self.parts[part],local(base),-pitch)
        # Zginaj kolana w kierunku ruchu postaci, a stopy unoś naprzemiennie.
        yaw=radians(g.pc.get_control_rotation().yaw)
        travel=(v.x*cos(yaw)+v.y*sin(yaw))/max(speed,1.)
        lateral=(v.y*cos(yaw)-v.x*sin(yaw))/max(speed,1.)
        for side,sign in [('R',1),('L',-1)]:
            step=sign*cos(self.walk)*self.blend
            high=max(0.,-sign*sin(self.walk))*self.blend
            hip=(-22.,sign*9.,base[2])
            ankle=(-7.+sign*2+step*19*travel,sign*13.+step*11*lateral,-154.+high*10+(6 if airborne else 0))
            leg=sub(ankle,hip)
            if hypot(*leg)>85.95:
                ankle=tuple(x+q*85.95/hypot(*leg) for x,q in zip(hip,leg))
            knee=solve(hip,ankle,(1,0,0),44.,42.)
            for part,start,end in [('Thigh',hip,knee),('Shin',knee,ankle)]:
                x,y,z=sub(end,start)
                angle=degrees(atan2(x,-z))
                pose(self.parts[part+side],local(start),angle-pitch,0,-degrees(atan2(y,hypot(x,z))))
            pose(self.parts['Boot'+side],local(ankle),-pitch-10*high)
        if g.rope:return
        # Interpoluj impuls narzędzia, także gdy kończy się animacja zbierania.
        self.phase+=(g.swing-self.phase)*min(1.,dt*26.)
        sh,el,wrist,angles=arm(pitch,g.s.tool,self.phase,bob,sin(2*pi*g.progress)*self.phase,g.stroke,self.style[-1])
        bone(self.parts['Upper'],sh,el)
        bone(self.parts['Cuff'],el,wrist)
        hand=grasp(el,wrist,angles)
        pose(g.tool,wrist,*hand)
        if g.s.tool:
            delta=sub(grip_center(hand),grip_center(angles))
            pose(self.parts['Haft'],tuple(a+b for a,b in zip(wrist,delta)),*angles)
