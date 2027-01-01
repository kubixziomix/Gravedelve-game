"""Gotowy teren obok zapisu gry. Wczytanie odtwarza tylko wykopy, których tu brakuje.

Plik jest wyłącznie pamięcią podręczną. Gdy go nie ma, jest uszkodzony albo
pochodzi z innej wersji kodu, teren powstaje z listy wykopów jak dotychczas.
"""
import hashlib,json,os,struct,threading,time,zlib
from array import array
from pathlib import Path
import unreal as u
MAGIC=b'DKT1'
BUDGET=.003
L=u.GeometryScript_List
def version():
    # Zmiana kształtu wykopów lub mapy unieważnia wcześniejsze pliki.
    here=Path(__file__).parent
    h=hashlib.sha1(u.SystemLibrary.get_engine_version().encode())
    for name in ('dk_soil.py','dk_land.py','dk_terrain.py','world.json'):h.update((here/name).read_bytes())
    return h.hexdigest()
VERSION=version()
def signature(s,n):
    text=json.dumps([VERSION,s.land_seed,s.old_pits,s.cuts[:n]],separators=(',',':'))
    return hashlib.sha1(text.encode()).hexdigest()
def pick(result,cls):return next(x for x in result if isinstance(x,cls))
def facts(mesh):return [mesh.get_is_closed_mesh(),mesh.get_vertex_count(),mesh.get_triangle_count()]

def snap(mesh):
    """Generator. Oddaje sterowanie co kilka milisekund, zwraca bufory siatki."""
    points=L.convert_vector_list_to_array(pick(mesh.get_all_vertex_positions(False),u.GeometryScriptVectorList))
    faces=L.convert_triangle_list_to_array(pick(mesh.get_all_triangle_indices(False),u.GeometryScriptTriangleList))
    yield
    sets=[]
    for mixed in (True,False):
        colors=L.convert_color_list_to_array(pick(mesh.get_mesh_per_vertex_colors(mixed),u.GeometryScriptColorList))
        rows=[]
        for i in range(0,len(colors),1500):
            rows+=[(c.r,c.g,c.b) for c in colors[i:i+1500]]
            yield
        sets.append(rows)
    # Na styku warstw jeden wierzchołek ma kilka kolorów. Rozdziel go w pliku,
    # a po wczytaniu zszyj krawędzie, zachowując podział kolorów.
    mean,last=sets
    split={i for i,(a,b) in enumerate(zip(mean,last)) if max(abs(p-q) for p,q in zip(a,b))>1e-5}
    ids={};pts=array('d');cols=array('f');tris=array('i')
    for t,f in enumerate(faces):
        if not t%250:yield
        abc=f.x,f.y,f.z
        if abc[0]<0:continue
        if split.isdisjoint(abc):tint=[last[v] for v in abc]
        else:tint=[(c.r,c.g,c.b) for c in mesh.get_triangle_vertex_colors(t) if isinstance(c,u.LinearColor)]
        for v,c in zip(abc,tint):
            key=(v,c) if v in split else v
            n=ids.get(key)
            if n is None:
                n=ids[key]=len(ids);p=points[v]
                pts.extend((p.x,p.y,p.z));cols.extend(c)
            tris.append(n)
    return facts(mesh),len(ids),len(tris)//3,pts.tobytes()+cols.tobytes()+tris.tobytes()

def build(mesh,want,nv,nt,raw):
    a=nv*24;b=a+nv*12
    pts=array('d',raw[:a]);cols=array('f',raw[a:b]);tris=array('i',raw[b:])
    if len(tris)!=nt*3:raise ValueError('bufory')
    data=u.GeometryScriptSimpleMeshBuffers()
    data.set_editor_property('vertices',[u.Vector(*p) for p in zip(pts[::3],pts[1::3],pts[2::3])])
    data.set_editor_property('vertex_colors',[u.LinearColor(*c,1) for c in zip(cols[::3],cols[1::3],cols[2::3])])
    data.set_editor_property('triangles',[u.IntVector(*f) for f in zip(tris[::3],tris[1::3],tris[2::3])])
    mesh.reset();mesh.append_buffers_to_mesh(data,0)
    mesh.weld_mesh_edges(u.GeometryScriptWeldEdgesOptions())
    if facts(mesh)!=want:raise ValueError('siatka')

class Terrain:
    def __init__(self,soil):
        self.soil=soil;self.thread=None;self.reset()
    def reset(self):
        self.job=None;self.tiles={};self.changed=set();self.trail=[]
    @property
    def path(self):
        file=self.soil.g.s.file
        return file.with_suffix('.teren') if file else None
    def touch(self,parts,offset,rad,rz):
        # Każdy wykop przerywa zapis w toku. Zmienione kafle czekają na menu.
        self.job=None
        self.changed.update(parts)
        self.trail.append((*offset,rad,rz))
    def step(self):
        """Wywoływane tylko w menu, z małym limitem czasu na klatkę."""
        if self.job is None:
            if not self.changed or not self.path:return
            self.job=self.work()
        end=time.perf_counter()+BUDGET
        try:
            while time.perf_counter()<end:next(self.job)
        except StopIteration:self.job=None
        except Exception as error:
            # Rozgrywka nie zależy od tego pliku.
            self.job=None;self.changed.clear();self.tiles.clear();self.trail.clear();self.broken()
            u.log_warning('DK_TERRAIN zapis: '+repr(error))
    def broken(self):
        # Bez kompletu kafli nie wolno zapisać następnego pliku w tej sesji.
        self.changed=Never()
    def work(self):
        for i in sorted(self.changed):
            self.tiles[i]=yield from snap(self.soil.meshes[i])
            self.changed.discard(i)
        for row in list(self.soil.impressions.values()):
            for b in row:
                if b.raw is None:b.raw=flatten(b);yield
        while self.thread and self.thread.is_alive():yield
        path=self.path
        parts=self.pack()
        self.thread=threading.Thread(target=write,args=(path,*parts))
        self.thread.start()
    def pack(self):
        soil=self.soil;s=soil.g.s;n=len(s.cuts)
        seen={id(b):b for row in soil.impressions.values() for b in row}
        stamps=b''.join(b.raw for b in seen.values())
        head=dict(sign=signature(s,n),cuts=n,below=[[*k,j] for k,j in soil.below.items()],
                  removed=sorted(soil.removed),trail=self.trail[:],stamps=len(seen))
        return head,dict(self.tiles),stamps
    def load(self):
        """Zwraca liczbę wykopów odtworzonych z pliku."""
        if self.thread:self.thread.join();self.thread=None
        self.reset()
        path=self.path;soil=self.soil;s=soil.g.s
        if not path or not s.cuts or not path.is_file():return 0
        try:
            head,tiles,stamps=read(path)
            n=head['cuts']
            if not 0<n<=len(s.cuts) or head['sign']!=signature(s,n):return 0
            stamps=unpack(stamps,head['stamps'])
        except Exception as error:
            u.log_warning('DK_TERRAIN odczyt: '+repr(error));return 0
        try:
            for i,tile in tiles.items():build(soil.edit(i),*tile)
        except Exception as error:
            u.log_warning('DK_TERRAIN siatka: '+repr(error))
            for i in tiles:
                if i<soil.surfaces:soil.surface(i)
                else:soil.edit(i).reset()
            return 0
        soil.blend.update(tiles)
        for i,d,j in head['below']:soil.below[i,d]=j
        soil.applied.update(tuple(c)[:8] for c in s.cuts[:n])
        for b in stamps:soil.remember(b)
        for row in head['trail']:soil.g.veins.reveal(tuple(row[:3]),*row[3:])
        for k in head['removed']:soil.uproot(k)
        self.tiles=tiles;self.trail=[tuple(row) for row in head['trail']]
        return n

class Never(set):
    """Zbiór zmian po błędzie. Pozostaje pusty do następnego wczytania."""
    def update(self,*_):pass

def write(path,head,tiles,stamps):
    tmp=path.with_suffix('.teren.tmp')
    try:
        head['tiles']=[];blobs=[]
        for i,(want,nv,nt,raw) in tiles.items():
            blob=zlib.compress(raw,1)
            head['tiles'].append([i,want,nv,nt,len(blob)]);blobs.append(blob)
        top=json.dumps(head,separators=(',',':')).encode()
        body=struct.pack('<I',len(top))+top+b''.join(blobs)+zlib.compress(stamps,1)
        tmp.write_bytes(MAGIC+hashlib.sha1(body).digest()+body)
        os.replace(tmp,path)
    except OSError:
        # Poprzedni plik pozostaje poprawny, tylko obejmuje mniej wykopów.
        try:tmp.unlink()
        except OSError:pass

def read(path):
    data=path.read_bytes();body=data[24:]
    if data[:4]!=MAGIC or hashlib.sha1(body).digest()!=data[4:24]:raise ValueError('suma kontrolna')
    size,=struct.unpack_from('<I',body);at=4+size
    head=json.loads(body[4:at]);tiles={}
    for i,want,nv,nt,length in head['tiles']:
        tiles[i]=want,nv,nt,zlib.decompress(body[at:at+length]);at+=length
    return head,tiles,zlib.decompress(body[at:])

def flatten(b):
    data=array('d',(b.x,b.y,b.reach,b.depth,b.start,b.count,len(b.rows)))
    for line in b.rows:
        for pair in line:data.extend(pair)
    return data.tobytes()

def unpack(raw,count):
    from dk_soil import Impression
    v=array('d',raw);at=0;result=[]
    for _ in range(count):
        first=at
        x,y,reach,depth,start,size,rows=v[at:at+7];at+=7
        b=Impression(x,y,reach,depth);b.start=start;b.count=int(size)
        for _ in range(int(rows)):
            end=at+2*b.count
            b.rows.append(list(zip(v[at:end:2],v[at+1:end:2])));at=end
        b.raw=raw[first*8:at*8]
        result.append(b)
    if at!=len(v):raise ValueError('odciski')
    return result
