"""Stogi z kłębów stałej wielkości oraz luźne źdźbła wypadające przy zbieraniu.

Kształt stogu to powierzchnia nad gruntem. Zbieranie obniża ją od góry i od strony gracza,
więc siano zawsze leży jak usypany stos. Ten sam zapis daje ten sam kształt.
"""
import math,random
from math import sin,cos,hypot
import unreal as u
from dk_grass import component,asset
V=u.Vector;R=u.Rotator
VARIANTS=14
STEP=25.;LAYER=17.
STRAWS=15         # 0-6 pojedyncze, 7-9 z kłosem, 10-14 kilka naraz.
KEEP=90;LIFE=100. # Ile źdźbeł i jak długo leży na ziemi.
def smin(a,b,k):
    h=max(k-abs(a-b),0)/k;return min(a,b)-h*h*k*.25
class Shape:
    """Kopa pomiędzy okrągłą a szeroką. Wariant ustala sylwetkę, ziarno szczegóły."""
    def __init__(self,variant,seed):
        v=random.Random(7000+variant);r=random.Random(seed);U=v.uniform;J=r.uniform
        self.H=U(108,140)*J(.95,1.05);self.rx=U(116,142)*J(.96,1.04);self.ry=U(100,114)*J(.96,1.04)
        self.e=U(1.9,2.5);self.q=U(.60,.80);self.yaw=J(0,math.tau);self.ph=[J(0,math.tau) for _ in range(6)]
        self.lobe=[U(.02,.075),U(.02,.06),U(.01,.035)];self.peak=(U(-.16,.16),U(-.16,.16))
        a=J(0,math.tau);self.hump=(cos(a)*U(25,55),sin(a)*U(20,42),U(-14,20),U(30,44))
        self.cols=[];n=int(165/STEP)+1
        for j in range(-n,n+1):
            for i in range(-n,n+1):
                x=(i+.5*(j%2))*STEP+J(-6,6);y=j*STEP*.88+J(-6,6)
                h=self.full(x,y)
                if h<4:continue
                rows=[(7+LAYER*k+J(-3.5,3.5),J(0,360),J(-7,7),J(-7,7),J(.94,1.12),r.randrange(3),J(-.5,.5)) for k in range(1+int(h/LAYER))]
                self.cols.append((x,y,h,self.full(x+8,y),self.full(x,y+8),rows))
        self.volume=sum(c[2] for c in self.cols);self.reach=max(hypot(c[0],c[1]) for c in self.cols)+14
        self.count=[sum(q[5]==k for c in self.cols for q in c[5]) for k in range(3)]
    def full(self,x,y):
        c,s=cos(self.yaw),sin(self.yaw);a=x*c+y*s;b=y*c-x*s;t=math.atan2(b,a);p=self.ph
        w=1+self.lobe[0]*sin(2*t+p[0])+self.lobe[1]*sin(3*t+p[1])+self.lobe[2]*sin(5*t+p[2])
        k=hypot(a/self.rx,b/self.ry)/w
        if k>=1:return (1-k)*300
        # Przesunięty wierzchołek i drugi garb psują idealną symetrię.
        m=hypot((a-self.peak[0]*self.rx*(1-k))/self.rx,(b-self.peak[1]*self.ry*(1-k))/self.ry)/w
        h=self.H*max(0,1-min(1,m)**self.e)**self.q
        h+=self.hump[2]*math.exp(-((a-self.hump[0])**2+(b-self.hump[1])**2)/(2*self.hump[3]**2))+4*sin(x*.055+p[3])+4*sin(y*.061+p[4])
        return smin(h,6+2.5*(1-k)*self.ry,16)
    def cutter(self,left,side):
        """Pochyła, nierówna płaszczyzna zbierania. Niżej od strony gracza."""
        a=math.radians(side);c,s=cos(a),sin(a);f=min(1,left/.42);f=f*f*(3-2*f);tilt=.10+.50*f;p=self.ph;dig=30*f*min(1,(1-left)*9)
        hx,hy=c*self.rx*.5,s*self.ry*.5;amp=.35+.65*f
        def cut(x,y):
            d=x*c+y*s;q=y*c-x*s
            return -tilt*d+.0016*q*q*f+amp*(8*sin(x*.041+p[1])+7*sin(y*.047+p[2])+5*sin((x+y)*.083+p[5]))-dig*math.exp(-((x-hx)**2+(y-hy)**2)/3600)
        return cut
    def level(self,cut,left):
        rows=[(c[2],cut(c[0],c[1])) for c in self.cols];lo,hi=-120.,420.;goal=left*self.volume
        for _ in range(15):
            z=(lo+hi)/2
            if sum(max(0,min(h,z+q)) for h,q in rows)<goal:lo=z
            else:hi=z
        return hi
    def wads(self,left,side):
        """Położenia kłębów: (rodzaj, x, y, z, normalna, obrót, skala) albo None, gdy kłąb zabrano."""
        full=left>=1
        if not full:cut=self.cutter(left,side);top=self.level(cut,left)
        for x,y,h0,hx,hy,rows in self.cols:
            if full:h=h0
            else:
                h=smin(h0,top+cut(x,y),16);hx=smin(hx,top+cut(x+8,y),16);hy=smin(hy,top+cut(x,y+8),16)
            gx=max(-2.6,min(2.6,(h-hx)/8));gy=max(-2.6,min(2.6,(h-hy)/8));slope=math.sqrt(1+gx*gx+gy*gy)
            on=[i for i,q in enumerate(rows) if q[0]<=h-3];last=on[-1] if on else 0 if h>3 else -1
            base=math.degrees(math.atan2(y,x))+90
            for i,(z,yaw,p,r,size,kind,tw) in enumerate(rows):
                if i>last or (i<last and (h-z)/slope>34):yield kind,None;continue
                if i==last:z=h-8
                yield kind,(x-gx*3/slope,y-gy*3/slope,z,(gx*.8+p*.014,gy*.8+r*.014),base+tw*95,size)
class Hay:
    def __init__(self,g):
        self.g=g;self.wad=[asset(f'Klab{k}') for k in range(3)];self.litter=[asset('Sciolka0'),asset('Sciolka1')]
        self.art=[asset(f'Zdzblo{k}') for k in range(STRAWS)];self.stacks={};self.straws=[];self.rng=random.Random()
        self.gone=u.Transform(V(0,0,-400),R(),V(.01,.01,.01));self.pool=None
    def place(self,key,x,y,z):
        g=self.g;a=g.objects[key];n=sorted(k for k,m in g.meta.items() if m['kind']=='hay').index(key)
        seed=g.land.seed*16+n;order=list(range(VARIANTS));random.Random(g.land.seed).shuffle(order);shape=Shape(order[n%VARIANTS],seed)
        t=self.stacks.get(key)
        if not t:
            a.static_mesh_component.set_static_mesh(None)
            t=self.stacks[key]=dict(parts=[component(a,m,u.InstancedStaticMeshComponent) for m in self.wad],litter=[component(a,m,u.InstancedStaticMeshComponent,False) for m in self.litter])
            for c in t['parts']:
                c.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY);c.set_collision_response_to_all_channels(u.CollisionResponseType.ECR_IGNORE)
                c.set_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY,u.CollisionResponseType.ECR_BLOCK)
        for c in t['parts']+t['litter']:c.clear_instances()
        t.update(shape=shape,reach=shape.reach,p=(x,y,z),new=True)
    def base(self,t,x,y):
        """Grunt pod kłębem względem środka stogu, razem z wykopami."""
        X=t['p'][0]+x;Y=t['p'][1]+y;soil=self.g.soil;z=soil.terrain_z(X,Y)-t['p'][2]
        dug=[b.sample(X,Y) for b in soil.impressions.get((int((X+8265)//870),int((Y+8265)//870)),())]
        return z-max(dug,default=0.)
    def show(self,key,hits):
        """Ustawia wszystkie kłęby dla bieżącej ilości siana."""
        t=self.stacks[key];shape=t['shape'];side=self.g.s.hay_side.get(key,0.);rows=[[],[],[]];make=u.MathLibrary.make_rot_from_zx
        for kind,q in shape.wads(max(0.,1-hits/100),side):
            if not q:rows[kind].append(self.gone);continue
            x,y,z,(gx,gy),yaw,s=q;a=math.radians(yaw)
            rows[kind].append(u.Transform(V(x,y,z+self.base(t,x,y)),make(V(gx,gy,1),V(cos(a),sin(a),0)),V(s,s,s)))
        for c,row in zip(t['parts'],rows):
            if t['new']:c.add_instances(row,False,False)
            else:c.batch_update_instances_transforms(0,row,False,True,True)
        if t['new']:
            # Luźne siano łączy stóg z trawą.
            r=random.Random(self.g.land.seed+len(key));rows=[[],[]]
            for i in range(16):
                a=i*2.4+r.uniform(-.3,.3);e=shape.reach*(r.uniform(.72,1.16) if i<13 else .4);x,y=cos(a)*e,sin(a)*e;s=r.uniform(.8,1.25)
                h=10.;gx=(self.base(t,x-h,y)-self.base(t,x+h,y))/(2*h);gy=(self.base(t,x,y-h)-self.base(t,x,y+h))/(2*h)
                rows[i%2].append(u.Transform(V(x,y,self.base(t,x,y)+.3),make(V(gx,gy,1),V(cos(i),sin(i),0)),V(s,s,s)))
            for c,row in zip(t['litter'],rows):c.add_instances(row,False,False)
            t['new']=False
    def harvest(self,key,hits,point):
        """Jedno uderzenie: ubytek od strony gracza, potem luźne źdźbła."""
        g=self.g;t=self.stacks[key];p=g.p.get_actor_location();want=math.degrees(math.atan2(p.y-t['p'][1],p.x-t['p'][0]));old=g.s.hay_side.get(key)
        if old is None:side=want
        else:
            # Przejście na drugą stronę przesuwa ubytek stopniowo.
            d=(want-old+180)%360-180;side=old+max(-7,min(7,d))
        g.s.hay_side[key]=round(side,1);self.show(key,hits);self.drop(point,want)
    def drop(self,point,yaw):
        r=self.rng;U=r.uniform
        if not self.pool:
            self.pool=[component(self.g.soil.a,m,u.InstancedStaticMeshComponent) for m in self.art]
            for c in self.pool:c.add_instances([self.gone]*12,False,True)
            self.free=[list(range(12)) for _ in self.pool]
        # Czasem jedno źdźbło, czasem kilka.
        n=r.choices((1,2,3,4,5,7),(30,24,18,13,9,6))[0]
        for _ in range(n):
            kinds=[k for k in range(STRAWS) if self.free[k]]
            if len(self.straws)>=KEEP or not kinds:self.lose(self.straws[0]);kinds=[k for k in range(STRAWS) if self.free[k]]
            k=r.choices(kinds,[1. if q<10 else .45 for q in kinds])[0];a=math.radians(yaw+U(-65,65));v=U(50,165);s=U(.86,1.16)
            self.straws.append(dict(k=k,i=self.free[k].pop(),p=[point[0]+cos(a)*9+U(-9,9),point[1]+sin(a)*9+U(-9,9),point[2]+U(-6,10)],v=[cos(a)*v,sin(a)*v,U(60,190)],
                a=[U(0,360),U(-50,50),U(-180,180)],w=[U(-260,260),U(-300,300),U(-380,380)],s=(s,s*U(.9,1.2),s*U(.9,1.2)),t=0.,rest=False))
    def lose(self,q):
        self.pool[q['k']].update_instance_transform(q['i'],self.gone,True,True,True);self.free[q['k']].append(q['i']);self.straws.remove(q)
    def ground(self,x,y,z):
        hit=u.SystemLibrary.line_trace_single(self.g.w,V(x,y,z+60),V(x,y,z-900),u.TraceTypeQuery.ECC_VISIBILITY,True,[self.g.p,self.g.tool,*self.g.veins.plants],u.DrawDebugTrace.NONE)
        if hit:h=hit.to_dict();return h['impact_point'].z,h['impact_normal']
        return None
    def step(self,dt):
        for q in self.straws[:]:
            q['t']+=dt
            if q['rest']:
                if q['t']>LIFE:self.lose(q)
                continue
            p,v,a=q['p'],q['v'],q['a'];air=math.exp(-dt*1.5)
            v[0]*=air;v[1]*=air;v[2]=max(-250.,v[2]-620*dt)
            old=p[2]
            for i in range(3):p[i]+=v[i]*dt;a[i]+=q['w'][i]*dt
            rot=R(yaw=a[0],pitch=a[1],roll=a[2])
            if v[2]<0:
                # Lot w dół: sprawdź grunt tylko na odcinku tej klatki.
                floor=self.ground(p[0],p[1],old)
                if floor is None or q['t']>6:self.lose(q);continue
                if p[2]<=floor[0]+1.2:
                    b=math.radians(a[0]);rot=u.MathLibrary.make_rot_from_xz(V(cos(b),sin(b),0),floor[1])
                    # Oś źdźbła w płaszczyźnie gruntu.
                    n=floor[1];d=cos(b)*n.x+sin(b)*n.y;rot=u.MathLibrary.make_rot_from_zx(n,V(cos(b)-d*n.x,sin(b)-d*n.y,-d*n.z))
                    p[2]=floor[0]+.35;q['rest']=True;q['t']=self.rng.uniform(0,25)
            self.pool[q['k']].update_instance_transform(q['i'],u.Transform(V(*p),rot,V(*q['s'])),True,True,True)
    def dig(self,x,y,radius):
        """Wykop obok: stóg osiada, a leżące źdźbła spadają na nowe dno."""
        for q in self.straws:
            if q['rest'] and hypot(q['p'][0]-x,q['p'][1]-y)<radius*1.5:q.update(rest=False,t=0.,v=[0.,0.,0.],w=[0.,20.,40.])
        for k,t in self.stacks.items():
            if k not in self.g.soil.removed and hypot(t['p'][0]-x,t['p'][1]-y)<radius*1.6+t['reach'] and k in self.g.nodes:self.show(k,self.g.nodes[k]['hits'])
    def clear(self):
        while self.straws:self.lose(self.straws[-1])
