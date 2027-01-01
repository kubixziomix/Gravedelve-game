"""Local terrain edits. All mesh operations run in the current PIE world."""
import math,time
import unreal as u
from math import sin,cos
from dk_land import Landscape
from dk_minerals import query_only
from dk_terrain import Terrain
V=u.Vector
T=u.Transform
SIZE=870
WIDTH=19
SURFACE=WIDTH*WIDTH
FLOOR=-388.35
STEP=480.
def axis(x):return min(WIDTH-1,max(0,int((x+SIZE*WIDTH*.5)//SIZE)))
def layer(z):return max(0,1+math.floor((FLOOR-z)/STEP))
# (promień, wysokość względem trafienia, udział darni).
# C — szeroki brzeg. Dwa pierścienie po obu stronach poziomu gruntu
# prowadzą niemal poziomo, żeby cięcie nie kończyło się pionową ścianką.
MOUTH=((0,-1,0),(.355,-.916,0),(.595,-.742,0),(.75,-.49,0),
       (.845,-.263,.04),(.978,-.102,.31),(1.155,-.018,.90),
       (1.32,.015,1),(1.38,.075,1),(.9,.48,1),(0,.78,1))
# Drugie uderzenie wyprowadza łuk darni w ścianę szybu. Średnica w
# miejscu łączenia musi pozostać większa od kapsuły gracza (64 cm).
THROAT=((0,-1,0),(.46,-.91,0),(.77,-.75,0),(.87,-.54,0),
        (.90,-.29,0),(.982,-.118,.08),(1.155,-.018,.78),
        (1.32,.015,1),(1.38,.075,1),(.9,.35,1),(0,.48,1))
# Kolejne uderzenia wewnątrz szybu muszą zachować prześwit dla postaci.
SHAFT=((0,-1,0),(.48,-.865,0),(.785,-.56,0),(.92,-.25,0),
       (.936,.01,0),(.93,.59,0),(.905,1.04,0),(0,1.18,0))
# Szerszy spadek boków przy połączonych wykopach.
BASIN=((0,-1,0),(.40,-.925,0),(.65,-.775,0),(.80,-.56,0),
       (.927,-.317,.015),(1.05,-.135,.19),(1.18,-.034,.76),
       (1.32,.014,1),(1.39,.11,1),(.89,.46,1),(0,.68,1))

# Głębokość, krzywizna dna, wydłużenie, spadek wzdłuż osi narzędzia.
# Nowe wzory mają numery 8..15. Numery 0..7 odtwarzają starsze zapisy.
PROFILES=(
    (0.68, 1.14, 0.11, 0.08),  # Rozległa niecka
    (1.34, 0.88, 0.04, 0.05),  # Głęboka kieszeń
    (0.83, 0.96, 0.20, -0.26),  # Skośny ślizg
    (1.15, 1.23, 0.16, 0.13),  # Wąski rowek
    (0.75, 0.84, 0.06, -0.07),  # Płaskie dno
    (1.25, 1.12, 0.10, -0.18),  # Podcięcie
    (0.94, 1.02, 0.22, 0.21),  # Wydłużona bruzda
    (1.06, 0.92, 0.13, -0.11),  # Krótka misa
)
def footprint(exponent):
    # Objętość obrotowej niecki pod poziomem darni, bez stałej pi/3.
    result=0.
    for (a,h,_),(b,k,_) in zip(MOUTH,MOUTH[1:]):
        if k>=0:b=a+(b-a)*h/(h-k)
        result+=((-h)**exponent-max(0.,-k)**exponent)*(a*a+a*b+b*b)
        if k>=0:break
    return result
WIDTHS=tuple(math.sqrt(footprint(1.)/(d*footprint(power))) for d,power,_,_ in PROFILES)

def collar(profile,span,radius):
    # W miarę pogłębiania wydłużaj środek szybu. Dno i darń zachowują
    # własne promienie zaokrąglenia, zamiast rozciągać się w pionie.
    ratio=span/radius
    t=max(0.,min(1.,(ratio-.6)/1.05))
    if not t:return profile
    t=t*t*(3-2*t)
    f=min(.6,1./ratio)
    target=((0,-1),(.41,-1+.09*f),(.68,-1+.24*f),(.84,-1+.47*f),
            (.93,-1+.77*f),(1.075,-.33*f),(1.255,-.09*f),
            (1.46,.015*f),(1.51,.075),(.92,.34),(0,.52))
    return tuple((r+(a-r)*t,h+(b-h)*t,g)
                 for (r,h,g),(a,b) in zip(profile,target))

TURF=(.062,.157,.038)
STRATA=((.23,.097,.04),(.13,.12,.15),(.07,.08,.102))

class Impression:
    """Przekrój faktycznie wyciętego dna, w cm poniżej pierwotnego gruntu."""
    def __init__(self,x,y,reach,depth):
        self.x=x;self.y=y;self.reach=reach;self.depth=depth
        self.rows=[];self.raw=None
    def sample(self,x,y):
        dx=x-self.x;dy=y-self.y
        rr=dx*dx+dy*dy
        if rr>=self.reach*self.reach:return 0.
        # Promień i głębokość są interpolowane między sąsiednimi promieniami
        # pierścienia, również wtedy, gdy poprzedni wykop był już połączony.
        r=math.sqrt(rr)
        t=(math.atan2(dy,dx)-self.start)*self.count/math.tau
        i=math.floor(t);w=t-i;i%=self.count;j=(i+1)%self.count
        a=0.;p=self.depth
        for line in self.rows:
            (ra,pa),(rb,pb)=line[i],line[j]
            b=ra+(rb-ra)*w;q=pa+(pb-pa)*w
            if r<=b:return max(0.,p+(q-p)*(r-a)/(b-a))
            a=b;p=q
        return 0.

def sculpt(brush,profile,radius,depth,nx,ny,nz,pattern,soil,rise,stamp,near,back):
    # Wspólny obrys pierścieni zachowuje osiem wzorów i ich pole przekroju.
    horizontal=math.hypot(nx,ny)
    ex,ey=(-ny/horizontal,nx/horizontal) if horizontal>1e-6 else (1.,0.)
    fx,fy,fz=-nz*ey,nz*ex,ny*-ex+nx*ey
    rings={}
    count=brush.get_vertex_count()
    for i in range(count):
        q,valid=brush.get_vertex_position(i)
        if valid:rings.setdefault(round(q.z,3),[]).append((math.atan2(q.y,q.x),i))
    assert len(rings)==len(profile)
    colors=[None]*count
    rad=rz=0.
    phase=(pattern or 0)*2.399963
    modern=pattern is not None and 8<=pattern<16
    if modern:
        _,power,stretch,bias=PROFILES[pattern-8]
        # W głębokim szybie modelujemy tylko dno, zachowując szerokość przejścia.
        influence=1. if profile is MOUTH else min(.78,radius*.62/depth)
        power=1+(power-1)*influence
        bias*=influence
    for level,(r,h,grass) in zip(sorted(rings),profile):
        ring=sorted(rings[level])
        weights=[1.]*len(ring)
        if pattern is not None and r:
            weights=[1+(.085+.015*(pattern%3))*cos(2*a+phase)+.064*sin((3+pattern%2)*a-phase*1.6)+.035*cos(5*a+phase) for a,i in ring]
        if modern and r:
            weights=[v+(stretch-.10)*cos(2*a+phase)+.055*cos(a+phase*.5) for v,(a,_) in zip(weights,ring)]
        if profile is not MOUTH:
            # Na szerokości korpusu ogranicz boczne występy różnych wzorów.
            variation=.52 if profile is BASIN or profile is THROAT else .18
            weights=[1+(v-1)*variation for v in weights]
        adj=math.sqrt(len(ring)/sum(v*weights[j-1] for j,v in enumerate(weights)))
        tint=u.LinearColor(*(v+(g-v)*grass for v,g in zip(soil,TURF)),1)
        line=[]
        if stamp and r and h<=.015:
            stamp.start=ring[0][0];stamp.count=len(ring)
            stamp.rows.append(line)
        for (a,i),weight in zip(ring,weights):
            length=radius*r*weight*adj
            p=cos(a)*length;q=sin(a)*length
            axial=h*(back if h>0 else depth)
            if modern and h<0 and r:
                v=(-h)**power
                # Wyższa ścianka po jednej stronie, dłuższy najazd po drugiej.
                axial=-depth*(v+bias*cos(a+phase*.5)*2*v*(1-v))
            dx=p*ex+q*fx+axial*nx
            dy=p*ey+q*fy+axial*ny
            dz=q*fz+axial*nz
            colors[i]=tint
            if stamp and r and h<=.015:
                if near and h<0:
                    # Łagodna suma dwóch zagłębień. Gdy oba mają tę samą
                    # głębokość D, wynik to a+b-a*b/D. Znika kant max(a,b).
                    x=stamp.x+dx;y=stamp.y+dy
                    old=max(neighbor.sample(x,y) for neighbor in near)
                    if old>0:
                        add=old*max(0.,1.+dz/depth)
                        # Przy samym brzegu narzędzie wychodzi w pustą
                        # przestrzeń. Nie tworzymy drugiego dna na starym.
                        dz-=add*min(1.,-h*5.2)
                        if grass:
                            mix=grass*max(0.,1.-old/max(1.,depth*.16))
                            colors[i]=u.LinearColor(*(v+(g-v)*mix for v,g in zip(soil,TURF)),1)
                line.append((length,-dz))
            if rise and r:dz+=rise(dx,dy)
            brush.set_vertex_position(i,V(dx,dy,dz),True)
            rad=max(rad,math.hypot(dx,dy));rz=max(rz,abs(dz))
    brush.set_per_vertex_normals()
    brush.set_mesh_per_vertex_colors(u.GeometryScript_List.convert_array_to_color_list(colors))
    return rad+.5,rz+.5
class Soil:
    def __init__(self,g):
        self.g=g;g.soil=self
        pool={str(tag):a for a in u.GameplayStatics.get_all_actors_of_class(g.w,u.DynamicMeshActor) for tag in a.tags}
        self.a=pool['DK_ground']
        actors=[self.a]+[pool['DK_Tile'+str(i)] for i in range(1,512)]
        self.ground=set(actors)
        # Ostatni kafel z puli łączy mapę z górami.
        self.apron=pool['DK_Tile512'].get_dynamic_mesh_component();self.apron.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        self.parts=[a.get_dynamic_mesh_component() for a in actors]
        self.meshes=[c.get_dynamic_mesh() for c in self.parts]
        self.applied=set()
        self.opts=u.GeometryScriptMeshBooleanOptions()
        self.opts.set_editor_property('fill_holes',True)
        self.opts.set_editor_property('simplify_output',True)
        self.primitive=u.GeometryScriptPrimitiveOptions()
        self.flags=u.GeometryScriptColorFlags()
        self.normals=u.GeometryScriptCalculateNormalsOptions()
        self.joins=u.GeometryScriptSplitNormalsOptions()
        self.joins.set_editor_property('opening_angle_deg',73.)
        self.blend=set()
        self.smooth=u.GeometryScriptIterativeMeshSmoothingOptions()
        self.smooth.set_editor_property('num_iterations',3)
        self.smooth.set_editor_property('alpha',.36)
        self.smooth.set_editor_property('empty_behavior',u.GeometryScriptEmptySelectionBehavior.EMPTY_SELECTION)
        self.identity=T()
        self.brushes={};self.top_faces=[];self.top_z={}
        self.impressions={}
        self.normal=(0,0,1)
        self.green={};self.removed=set()
        self.bounds=[(840,-585,145),(287,-1120,211),(1450,-1002,155),(5300,0,180),(557,-524,75)]
        self.dirty=set();self.below={}
        self.surfaces=SURFACE;self.cache=Terrain(self)
        self.restore()
    def edit(self,i):
        if i not in self.dirty:
            self.parts[i].set_deferred_collision_updates_enabled(True,False)
            self.dirty.add(i)
        return self.meshes[i]
    def flush(self,live=False):
        # Cook each affected part once. Suppress stale DDC reuse only on large meshes.
        sys=u.SystemLibrary
        if not self.dirty:return
        tri=max(self.meshes[i].get_triangle_count() for i in self.dirty)
        revert={}
        try:
            if tri>5000:
                for key,limit in [('p.BodySetupSkipDDCThreshold',tri*3+1),('geometry.DynamicMesh.MaxComplexCollisionTriCount',tri)]:
                    prev=sys.get_console_variable_int_value(key)
                    if prev<0 or prev>=limit:continue
                    revert[key]=prev
                    sys.execute_console_command(self.g.pc,f'{key} {limit}',self.g.pc)
            for i in self.dirty:
                # Połącz oświetlenie na styku sąsiednich cięć. Zachowaj
                # ostre podziały na pionowych ścianach kafla poza wykopem.
                if i in self.blend:
                    self.meshes[i].compute_split_normals(self.joins,self.normals)
                c=self.parts[i]
                c.set_deferred_collision_updates_enabled(False,False)
                if live:
                    c.set_editor_property('use_async_cooking',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
                c.update_collision(False)
                if live:c.set_editor_property('use_async_cooking',False,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
        finally:
            self.dirty.clear();self.blend.clear()
            for key,prev in revert.items():sys.execute_console_command(self.g.pc,f'{key} {prev}',self.g.pc)
    def top_template(self,mesh,x,y):
        # Odczytujemy tylko raz podział wierzchu kafla na trójkąty.
        # Ta sama interpolacja działa po obu stronach łączenia kafli.
        self.top_faces=[]
        for j in range(mesh.get_triangle_count()):
            valid,a,b,c=mesh.get_triangle_positions(j)
            if not valid or min(a.z,b.z,c.z)<-2:continue
            ax=a.x-x;ay=a.y-y
            bx=b.x-a.x;by=b.y-a.y;cx=c.x-a.x;cy=c.y-a.y
            det=bx*cy-cx*by
            self.top_faces.append((ax,ay,bx,by,cx,cy,1/det))
    def terrain_z(self,x,y):
        # Użycie pierwotnego terenu zamiast bieżącej kolizji pozwala odtworzyć
        # identyczną krawędź przy wczytywaniu zapisu i podczas kopania na stoku.
        ox=(axis(x)-WIDTH//2)*SIZE;oy=(axis(y)-WIDTH//2)*SIZE
        for ax,ay,bx,by,cx,cy,inv in self.top_faces:
            px=ox+ax;py=oy+ay
            u1=((x-px)*cy-(y-py)*cx)*inv
            if u1< -1e-7:continue
            v1=((y-py)*bx-(x-px)*by)*inv
            if v1>=-1e-7 and u1+v1<=1.0000001:
                return (self.top_z[px,py]*(1-u1-v1)+self.top_z[px+bx,py+by]*u1+
                        self.top_z[px+cx,py+cy]*v1)
        return self.g.land.height(x,y)
    def surface(self,i):
        mesh=self.edit(i);mesh.reset()
        x=(i%WIDTH-WIDTH//2)*SIZE;y=(i//WIDTH-WIDTH//2)*SIZE
        mesh.append_box(self.primitive,T(location=[x,y,FLOOR]),SIZE,SIZE,-FLOOR,3,3,0)
        if not self.top_faces:self.top_template(mesh,x,y)
        for j in range(mesh.get_vertex_count()):
            v,ok=mesh.get_vertex_position(j)
            if ok and v.z>-2:
                h=self.g.land.height(v.x,v.y)
                self.top_z[v.x,v.y]=h
                mesh.set_vertex_position(j,V(v.x,v.y,h),True)
        mesh.recompute_normals(self.normals)
        mesh.set_mesh_constant_vertex_color(u.LinearColor(*TURF,1),self.flags,True)
    def section(self,i,d):
        if not d:return i
        key=(i,d)
        if key in self.below:return self.below[key]
        # Allocate deep strata on demand. After the pool fills, append new strata
        # to their own column. No part of the world stops being diggable.
        j=SURFACE+len(self.below)
        if j>=len(self.meshes):j=i
        self.below[key]=j
        x=(i%WIDTH-WIDTH//2)*SIZE;y=(i//WIDTH-WIDTH//2)*SIZE
        mesh=self.edit(j)
        if j!=i:mesh.reset()
        part=mesh if j!=i else u.new_object(u.DynamicMesh,outer=self.a)
        part.append_box(self.primitive,T(location=[x,y,FLOOR-d*STEP]),SIZE,SIZE,STEP)
        part.set_mesh_constant_vertex_color(u.LinearColor(.11,.103,.124,1),self.flags,True)
        if j==i:mesh.append_mesh(part,self.identity)
        return j
    def restore(self):
        g=self.g;s=g.s;start=time.perf_counter()
        self.applied.clear();self.impressions.clear();self.removed.clear();self.normal=(0,0,1)
        g.land=Landscape(s.land_seed,s.old_pits)
        g.veins.reset()
        # Clear old underground pieces when switching saves or starting a run.
        for j in set(self.below.values()):
            if j>=SURFACE:self.edit(j).reset()
        self.below.clear()
        for i in range(SURFACE):self.surface(i)
        self.flush()
        self.plant()
        planted=time.perf_counter()
        ready=self.cache.load()
        for cut in s.cuts[ready:]:self.cut(cut,True)
        self.flush()
        for key,t in g.nodes.items():
            if not t['k']:g.size_hay(key,t)
        g.border.restart();g.grass.restart()
        u.log(f'DK_LAND {s.land_seed} trees={sum(n["k"] for n in g.nodes.values())} plants={len(self.green)} cuts={len(self.applied)} cached={ready} layout={planted-start:.3f}s replay={time.perf_counter()-planted:.3f}s')
    def plant(self):
        self.g.debris.clear(trees=True);self.g.hay.clear()
        g=self.g
        # Old plant colliders must not intercept height probes when switching runs.
        for key in g.nodes:g.objects[key].set_actor_enable_collision(False)
        g.nodes.clear();self.green.clear()
        for key,x,y,model,yaw,size,height in g.land.layout(g.meta):
            a=g.objects[key];m=g.meta[key];kind=m['kind']
            z=g.land.height(x,y)
            tilt=roll=0.
            hit=u.SystemLibrary.line_trace_single(g.w,V(x,y,z+121),V(x,y,z-121),u.TraceTypeQuery.ECC_VISIBILITY,True,[g.p,g.tool],u.DrawDebugTrace.NONE)
            if hit:
                data=hit.to_dict()
                if data['hit_actor'] in self.ground:
                    z=data['impact_point'].z
                    if kind!='wood':
                        n=data['impact_normal'];rad=math.radians(yaw)
                        tilt=-math.degrees(math.atan2(n.x*cos(rad)+n.y*sin(rad),n.z))
                        roll=math.degrees(math.asin(max(-1,min(1,n.y*cos(rad)-n.x*sin(rad)))))
            m.update(mesh=model,pos=[x,y,z])
            if kind=='hay':
                # Stóg sam układa się na nachylonym gruncie.
                z=self.terrain_z(x,y);yaw=tilt=roll=0.;m['pos'][2]=z
            else:g.mesh(key,model)
            g.hide(key,False)
            a.set_actor_location(V(x,y,z-(0 if kind=='hay' else 1.6)),False,True)
            a.set_actor_rotation(u.Rotator(pitch=tilt,yaw=yaw,roll=roll),True)
            a.set_actor_scale3d(V(1,1,1) if kind=='hay' else V(size,size,height))
            if kind=='hay':g.hay.place(key,x,y,z)
            self.green[key]=m['pos']
            if kind in ('hay','wood'):
                hits=g.s.hay.get(key,0) if kind=='hay' else 0
                t=g.nodes[key]=dict(p=m['pos'],k=int(kind=='wood'),zone=0,cool=0,kind=kind,hits=hits,size=size)
                if kind=='hay':
                    if hits>=100:t['cool']=75;g.hide(key)
                elif g.s.trees.get(key,0)>0:t['cool']=g.s.trees[key];g.hide(key)
        g.veins.plants={g.objects[k]:k for k in g.nodes}
        for obj,k in g.veins.plants.items():
            if g.nodes[k]['k']:query_only(obj)
            obj.set_actor_enable_collision(g.nodes[k]['cool']<=0)
        g.refresh_gravel()
    def trace(self):
        g=self.g;c=g.pc.player_camera_manager
        start=c.get_camera_location();rot=g.pc.get_control_rotation()
        d=math.radians(rot.pitch);y=math.radians(rot.yaw)
        # A steep downward aim digs directly beneath the capsule, avoiding a lip under the heel.
        if (rot.pitch+180)%360-180<=-68:
            p=g.p.get_actor_location()
            start=V(p.x,p.y,start.z);d=-math.pi/2
        reach=385*g.s.factor(18)
        end=start+V(math.cos(y)*math.cos(d),math.sin(y)*math.cos(d),math.sin(d))*reach
        hit=u.SystemLibrary.line_trace_single(g.w,start,end,u.TraceTypeQuery.ECC_VISIBILITY,True,[g.p,g.tool,*g.veins.nodes],u.DrawDebugTrace.NONE)
        if not hit:return
        data=hit.to_dict()
        if data['hit_actor'] not in self.ground:return
        v=data['impact_point']
        x,y,z=round(v.x),round(v.y),round(v.z)
        if abs(x)>7950 or abs(y)>7950 or z< -9050:return
        if z>-300 and any(math.hypot(x-a,y-b)<165+r for a,b,r in self.bounds):return
        n=data['impact_normal']
        self.normal=(0,0,1) if n.z>.72 else (round(n.x,4),round(n.y,4),round(n.z,4))
        return (x,y,z)
    def soften(self,part,cx,cy,cz,radius,rz):
        mesh=self.meshes[part]
        x=(part%WIDTH-WIDTH//2)*SIZE;y=(part//WIDTH-WIDTH//2)*SIZE
        limit=SIZE*.5-.25
        w=radius*1.35
        lo=V(max(cx-w,x-limit),max(cy-w,y-limit),max(FLOOR+.5,cz-rz-1))
        hi=V(min(cx+w,x+limit),min(cy+w,y+limit),cz+rz)
        if lo.x>=hi.x or lo.y>=hi.y:return
        box=u.Box(min=lo,max=hi)
        _,selected=mesh.select_mesh_elements_in_box(box,u.GeometryScriptMeshSelectionType.VERTICES)
        _,inside=mesh.expand_contract_mesh_selection(selected,1,True)
        mesh.apply_iterative_smoothing_to_mesh(inside,self.smooth)
        self.blend.add(part)
    def cut(self,pt,replay=False):
        x,y,z=pt[:3]
        surface=self.g.land.height(x,y)
        k=0 if z>surface-285 else 1 if z>surface-2100 else 2
        if replay:
            key=tuple(pt)
        else:
            radius,depth=self.g.s.dig_size(k!=0)
            if radius<1:return False
            cuts=self.g.s.cuts
            pattern=(self.g.s.land_seed+len(cuts)*5+(len(cuts)//8)*2)%8
            depth=round(depth*PROFILES[pattern][0],2)
            key=(x,y,z,radius,depth,*self.normal,8+pattern)
        # Repeated identical cutters remove no material. Skip old duplicates
        # without modifying the save, and never award loot twice for one cut.
        if key[:8] in self.applied:return False
        pattern=key[8] if len(key)>8 else None
        old=len(key)==3
        if old:radius,depth,nx,ny,nz=165,179.75,0,0,1
        else:radius,depth,nx,ny,nz=key[3:8]
        cx=x+.13;cy=y-.21
        ground=self.terrain_z(cx,cy) if k==0 else None
        # Płytkie trafienie w bok dołka pozostaje częścią powierzchni.
        # Ściany tuneli nadal można podkopywać w dowolnym kierunku.
        mouth=ground is not None and -1.5<ground-z<=max(depth+1.5,.9*radius)
        if not mouth and ground is not None and nz>.95 and .9*radius<ground-z<=2.5*radius:
            # Tylko dno połączone z otwartym wykopem. Zostaw strop tunelu.
            above=self.impressions.get((axis(cx),axis(cy)),())
            # Starsze zapisy mogą mieć głębszy ślad niż odtworzony po
            # wygładzeniu. Wymagaj otworu nad trafieniem i ciągłości dna.
            mouth=any(b.depth+depth+2>=ground-z and b.sample(cx,cy)>min(.32*radius,.45*(ground-z))
                      for b in reversed(above))
        if mouth:nx,ny,nz=0,0,1
        profile=SHAFT
        if mouth:profile=MOUTH if abs(z-ground)<1.5 else THROAT
        span=depth+round(ground-z) if profile is THROAT else depth
        # Minimalne przesunięcie chroni przed współpłaszczyznowymi cięciami.
        # Brzeg podąża za gruntem, nawet gdy trafienie zaokrąglono do pełnego cm.
        cz=(ground if mouth else z)-.07
        # Płaskie centrum można współdzielić tylko gdy wszystkie wierzchołki
        # trójkątów pod całym narzędziem mieszczą się na równinie.
        slope=mouth and math.hypot(x,y)+radius*1.8+SIZE/math.sqrt(2)>1810
        stamp=None;near=[]
        if mouth:
            stamp=Impression(cx,cy,1.68*radius,span)
            candidates=dict.fromkeys(b for cell in self.cells(stamp) for b in self.impressions.get(cell,()))
            for b in candidates:
                distance=math.hypot(cx-b.x,cy-b.y)
                if .14*radius<distance<.92*(stamp.reach+b.reach):near.append(b)
        if profile is THROAT:profile=collar(BASIN if near else THROAT,span,radius)
        back=span
        if not mouth and nz>.999 and depth<.74*radius:
            # Zaokrąglone dno zamiast płaskiego krążka o grubości uderzenia.
            # Cofnięcie środka zachowuje dokładną głębokość trafienia.
            span=min(.74*radius,depth+max(0.,(ground-z)*.48)) if ground is not None else .74*radius
            cz+=span-depth
            back=max(depth,.32*radius)
        offset=(cx,cy,cz)
        brushkey=(k,radius,span,nx,ny,nz,pattern,back)
        cached=None if mouth else self.brushes.get(brushkey)
        if cached is None:
            brush=u.new_object(u.DynamicMesh,outer=self.a)
            brush.append_sphere_lat_long(self.primitive,T(),radius,len(profile),22 if mouth else 16)
            # Płytka łopata wycinała wcześniej tylko dolny wycinek kuli.
            # Skoryguj promień, aby szeroki brzeg nie zwiększał ilości urobku.
            scale=min(1.038,.82+.034*(depth-8)) if profile is MOUTH else 1.
            if pattern is not None and 8<=pattern<16:
                idx=pattern-8
                if profile is MOUTH:
                    base=depth/PROFILES[idx][0]
                    scale=min(1.038,.82+.034*(base-8))*WIDTHS[idx]
                else:
                    scale=max(48/radius,1.+(WIDTHS[idx]-1.)*.58)
            rise=(lambda dx,dy:self.terrain_z(cx+dx,cy+dy)-ground) if slope else None
            rad,rz=sculpt(brush,profile,radius*scale,span,nx,ny,nz,pattern,STRATA[k],rise,stamp,near,back)
            if not mouth:
                if len(self.brushes)>=64:self.brushes.pop(next(iter(self.brushes)))
                self.brushes[brushkey]=(brush,rad,rz)
        else:brush,rad,rz=cached
        chunks=set()
        for iy in range(axis(cy-rad),axis(cy+rad)+1):
            for ix in range(axis(cx-rad),axis(cx+rad)+1):
                for d in range(layer(cz+rz),layer(cz-rz)+1):
                    chunks.add(self.section(iy*WIDTH+ix,d))
        tool=T(location=offset)
        for part in chunks:
            self.edit(part).apply_mesh_boolean(self.identity,brush,tool,u.GeometryScriptBooleanOperation.SUBTRACT,self.opts)
        # Po przecięciu dwóch narzędzi przelicz oświetlenie również w głębi.
        self.blend.update(chunks)
        if stamp:
            if near:
                for part in chunks:
                    if part<SURFACE:self.soften(part,cx,cy,cz,radius,rz)
            self.remember(stamp)
        if not replay:
            self.flush(True)
            self.g.s.cuts.append(list(key))
        self.applied.add(key[:8])
        self.cache.touch(chunks,offset,rad,rz)
        self.g.veins.reveal(offset,rad,rz)
        if z>surface-163:
            for n,p in self.green.items():
                if math.dist((x,y,z),p)<(radius+185 if self.g.meta[n]['kind']=='grass' else radius):
                    self.uproot(n)
            if not replay:self.g.grass.cut(x,y,z,radius);self.g.hay.dig(x,y,radius)
        return True
    def uproot(self,n):
        self.removed.add(n);self.g.hide(n,True,n in self.g.nodes)
    def remember(self,stamp):
        # Indeks po kaflach. Ten sam sąsiad może leżeć po obu stronach szwu.
        for cell in self.cells(stamp):self.impressions.setdefault(cell,[]).append(stamp)
    @staticmethod
    def cells(stamp):
        return [(i,j) for i in range(axis(stamp.x-stamp.reach),axis(stamp.x+stamp.reach)+1)
                      for j in range(axis(stamp.y-stamp.reach),axis(stamp.y+stamp.reach)+1)]
    def rim(self,x,y):
        for r in (230,315,470,610,820,1100):
            for i in range(16):
                a=i*math.tau/16;tx=x+r*math.cos(a);ty=y+r*math.sin(a)
                if max(abs(tx),abs(ty))>7850:continue
                if any(math.hypot(tx-u,ty-v)<d for u,v,d in self.bounds):continue
                z=self.g.land.height(tx,ty)
                if any(math.dist((tx,ty,z),p[:3])<(p[3] if len(p)>3 else 165)+71 for p in self.g.s.cuts):continue
                hit=u.SystemLibrary.line_trace_single(self.g.w,V(tx,ty,z+390),V(tx,ty,z-130),u.TraceTypeQuery.ECC_VISIBILITY,True,[self.g.p,self.g.tool],u.DrawDebugTrace.NONE)
                if hit and hit.to_dict()['hit_actor'] in self.ground:return [tx,ty,hit.to_dict()['impact_point'].z+111]
    def path(self,p):
        from collections import deque
        # Follow adjacent cavities back to any open mouth, including older saves.
        holes=self.g.s.cuts
        if not holes:return []
        def rad(i):return holes[i][3] if len(holes[i])>3 else 165
        start=min(range(len(holes)),key=lambda i:math.dist(p,holes[i][:3]))
        q=deque([start]);parent={start:None}
        while q:
            i=q.popleft()
            x,y,z=holes[i][:3];h=self.g.land.height(x,y)
            if z>=h-52:
                anchor=self.rim(x,y)
                if anchor:
                    pts=[[x,y,h+195],[anchor[0],anchor[1],max(h+195,anchor[2]+65)],anchor]
                    while i is not None:
                        a,b,c=holes[i][:3]
                        if p[2]-70<c<z-45:pts.insert(0,[a,b,c+32])
                        i=parent[i]
                    return pts
            for j,hole in enumerate(holes):
                if j not in parent and abs(z-hole[2])<355 and math.dist(holes[i][:3],hole[:3])<rad(i)+rad(j)+24:
                    parent[j]=i;q.append(j)
        return []
