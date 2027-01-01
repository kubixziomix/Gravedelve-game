"""Ruchy zbierania w przestrzeni kamery. Czas znormalizowany do jednego zamachu."""
from math import sin,cos,radians

# Faza, położenie nadgarstka (cm), kąt trzonka, odchylenie i skręt.
# None na początku i końcu oznacza bieżącą pozę spoczynkową, wraz z oddechem.
SHOVEL=(
    (0,None),(.19,(31,23,-7,-34,-10,11)),(.30,(40,16,-10,-42,-13,4)),
    (.39,(55,12,-13,-50,-12,0)),(.45,(57,10,-16,-56,-9,0)),
    (.57,(46,11,-18,-47,-10,1)),(.70,(37,14,-11,-42,-10,6)),
    (.79,(34,24,-8,-43,3,17)),(.87,(35,30,-10,-49,17,51)),(1,None))
PICK=(
    (0,None),(.27,(29,22,-5,18,-16,10)),(.37,(28,21,-4,21,-14,8)),
    (.46,(38,16,-6,9,-14,4)),(.54,(54,12,-13,-8,-13,-2)),
    (.58,(54,12,-14,-10,-13,-2)),(.68,(42,14,-10,-2,-15,2)),
    (.80,(39,16,-13,-8,-14,3)),(1,None))
AXE=(
    (0,None),(.24,(30,31,-12,1,-17,40)),(.34,(31,32,-10,3,-23,48)),
    (.44,(42,29,-12,-3,-35,31)),(.52,(51,26,-16,-7,-51,18)),
    (.56,(52,23,-17,-8,-54,14)),(.65,(45,25,-14,-5,-46,19)),
    (.76,(38,26,-12,-8,-31,17)),(1,None))
CURVES={1:SHOVEL,2:PICK,3:AXE}
CONTACT={k:curve[3 if k==1 else 4][0] for k,curve in CURVES.items()}
RELEASE=.79

class Stroke:
    def __init__(self):
        self.target=''
        self.tool=0
        self.t=0.
        self.hit=False
        self.overflow=0.
        self.loaded=False
    def clear(self):
        self.target='';self.tool=0;self.t=0.;self.hit=False;self.loaded=False;self.overflow=0.
    def recover(self,dt):
        if not self.hit:return
        self.t+=(dt+self.overflow)/self.period
        self.overflow=0.
        if self.t>=1.:self.clear()
    def advance(self,k,tool,dt,period):
        if self.hit:return False
        if k!=self.target or tool!=self.tool:
            self.clear()
            self.tool=tool;self.target=k
            self.period=max(.31 if tool==3 else .29,period)
        self.t+=dt/self.period
        if self.t<CONTACT[tool]:return False
        # Nawet przy niskim FPS pokaż klatkę trafienia. Reszta czasu przechodzi
        # na wycofanie narzędzia. Efekty i nagroda mogą wystąpić tylko raz.
        self.overflow=(self.t-CONTACT[tool])*self.period
        self.t=CONTACT[tool];self.hit=True
        return True
    def pose(self,rest,angles):
        keys=CURVES[self.tool]
        for (start,a),(end,b) in zip(keys,keys[1:]):
            if self.t<=end:
                w=(self.t-start)/(end-start)
                # Wyhamuj przy zmianie kierunku, zachowaj impet przy wbiciu.
                if start==0 or end==1 or end<=.34 or start>=.56:w=w*w*(3-2*w)
                values=tuple(x+(y-x)*w for x,y in zip(a or rest+angles,b or rest+angles))
                return values[:3],values[3:]
        return rest,angles
    def correction(self,style,wrist,hand,angles):
        # W FPP narzędzie jest bliżej obiektywu. Zgraj projekcję końcówki z
        # promieniem celownika, uwzględniając długość każdego z trzech ostrzy.
        amount=max(0.,1-abs(self.t-CONTACT[self.tool])/.135)
        if not amount:return wrist
        x,z={1:((20,52),(19,50),(19,55)),2:((38,22),(38,18),(38,19)),
             3:((29,30),(31,26),(33,26))}[self.tool][style]
        def offset(angles,x,y,z):
            p,a,r=map(radians,angles)
            high=z*cos(r)-y*sin(r)
            side=y*cos(r)+z*sin(r)
            forward=x*cos(p)-high*sin(p)
            return forward*sin(a)+side*cos(a),x*sin(p)+high*cos(p)
        y1,z1=offset(hand,9,-3,0)
        y2,z2=offset(angles,x,0,z)
        amount=amount*amount*(3-2*amount)
        return (wrist[0],wrist[1]*(1-amount)-.925*(y1+y2)*amount,
                wrist[2]*(1-amount)-.925*(z1+z2)*amount)
