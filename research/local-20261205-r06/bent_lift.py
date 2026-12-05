"""VQC-005 R06: synthetic growing bent-gate screening, not a cryptographic primitive."""
import json, random, math
from fractions import Fraction
from collections import Counter

SEED=2026120506

def parity(x): return x.bit_count() & 1

def dim(n): return n*(n+1)//2

def pairs(n): return [(i,j) for i in range(n) for j in range(i+1,n)]

def lift(s,n):
    x=s
    for t,(i,j) in enumerate(pairs(n),n):
        x |= (((s>>i)&(s>>j)&1)<<t)
    return x

def pair_coeff(a,b,n):
    row=a&b
    pos=n
    for i in range(n-1):
        q=(b>>(i+1) if a>>i&1 else 0) ^ (a>>(i+1) if b>>i&1 else 0)
        row |= q<<pos
        pos += n-i-1
    return row

def label(s,ab,c):
    return parity(c&s) ^ (sum(parity(a&s)*parity(b&s) for a,b in ab)&1)

def sample(rng,n,k,s):
    ab=[(rng.getrandbits(n),rng.getrandbits(n)) for _ in range(k)]
    c=rng.getrandbits(n); row=c
    for a,b in ab: row ^= pair_coeff(a,b,n)
    return row,label(s,ab,c)

class Basis:
    def __init__(self): self.rows={}
    def insert(self,a,b):
        while a:
            i=a.bit_length()-1
            if i not in self.rows:
                self.rows[i]=(a,b); return True
            x,y=self.rows[i]; a^=x; b^=y
        if b: raise ValueError('inconsistent row')
        return False
    def solve(self,d):
        if len(self.rows)!=d: raise ValueError('rank deficient')
        x=0
        for i in range(d):
            a,b=self.rows[i]; x |= (b^parity(a&x))<<i
        return x

def rank(rows):
    bas=Basis()
    for a in rows: bas.insert(a,0)
    return len(bas.rows)

def alt_rank(mask,n):
    mat=[0]*n
    for t,(i,j) in enumerate(pairs(n)):
        if mask>>t&1: mat[i]|=1<<j; mat[j]|=1<<i
    return rank(mat)

def dual_matrix_rank(v,n):
    mat=[((v>>i)&1)<<i for i in range(n)]
    for t,(i,j) in enumerate(pairs(n),n):
        if v>>t&1: mat[i]|=1<<j; mat[j]|=1<<i
    return rank(mat)

def fwht(a):
    a=list(a); h=1
    while h<len(a):
        for i in range(0,len(a),2*h):
            for j in range(i,i+h):
                x,y=a[j],a[j+h]; a[j]=x+y; a[j+h]=x-y
        h*=2
    return a

def exact_offdiag_tv(n,k):
    # All dual Fourier characters are 2**(-k*rank(M)); scale by 2**(n*k).
    q=n*(n-1)//2; N=1<<q; scale=1<<(n*k)
    ranks=[alt_rank(v,n) for v in range(N)]
    masses=fwht([1<<(k*(n-r)) for r in ranks])
    assert min(masses)>=0 and sum(masses)==N*scale
    return Fraction(sum(abs(x-scale) for x in masses),2*N*scale)

def walsh_bent(k):
    return fwht([(-1)**(sum(((z>>(2*i))&(z>>(2*i+1))&1) for i in range(k))&1) for z in range(1<<(2*k))])

def noiseless(rng,n,k):
    s=rng.randrange(1,1<<n); target=lift(s,n); d=dim(n); bas=Basis(); checks=0; maxalt=0
    for m in range(1,2*d+64):
        a,b=sample(rng,n,k,s); checks+=1
        assert b==parity(a&target)
        if m<=8: maxalt=max(maxalt,alt_rank(a>>n,n))
        bas.insert(a,b)
        if len(bas.rows)==d:
            x=bas.solve(d)
            return dict(n=n,k=k,dimension=d,rows=m,excess=m-d,rank=d,correct=(x==target),max_offdiag_rank_first8=maxalt)
    return dict(n=n,k=k,dimension=d,rows=m,rank=len(bas.rows),correct=False,max_offdiag_rank_first8=maxalt)

def noisy_basis(rng,n,k,eta_num,eta_den):
    s=rng.randrange(1,1<<n); d=dim(n); bas=Basis(); used_errors=0; attempts=0
    # Row independence determined without labels; stop at first full-rank basis.
    while len(bas.rows)<d:
        a,b=sample(rng,n,k,s); e=int(rng.randrange(eta_den)<eta_num); attempts+=1
        # Eliminate with stored noisy RHS, but discard dependent rows regardless of RHS.
        while a:
            i=a.bit_length()-1
            if i not in bas.rows:
                bas.rows[i]=(a,b^e); used_errors+=e; break
            x,y=bas.rows[i]; a^=x; b^=y
    x=bas.solve(d); recovered=(x==lift(s,n)); assert recovered==(used_errors==0)
    return dict(rows=attempts,basis_errors=used_errors,exact_lift=recovered,valid_lift=(x==lift(x&((1<<n)-1),n)))

def run():
    rng=random.Random(SEED)
    clean=[]
    for n in (8,16,32,64):
        for k in (1,4,8,16):
            for trial in range(3): clean.append(dict(trial=trial,**noiseless(rng,n,k)))
    noise=[]
    for n in (6,10):
        for k in (1,8):
            for a,b in ((1,100),(5,100),(10,100)):
                for trial in range(64): noise.append(dict(n=n,k=k,eta=[a,b],trial=trial,**noisy_basis(rng,n,k,a,b)))
    tv=[]
    for n in (3,4,5):
        for k in (1,2,3,4,8):
            t=exact_offdiag_tv(n,k); tv.append(dict(n=n,k=k,num=t.numerator,den=t.denominator,value=float(t)))
    return dict(seed=SEED,scope='synthetic noiseless and noisy basis screening; not a cryptographic primitive',clean=clean,noise=noise,tv=tv)

if __name__=='__main__': print(json.dumps(run(),indent=2))
