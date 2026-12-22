#!/usr/bin/env python3
# Stands in for `impy` (as $IMPY) and plays the script's part of the protocol with random commands and queries, some of them
# malformed, from seed $SEED. storm.py runs it; with $LOG it writes down the whole conversation, to compare two builds of the bridge.
import os,sys,random,re
d=os.environ["IMPY_DOOM"]; R=random.Random(int(os.environ["SEED"])); log=open(os.environ.get("LOG",os.devnull),"w")
ids=[0,999999,-5]; pl=[0]; X=[0,0]; F=65536
def recv():
    s=open(d+"/s").read().split(); n=int(s[0]); b=b"".join(int(w).to_bytes(7,"little") for w in s[1:])[:n].decode("latin1"); log.write(b+"\n==\n"); log.flush()
    for l in b.replace("R A","A").replace("R P","P").split("\n"):
        w=l.split()
        if w and w[0]=="A" and len(w)==16:
            i=int(w[1]); 
            if i not in ids: ids.append(i)
            if len(ids)>60: ids.pop(3)
            if w[2]=="0": pl[0]=i; X[:]=[int(w[3]),int(w[4])]
    return b
def send(t): log.write("> "+t.replace("\n","\n> ")+"\n"); f=open(d+"/e","w"); f.write(t+"\n"); f.close()
def I(): return R.choice(ids)
def M(): return R.choice([i for i in ids if i!=pl[0]] )
def xy(): return f"{X[0]+R.randint(-400,400)*F} {X[1]+R.randint(-400,400)*F}"
T=lambda: R.choice([1,2,3,4,11,14,15,16,31,33,34,38,43,60,68,137,138,139,200,648,649,-1,8,21])
ang=lambda: R.randint(-2**31,2**31-1)
def cmd():
    return R.choice([
    lambda:f"msg hello {R.random()} "+"x"*R.choice([0,3,200]), lambda:"msg", lambda:f"snd {I()} {R.choice(['pistol','BFG','nosuch','getpow'])}", lambda:f"snd {I()}",
    lambda:f"spr {M()} {R.choice(['TROO','troo','NOPE','BAL1'])} {R.choice([0,1,2,32768,99])} {R.randint(1,9)}", lambda:f"spr {M()} TROO 1",
    lambda:f"set {M()} 0 {ang()}", lambda:f"set {M()} {R.choice([1,2,3])} {R.randint(-8*F,8*F)}", lambda:f"set {M()} 4 {R.randint(1,300)}", lambda:f"set {M()} 6 {I()}",
    lambda:f"set {M()} 7 {R.randint(1,30)}", lambda:f"set {M()} 9 {R.randint(8,30)*F}", lambda:f"set {M()} 10 {R.randint(16,64)*F}", lambda:f"set {M()} 11 {R.randint(0,20)}", lambda:f"set {M()} 12 4",
    lambda:f"set {M()} 8 {R.randint(0,60)*F}",
    lambda:f"pos {I()} {xy()} {R.randint(0,40)*F}", lambda:f"rm {M()}", lambda:f"rm {pl[0]}", lambda:f"dmg {M()} {I()} {I()} {R.randint(1,60)}", lambda:f"dmg {pl[0]} 0 {I()} 1",
    lambda:f"state {M()} {R.randint(-1,8)}", lambda:f"blast {M()} {I()} {R.randint(1,90)}", lambda:f"noise {I()}",
    lambda:f"pset {R.choice([0,0,0,-1,4])} {R.choice([0,1,2,3,10,11,12,13,20,21,30,31,32,33,34,40,41,42,43,45,46,60,61,65,66,99])} {R.randint(1,200)}", lambda:"pset 0 0 100",
    lambda:f"sec {R.randint(-1,90)} {R.choice([2,7])} {R.choice([0,200])}", lambda:f"plane {R.randint(-1,90)} {R.randint(0,1)} {R.randint(-3,12)*8*F} {F}", lambda:f"door {R.randint(0,9)} {R.randint(0,4)}",
    lambda:"bogus 1 2 3", lambda:"", lambda:"set", lambda:"set x", lambda:"  noise   "+str(I()), lambda:"set 1 +2 -3x"])()
def q():
    return "? "+R.choice([
    lambda:f"get {I()}", lambda:f"player {R.randint(-1,4)}", lambda:f"spawn {T()} {xy()} {R.choice([-2**31,2**31-1,0])} {ang()}", lambda:f"spawn {R.choice([1,2,11,12,31])} {xy()} {-2**31} 0", lambda:f"missile {M()} {I()} {T()}",
    lambda:f"aim {I()} {ang()} {R.randint(64,2000)*F}", lambda:f"shoot {I()} {ang()} {R.randint(64,2000)*F} {R.randint(1,20)}", lambda:f"sight {I()} {I()}", lambda:f"step {M()} {xy()}", lambda:f"fits {I()} {xy()}",
    lambda:f"give {R.randint(0,1)} {R.choice([1,43,45,60,63,68,70,72,74,137,-1])}", lambda:f"find {R.choice([-1,1,2,11,137])} {R.choice([0,4,0x400000])} {R.randint(0,1)}", lambda:f"near {I()} {R.randint(50,900)*F} {R.choice([0,2,4])}",
    lambda:f"tag {R.randint(0,9)}", lambda:f"secat {xy()}", lambda:f"sec {R.randint(-1,90)}", lambda:"level", lambda:"random", lambda:"nonsense 4", lambda:"", lambda:"get"])()
turns=0
while True:
    m=recv()
    hs=m[0]=="H"; 
    if hs:
        L=["def 137 11 -1 0 7","def 138 15 11 0 6","def 139 16 -1 5001 0","def 140 137 1 0 15","prop 137 health 333","prop 137 see_sound pistol","prop 137 see_sound nosuch","prop 138 missile 31","prop 137 missile 999","prop 137 set_flags 512","prop 140 clear_flags 512","prop 140 speed 20","prop 140 radius 1000000","prop 137 colour 3","prop 137 pain_chance","prop 140 reaction_time -3",
           "sub damage","sub use","sub cross","sub shoot","sub key 106","sub nothing","sub","bogus 1",". 0"]
        send("\n".join(L)); continue
    lines=[cmd() for _ in range(R.randint(0,5))] if m[0] in "TR" else []
    if m[0]=="E": send(". 0"); continue
    if m[0]=="D": send(R.choice([f". {R.randint(0,30)}",". -1",".","? get "+str(I())])); continue
    turns+=1
    if R.random()<.55: send("\n".join(lines+[q()]))
    else: send("\n".join(lines+["." if R.random()<.3 else f". {R.choice([0,0,0,1])}"]))
