"""Działanie premii specjalnych w świecie gry. Liczby i opisy są w dk_gifts.py."""
import math,random
import unreal as u
from dk_core import *
from dk_field import BEDS
V=u.Vector
RUSH_HITS=12      # Tyle trafień z rzędu daje pełny Rozpęd.
RUSH_PAUSE=2.5    # Po tylu sekundach bez trafienia Rozpęd znika.
class Boons:
    def reset_boons(self):
        self.digs=0;self.reaped=0;self.rush=0;self.rush_left=0.;self.blast=False
        self.pulling={};self.toppling=[];self.magnet_in=0.;self.dodged=0.
    def pace(self,i):
        """Ile razy szybciej kopie Rozpęd."""
        return 1+self.s.gift(RUSH)*.01*self.rush/RUSH_HITS if i>1 else 1.
    def dig_shape(self,stone):
        """Wymiary uderzenia po Świdrze i Wybuchowym ciosie. Granice wynikają z siatki terenu."""
        s=self.s;radius,depth=s.dig_size(stone)
        if radius<1:return radius,depth
        pitch=(self.pc.get_control_rotation().pitch+180)%360-180
        if s.gifts[DRILL] and pitch<=-68:radius=max(50,round(radius*.75));depth=min(165,round(depth*(1+s.gift(DRILL)/100)))
        if self.blast:radius=min(165,max(90,round(radius*1.5)));depth=min(165,max(40,depth*2))
        return radius,depth
    def dug(self,i,point):
        """Po udanym kopnięciu: mnożnik urobku i liczniki."""
        s=self.s;times=s.gift(BLAST) if self.blast else 1
        if self.blast:
            self.sound('Stone',.5);self.sound('Fall',.34);self.flash=.16
        self.digs+=1;self.rush=min(RUSH_HITS,self.rush+1);self.rush_left=RUSH_PAUSE
        return times
    def reap(self,t):
        """Żniwiarz: co dziesiąty zbiór zabiera więcej siana ze stogu."""
        self.reaped+=1;n=self.s.gift(REAPER)
        if not n or self.reaped%10:return 1
        n=max(1,min(n,100-t['hits']));t['hits']+=n-1
        return n
    def topple(self,key):
        """Domino: najbliższe stojące drzewa padają po kolei."""
        n=self.s.gift(DOMINO)
        if not n:return
        x,y,_=self.nodes[key]['p'];busy={k for _,k in self.toppling}
        near=sorted((math.hypot(t['p'][0]-x,t['p'][1]-y),k) for k,t in self.nodes.items() if t['k']==1 and t['cool']<=0 and k!=key and k not in busy and k not in self.soil.removed)
        for j,(d,k) in enumerate(near[:n]):
            if d<2600:self.toppling.append([.35+.3*j,k])
    def fell_neighbours(self,dt):
        for q in self.toppling[:]:
            q[0]-=dt
            if q[0]>0:continue
            self.toppling.remove(q);k=q[1];t=self.nodes.get(k)
            if not t or t['cool']>0 or k in self.soil.removed or k in self.debris.falling:continue
            t['hits']=3;t['cool']=self.s.trees[k]=self.regrowth();self.debris.fell(k)
            got,msg=self.s.harvest(1,free=True)
            if got:self.popup(1,got,self.s.last_gain)
    def regrowth(self):return max(1.3,42/(1+.055*self.s.level))
    def vein(self,kind,uid,xyz):
        """Żyła: najbliższa taka sama ruda wysuwa się w miejscu wykopanej."""
        s=self.s;v=self.veins
        if random.random()>=s.gift(VEIN)/100:return
        _,_,_,w,h=BEDS[kind-3];best=None
        for k in (1.5,3.):
            best=min(((math.dist(r[2],xyz),r) for r in v.field.near(xyz,w*k,h*k) if r[1]==kind and r[0]!=uid and r[0] not in v.exposed),default=None)
            if best:break
        if best:
            r=best[1];v.exposed[r[0]]=(r[0],kind,(xyz[0],xyz[1],xyz[2]+22),r[3],r[4]);v.origin=None
            self.sound('Ready',.3)
    def magnet(self,dt,p):
        """Magnes: odsłonięta ruda leci do gracza i trafia do plecaka."""
        s=self.s;v=self.veins
        for k,(uid,t,start) in list(self.pulling.items()):
            rec=v.active.get(k)
            if not rec or rec[0]!=uid:del self.pulling[k];continue
            t+=dt/.38;f=min(1.,t)**2;ob=self.objects[k]
            ob.set_actor_location(V(*[a+(b-a)*f for a,b in zip(start,(p[0],p[1],p[2]-20))]),False,True)
            self.pulling[k]=(uid,t,start)
            if t<1:continue
            del self.pulling[k];kind=rec[1];got=v.mine(k,True)
            if got:
                self.popup(kind,got,s.last_gain);self.sound('Ore',.3);self.vein(kind,uid,start)
                if s.pending:self.open('level');return
            else:v.origin=None;v.settle=True
        self.magnet_in-=dt
        if self.magnet_in>0 or not s.gifts[MAGNET] or not s.tools[2] or len(self.pulling)>2:return
        self.magnet_in=.16;reach=s.gift(MAGNET)*100
        for k,rec in sorted(v.active.items(),key=lambda q:math.dist(q[1][2],p)):
            if k in self.pulling:continue
            a=self.objects[k].get_actor_location();q=(a.x,a.y,a.z)
            if math.dist(q,p)>reach:
                continue
            if s.load+WT[rec[1]]*(1+len(self.pulling))>s.limit:break
            if not self.visible(k,q):continue
            if k==v.light:v.highlight()
            self.pulling[k]=(rec[0],0.,q);break
    def visible(self,k,q):
        """Ruda jest odsłonięta, gdy z oczu gracza nie zasłania jej grunt."""
        eye=self.pc.player_camera_manager.get_camera_location();ob=self.objects[k]
        skip=[self.p,self.tool,*[o for o in self.veins.nodes if o!=ob]]
        hit=u.SystemLibrary.line_trace_single(self.w,eye,V(q[0],q[1],q[2]+6),u.TraceTypeQuery.ECC_VISIBILITY,True,skip,u.DrawDebugTrace.NONE)
        return not hit or hit.to_dict()['hit_actor']==ob
    def courier(self):
        """Kurier: pełny plecak sprzedaje się bez powrotu do depozytu."""
        s=self.s
        if not s.gifts[COURIER] or s.courier>0 or self.zone or not any(s.bag) or s.load+WT[10]<=s.cap:return
        s.courier=s.gift(COURIER)*60.;self.say('Kurier   •   '+s.deposit(0),3.2);self.sound('Coins',.3)
    def spikes(self,p):
        """Kolce: unik w chwili ciosu rani wszystkich obok."""
        s=self.s
        if not s.gifts[SPIKES] or self.dodged<=0:return
        self.dodged=0.;dmg=max(1,round(s.attack*s.gift(SPIKES)/100))
        for e in self.enemies:
            q=e['p']
            if e['dead'] or not e['aggro'] or math.dist(q[:2],p[:2])>420:continue
            if e['id']==3 and not all(j['dead'] for j in self.enemies[:3]):continue
            self.sound('Flesh',.34);self.debris.impact(10,(q[0],q[1],q[2]+143));self.wound(e,dmg)
    def wound(self,e,dmg):
        """Obrażenia i śmierć wroga. Zwraca True, gdy zginął."""
        s=self.s;i=e['id'];boss=i==3;q=e['p'];e['hp']-=dmg
        if e['hp']>0:return False
        self.sound('Perish',.4,.1)
        e['dead']=True;self.hide('mob'+str(i));self.hide('signal'+str(i))
        k='loot'+str(i);self.hide(k,False);self.objects[k].set_actor_location(V(*q),False,True)
        if boss:s.boss=True
        gold=s.bounty()
        if boss or gold:s.save()
        self.say(('Król Cierni upadł' if boss else 'Pokutnik pokonany')+(f'    /    +{num(gold)} złota' if gold else '')+'    /    E przy skrzyni z łupem',3)
        self.threat=None
        return True
    def boons(self,dt,p):
        self.rush_left-=dt;self.dodged-=dt
        if self.rush_left<=0:self.rush=0
        if self.toppling:self.fell_neighbours(dt)
        if not self.zone:
            self.magnet(dt,p)
            if not self.menu:self.courier()
        if self.s.pending and not self.menu:self.open('level')
