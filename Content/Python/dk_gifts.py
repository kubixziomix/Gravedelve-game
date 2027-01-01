"""Premie specjalne. Co trzeci poziom zastępują zwykłe procenty, każda ma trzy stopnie.

Zapis trzyma stopnie w `gifts`. W wyborze i po śmierci premia specjalna ma numer GIFT+i.
"""
import random
GIFT=100
RANKS=3
# Nazwa, potrzebne narzędzie (0: żadne) i opis. Liczby dla stopni stoją w VAL.
GIFTS=[
 ('Wybuchowy cios',1,'Co piąte kopnięcie wysadza duży dół i daje {} razy więcej urobku'),
 ('Żyła',2,'Wykopana ruda w {}% przypadków odsłania obok drugą taką samą'),
 ('Magnes',2,'Odsłonięte rudy z {} m same wpadają do plecaka'),
 ('Świder',1,'Patrząc pod nogi, kopiesz {}% głębiej, ale węziej'),
 ('Serce skały',2,'Kamień w {}% przypadków kryje losową rudę'),
 ('Domino',3,'Ścięte drzewo przewraca sąsiednie. Ile: {}'),
 ('Żniwiarz',0,'Co dziesiąty zbiór siana zabiera {} porcji naraz'),
 ('Igła w stogu',0,'Połowa siana, ale sprzęt trafia się w nim raz na {} zbiorów'),
 ('Alchemik',2,'Przy sprzedaży {}% węgla zmienia się w złoto'),
 ('Kurier',0,'Pełny plecak sprzedaje się sam, raz na {} min'),
 ('Targowanie',0,'Możesz wymienić całą ofertę kupca. Ile razy na poziom: {}'),
 ('Chciwość',0,'Im pełniejszy plecak, tym drożej sprzedajesz. Do +{}%'),
 ('Ostatni grosz',0,'Sprzedaż w {}% przypadków płaci potrójnie'),
 ('Zew głębin',1,'Co 10 m w dół kopiesz szybciej i zbierasz więcej o {}%'),
 ('Rozpęd',1,'Kopanie bez przerwy przyspiesza aż o {}%. Pauza to kasuje'),
 ('Przeciążenie',0,'Niesiesz do {}% ponad limit, ale coraz wolniej chodzisz'),
 ('Kolce',5,'Unik przed ciosem rani wrogów obok. Siła: {}% Twojego ciosu'),
 ('Krwawy łup',5,'Zabity wróg daje złoto i leczy {}% życia'),
 ('Druga szansa',5,'Raz na podejście wstajesz po śmierci z {}% życia, bez plecaka')]
BLAST,VEIN,MAGNET,DRILL,HEART,DOMINO,REAPER,NEEDLE,ALCHEMY,COURIER,HAGGLE,GREED,PENNY,DEEP,RUSH,LOADED,SPIKES,BLOOD,SECOND=range(19)
VAL=[(2,3,4),(30,40,50),(4,6,9),(60,100,140),(3,4,5),(1,2,3),(8,12,16),(120,90,60),(4,6,8),(6,5,4),
     (1,2,3),(12,20,28),(6,9,12),(3,4,5),(30,45,60),(30,45,60),(150,225,300),(12,18,25),(50,70,90)]
# Szanse rud w Sercu skały, od węgla do szafiru.
HEARTS=(40,28,17,9,2,.5,.05)
# Złoto z Krwawego łupu na stopień, przed premią do wartości.
BOUNTY=(900,1400,2000)
def gift_name(i,rank=0):return GIFTS[i][0]+(' '+'I'*rank if rank else '')
def gift_text(i,rank):return GIFTS[i][2].format(VAL[i][max(1,rank)-1])
class Gifts:
    """Część stanu gracza. Sama logika, bez silnika gry."""
    def gift(self,i):
        """Wartość premii na obecnym stopniu albo 0."""
        r=self.gifts[i]
        return VAL[i][r-1] if r else 0
    def offer_gifts(self):
        """Trzy premie specjalne do wyboru. Najpierw takie, których da się teraz użyć."""
        free=[i for i in range(len(GIFTS)) if self.gifts[i]<RANKS]
        ready=[i for i in free if not GIFTS[i][1] or self.tools[GIFTS[i][1]]]
        pool=ready if len(ready)>=3 else free
        return [GIFT+i for i in random.sample(pool,3)] if len(pool)>=3 else []
    @property
    def metres(self):return (self.depth-1)*1.85
    def abyss(self):return 1+self.gift(DEEP)*.01*self.metres/10
    @property
    def limit(self):return round(self.cap*(1+self.gift(LOADED)/100))
    @property
    def slowdown(self):
        """Mnożnik chodu po przekroczeniu zwykłego udźwigu."""
        over=self.load/self.cap-1
        return 1. if over<=0 or not self.gift(LOADED) else max(.55,1-.75*over)
    def greed(self):return 1+self.gift(GREED)*.01*min(1,self.load/self.cap)
    def transmute(self,arr):
        """Alchemik: część sprzedawanego węgla staje się złotem."""
        p=self.gift(ALCHEMY)/100
        n=sum(random.random()<p for _ in range(arr[3])) if p else 0
        arr[3]-=n;arr[6]+=n
        return n
    def haggle_left(self):return max(0,self.gift(HAGGLE)-self.haggled)
    def haggle(self):
        if not self.haggle_left():return 'Brak wymian na tym poziomie'
        self.haggled+=1;self.restock();self.save()
        return 'Nowa oferta kupca'
    def bounty(self):
        """Krwawy łup po zabitym wrogu: złoto i zdrowie."""
        r=self.gifts[BLOOD]
        if not r:return 0
        n=round(BOUNTY[r-1]*self.income);self.gold+=n
        self.hp=min(self.maxhp,self.hp+round(self.maxhp*self.gift(BLOOD)/100))
        return n
    def rescue(self):
        """Druga szansa. Zwraca True, gdy śmierć została cofnięta."""
        if not self.gifts[SECOND] or self.rescued:return False
        self.rescued=True;self.bag=[0]*11;self.hp=round(self.maxhp*self.gift(SECOND)/100);self.save()
        return True
