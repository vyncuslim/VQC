"""Insecure small Reed-Solomon PKE/KEM control over F_17; no CCA proof."""
import random,itertools,json,hashlib
P=17;N=12;K=5;T=3;SEED=202612050640

def solve(a,b):
    if not a:return [] if not b else None
    m=[[(v%P) for v in row]+[z%P] for row,z in zip(a,b)];n=len(a[0]);piv=[];r=0
    for j in range(n):
        p=next((i for i in range(r,len(m)) if m[i][j]),None)
        if p is None:continue
        m[r],m[p]=m[p],m[r];s=pow(m[r][j],-1,P);m[r]=[(v*s)%P for v in m[r]]
        for i in range(len(m)):
            if i!=r and m[i][j]:
                v=m[i][j];m[i]=[(x-v*y)%P for x,y in zip(m[i],m[r])]
        piv.append(j);r+=1
    if any(not any(row[:-1]) and row[-1] for row in m):return None
    x=[0]*n
    for i,j in enumerate(piv):x[j]=m[i][-1]
    return x

def rank(a):
    if not a:return 0
    b=[]
    for row in a:
        v=list(row)
        for j,w in b:
            z=v[j];v=[(x-z*y)%P for x,y in zip(v,w)]
        if any(v):
            j=next(i for i,x in enumerate(v) if x);s=pow(v[j],-1,P);b.append((j,[(x*s)%P for x in v]))
    return len(b)

def peval(f,x):
    y=0
    for a in reversed(f):y=(y*x+a)%P
    return y

def encode(g,m):return [sum(x*y for x,y in zip(m,col))%P for col in zip(*g)]

def keygen(rng):
    xs=rng.sample(range(P),N)
    while True:
        s=[[rng.randrange(P) for _ in range(K)] for _ in range(K)]
        if rank(s)==K:break
    g=[[peval(row,x) for x in xs] for row in s];return g,(xs,s)

def decode(sk,y):
    xs,s=sk
    # Monic locator of degree exactly T, Q=E*f, deg Q < K+T.
    a=[[pow(x,j,P) for j in range(K+T)]+[(-z*pow(x,j,P))%P for j in range(T)] for x,z in zip(xs,y)]
    b=[z*pow(x,T,P)%P for x,z in zip(xs,y)];v=solve(a,b)
    if v is None:return None
    q=v[:K+T];e=v[K+T:]+[1];f=[0]*K
    for j in range(K-1,-1,-1):
        f[j]=q[j+T]
        for i,c in enumerate(e):q[j+i]=(q[j+i]-f[j]*c)%P
    if any(q) or sum(peval(f,x)!=z for x,z in zip(xs,y))>T:return None
    return solve(list(map(list,zip(*s))),f)

def public_decode(g,y):
    for count,ix in enumerate(itertools.combinations(range(N),K),1):
        m=solve([[g[j][i] for j in range(K)] for i in ix],[y[i] for i in ix])
        if m is not None and sum(a!=b for a,b in zip(encode(g,m),y))<=T:return m,count
    return None,count

def derive(g,y,m):return hashlib.sha256(b'VQC-R04-INSECURE-RS\0'+bytes(sum(g,[]))+bytes(y)+bytes(m)).hexdigest()

def schur(g):return rank([[a*b%P for a,b in zip(g[i],g[j])] for i in range(K) for j in range(i,K)])

def experiment():
    rng=random.Random(SEED);rows=[];control=[]
    for i in range(12):
        g,sk=keygen(rng);counts=[];correct=0;recoveries=0
        for j in range(8):
            m=[rng.randrange(P) for _ in range(K)];y=encode(g,m)
            for k in rng.sample(range(N),T):y[k]=(y[k]+rng.randrange(1,P))%P
            d=decode(sk,y);z,k=public_decode(g,y);correct+=d==m and derive(g,y,d)==derive(g,y,m);recoveries+=z==m;counts.append(k)
        rows.append(dict(key=i,roundtrips=correct,public_recoveries=recoveries,public_subsets_min=min(counts),public_subsets_max=max(counts),public_subsets_sum=sum(counts),private_decoder_calls=8,private_linear_solves=16,schur_rank=schur(g)))
        while True:
            h=[[rng.randrange(P) for _ in range(N)] for _ in range(K)]
            if rank(h)==K:break
        control.append(schur(h))
    return dict(seed=SEED,p=P,n=N,k=K,t=T,rows=rows,random_control_schur_ranks=control,schur_bound=2*K-1)
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
