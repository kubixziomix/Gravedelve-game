"""Gravedelve • reguły dziedziczenia, ekwipunku i wydobycia."""
import random, math, json, os
from pathlib import Path
from dk_gifts import *
NAMES=['Siano','Drewno','Ziemia','Węgiel','Miedź','Srebro','Złoto','Diament','Szmaragd','Szafir','Kamień']
PRICE=[3,26,6,150,380,1050,3000,11000,32000,120000,11]
# One unit = 10 g. Saved bags store quantities, never weights.
WT=[3,11,4,10,15,20,26,45,65,110,7]
GW=[20,40,60,80,110,140,180,240]
def kg(n):return f'{n/100:g}'.replace('.',',')
TIERS=['Common','Uncommon','Magic','Rare','Epic','Unique','Legendary','Mythic']
TINT=['c3beb4','9bda85','79bffc','f1d169','d599ff','58dfd7','ff994d','ff637d']
SLOTS=['Rękawice','Zbroja','Buty','Hełm','Pierścień','Pierścień','Amulet','Pas']
SLOTS+=['Łopata','Kilof','Siekiera','Grabie','Miecz']
STATS=['Zbiór','Ruch','Udźwig','Zdrowie','Obrażenia','Wartość','Szczęście','Plon','Pancerz']
STATS+=['Tempo ataku','Kryt.','Kopanie','Kruszenie','Wyrąb','Grabienie','Urobek','Drewno','Kłosy','Zasięg','Siła krytu']
STATS+=['Przypływ']
COLORS=["ffbc53","48dfbf","94c7ff","ff4458","ff5144","ffce44","ffdb48","78ee5a","6fa7ff","ff8c43","ff708e","c69462","57bdfa","bbda55","aff45a","e89945","ec9157","f6e376","5adcfc","de81f4","ffe178"]
BOOSTS=['Wydobycie','Sprzedaż','Bieg']
BOOST_ICONS=[11,5,1]
PROFILES=[(0,7,2,6,1),(3,8,2,4,1),(1,2,0,8,6),(8,3,6,4,5),(4,10,9,19,3),(5,7,2,6,1),(6,10,3,5,7),(2,0,7,3,1),
          (11,15,18,6,2),(12,6,15,18,2),(13,16,18,1,7),(14,17,7,6,0),(4,9,10,19,3)]
PERKS=['Dłonie żniwiarza','Lekki krok','Sakwa wygnańca','Krew olbrzyma','Gniew stali','Myto kupca','Oko kruka','Podwójny kłos','Kościana tarcza']
BON=[10,6,15,12,11,8,12,9,7]
PERKS+=['Długie zaćmienie']
BON+=[12]
RINGS=(4,5)
def slots_for(gear):
    kind=gear[0]
    return RINGS if kind in RINGS else (kind,)
def xp_goal(level):
    n=level-1
    return 110+28*n+n*n//2
def xp_gain(resource,tool):
    return {0:3 if tool==0 else 5,1:14,2:7,10:10}[resource]
TOOLS=['Dłonie','Łopata','Kilof','Siekiera','Grabie','Miecz']
SHOP=[60,175,510,1750,8200,25400,98000,360000]
FEE=[31,121,420,1550,4450,14000,39600,108000]
# Złoto potrzebne do przejścia dalej, osobno dla każdego etapu.
GOALS=(1000000,5000000,15000000,45000000,120000000)
def goal(stage):return GOALS[stage-1] if stage<=len(GOALS) else int(round(GOALS[-1]*2.6**(stage-len(GOALS)),-7))
CHEST=1300;KING=26000
def num(n):return f'{int(n):,}'.replace(',',' ')
def perkstat(i):return 20 if i==9 else i
def ilvl(g):return g[4] if len(g)>4 else 1
def cost(g):return round(SHOP[g[1]]*(1+.032*(ilvl(g)-1)))
def boon_name(k):return gift_name(k-GIFT) if k>=GIFT else PERKS[k]
def boon_icon(k):return f'Gift{k-GIFT}' if k>=GIFT else f'Stat{perkstat(k)}'
def perks_txt(id):return f'Moc i czas premii +{BON[id]}%' if id==9 else f'{STATS[id]} +{BON[id]}%'
# Headline stat, secondary focus and tradeoffs are rolled once from the item seed.
VARIANTS=[('Żniwiarza','Siewcy','Tragarza'),('Czuwania','Bastionu','Taboru'),
 ('Wędrowca','Posłańca','Tropiciela'),('Straży','Olbrzyma','Wieszcza'),
 ('Żaru','Szponu','Furii'),('Kupca','Obfitości','Karawany'),('Zaświatów','Kruka','Świtu'),
 ('Tragarza','Młynarza','Dożynki'),('Pielgrzyma','Kopacza','Zwiadu'),
 ('Głębin','Odkrywcy','Górnika'),('Olszyny','Drwala','Borów'),
 ('Żniw','Kłosów','Urodzaju'),('Przysięgi','Wichru','Łowcy')]
# Primary roll limits at item level 1, in percentage points.
ROLLS=((2,5),(5,9),(8,13),(12,18),(16,23),(20,28),(25,34),(31,42))
SCALE={0:.72,1:.58,2:1.28,5:.72,6:1.12,7:.56,9:.8,10:.32,18:.42,19:1.25}
def variant(g):return g[3]%3
def gear_icon(g):
    return f'Kit_{g[0]}_{variant(g)}_{g[1]}'
def equipped_style(s,slot):
    j=s.equipped[slot]
    return variant(s.items[j]) if j>=0 else -1
def equipped_icon(s,slot):
    j=s.equipped[slot]
    return gear_icon(s.items[j]) if j>=0 else 'Gear'+str(slot)
def attributes(g):
    i,r,l,seed=g[:4]
    gen=random.Random(seed)
    profile=PROFILES[i]
    head=profile[variant(g)]
    # A stable ordering preserves existing bonuses on promotion.
    choices=[k for k in profile if k!=head]
    gen.shuffle(choices)
    if i>=8 and head!=profile[0]:
        choices.remove(profile[0]);choices.insert(0,profile[0])
    positive=[head]+choices
    penalties=gen.sample([k for k in range(9) if k not in profile],2)
    lo,hi=ROLLS[r]
    improvement=min(5,l)+(min(50,ilvl(g)-1)//10)
    affixes=[]
    for j,k in enumerate(positive):
        scale=SCALE.get(k,1)*(1,.77,.61,.49,.42)[j]
        a=max(1,round(lo*scale))+round(improvement*min(1,scale))
        b=max(a+1,round(hi*scale)+round(improvement*min(1,scale)))
        affixes.append((k,a+int(gen.random()*(b-a+1)),a,b))
    result=affixes[:(1,1,2,3,3,4,4,4)[r]]
    for k in penalties[:2 if r==0 else 1]:
        low,high=((1,3),(1,2),(1,3),(2,4),(2,4),(2,5),(2,5),(2,5))[r]
        if k in (0,1,7):high=max(low+1,high-1)
        result.append((k,-gen.randint(low,high),-high,-low))
    return result
def mods(g):return [(k,v) for k,v,_,_ in attributes(g)]
def spread(a,b):return f'{a:+d}…{b:+d}%'
def describe(g,sep='   '):return sep.join(f'{STATS[k]} {v:+d}%' for k,v in mods(g))
def recipe(rank,upgrade=False):
    if upgrade:
        return {1:2+rank, min(9,rank+3):1+rank//3}
    if rank==0:return {0:8,1:3}
    return {1:2+rank,rank+2:2+rank,10 if rank==1 else rank+1:2+rank}
def formula(items):return '   +   '.join(f'{n} × {NAMES[k]}' for k,n in items.items())
def make_item(slot,rank,lv=0,seed=None,level=1):
    return [slot,rank,lv,random.randrange(10**8) if seed is None else seed,max(1,level)]
def gear_name(g):return SLOTS[g[0]]+' '+VARIANTS[g[0]][variant(g)]+((' +'+str(g[2])) if g[2] else '')
def resale(g):return round(cost(g)*.27+g[2]*FEE[g[1]]*.1)
class State(Gifts):
    def __init__(self,file=None):
        self.file=file;self.balance=2
        self.gold=0; self.level=1; self.stage=1; self.xp=0;self.hp=100;self.flasks=0
        self.kills=0;self.boss=False;self.runs=1;self.depth=1;self.best=1
        self.vault=[0]*11; self.bag=[0]*11;self.tools=[0]*6;self.tool=0
        self.perks=[];self.carryover=[];self.pending=[]
        # Stopnie premii specjalnych, zaległe wybory i zużycie premii jednorazowych.
        self.gifts=[0]*len(GIFTS);self.owed=0;self.haggled=0;self.rescued=False;self.courier=0.
        self.items=[];self.equipped=[-1]*13
        self.seed=random.randrange(999999)
        # One seed per landscape, independent of forging, shop rolls and loot.
        self.land_seed=random.SystemRandom().getrandbits(52)
        self.old_pits=[]
        self.dug=0;self.high=1;self.harvests=0;self.sold=0
        self.trees={} # Ścięte drzewa i sekundy do odrośnięcia.
        self.hay={};self.hay_side={};self.cuts=[];self.mined=[];self.market=0;self.rift=None
        self.shop_level=0
        self.shop_offers=[]
        self.day=8.;self.elapsed=0.;self.boost=-1;self.remaining=0.;self.nextboost=300.
        self.climbs=0;self.boosts=0;self.crafted=0;self.royals=0;self.found_gem=False
        self.checkpoint=None;self.volume=70;self.foot_volume=50;self.fov=90;self.sprint_toggle=False;self.compass=True;self.last_gain=0
        self.refresh();self.hp=self.maxhp
        data={}
        if file and file.exists():
            data=json.loads(file.read_text(encoding='utf-8'))
            for key in vars(self).copy():
                if key!='file' and key in data:setattr(self,key,data[key])
            if 'land_seed' not in data:
                self.land_seed=(self.seed*73856093+self.runs*19349663+self.stage*83492791)%(1<<52)
                # Retain the old surface around the mouths of legacy shafts.
                self.old_pits=sorted({(round(c[0]/300)*300,round(c[1]/300)*300) for c in self.cuts if c[2]>-220})
            if data.get('balance',1)<2:
                # Carry over fractional progress, including overflow during perk selection.
                self.xp=round(self.xp*self.needed/(55+15*self.level))
                self.balance=2
            self.items=[g if len(g)>4 else g+[1] for g in self.items]
            # Postać sprzed premii specjalnych wybiera je za zdobyte już poziomy.
            if 'gifts' not in data:self.owed=self.level//3
            self.gifts=(self.gifts+[0]*len(GIFTS))[:len(GIFTS)]
            self.last_gain=0
            self.refresh()
        # Older saves had no fixed shelves. Keep their most recent visible offers.
        if self.shop_level!=self.level or len(self.shop_offers)!=8:
            self.restock(legacy=bool(data) and 'shop_offers' not in data)
        if self.owed and not self.pending:self.settle()
    def save(self):
        if not self.file:return
        self.file.parent.mkdir(parents=True,exist_ok=True)
        data={k:v for k,v in vars(self).items() if k not in ('file','stats')}
        tmp=self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        os.replace(tmp,self.file)
    def refresh(self):
        self.stats=[0]*len(STATS);self.tools=[0]*6
        self.power=0
        for i in self.perks:self.stats[perkstat(i)]+=BON[i]
        for j in self.equipped:
            if j<0:continue
            g=self.items[j]
            if g[0]>7:self.tools[g[0]-7]=g[1]+1+g[2]
            self.power+=1+g[1]+g[2]*.32
            for k,v in mods(g):self.stats[k]+=v
        if not self.tools[self.tool]:self.tool=0
        self.cap=round(1200*self.factor(2))
        self.speed=round(485*(1+min(1.7,self.stats[1]*.009)))
        self.maxhp=round(100*self.factor(3))
        self.hp=min(self.maxhp,self.hp)
        self.attack=round((18+4*self.tools[5])*self.factor(4)) if self.tools[5] else 0
        self.crit=min(.78,.05+self.stats[10]/100)
        self.guard=self.stats[8]/(115+max(0,self.stats[8]))
        self.income=self.factor(5)*(1+.082*(self.level-1))*(1.4*1.55**(self.stage-2) if self.stage>1 else 1)
        self.danger=(1+.045*(self.level-1))*1.32**(self.stage-1)
    def tick_time(self,dt):
        self.elapsed+=dt
        self.day=(self.day+dt/30)%24
        self.nextboost-=dt;self.courier=max(0.,self.courier-dt)
        if self.remaining>0:
            self.remaining=max(0,self.remaining-dt)
            if self.remaining==0:self.boost=-1
        if self.nextboost<=0:
            self.nextboost+=300;self.boosts+=1
            self.boost=random.randrange(3)
            self.remaining=min(180,30*self.factor(20))
            return BOOSTS[self.boost]
    def boostmult(self,i):
        return 1+([1.5,1.,.75][i]*self.factor(20) if self.boost==i and self.remaining>0 else 0)
    def achievements(self):
        return [('Pierwszy kłos','Mat0',self.harvests,1),('Kupiecki fach','Coin',self.sold,10000),
          ('Zejście w mrok','Gear9',self.high,10),('Powrót po linie','Rope',self.climbs,1),
          ('Mistrz kuźni','Forge',self.crafted,5),('Przypływ','Stat20',self.boosts,1),
          ('Pielgrzym','Stat6',self.best,20),('Błękit otchłani','Mat9',int(self.found_gem or self.available(9)>0),1),
          ('Koniec panowania','Crypt',max(int(self.boss),self.royals,self.stage-1),1),('Następny świt','Gate',self.stage-1,1)]
    def dig_size(self,stone):
        j=self.equipped[9 if stone else 8]
        if j<0:return 0,0
        g=self.items[j];rank=g[1]
        radius=[50,58,68,81,96,113,133,156][rank]
        depth=[8,13,20,31,46,68,99,148][rank]
        growth=1+.09*g[2]+.006*min(45,ilvl(g)-1)
        return min(165,radius+2*g[2]),min(180,round(depth*growth))
    def factor(self,k):return max(.42,1+self.stats[k]/100)
    @property
    def load(self):return sum(n*w for n,w in zip(self.bag,WT))+sum(GW[g[1]] for j,g in enumerate(self.items) if j not in self.equipped)
    @property
    def needed(self):return xp_goal(self.level)
    def worth(self,i):return round(PRICE[i]*self.income*self.boostmult(1))
    def bill(self,arr):return sum(self.worth(i)*n for i,n in enumerate(arr))
    def advance(self,n):
        self.last_gain=n;self.xp+=n
        if not self.pending and self.xp>=self.needed:
            self.xp-=self.needed;self.level+=1;self.best=max(self.best,self.level)
            self.haggled=0;self.restock()
            self.pending=(self.offer_gifts() if self.level%3==0 else []) or random.sample(range(len(PERKS)),3)
            self.refresh()
    def settle(self):
        """Kolejny zaległy wybór premii specjalnej."""
        self.pending=self.offer_gifts();self.owed=self.owed-1 if self.pending else 0
    def pick(self,i):
        if not self.pending:return
        k=self.pending[i]; self.pending=[]
        if k>=GIFT:self.gifts[k-GIFT]+=1
        else:self.perks.append(k)
        self.refresh();self.hp=min(self.maxhp,self.hp+round(.21*self.maxhp))
        if self.owed:self.settle()
        self.advance(0);self.save()
        return gift_name(k-GIFT,self.gifts[k-GIFT]) if k>=GIFT else PERKS[k]
    def add(self,i,n):
        take=min(max(0,(self.limit-self.load)//WT[i]),n)
        self.bag[i]+=take
        return take
    def loot(self,minimum=2,source='chest'):
        rank=random.choices([2,3,4,5,6],[33,36,21,8,2])[0]
        if source=='boss' and random.randrange(100000)==0:rank=7
        if source=='myth':rank=7
        g=make_item(random.randrange(8 if source=='hay' else 13),max(rank,min(6,minimum)),level=self.level)
        self.give(g)
        return TIERS[g[1]]+'  •  '+gear_name(g)
    def give(self,g):
        self.items.append(g)
        for slot in slots_for(g):
            if self.equipped[slot]<0:
                self.equipped[slot]=len(self.items)-1;break
        self.refresh()
    def extract(self,uid,k,pulled=False):
        # Magnes zbiera rudę z dowolnym narzędziem w ręku, ale kilof trzeba mieć.
        if not (3<=k<=9 and (self.tool==2 or pulled) and self.tools[2]) or uid in self.mined:return 0
        # Luck may yield a second piece of the exposed mineral, never another kind.
        rich=random.Random(str(self.land_seed)+'#'+uid).random()<min(.35,max(0,self.stats[6])*.004)
        count=self.add(k,1+int(rich)+int(random.random()<self.abyss()-1))
        if not count:return 0
        self.mined.append(uid)
        if k==9:self.found_gem=True
        self.harvests+=1
        self.advance((13,17,23,31,45,65,125)[k-3])
        self.save()
        return count
    def duration(self,k):
        if 3<=k<=9:return self.duration(10)*(.72+.07*(k-3))
        pace={0:1.16 if not self.tool else .98,1:1.82,2:.89,10:1.11}[k]
        mod={0:14,1:13,2:11,10:12}[k]
        mul=self.factor(mod)*(1+.068*max(0,self.tools[self.tool]-1))
        if k in (2,10):mul*=self.boostmult(0)*self.abyss()
        return max(.19 if k==0 else .13,pace*(1+.008*(self.level-1)+.04*(self.stage-1))/(mul*self.factor(0)))
    def harvest(self,k,times=1,free=False):
        """Jeden zbiór. times mnoży urobek, free pomija narzędzie w ręku (Domino)."""
        need={0:(0,4),1:(3,),2:(1,),10:(2,)}[k]
        if not free and (self.tool not in need or (self.tool and not self.tools[self.tool])):return 0,'Brak narzędzia'
        if self.load+WT[k]>self.limit:return 0,'Brak miejsca'
        mult=self.factor({0:17,1:16,2:15,10:15}[k])
        count={0:1 if not self.tool else 2,1:7,2:4,10:3}[k]
        bulk=times*(self.abyss() if k in (2,10) else .5 if k==0 and self.gifts[NEEDLE] else 1)
        amount=max(1,int(count*mult*self.factor(7)*(1+.016*(self.level-1))*bulk+random.random()))
        got=self.add(k,amount)
        msg=f'+{got}  {NAMES[k]}'
        if k==0 and random.random()<min(2.5,self.factor(6))/5000:msg+='   •   '+self.loot(5,'hay')
        elif k==0 and self.gifts[NEEDLE] and random.randrange(self.gift(NEEDLE))==0:msg+='   •   '+self.loot(2,'hay')
        if k==10:
            self.dug+=1
            if random.randrange(100000)==0:msg+='   •   '+self.loot(7,'myth')
            elif random.random()<min(2.5,self.factor(6))/110:msg+='   •   '+self.loot(2,'stone')
            if random.random()<self.gift(HEART)/100:
                ore=random.choices(range(3,10),HEARTS)[0]
                if self.add(ore,1):
                    msg+='   •   Serce skały: '+NAMES[ore]
                    if ore==9:self.found_gem=True
        self.harvests+=1;self.advance(round(xp_gain(k,self.tool)*(1+.3*(times-1))))
        # The gameplay timer flushes bulk collection outside the impact frame.
        return got,msg
    def bag_value(self,which=None):
        """Cena plecaka albo jednego surowca z plecaka, z Chciwością."""
        arr=self.bag if which is None else [n if i==which else 0 for i,n in enumerate(self.bag)]
        return round(self.bill(arr)*self.greed())
    def deposit(self,mode,which=0):
        """0 plecak, 1 do skarbca, 2 skarbiec, 3 jeden surowiec z plecaka, 4 jeden ze skarbca."""
        if mode<2 and not any(self.bag):return 'Plecak jest pusty'
        if mode==1:
            self.vault=[a+b for a,b in zip(self.vault,self.bag)]; self.bag=[0]*11
            self.save();return 'Przeniesiono do skarbca'
        if mode==2 and not any(self.vault):return 'Skarbiec jest pusty'
        arr=self.bag if mode in (0,3) else self.vault
        if mode>2 and arr[which]<=0:return 'Nie masz tego surowca'
        rate=self.greed() if mode in (0,3) else 1.
        sold=[n if mode<3 or i==which else 0 for i,n in enumerate(arr)]
        for i,n in enumerate(sold):arr[i]-=n
        turned=self.transmute(sold);money=round(self.bill(sold)*rate)
        lucky=random.random()<self.gift(PENNY)/100
        if lucky:money*=3
        self.sold+=money;self.gold+=money;self.save()
        return '+'+num(money)+' złota'+('   •   Ostatni grosz ×3' if lucky else '')+(f'   •   Alchemik: {turned} × Złoto' if turned else '')
    def offer(self,i,r):return make_item(i,r,0,self.seed+i*100+r,self.level)
    def restock(self,legacy=False):
        # The forge and the equipment screen must never reroll existing shelves.
        seed=self.seed+691*self.market if legacy else f'shop/{self.land_seed}/{self.runs}/{self.level}'
        # Targowanie daje kolejne oferty, pierwsza zostaje taka jak zawsze.
        if self.haggled and not legacy:seed+=f'/{self.haggled}'
        rng=random.Random(seed)
        gear=list(range(8));rng.shuffle(gear)
        kinds=[8,10,9,11,12]+gear[:3]
        # Missing tools are always on offer. Owned ones can free slots for armour.
        if self.market:
            for j in range(5):
                if self.equipped[kinds[j]]>=0 and rng.random()<.78:
                    kinds[j]=gear[3+j]
        lv=self.level
        if lv<3:ranks=[0,0,0,0,0,0,0,int(lv==2)]
        elif lv<6:ranks=[0,0,0,1,1,1,1,2]
        elif lv<10:ranks=[0,0,1,1,2,2,2,3]
        elif lv<15:ranks=[0,0,1,1,2,3,3,4]
        else:ranks=[0,0,1,1,2,3,4,rng.choices([4,5,6],[88,9,3] if lv<25 else [75,17,8])[0]]
        self.shop_level=lv
        self.shop_offers=[make_item(i,r,0,rng.randrange(10**8),max(1,lv-rng.randint(0,2))) for i,r in zip(kinds,ranks)]
    def stock(self):
        if self.shop_level!=self.level:self.restock()
        return self.shop_offers.copy()
    def price(self,g):return round(cost(g)*1.9**(self.stage-1))
    def resale(self,g):return round(resale(g)*1.5**(self.stage-1))
    def buy(self,n):
        stock=self.stock()
        if not 0<=n<len(stock) or stock[n] is None:return 'Brak oferty'
        g=stock[n];fee=self.price(g)
        if self.gold<fee:return 'Za mało złota'
        self.shop_offers[n]=None
        self.gold-=fee;self.give(g);self.market+=1;self.save()
        return 'Kupiono  •  '+gear_name(g)
    def available(self,i):return self.bag[i]+self.vault[i]
    def craft(self,i,r,up=False):
        if not up and not 0<=r<=6:return 'Poza zasięgiem kuźni'
        if up:
            j=self.equipped[i]
            if j<0:return 'Najpierw załóż przedmiot'
            g=self.items[j]
            if g[1]>=6 and g[2]>=5:return 'Maksymalne ulepszenie'
            r=g[1]
        mats=recipe(r,up);cost=FEE[r]//2 if up else FEE[r]
        if self.gold<cost:return 'Za mało złota'
        if any(self.available(k)<n for k,n in mats.items()):return 'Brakuje surowców'
        for k,n in mats.items():
            nbag=min(n,self.bag[k]);self.bag[k]-=nbag;self.vault[k]-=n-nbag
        self.gold-=cost
        if up:
            g[2]+=1
            if g[2]>=3 and g[1]<6:g[1]+=1;g[2]=1
            self.refresh()
        else:
            g=self.offer(i,r);self.give(g);self.seed+=731
        self.crafted+=1;self.save()
        return ('Wzmocniono' if up else 'Wykuto')+'  /  '+gear_name(g)
    def wear_at(self,j,slot):
        if not 0<=j<len(self.items) or slot not in slots_for(self.items[j]):return False
        # The item index identifies the instance. Its type determines which slots accept it.
        old=self.equipped.index(j) if j in self.equipped else -1
        if old==slot:return True
        if old>=0:self.equipped[old]=self.equipped[slot]
        self.equipped[slot]=j
        self.refresh();self.save()
        return True
    def wear(self,j):
        if not 0<=j<len(self.items):return False
        if j in self.equipped:
            self.equipped[self.equipped.index(j)]=-1
            self.refresh();self.save()
            return True
        allowed=slots_for(self.items[j])
        target=next((i for i in allowed if self.equipped[i]<0),allowed[0])
        return self.wear_at(j,target)
    def sell_item(self,j):
        if j in self.equipped:return 'Najpierw zdejmij przedmiot'
        g=self.items.pop(j)
        amount=self.resale(g)
        self.equipped=[v-1 if v>j else v for v in self.equipped]
        self.gold+=amount;self.sold+=amount;self.save()
        return '+'+num(amount)+' złota'
    def new_land(self):
        self.land_seed=(self.land_seed+random.SystemRandom().randrange(1,1<<52))%(1<<52)
        self.cuts=[];self.mined=[];self.hay={};self.hay_side={};self.trees={};self.rift=None;self.dug=0;self.depth=1
        self.old_pits=[];self.checkpoint=None;self.haggled=0;self.rescued=False
    def die(self):
        self.checkpoint=None;lost=self.load
        # Zostają trzy losowe premie. Każdy stopień premii specjalnej to osobny los.
        owned=self.perks+[GIFT+i for i,n in enumerate(self.gifts) for _ in range(n)]
        kept=random.sample(owned,3) if len(owned)>=3 else owned+random.sample([k for k in range(len(PERKS)) if k not in owned],3-len(owned))
        self.perks=[k for k in kept if k<GIFT];self.gifts=[kept.count(GIFT+i) for i in range(len(GIFTS))]
        self.carryover=kept;self.owed=0
        self.level=1;self.xp=0;self.bag=[0]*11;self.pending=[]
        self.runs+=1;self.new_land();self.restock();self.flasks=3;self.refresh();self.hp=self.maxhp
        self.save();return lost
    @property
    def goal(self):return goal(self.stage)
    def ascend(self):
        if self.gold<self.goal or not self.boss:return False
        self.checkpoint=None;self.gold-=self.goal;self.boss=False;self.stage+=1;self.new_land()
        self.refresh();self.hp=self.maxhp;self.flasks=3;self.save();return True
    def treasure(self,boss):
        income=round((KING if boss else CHEST)*self.income*(1+.03*self.depth))
        self.gold+=income;self.kills+=1
        if boss:self.boss=True;self.royals+=1
        ore=random.choices([6,7,8],[55,36,9] if boss else [78,20,2])[0]
        self.vault[ore]+=3 if boss else 1
        reward=self.loot(4 if boss else 2,'boss' if boss else 'chest') if boss or random.random()<.48 else NAMES[ore]+' do skarbca'
        self.save();return f'+{num(income)} złota   •   '+reward
