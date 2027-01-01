"""Trawa jako małe kępy. Każda stoi na wysokości i nachyleniu dokładnie pod sobą."""
import math,random,time
from math import sin,cos,exp,hypot
import unreal as u
from dk_land import on_trail,CAMP,SPIRES,ARCHES
V=u.Vector
KINDS=7
REGIONS=9
EDGE=8265.
RIM=9200.         # Trawa rzednie na pasie przed górami.
AREA=2*RIM/REGIONS
TRIES=1020        # Próby posadzenia kępy na obszar. Odrzucone zostawiają przerwy.
FAR=6200.         # Dalej trawy nie widać.
STEEP=.74         # Najmniejsza pionowa składowa normalnej.
# Udział siedmiu kęp: łąka, wrzosowisko, dzika trawa.
MIX=((34,30,8,3,13,8,0),(20,16,8,26,4,2,24),(12,24,34,8,22,0,0))
def component(actor,mesh,cls=None,shadow=True):
    """Komponent instancji w świecie gry. Mapa pozostaje bez zmian."""
    c=actor.call_method('AddComponentByClass',(cls or u.HierarchicalInstancedStaticMeshComponent,False,u.Transform(),False))
    c.set_mobility(u.ComponentMobility.MOVABLE);c.set_static_mesh(mesh)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);c.set_cast_shadow(shadow)
    return c
def asset(name):return u.load_asset('/Game/Kraina/'+name)
def zones(x,y,z):
    """Płynny udział trzech odmian krajobrazu. Ten sam wzór jest w materiałach."""
    a=exp(2.6*sin(x*.00098+z[0]+1.1*sin(y*.00077+z[1])))
    b=exp(2.6*sin(y*.00104+z[1]+1.2*sin(x*.00069+z[2])))
    c=exp(2.6*sin((x+y)*.00071+z[2]+1.1*sin((x-y)*.00083+z[3])))
    s=a+b+c;return a/s,b/s,c/s
def phases(seed):
    r=random.Random(seed^0x3C5A7);return [r.uniform(0,math.tau) for _ in range(4)]
class Grass:
    def __init__(self,g):
        self.g=g;self.art=[asset(f'Kepa{k}') for k in range(KINDS)]
        self.look=asset('M_Trawa');self.ground=asset('M_Ziemia');self.skin=self.soilskin=None
        self.regions={};self.job=None;self.hidden=u.Transform(V(0,0,-30000),u.Rotator(),V(.01,.01,.01))
    def paint(self):
        """Wspólny materiał ziemi i trawy dla bieżącej mapy."""
        g=self.g;L=g.land;p=L.phase;self.zone=phases(L.seed)
        if not self.soilskin:self.soilskin=g.soil.parts[0].create_dynamic_material_instance(0,self.ground)
        C=u.LinearColor;m=self.soilskin
        for k,v in [('Zone',self.zone),('PhA',p[:4]),('PhB',p[4:7]+[0])]+[(f'H{i}',h) for i,h in enumerate(L.hills)]:m.set_vector_parameter_value(k,C(*v))
        for c in (*g.soil.parts,g.soil.apron):c.set_material(0,m)
        if self.skin:self.skin.set_vector_parameter_value('Zone',C(*self.zone))
    def restart(self):
        for r in self.regions.values():
            for c in r['parts'].values():c.call_method('K2_DestroyComponent',(c,))
        self.regions.clear();self.paint();self.obstacles();self.cells={}
        # Podział kafla na trójkąty taki jak w siatce terenu.
        t=self.g.soil;self.faces=[[] for _ in range(9)];q=290.
        for f in t.top_faces:
            ax,ay,bx,by,cx,cy,inv=f;i=int((ax+(bx+cx)/3+435)//q);j=int((ay+(by+cy)/3+435)//q);self.faces[j*3+i].append(f)
        p=self.g.s.checkpoint or (0,0)
        order=sorted(((i,j) for i in range(REGIONS) for j in range(REGIONS)),key=lambda c:hypot(-RIM+(c[0]+.5)*AREA-p[0],-RIM+(c[1]+.5)*AREA-p[1]))
        self.job=self.work(order);self.step(.22)
    def step(self,budget=.0022):
        """Sadzi kolejne kępy w krótkich porcjach, od najbliższych."""
        if not self.job:return
        end=time.perf_counter()+budget
        try:
            while time.perf_counter()<end:next(self.job)
        except StopIteration:self.job=None
    def obstacles(self):
        g=self.g;rows=[(a,b,c*.8) for a,b,c in CAMP if (a,b)!=(0,0)]
        for x,y in SPIRES:rows.append((x,y,520))
        for i,(x,y) in enumerate(ARCHES):
            a=math.radians((0,0,45,-45)[i])
            for s in (-1,1):
                for f,w,r in ((0,258,105),(-99,262,60)):rows.append((x+f*cos(a)-s*w*sin(a),y+f*sin(a)+s*w*cos(a),r))
        rows.append((5300,0,150))
        for k,t in g.nodes.items():rows.append((*t['p'][:2],38*t['size']+8 if t['k'] else g.hay.stacks[k]['reach']*.93))
        for _,p,r in g.gravel:rows.append((p[0],p[1],r*.72))
        self.block={}
        for x,y,r in rows:
            for i in range(int((x-r)//400),int((x+r)//400)+1):
                for j in range(int((y-r)//400),int((y+r)//400)+1):self.block.setdefault((i,j),[]).append((x,y,r*r))
    def floor(self,x,y):
        """Wysokość i normalna narysowanego trójkąta terenu."""
        if max(abs(x),abs(y))>=EDGE:return self.g.border.floor(x,y)
        i=min(18,int((x+EDGE)//870));j=min(18,int((y+EDGE)//870));ox=(i-9)*870;oy=(j-9)*870;top=self.g.soil.top_z
        a=min(2,int((x-ox+435)//290));b=min(2,int((y-oy+435)//290))
        for ax,ay,bx,by,cx,cy,inv in self.faces[b*3+a]:
            px=ox+ax;py=oy+ay;s=((x-px)*cy-(y-py)*cx)*inv;t=((y-py)*bx-(x-px)*by)*inv
            if s>-1e-6 and t>-1e-6 and s+t<1.000001:
                z=top[px,py];zb=top[px+bx,py+by]-z;zc=top[px+cx,py+cy]-z
                return z+zb*s+zc*t,(zc*by-zb*cy)*inv,(zb*cx-zc*bx)*inv
        return self.g.soil.terrain_z(x,y),0.,0.
    def dug(self,x,y,z,cuts):
        for a,b,c,r in cuts:
            if (a-x)**2+(b-y)**2+(c-z)**2<r*r:return True
        soil=self.g.soil;cell=int((x+EDGE)//870),int((y+EDGE)//870)
        return any(b.sample(x,y)>.6 for b in soil.impressions.get(cell,()))
    def work(self,order):
        g=self.g;L=g.land;make=u.MathLibrary.make_rot_from_zx;z4=self.zone
        for ci,cj in order:
            x0=-RIM+ci*AREA;y0=-RIM+cj*AREA;rnd=random.Random(L.seed*128+ci*9+cj);U=rnd.random;rows=[[] for _ in range(KINDS)];spots=[[] for _ in range(KINDS)]
            cuts=[(c[0],c[1],c[2],(c[3] if len(c)>3 else 165)*1.05) for c in g.s.cuts if x0-200<c[0]<x0+AREA+200 and y0-200<c[1]<y0+AREA+200 and c[2]>L.height(c[0],c[1])-200]
            for n in range(TRIES+TRIES//5):
                if not n%40:yield
                x=x0+U()*AREA;y=y0+U()*AREA
                # Skupiska z przerwami zamiast równej siatki.
                m=.5+.27*sin(x*.0061+z4[0]+1.3*sin(y*.0043))+.23*sin(y*.0083+z4[1]+1.1*sin(x*.0037)+2)
                far=max(abs(x),abs(y))-EDGE
                if U()>(.12+1.1*m)*(1 if far<0 else 1-far/(RIM-EDGE)) or on_trail(x,y):continue
                if any((a-x)**2+(b-y)**2<r for a,b,r in self.block.get((int(x//400),int(y//400)),())):continue
                z,nx,ny=self.floor(x,y);up=1/math.sqrt(1+nx*nx+ny*ny)
                if up<STEEP:continue
                w=zones(x,y,z4);p=[]
                for i in range(KINDS):p.append((w[0]*MIX[0][i]+w[1]*MIX[1][i]+w[2]*MIX[2][i])*max(.06,1+.95*sin(x*.0031*(1+i*.17)+y*.0027+i*2.1+z4[2])))
                k=rnd.choices(range(KINDS),p)[0];s=(.75+.55*U())*(.8+.45*m);a=U()*math.tau
                size=V(s*(.9+.25*U()),s,s*(.78+.44*U()))
                # Dopiero po losowaniu, żeby wykop nie przestawiał pozostałych kęp.
                if self.dug(x,y,z,cuts):continue
                rows[k].append(u.Transform(V(x,y,z-2),make(V(nx,ny,1),V(cos(a),sin(a),0)),size));spots[k].append((x,y,z))
            parts={}
            for k,t in enumerate(rows):
                if not t:continue
                c=component(g.soil.a,self.art[k],shadow=False);c.set_cull_distances(int(FAR*.97),int(FAR))
                if not self.skin:
                    self.skin=c.create_dynamic_material_instance(0,self.look);self.skin.set_vector_parameter_value('Zone',u.LinearColor(*z4));self.skin.set_scalar_parameter_value('Far',FAR)
                c.set_material(0,self.skin);c.add_instances(t,False,True);parts[k]=c;yield
            # Wykop w trakcie sadzenia tego obszaru.
            r=self.regions[ci,cj]=dict(parts=parts,spots=spots)
            for c in g.s.cuts[-3:]:self.clear(r,c[0],c[1],c[2],c[3] if len(c)>3 else 165)
    def clear(self,r,x,y,z,radius):
        cuts=((x,y,z,radius*1.05),);far=(radius*2)**2
        for k,c in r['parts'].items():
            row=r['spots'][k];gone=[i for i,q in enumerate(row) if q and (q[0]-x)**2+(q[1]-y)**2<far and self.dug(*q,cuts)]
            for i in gone:
                row[i]=None;c.update_instance_transform(i,self.hidden,False,i==gone[-1],True)
    def cut(self,x,y,z,radius):
        """Po wykopie znika trawa, która straciła grunt."""
        for i in range(int((x-2*radius+RIM)//AREA),int((x+2*radius+RIM)//AREA)+1):
            for j in range(int((y-2*radius+RIM)//AREA),int((y+2*radius+RIM)//AREA)+1):
                if (i,j) in self.regions:self.clear(self.regions[i,j],x,y,z,radius)
