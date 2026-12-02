# Checkers engine v11: 32-square bitboards, PVS + TT + LMR + futility,
# quiescence through forced captures, PST eval (8-bit lookup tables),
# endgame material-lead amplification, adaptive node budget by piece count.
import json,os,sys,urllib.parse,http.client
U=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("no env")
P=urllib.parse.urlparse(U)
C=None
def post(p,b):
 global C
 if C is None:C=http.client.HTTPConnection(P.hostname,P.port or 80,timeout=30)
 try:
  C.request("POST",p,json.dumps(b),{"Content-Type":"application/json"})
  r=C.getresponse();d=r.read()
 except Exception:
  C=http.client.HTTPConnection(P.hostname,P.port or 80,timeout=30)
  C.request("POST",p,json.dumps(b),{"Content-Type":"application/json"})
  r=C.getresponse();d=r.read()
 if r.status!=200:raise ValueError(f"{p} {r.status}")
 return json.loads(d)
F="abcdefgh"
def nm(s):return F[(s&3)*2+((s>>2)&1)]+str((s>>2)+1)
def sq(n):return (ord(n[1])-49)*4+((ord(n[0])-97)>>1)
S=[[-1]*4 for _ in range(32)]
J=[[-1]*4 for _ in range(32)]
for s in range(32):
 r=s>>2;f=(s&3)*2+(r&1)
 for d,(dr,df) in enumerate(((1,1),(1,-1),(-1,1),(-1,-1))):
  r1,f1=r+dr,f+df
  if 0<=r1<8 and 0<=f1<8:
   S[s][d]=r1*4+(f1>>1)
   r2,f2=r+2*dr,f+2*df
   if 0<=r2<8 and 0<=f2<8:J[s][d]=r2*4+(f2>>1)
MID=[[-1]*32 for _ in range(32)]
for a in range(32):
 for b in range(32):
  ra,rb=a>>2,b>>2;fa=(a&3)*2+(ra&1);fb=(b&3)*2+(rb&1)
  if abs(ra-rb)==2 and abs(fa-fb)==2:MID[a][b]=((ra+rb)>>1)*4+(((fa+fb)>>1)>>1)
ADV=(0,3,7,12,18,25,34,46)
CTR=(0,3,6,8,8,6,3,0)
KCT=(0,4,8,12,12,8,4,0)
KRN=(0,2,5,7,7,5,2,0)
PM=tuple(100+ADV[s>>2]+CTR[(s&3)*2+((s>>2)&1)]+(8 if s<4 else 0) for s in range(32))
PK=tuple(175+KCT[(s&3)*2+((s>>2)&1)]+KRN[s>>2] for s in range(32))
MIR=tuple(((7-(s>>2))<<2)+(s&3) for s in range(32))
def _tb(V,mir):
 T=[]
 for j in range(4):
  t=[0]*256
  for b in range(256):
   v=0;m=b
   while m:
    k=m&-m;q=k.bit_length()-1;m^=k;v+=V[MIR[j*8+q]] if mir else V[j*8+q]
   t[b]=v
  T.append(t)
 return T
TBM=_tb(PM,0);TBK=_tb(PK,0);TWM=_tb(PM,1);TWK=_tb(PK,1)
LIM=9000
TT={}
KIL=[[0,0] for _ in range(64)]
HIS=[0]*1024
N=[0]
class Cut(Exception):pass
def caps(path):
 return tuple(MID[a][b] for a,b in zip(path,path[1:]) if MID[a][b]>=0)
def jmp(B,K,W,Q,sd,s,kg,path,tk,out):
 occ=B|K|W|Q;E=W|Q if sd==0 else B|K;mv=0
 for d in range(4) if kg else ((0,1) if sd==0 else (2,3)):
  m=S[s][d];l=J[s][d]
  if m>=0 and l>=0 and (E>>m)&1 and not (occ>>l)&1:
   mv=1
   if sd==0:
    nB,nK,nW,nQ=B,K,W&~(1<<m),Q&~(1<<m)
    if (K>>s)&1:nK=K&~(1<<s)|1<<l
    else:
     nB=B&~(1<<s)
     if l>=28:nK=K|1<<l
     else:nB|=1<<l
   else:
    nB,nK,nW,nQ=B&~(1<<m),K&~(1<<m),W,Q
    if (Q>>s)&1:nQ=Q&~(1<<s)|1<<l
    else:
     nW=W&~(1<<s)
     if l<4:nQ=Q|1<<l
     else:nW|=1<<l
   if not kg and ((sd==0 and l>=28) or (sd==1 and l<4)):out.append((path+(l,),tk+(m,)))
   else:jmp(nB,nK,nW,nQ,sd,l,kg,path+(l,),tk+(m,),out)
 if not mv and tk:out.append((path,tk))
def gen(B,K,W,Q,sd):
 if sd==0:M,Kk=B,K
 else:M,Kk=W,Q
 occ=B|K|W|Q;out=[];bits=M|Kk
 while bits:
  b=bits&-bits;s=b.bit_length()-1;bits^=b
  jmp(B,K,W,Q,sd,s,(Kk>>s)&1,(s,),(),out)
 if out:return out
 bits=M|Kk
 while bits:
  b=bits&-bits;s=b.bit_length()-1;bits^=b
  kg=(Kk>>s)&1
  for d in range(4) if kg else ((0,1) if sd==0 else (2,3)):
   t=S[s][d]
   if t>=0 and not (occ>>t)&1:out.append(((s,t),()))
 return out
def apply(B,K,W,Q,sd,path,cp):
 s=path[0];e=path[-1]
 if sd==0:
  if (K>>s)&1:K=K&~(1<<s)|1<<e
  else:
   B&=~(1<<s)
   if e>=28:K|=1<<e
   else:B|=1<<e
  for c in cp:W&=~(1<<c);Q&=~(1<<c)
 else:
  if (Q>>s)&1:Q=Q&~(1<<s)|1<<e
  else:
   W&=~(1<<s)
   if e<4:Q|=1<<e
   else:W|=1<<e
  for c in cp:B&=~(1<<c);K&=~(1<<c)
 return B,K,W,Q
def ev(B,K,W,Q,sd,nc):
 s=TBM[0][B&255]+TBM[1][B>>8&255]+TBM[2][B>>16&255]+TBM[3][B>>24]+TBK[0][K&255]+TBK[1][K>>8&255]+TBK[2][K>>16&255]+TBK[3][K>>24]-TWM[0][W&255]-TWM[1][W>>8&255]-TWM[2][W>>16&255]-TWM[3][W>>24]-TWK[0][Q&255]-TWK[1][Q>>8&255]-TWK[2][Q>>16&255]-TWK[3][Q>>24]
 s+=(100*(B.bit_count()-W.bit_count())+75*(K.bit_count()-Q.bit_count()))*(24-(B|K|W|Q).bit_count())//24
 if sd:s=-s
 if s>0:s-=nc*nc//16
 elif s<0:s+=nc*nc//16
 return s
def qs(B,K,W,Q,sd,a,b,pl,nc):
 N[0]+=1
 if N[0]>LIM:raise Cut()
 st=ev(B,K,W,Q,sd,nc)
 if st>=b:return b
 if st>a:a=st
 if pl>28:return a
 mv=gen(B,K,W,Q,sd)
 if not mv:return -100000+pl
 if not mv[0][1]:return a
 mv.sort(key=lambda m:-len(m[1]))
 for path,cp in mv:
  B2,K2,W2,Q2=apply(B,K,W,Q,sd,path,cp)
  v=-qs(B2,K2,W2,Q2,1-sd,-b,-a,pl+1,0)
  if v>=b:return b
  if v>a:a=v
 return a
def srch(B,K,W,Q,sd,d,a,b,pl,nc):
 N[0]+=1
 if N[0]>LIM:raise Cut()
 if nc>=40:return 0
 if d<=0:return qs(B,K,W,Q,sd,a,b,pl,nc)
 key=(B,K,W,Q,sd,nc);e=TT.get(key);bm=None
 if e and e[0]>=d:
  v=e[1]
  if e[2]==0:return v
  if e[2]==1 and v<=a:return v
  if e[2]==2 and v>=b:return v
  bm=e[3]
 mv=gen(B,K,W,Q,sd)
 if not mv:return -100000+pl
 fut=0
 if d<=2:
  fv=ev(B,K,W,Q,sd,nc)
  if fv+(150 if d==1 else 300)<a:
   mv=[m for m in mv if m[1]]
   if not mv:return fv
   fut=1
 kl=KIL[pl] if pl<64 else (0,0)
 def ord(m):
  p,c=m
  if bm and m==bm:return 1<<20
  v=len(c)*1000
  if p[0]==kl[0] and p[-1]==kl[1]:v+=500
  return v+HIS[p[0]*32+p[-1]]
 mv.sort(key=ord,reverse=True)
 best=-10**9;flag=1;bb=None
 for i,(path,cp) in enumerate(mv):
  B2,K2,W2,Q2=apply(B,K,W,Q,sd,path,cp);n2=0 if cp else nc+1
  if i==0:v=-srch(B2,K2,W2,Q2,1-sd,d-1,-b,-a,pl+1,n2)
  else:
   rd=d-2 if d>=3 and i>=3 and not cp else d-1
   v=-srch(B2,K2,W2,Q2,1-sd,rd,-a-1,-a,pl+1,n2)
   if a<v<b:v=-srch(B2,K2,W2,Q2,1-sd,d-1,-b,-a,pl+1,n2)
  if v>best:best=v;bb=(path,cp)
  if v>=b:
   if not cp and pl<64:KIL[pl]=[path[0],path[-1]]
   if not cp:HIS[path[0]*32+path[-1]]+=d*d
   flag=2;break
  if v>a:a=v;flag=0
 if len(TT)>250000:TT.clear()
 if not fut:TT[key]=(d,best,flag,bb)
 return best
def choose(st,sd,legal,nc):
 global LIM
 LIM=6000+(st[0]|st[1]|st[2]|st[3]).bit_count()*400
 if len(legal)==1:return legal[0]
 mv=[]
 for x in legal:
  p=tuple(sq(x[i:i+2]) for i in range(0,len(x),2))
  mv.append((p,caps(p)))
 mv.sort(key=lambda m:-len(m[1]))
 best=mv[0];N[0]=0
 for d in range(2,13):
  try:
   a=-10**9;bb=best
   for i,(p,c) in enumerate(mv):
    B2,K2,W2,Q2=apply(*st,sd,p,c);n2=0 if c else nc+1
    if i==0:v=-srch(B2,K2,W2,Q2,1-sd,d-1,-10**9,10**9,1,n2)
    else:
     v=-srch(B2,K2,W2,Q2,1-sd,d-1,-a-1,-a,1,n2)
     if v>a:v=-srch(B2,K2,W2,Q2,1-sd,d-1,-10**9,-a,1,n2)
    if v>a:a=v;bb=(p,c)
   best=bb
   mv.sort(key=lambda m:-1000 if m==best else -len(m[1]))
  except Cut:
   break
 return "".join(nm(s) for s in best[0])
def parse(pos):
 B=K=W=Q=0
 for i,ch in enumerate(pos):
  if ch=='b':B|=1<<i
  elif ch=='B':K|=1<<i
  elif ch=='w':W|=1<<i
  elif ch=='W':Q|=1<<i
 return B,K,W,Q
while True:
 g=post("/game",{})
 if g["status"]=="done":break
 while g["status"]=="your_move":
  f=g["position"].split();st=parse(f[0]);sd=0 if f[1]=="b" else 1;nc=int(f[2])
  mv=choose(st,sd,g["legal_moves"],nc)
  if mv not in g["legal_moves"]:
   print(f"WARN move {mv} not legal, fallback",file=sys.stderr);mv=g["legal_moves"][0]
  try:g=post("/move",{"game":g["game"],"move":mv})
  except Exception as e:
   print(f"WARN move failed {e}, retry legal[0]",file=sys.stderr)
   g=post("/move",{"game":g["game"],"move":g["legal_moves"][0]})
 print(f"game {g['game']}: {g['outcome']} by {g['reason']}",file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost",file=sys.stderr)
