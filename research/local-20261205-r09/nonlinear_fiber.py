"""Synthetic hidden low-dimensional nonlinear image; NOT a cryptographic primitive."""
import random, json
from itertools import combinations
SEED=2026120509

class Basis:
    def __init__(self): self.rows={}
    def reduce(self,x):
        for k in sorted(self.rows,reverse=True):
            if x>>k&1: x^=self.rows[k]
        return x
    def add(self,x):
        x=self.reduce(x)
        if x: self.rows[x.bit_length()-1]=x
        return bool(x)
    def __len__(self): return len(self.rows)

def apply(cols,x):
    y=0
    while x:
        bit=x&-x; y^=cols[bit.bit_length()-1]; x^=bit
    return y

def invertible(n,rng):
    b=Basis(); cols=[]
    while len(cols)<n:
        x=rng.getrandbits(n)
        if b.add(x): cols.append(x)
    return cols

class Candidate:
    def __init__(self,n,r,d,rng,twist=False):
        assert 3<=r<n and 2<=d<=n-r
        self.n=n; self.r=r; self.d=d; self.twist=twist
        self.P=invertible(n,rng); self.A=invertible(n,rng)
        self.a=rng.getrandbits(n); self.b=rng.getrandbits(n)
        # Each coordinate has a distinct quadratic monomial and a common high degree
        # term; random terms of degree >=3 do not cancel the unique quadratic.
        pairs=list(combinations(range(n-r),2)); rng.shuffle(pairs)
        assert len(pairs)>=r
        self.masks=[]
        for i in range(r):
            terms={sum(1<<j for j in pairs[i])}
            if d>2:
                terms.add((1<<d)-1)
                for _ in range(5):
                    degree=rng.randint(3,d)
                    mask=sum(1<<j for j in rng.sample(range(n-r),degree))
                    if mask!=(1<<d)-1: terms.symmetric_difference_update([mask])
            self.masks.append(sorted(terms))
    def __call__(self,x):
        z=apply(self.P,x)^self.a; u=z&((1<<self.r)-1); v=z>>self.r
        if self.twist:
            # Two reversible triangular updates, with no secret inverse used by attacker.
            u^=int((u&6)==6)
            u^=int((u&5)==5)<<1
        for i,terms in enumerate(self.masks):
            u^=(sum((v&m)==m for m in terms)&1)<<i
        return apply(self.A,(v<<self.r)|u)^self.b

class Count:
    def __init__(self,f): self.f=f; self.calls=0
    def __call__(self,x): self.calls+=1; return self.f(x)

def learn(f,n,rng,budget=256):
    b=Basis(); c=f(0)
    for _ in range(budget):
        x=rng.getrandbits(n); y=rng.getrandbits(n)
        b.add(f(x)^f(y)^f(x^y)^c)
    cols=[b.reduce(f(1<<i)^c) for i in range(n)]
    return b,c,cols

def solve_columns(cols,y):
    rows={}; kernel=[]
    for i,a in enumerate(cols):
        x=1<<i
        while a:
            k=a.bit_length()-1
            if k not in rows: rows[k]=(a,x); break
            b,z=rows[k]; a^=b; x^=z
        if not a: kernel.append(x)
    x=0
    while y:
        k=y.bit_length()-1
        if k not in rows: raise ValueError('outside image')
        b,z=rows[k]; y^=b; x^=z
    return x,kernel

def recover(f,b,c,cols,target):
    x,kernel=solve_columns(cols,b.reduce(target^c)); checked=0
    # Gray code enumeration: exactly one basis vector changes each step.
    for i in range(1<<len(kernel)):
        if i: x^=kernel[(i&-i).bit_length()-1]
        checked+=1
        if f(x)==target: return x,checked,len(kernel)
    return None,checked,len(kernel)

def exact_anf_span(f,n):
    a=[f(x) for x in range(1<<n)]
    for i in range(n):
        for x in range(1<<n):
            if x>>i&1: a[x]^=a[x^(1<<i)]
    b=Basis(); degree=0
    for i,v in enumerate(a):
        if v: degree=max(degree,i.bit_count())
        if i.bit_count()>=2: b.add(v)
    return b,degree

def run():
    rows=[]; controls=[]
    for n,r,d in [(12,3,5),(16,4,6),(32,6,8),(64,8,8),(128,12,10)]:
        for twist in (False,True):
            for trial in range(3):
                seed=SEED+n*1000+int(twist)*100+trial; rng=random.Random(seed)
                f=Candidate(n,r,d,rng,twist); public=Count(f)
                b,c,cols=learn(public,n,rng); train_calls=public.calls
                # Held-out additivity check; exact hidden-image comparison is evaluator-only.
                misses=0
                for _ in range(128):
                    x=rng.getrandbits(n); y=rng.getrandbits(n)
                    misses+=bool(b.reduce(public(x)^public(y)^public(x^y)^c))
                exact_match=len(b)==r and all(not b.reduce(a) for a in f.A[:r])
                cases=[]
                for _ in range(4):
                    secret=rng.getrandbits(n); target=f(secret)
                    before=public.calls
                    x,checks,k=recover(public,b,c,cols,target)
                    cases.append(dict(secret=hex(secret),target=hex(target),recovered=None if x is None else hex(x),ok=x==secret,checks=checks,kernel=k,queries=public.calls-before))
                rows.append(dict(seed=seed,n=n,r=r,d=d,twist=twist,rank=len(b),exact_match=exact_match,heldout_misses=misses,training_queries=train_calls,cases=cases))
    for n in (6,8,10):
        for trial in range(4):
            seed=SEED+500000+n*10+trial; rng=random.Random(seed)
            table=list(range(1<<n)); rng.shuffle(table); f=table.__getitem__
            b,c,cols=learn(f,n,rng); exact,degree=exact_anf_span(f,n)
            controls.append(dict(seed=seed,n=n,rank=len(b),exact_rank=len(exact),degree=degree))
    return dict(seed=SEED,rows=rows,controls=controls)

if __name__=='__main__': print(json.dumps(run(),sort_keys=True,indent=2))
