"""Keep exposed minerals in world space, using the map's reusable mesh actors."""
import math
import unreal as u
from dk_field import Field
V=u.Vector
def query_only(a):
    c=a.static_mesh_component
    c.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
    c.set_collision_response_to_all_channels(u.CollisionResponseType.ECR_IGNORE)
    c.set_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY,u.CollisionResponseType.ECR_BLOCK)

class Minerals:
    def __init__(self,g):
        self.g=g
        self.pool=['ore'+str(i) for i in range(80)]
        self.light=''
        self.outline=next(a for a in u.GameplayStatics.get_all_actors_of_class(g.w,u.PostProcessVolume) if 'DK_Highlight' in map(str,a.tags))
        self.outline.set_editor_property('blend_weight',0.)
        self.active={}
        self.nodes={}
    def glow(self,key,on):
        # Stóg składa się z wielu komponentów.
        t=self.g.hay.stacks.get(key);obj=self.g.objects[key]
        for c in t['parts'] if t else (obj.static_mesh_component,):c.set_render_custom_depth(on)
    def highlight(self,key=''):
        if self.light==key:return
        if self.light:self.glow(self.light,False)
        self.light=key
        self.outline.set_editor_property('blend_weight',1. if key else 0.)
        if key:self.glow(key,True)
    def reset(self):
        self.highlight()
        for k in list(self.active):self.release(k)
        self.field=Field(self.g.land,self.g.s.mined)
        self.exposed={}
        self.origin=None
        self.settle=False
        self.fallen={}
    def reveal(self,center,r,rz):
        # Only candidates close to cuts need a mesh. Intact terrain hides
        # the buried part both from the renderer and from the camera ray.
        for rec in self.field.near(center,r+32,rz+32):
            if rec[0] not in self.exposed:
                self.exposed[rec[0]]=rec
                self.origin=None
        self.settle=True
    def release(self,k):
        obj=self.g.objects[k]
        if k==self.light:self.highlight()
        obj.set_actor_enable_collision(False)
        self.g.hide(k)
        self.active.pop(k)
        self.nodes.pop(obj,None)
        self.pool.append(k)
    def mine(self,k,pulled=False):
        uid,kind,*_=self.active[k]
        count=self.g.s.extract(uid,kind,pulled)
        if not count:return 0
        self.field.taken.add(uid)
        self.exposed.pop(uid)
        self.fallen.pop(uid,None)
        self.release(k)
        self.origin=None
        return count
    def update(self,p):
        g=self.g
        if self.origin is None or math.dist(p,self.origin)>110:
            self.origin=p
            near=sorted((math.dist(self.fallen.get(uid,rec[2]),p),uid) for uid,rec in self.exposed.items() if abs(self.fallen.get(uid,rec[2])[2]-p[2])<1450)
            use={uid for d,uid in near[:80] if d<1450}
            for k,rec in list(self.active.items()):
                if rec[0] not in use:self.release(k)
                else:use.remove(rec[0])
            for uid in sorted(use):
                k=self.pool.pop()
                rec=self.active[k]=self.exposed[uid]
                _,kind,xyz,size,yaw=rec
                obj=g.objects[k];self.nodes[obj]=k
                g.mesh(k,'Lode'+str(kind))
                obj.set_actor_location(V(*xyz),False,True)
                obj.set_actor_rotation(u.Rotator(yaw=yaw,pitch=yaw*.33),True)
                obj.set_actor_scale3d(V(size,size,size))
                query_only(obj)
                obj.set_actor_enable_collision(True);g.hide(k,False)
                self.settle=True
        if self.settle:
            self.settle=False
            ignore=[g.p,g.tool,*self.nodes]
            for k,(uid,kind,xyz,size,_) in self.active.items():
                # When a seam has been dug free, rest it on the new floor.
                if k in g.pulling:continue
                obj=g.objects[k]
                point=V(*xyz)
                hit=u.SystemLibrary.line_trace_single(g.w,point,point-V(0,0,10000),u.TraceTypeQuery.ECC_VISIBILITY,True,ignore,u.DrawDebugTrace.NONE)
                if hit:
                    info=hit.to_dict()
                    if info['hit_actor'] in g.soil.ground and info['impact_normal'].z>.05:
                        new_z=info['impact_point'].z+size*10
                        if new_z<xyz[2]:
                            point.z=new_z
                            self.fallen[uid]=(xyz[0],xyz[1],new_z)
                obj.set_actor_location(point,False,True)
    def aim(self):
        g=self.g;cam=g.pc.player_camera_manager
        start=cam.get_camera_location()
        end=start+u.MathLibrary.get_forward_vector(cam.get_camera_rotation())*385*g.s.factor(18)
        hit=u.SystemLibrary.line_trace_single(g.w,start,end,u.TraceTypeQuery.ECC_VISIBILITY,True,[g.p,g.tool],u.DrawDebugTrace.NONE)
        if hit:
            info=hit.to_dict()
            a=info['hit_actor']
            k=self.nodes.get(a) or self.plants.get(a)
            if k in self.active or (k in g.nodes and g.nodes[k]['cool']<=0 and k not in g.soil.removed):
                pt=info['impact_point']
                g.point=(pt.x,pt.y,pt.z)
                return k
        return ''
