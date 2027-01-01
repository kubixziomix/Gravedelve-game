"""Seeded mineral field. Coordinates in centimetres below the local surface."""
import math,random
from functools import lru_cache

# Material, start, end, horizontal cell width, vertical spacing.
BEDS=((3,105,620,148,135),(4,320,1120,204,173),(5,775,1760,266,205),
      (6,1460,2720,335,261),(7,2390,4070,440,354),(8,3620,5730,630,435),
      (9,5610,8870,1280,790))

class Field:
    def __init__(self,land,mined):
        self.land=land
        self.taken=set(mined)
        self.cell=lru_cache(maxsize=2048)(self._cell)
    def _cell(self,k,x,y,j):
        kind,start,end,width,height=BEDS[k]
        uid=f'{kind}/{x}/{y}/{j}'
        rng=random.Random(str(self.land.seed)+'/'+uid)
        px=(x+rng.uniform(.14,.86))*width
        py=(y+rng.uniform(.14,.86))*width
        depth=start+(j+rng.uniform(.12,.88))*height
        if depth>=end or max(abs(px),abs(py))>7940:return
        z=self.land.height(px,py)-depth
        return uid,kind,(px,py,z),rng.uniform(.86,1.22),rng.uniform(-180,180)
    def near(self,center,radius,vertical):
        x,y,z=center
        depth=self.land.height(x,y)-z
        for k,(_,start,end,width,height) in enumerate(BEDS):
            if depth+vertical+radius+150<start or depth-vertical-radius-150>end:continue
            for ix in range(math.floor((x-radius)/width),math.floor((x+radius)/width)+1):
                for iy in range(math.floor((y-radius)/width),math.floor((y+radius)/width)+1):
                    for j in range(max(0,int((depth-start-vertical-radius-150)//height)),min(math.ceil((end-start)/height),int((depth-start+vertical+radius+150)//height)+1)):
                        record=self.cell(k,ix,iy,j)
                        if not record or record[0] in self.taken:continue
                        px,py,pz=record[2]
                        if abs(pz-z)<=vertical and (px-x)**2+(py-y)**2<=radius**2:yield record
