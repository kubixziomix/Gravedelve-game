"""Deterministic surface for one run. Positions and elevations are in cm."""
import random
from math import hypot,sin,cos,tau,pi
SPIRES=((6800,-2000),(7020,-1320),(7530,-2310),(4500,-6290),(-4410,6310),(-6850,1120),(-1700,-6050))
ARCHES=((5310,0),(-4680,1100),(4800,-5400),(5330,5120))
CAMP=((840,-585,310),(287,-1120,334),(1450,-1002,325),(557,-524,190),(0,0,290))
def on_trail(x,y):
    # Centre of the same worn route as the M_Heath material.
    centre=-310+.058*x+124*sin(x*.00235)+53*cos(x*.00546)
    return (-180<x<5520 and abs(y-centre)<97) or hypot((x-660)*.75,y+801)<451
def ease(x):
    if x>=1:return 1.
    if x<=0:return 0.
    return x*x*(3-2*x)
def original(x,y):
    amp=min(1,max(0,(hypot(x,y)-2270)/1420))
    gate=min(1,max(0,(hypot(x-5310,y)-680)/995))
    return amp*gate*(129+116*sin(x*.0014+y*.00047)+70*cos(y*.0021)+33*sin(x*.003+y*.002))
class Landscape:
    def __init__(self,seed,old_pits=()):
        self.seed=seed
        rng=random.Random(seed)
        self.old_pits=tuple(old_pits)
        self.phase=[rng.uniform(-pi,pi) for _ in range(7)]
        self.xx=cos(self.phase[0]);self.yy=sin(self.phase[0])
        self.anchors=[(x,y,520) for x,y in SPIRES]+[(x,y,590) for x,y in ARCHES]+[(x,y,580) for x,y in old_pits]
        self.hills=[]
        for i in range(6):
            a=(i+rng.random())*tau/6
            r=rng.uniform(3300,6100)
            self.hills.append((cos(a)*r,sin(a)*r,rng.uniform(1580,2830),rng.uniform(200,475)))
    def height(self,x,y):
        dist=hypot(x,y)
        if dist<1810:return 0.
        weight=ease((dist-1810)/1650)
        for a,b,r in self.anchors:
            if abs(a-x)>r+1450 or abs(b-y)>r+1450:continue
            weight=min(weight,ease((hypot(a-x,b-y)-r)/1450))
        if not weight:return original(x,y)
        u=x*self.xx+y*self.yy;v=y*self.xx-x*self.yy;p=self.phase
        elev=91+97*sin(.00095*u+p[1])+95*cos(.00086*v+p[2])
        elev+=48*sin(.00193*u+.00067*v+p[3])+25*cos(.00246*v-.00161*u+p[4])
        elev+=12*sin(.004*x+.0022*y+p[5])+8*cos(.0036*y+p[6])
        for a,b,r,h in self.hills:
            q=((a-x)**2+(b-y)**2)/(r*r)
            if q<1:elev+=h*(1-q)**2
        return original(x,y)*(1-weight)+elev*weight
    def layout(self,meta):
        rng=random.Random(self.seed ^ 0x81498)
        R=rng.uniform
        used=[(x,y,560) for x,y in SPIRES]+[(x,y,570) for x,y in ARCHES]+list(CAMP)
        def reserve(x,y,r):
            if max(abs(x),abs(y))>7330:return False
            if any(hypot(a-x,b-y)<max(d,r) for a,b,d in used):return False
            used.append((x,y,r));return True
        def spot(i,kind):
            if kind=='hay' and not i:
                x,y=438,63
                reserve(x,y,460)
                return x,y
            for j in range(300):
                if kind=='hay':
                    theta=i*tau/6+R(-.4,.4);d=R(1940,6250)
                elif i<4 and j<90:
                    theta=i*pi*.5+R(-.39,.38)+.47;d=R(1260,2850)
                else:
                    theta=R(0,tau);d=R(2350,8410)
                x,y=round(cos(theta)*d),round(sin(theta)*d)
                if (-180<x<2300 and -1410<y<225) or on_trail(x,y):continue
                if reserve(x,y,840 if kind=='hay' else 540):return x,y
            raise RuntimeError('No valid surface position')
        # Separate random streams: visual clutter does not move interactive nodes.
        for kind in ('hay','wood'):
            for i,key in enumerate(k for k,m in meta.items() if m['kind']==kind):
                x,y=spot(i,kind)
                size=R(.88,1.05) if kind=='hay' else R(.81,1.42)
                mesh='' if kind=='hay' else rng.choice(['BlackFir','SilverFir','WindBirch','CopperOak','BlackFir','WindBirch'])
                yield key,x,y,mesh,R(-180,180),size,size
        rng=random.Random(self.seed ^ 0x54A9601)
        R=rng.uniform
        index=0
        # Trawę sadzi dk_grass. Tutaj zostają kamyki.
        for key,m in meta.items():
            if m['kind']!='grass':continue
            for attempt in range(60):
                if index%5==1 or index%13==3:x,y=R(-2350,3050),R(-2200,2400)
                else:x,y=R(-7850,7850),R(-7850,7850)
                if any(hypot(a-x,b-y)<d*.88 for a,b,d in CAMP):continue
                if hypot(x-5300,y)<360 or hypot(x-438,y-63)<118:continue
                break
            index+=1
            size=R(.51,1.72)
            yield key,x,y,'Gravel',R(-180,180),size,size
