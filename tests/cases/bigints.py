import random
random.seed(5)
E=[0,1,-1,2,-2,7,-7,2**31-1,-2**31,2**31,2**32,-2**32-1,2**62,2**63-1,-2**63,2**63,-2**63-1,2**64+3,3**50]
E+= [random.randint(-2**k,2**k) for k in (20,33,40,50,62,63,64,70) for _ in range(6)]
h=0
import operator as o
for a in E:
    for b in E:
        l=[a+b,a-b,a*b,a&b,a|b,a^b,a<b,a==b]
        if b: l+=[a//b,a%b]
        if 0<=b<100: l+=[a>>b,a<<b]
        print(l)
        if b in (7,-7): print(l[-2:],end=" ")

for a in ((10,),(0,),(5,5),(1,9,3),(9,1,-3),(1,5,0),(-2**70,2**70)):
    try: print(random.randrange(*a))
    except ValueError as e: print(e)
