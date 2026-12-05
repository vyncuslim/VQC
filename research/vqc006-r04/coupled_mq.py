"""Toy balanced oil-vinegar structural screen; established attack principle, not novel or secure."""
import random,json,hashlib
SEED=202612050604

def span_add(b,x):
    while x:
        i=x.bit_length()-1
        if i in b:x^=b[i]
        else:b[i]=x;return True
    return False

def basis(xs):
    b={}
    for x in xs:span_add(b,x)
    return list(b.values())

def apply(cols,x):
    y=0
    while x:
        a=x&-x;y^=cols[a.bit_length()-1];x^=a
    return y

def solve(cols,target):
    b={}
    for i,v in enumerate(cols):
        c=1<<i
        while v:
            j=v.bit_length()-1
            if j in b:v^=b[j][0];c^=b[j][1]
            else:b[j]=(v,c);break
    ans=0
    while target:
        j=target.bit_length()-1
        if j not in b:return None
        v,c=b[j];target^=v;ans^=c
    return ans

def inv(cols):
    n=len(cols)
    if len(basis(cols))!=n:return None
    return [solve(cols,1<<i) for i in range(n)]

def central(o,rng):
    n=2*o;linear=[rng.randrange(1<<o) for _ in range(n)];quad={(i,j):rng.randrange(1<<o) for i in range(n) for j in range(i+1,n) if i<o};return linear,quad

def eval_map(pk,x):
    linear,quad=pk;out=apply(linear,x)
    for (i,j),v in quad.items():
        if (x>>i&1) and (x>>j&1):out^=v
    return out

def keygen(o,rng):
    n=2*o
    while True:
        transform=[rng.randrange(1<<n) for _ in range(n)];back=inv(transform)
        if back is not None:break
    f=central(o,rng);p=[eval_map(f,t) for t in transform]
    q={(i,j):eval_map(f,transform[i]^transform[j])^p[i]^p[j] for i in range(n) for j in range(i+1,n)}
    return (p,q),back[o:]

def polar(pk,o):
    n=len(pk[0]);mat=[]
    for bit in range(o):
        cols=[0]*n
        for (i,j),v in pk[1].items():
            if v>>bit&1:cols[i]|=1<<j;cols[j]|=1<<i
        mat.append(cols)
    return mat

def xor_mats(mats,mask):return [apply([m[i] for m in mats],mask) for i in range(len(mats[0]))]

def isotropic(mats,sub):
    return all((apply(m,x)&y).bit_count()%2==0 for m in mats for x in sub for y in sub)

def orbit(maps,x,limit):
    b={};span_add(b,x);todo=[x];steps=0
    for v in todo:
        for m in maps:
            y=apply(m,v);steps+=1
            if span_add(b,y):
                if len(b)>limit:return None,steps
                todo.append(y)
    return list(b.values()),steps

def recover(pk,o,rng):
    mats=polar(pk,o);n=2*o
    for c in range(1,1<<o):
        a=xor_mats(mats,c);ai=inv(a)
        if ai is not None:break
    else:return None,0,0,'no invertible polar combination'
    maps=[[apply(ai,v) for v in m] for m in mats];candidates=list(range(1,1<<n));rng.shuffle(candidates)
    steps=0
    for i,x in enumerate(candidates,1):
        b,s=orbit(maps,x,o);steps+=s
        if b is not None and len(b)==o and isotropic(mats,b):return b,i,steps,'found'
    return None,len(candidates),steps,'no certified dimension-o orbit'

def invert_target(pk,sub,target,rng,attempts=256):
    # F(a+u)=F(a)+sum_j u_j*(F(a+b_j)+F(a)), valid on isotropic subspace.
    for i in range(1,attempts+1):
        a=rng.randrange(1<<len(pk[0]));f=eval_map(pk,a);cols=[eval_map(pk,a^b)^f for b in sub]
        u=solve(cols,target^f)
        if u is not None:
            s=a^apply(sub,u)
            if eval_map(pk,s)!=target:raise AssertionError('not affine on subspace')
            return s,i
    return None,attempts

def digest(msg,o):return int.from_bytes(hashlib.sha256(b'VQC-R04-INSECURE-SIG\0'+msg).digest(),'big')&((1<<o)-1)

def experiment():
    rng=random.Random(SEED);rows=[]
    for o in (4,6,8):
        for trial in range(4):
            pk,secret=keygen(o,rng);mats=polar(pk,o);assert isotropic(mats,secret)
            recovered,ntry,steps,reason=recover(pk,o,rng);same=recovered is not None and len(basis(secret+recovered))==o
            legit=[];forged=[]
            for i in range(16):
                t=digest(f'legit/{o}/{trial}/{i}'.encode(),o);s,k=invert_target(pk,secret,t,rng);legit.append(s is not None)
                t=digest(f'fresh/{o}/{trial}/{i}'.encode(),o)
                if recovered is not None:
                    s,k=invert_target(pk,recovered,t,rng);forged.append(s is not None)
            rows.append(dict(n=2*o,o=o,trial=trial,public_terms=len(pk[1]),nonzero_terms=sum(v!=0 for v in pk[1].values()),recovered=recovered is not None,same_secret_subspace=same,orbit_candidates=ntry,matrix_vector_applications=steps,reason=reason,legit=sum(legit),forged=sum(forged),forgery_attempts=len(forged)))
    # Dense random negative controls: any found subspace is recorded, not assumed absent.
    controls=[]
    for trial in range(4):
        o=4;n=8;pk=([rng.randrange(1<<o) for _ in range(n)],{(i,j):rng.randrange(1<<o) for i in range(n) for j in range(i+1,n)})
        b,k,s,reason=recover(pk,o,rng);controls.append(dict(found=b is not None,reason=reason,candidates=k,steps=s))
    return dict(seed=SEED,rows=rows,controls=controls)
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
