"""Steps follow actual horizontal movement and ground contacts, in centimetres."""
import unreal as u
import math,random
from dk_land import on_trail
V=u.Vector
class Footsteps:
    def init_steps(self):
        # Podłoże, potem chód albo bieg, po pięć nagrań.
        self.steps=[[[u.load_asset(f'/Game/Sounds/N_{k}{i}_{j}') for j in range(5)] for k in ('Walk','Run')] for i in range(6)]
        self.last_step=-1;self.reset_steps()
    def refresh_gravel(self):
        self.gravel=[]
        for key,m in self.meta.items():
            if m.get('mesh')=='Gravel' and m['zone']==0 and key in self.objects:
                self.gravel.append((key,m['pos'],55*self.objects[key].get_actor_scale3d().x))
    def reset_steps(self):
        self.footpos=None;self.stride=0.;self.step_wait=0.
    def underfoot(self,p):
        x,y,z=p
        hit=u.SystemLibrary.line_trace_single(self.w,V(x,y,z),V(x,y,z-160),u.TraceTypeQuery.ECC_VISIBILITY,True,[self.p,self.tool],u.DrawDebugTrace.NONE)
        if not hit:return None
        h=hit.to_dict();obj=h['hit_actor'];v=h['impact_point']
        if obj in self.soil.ground:
            below=self.land.height(v.x,v.y)-v.z
            if below>=285:return 3
            if below>1:
                for cut in reversed(self.s.cuts):
                    a,b,c=cut[:3];r=cut[3] if len(cut)>3 else 165
                    if abs(c-v.z)<220 and (v.x-a)**2+(v.y-b)**2<(r+3)**2:return 1
            for key,xyz,r in self.gravel:
                if key not in self.soil.removed and math.hypot(x-xyz[0],y-xyz[1])<r:return 2
            return 1 if on_trail(x,y) else 0
        if isinstance(obj,u.StaticMeshActor):
            m=obj.static_mesh_component.static_mesh
            name=m.get_name().lower() if m else ''
            if any(k in name for k in ('timber','wood','plank','board')):return 4
            if 'gravel' in name:return 2
            if 'earth' in name:return 1
        return 5 if self.zone==2 else 3
    def walk_sound(self,p,dt):
        last=self.footpos
        self.footpos=p;self.step_wait=max(0,self.step_wait-dt)
        if self.p.character_movement.movement_mode not in (u.MovementMode.MOVE_WALKING,u.MovementMode.MOVE_NAV_WALKING):
            self.stride=0.;return
        if last is None:return
        dist=math.hypot(p[0]-last[0],p[1]-last[1])
        vel=self.p.get_velocity()
        if dist<.08 or dist>max(180,dt*self.last_speed*2) or math.hypot(vel.x,vel.y)<28:
            self.stride=0.;return
        length=230 if self.sprint else 178
        if self.stride==0:self.stride=length*.52
        self.stride+=dist
        if self.stride<length or self.step_wait>0:return
        self.stride=max(.01,self.stride%length)
        surface=self.underfoot(p)
        if surface is None:return
        n=(self.last_step+random.randint(1,4))%5
        self.last_step=n;self.step_wait=.228 if self.sprint else .285
        clip=self.steps[surface][bool(self.sprint)][n]
        if clip and self.s.volume and self.s.foot_volume:
            pitch=random.uniform(.94,1.05)
            volume=(.27 if self.sprint else .2)*self.s.volume*self.s.foot_volume*.0001
            u.GameplayStatics.play_sound2d(self.pc,clip,volume,pitch)
