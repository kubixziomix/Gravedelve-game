"""Góry, wodospady i las za granicą mapy. Styl losuje się razem z mapą."""
import json,math,random
from pathlib import Path
import unreal as u
from dk_grass import component,asset
V=u.Vector;R=u.Rotator
STYLES='ABC'      # Ośnieżone szczyty, warstwowe klify, mroczne iglice.
ROWS=(0,500,1000,1500,2000,2300)
EDGE=8265.;COUNT=228
def style(seed):return random.Random(seed^0x6B1D).choice(STYLES)
class Border:
    def __init__(self,g):
        self.g=g;self.kind='';self.parts=[];self.wet=[]
        self.data=json.loads((Path(__file__).parents[1]/'Kraina'/'gory.json').read_text(encoding='utf-8'))
    def restart(self):
        k=style(self.g.land.seed)
        if k!=self.kind:
            for c in self.parts:c.call_method('K2_DestroyComponent',(c,))
            self.kind=k;a=self.g.soil.a;D=self.data[k];one=[u.Transform()]
            self.parts=c=[component(a,asset('Gory'+k)),component(a,asset('Woda'+k),shadow=False),component(a,asset('Mgielka'),shadow=False),component(a,asset('Jodelka'))]
            c[0].add_instances(one,False,True);c[1].add_instances(one,False,True)
            c[2].add_instances([u.Transform(V(x,y,z+q*60),R(yaw=b),V(w*q/50,w*q/50,w*q/62)) for x,y,z,w,b in D['mist'] for q in (1.2,2.1)],False,True)
            c[3].add_instances([u.Transform(V(x,y,z),R(yaw=b),V(q,q,q)) for x,y,z,b,q in D['firs']],False,True)
            self.wet=[q.create_dynamic_material_instance(0,q.get_material(0)) for q in c[1:3]]
        self.apron()
    def apron(self):
        """Pas ziemi od krawędzi mapy do podnóża gór. Zależy od wzgórz tej mapy."""
        L=self.g.land;T=self.data[self.kind]['foot'];v=[];t=[];E=EDGE;N=COUNT
        for j,d in enumerate(ROWS):
            for i in range(N):
                f=(i%57)/57*2-1;x,y=((E,E*f),(-E*f,E),(-E,-E*f),(E*f,-E))[i//57];k=1+d/E;x*=k;y*=k
                f=min(1,d/2000);f=f*f*(3-2*f);h=L.height(x,y);v.append(V(x,y,h if not j else h*(1-f)+T[j-1][i]*f-(70 if d>2000 else 0)))
        for j in range(len(ROWS)-1):
            for i in range(N):a=j*N+i;b=j*N+(i+1)%N;t+=[u.IntVector(a,b,a+N),u.IntVector(b,b+N,a+N)]
        self.rows=[[(p.x,p.y,p.z) for p in v[j*N:(j+1)*N]] for j in range(len(ROWS))]
        q=u.GeometryScriptSimpleMeshBuffers()
        q.set_editor_property('vertices',v);q.set_editor_property('vertex_colors',[u.LinearColor(.062,.157,.038,1)]*len(v));q.set_editor_property('triangles',t)
        m=self.g.soil.apron.get_dynamic_mesh();m.reset();m.append_buffers_to_mesh(q,0);m.set_per_vertex_normals()
    def floor(self,x,y):
        """Wysokość i normalna pasa przed górami w dowolnym punkcie."""
        m=max(abs(x),abs(y));d=(m/EDGE-1)*EDGE;j=max(i for i in range(len(ROWS)-1) if ROWS[i]<=d)
        side=0 if x==m else 1 if y==m else 2 if x==-m else 3;f=((y,-x,-y,x)[side]/m+1)*28.5;i=min(56,int(f))+57*side;k=(i+1)%COUNT
        a,b,c,e=self.rows[j][i],self.rows[j][k],self.rows[j+1][i],self.rows[j+1][k]
        for p,q,r in ((a,b,c),(b,e,c)):
            ux,uy,uz=(q[n]-p[n] for n in range(3));vx,vy,vz=(r[n]-p[n] for n in range(3));det=ux*vy-uy*vx;s=((x-p[0])*vy-(y-p[1])*vx)/det;t=((y-p[1])*ux-(x-p[0])*uy)/det
            if s>-.01 and t>-.01 and s+t<1.01:return p[2]+uz*s+vz*t,(vz*uy-uz*vy)/det,(uz*vx-vz*ux)/det
        return a[2],0.,0.
    def light(self,f):
        for m in self.wet:m.set_scalar_parameter_value('Light',f)
    def visible(self,show):
        for c in self.parts:c.set_visibility(show,False)
        self.g.soil.apron.set_visibility(show,False)
