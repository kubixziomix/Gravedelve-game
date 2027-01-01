"""Ruch prawego ramienia i nóg w centymetrach. X przód, Y prawo, Z góra."""
import math
from math import sin,cos,radians,sqrt,hypot

def add(p,q):return tuple(x+y for x,y in zip(p,q))
def sub(p,q):return tuple(x-y for x,y in zip(p,q))
def mul(p,k):return tuple(x*k for x in p)
def dot(p,q):return sum(x*y for x,y in zip(p,q))

def solve(s,w,p,a,b):
    # Przecięcie dwóch sfer. Kierunek p wybiera stronę zgięcia stawu.
    v=sub(w,s)
    d=math.hypot(*v)
    n=mul(v,1/d) if d>1e-6 else (1,0,0)
    d=max(abs(a-b)+.001,min(a+b-.001,d))
    along=(a*a-b*b+d*d)/(2*d)
    bend=sub(p,mul(n,dot(n,p)))
    if math.hypot(*bend)<1.e-5:
        fallback=(0,1,0) if abs(n[1])<.9 else (0,0,1)
        bend=sub(fallback,mul(n,dot(n,fallback)))
    return add(add(s,mul(n,along)),mul(bend,sqrt(max(0,a*a-along*along))/math.hypot(*bend)))

def arm(pitch,tool,phase,bob=0.,sweep=0.,stroke=None,style=0):
    # Bark pozostaje na tułowiu podczas pochylania głowy.
    c=cos(radians(pitch));s=sin(radians(pitch))
    down=max(0.,-s)**3
    lift=max(0.,s)**2
    a=max(0.,min(1.,phase))
    sx=-22+9*lift+3*a;sz=-24+8*lift+2*a
    shoulder=(sx*c+sz*s,20.,sz*c-sx*s)
    if tool:
        wrist=(36+10*a+11*down,22-9*a+8*down,-15+bob+18*down-5*a)
        angles=(-12-31*a+2*down,-14+5*a-6*down,7+7*a)
    else:
        wrist=(33+12*a+10*down,18-10*a+6*down+2*sweep,-14+bob+6*a+16*down)
        angles=(8-6*a+4*sweep,-17+4*a+5*sweep,-34+8*a)
    active=stroke and stroke.tool==tool and tool
    if active:wrist,angles=stroke.pose(wrist,angles)
    lean=max(0.,-s)
    pole=(-1.22*lean,.59+.67*lean,-1+1.12*lean-1.42*down**2)
    base=wrist
    hand=angles
    for _ in range(3 if active else 1):
        if active:wrist=stroke.correction(style,base,hand,angles)
        delta=sub(wrist,shoulder)
        length=math.hypot(*delta)
        if length>59.75:wrist=add(shoulder,mul(delta,59.75/length))
        elbow=solve(shoulder,wrist,pole,32.,28.)
        if active:hand=grasp(elbow,wrist,angles)
    return shoulder,elbow,wrist,angles

def grasp(elbow,wrist,angles):
    # Odchylenie w stawie zmienia punkt chwytu, uwzględnij je też przy celowaniu.
    x,y,z=sub(wrist,elbow)
    p=math.degrees(math.atan2(z,hypot(x,y)))
    a=math.degrees(math.atan2(y,x))
    return max(p-37,min(p+31,angles[0])),max(a-23,min(a+23,angles[1])),angles[2]
