"""Niebo. Trzy palety mieszają się płynnie, a każda pora doby losuje własną."""
import math,random
import unreal as u
F=lambda *a:list(a)
SKIES={
'A':(dict(Zen=F(0.022,0.068,0.240),Mid=F(0.088,0.200,0.448),Hor=F(0.480,0.464,0.560),Glow=F(0.240,0.136,0.096),Core=F(3.2,2.7,2.1),Rim=F(1.0,.62,.38),CloudA=F(0.800,0.744,0.736),CloudB=F(0.320,0.304,0.464),Neb1=F(0,0,0),Neb2=F(0,0,0),Form=F(.085,.030,0,1.2),Cover=.66),
     dict(Zen=F(0.044,0.009,0.088),Mid=F(0.260,0.026,0.114),Hor=F(0.546,0.130,0.057),Glow=F(0.442,0.104,0.026),Core=F(3.4,1.5,.8),Rim=F(1.3,.32,.16),CloudA=F(0.650,0.156,0.114),CloudB=F(0.088,0.016,0.078),Neb1=F(.05,.01,.1),Neb2=F(.1,.01,.05)),
     dict(Zen=F(.006,.009,.034),Mid=F(.018,.020,.075),Hor=F(.065,.045,.13),Glow=F(.03,.035,.085),Core=F(1.5,1.6,2.0),Rim=F(.26,.24,.52),CloudA=F(.10,.095,.19),CloudB=F(.016,.014,.042),Neb1=F(.045,.014,.10),Neb2=F(.13,.018,.07),Form=F(.072,.028,0,1.2))),
'B':(dict(Zen=F(0.044,0.048,0.232),Mid=F(0.160,0.152,0.440),Hor=F(0.576,0.416,0.576),Glow=F(0.272,0.104,0.208),Core=F(3.0,2.5,2.4),Rim=F(1.0,.50,.72),CloudA=F(0.800,0.688,0.760),CloudB=F(0.280,0.216,0.448),Neb1=F(0,0,0),Neb2=F(0,0,0),Form=F(.055,.026,1,.55),Cover=.62),
     dict(Zen=F(0.026,0.008,0.104),Mid=F(0.140,0.018,0.218),Hor=F(0.468,0.083,0.218),Glow=F(0.343,0.057,0.187),Core=F(3.2,1.7,1.9),Rim=F(1.1,.24,.62),CloudA=F(0.530,0.125,0.322),CloudB=F(0.057,0.011,0.114),Neb1=F(.1,.01,.16),Neb2=F(.1,.01,.1)),
     dict(Zen=F(.010,.006,.040),Mid=F(.032,.014,.095),Hor=F(.10,.035,.17),Glow=F(.06,.025,.12),Core=F(1.7,1.5,2.1),Rim=F(.40,.20,.62),CloudA=F(.14,.070,.25),CloudB=F(.022,.010,.055),Neb1=F(.12,.016,.22),Neb2=F(.26,.022,.16),Form=F(.055,.026,1,.55))),
'C':(dict(Zen=F(0.048,0.104,0.240),Mid=F(0.160,0.256,0.416),Hor=F(0.560,0.496,0.480),Glow=F(0.200,0.128,0.096),Core=F(2.8,2.5,2.2),Rim=F(.85,.62,.48),CloudA=F(0.760,0.720,0.704),CloudB=F(0.384,0.368,0.464),Neb1=F(0,0,0),Neb2=F(0,0,0),Form=F(.13,.019,0,0.0),Cover=.70),
     dict(Zen=F(0.052,0.036,0.125),Mid=F(0.218,0.083,0.177),Hor=F(0.494,0.229,0.166),Glow=F(0.260,0.114,0.062),Core=F(3.0,1.9,1.4),Rim=F(1.0,.46,.34),CloudA=F(0.520,0.239,0.239),CloudB=F(0.130,0.057,0.130),Neb1=F(.03,.01,.05),Neb2=F(.04,.01,.03)),
     dict(Zen=F(.008,.014,.040),Mid=F(.022,.032,.080),Hor=F(.070,.070,.13),Glow=F(.03,.04,.07),Core=F(1.4,1.55,1.8),Rim=F(.20,.24,.40),CloudA=F(.10,.11,.17),CloudB=F(.018,.020,.040),Neb1=F(.02,.014,.05),Neb2=F(.04,.014,.04),Form=F(.11,.018,0,0.0)))}

NAMES='ABC'
COLORS=('Zen','Mid','Hor','Glow','Core','Rim','CloudA','CloudB','Neb1','Neb2')
def sat(f):return min(1.,max(0.,f))
def soft(f):f=sat(f);return f*f*(3-2*f)
def order(seed,slot,block):
    """Trzy style w losowej kolejności. Dwa razy z rzędu nie wypada ten sam."""
    def deal(b):q=list(NAMES);random.Random(f'{seed}/{slot}/{b}').shuffle(q);return q
    row=deal(block)
    if block and row[0]==deal(block-1)[2]:row[0],row[1]=row[1],row[0]
    return row
def choose(seed,slot,n):
    """Główny styl, domieszka drugiego i jej siła dla n-tej pory doby."""
    n=max(0,n);row=order(seed,slot,n//3);main=row[n%3];r=random.Random(f'{seed}/{slot}/{n}/mix')
    return main,r.choice([k for k in NAMES if k!=main]),r.uniform(0,.38)
def blend(a,b,f):return [p+(q-p)*f for p,q in zip(a,b)]
def palette(seed,slot,n,part):
    a,b,f=choose(seed,slot,n);A,B=SKIES[a][part],SKIES[b][part]
    P={k:blend(A[k],B[k],f) for k in COLORS}
    # Kształt smugi należy do głównego stylu. Mieszanie obrotów dawałoby przypadkowe formy.
    P['Form']=A.get('Form');P['Cover']=SKIES[a][0]['Cover']+(SKIES[b][0]['Cover']-SKIES[a][0]['Cover'])*f
    return P
class Sky:
    def __init__(self,g):
        self.g=g;self.dome=g.objects['dome'];self.dome.set_actor_scale3d(u.Vector(2.75,2.75,3.8))
        self.m=self.dome.static_mesh_component.create_dynamic_material_instance(0,u.load_asset('/Game/Kraina/M_Niebo'))
        self.key=None
    def days(self):
        """Numer doby. Czas gry rusza o ósmej rano."""
        s=self.g.s;return max(0,round((8+s.elapsed/30-s.day)/24))
    def update(self,h,sun,light):
        """Ustawia niebo i zwraca kolor horyzontu. h: wysokość słońca, light: kierunek światła."""
        s=self.g.s;n=self.days();seed=s.land_seed;late=s.day>=12
        # Zmiana doby każdej palety wypada wtedy, gdy nie ma ona żadnego udziału.
        key=(seed,n,late)
        if key!=self.key:
            self.key=key;self.P=(palette(seed,'dzien',n,0),palette(seed,'zachod' if late else 'wschod',n,1),palette(seed,'noc',n+int(late),2))
        D,Z,N=self.P;dusk=soft(1-abs(h)*2.6);C=u.LinearColor;m=self.m;hor=None
        # Słońce gaśnie o zmierzchu, a księżyc zapala się w tym samym miejscu światła.
        body=sat((abs(h+.06)-.02)*9)
        for k in COLORS:
            c=blend(blend(N[k],D[k],sun),Z[k],dusk)
            if k=='Hor':hor=c
            if k in('Core','Rim'):c=[q*body for q in c]
            m.set_vector_parameter_value(k,C(*c,1))
        form=(D if h>-.06 else N)['Form'];m.set_vector_parameter_value('Form',C(*form))
        m.set_vector_parameter_value('Sun',C(-light.x,-light.y,-light.z,0))
        m.set_scalar_parameter_value('Cover',blend([N['Cover']],[D['Cover']],sun)[0]);m.set_scalar_parameter_value('Night',(1-sun)*(1-.85*dusk))
        p=self.g.p.get_actor_location();self.dome.set_actor_location(u.Vector(p.x,p.y,0),False,True)
        return hor,dusk
