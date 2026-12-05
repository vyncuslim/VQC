"""Synthetic GF(2) matrix/tensor screening; deliberately broken toy KEM/PKE."""
import hashlib,itertools,json,random
from collections import Counter
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
SEED=202612050650

def elim(rows):
    basis={};xors=0
    for x in rows:
        while x:
            j=x.bit_length()-1
            if j in basis:x^=basis[j];xors+=1
            else:basis[j]=x;break
    return basis,xors

def null(rows,n):
    b,ops=elim(rows);out=[]
    for f in range(n):
        if f in b:continue
        x=1<<f
        for j,v in sorted(b.items()):
            if (v&x).bit_count()&1:x|=1<<j
        out.append(x)
    assert all(not ((r&x).bit_count()&1) for x in out for r in rows)
    return out,ops

def rows(x,n):return [(x>>(n*i))&((1<<n)-1) for i in range(n)]
def mat(v,n):return sum(x<<(i*n) for i,x in enumerate(v))
def eye(n):return sum(1<<(i*n+i) for i in range(n))
def mul(a,b,n):
    br=rows(b,n);out=[]
    for r in rows(a,n):
        x=0
        while r:
            v=r&-r;x^=br[v.bit_length()-1];r^=v
        out.append(x)
    return mat(out,n)
def inv(a,n):
    v=[r|(1<<(n+i)) for i,r in enumerate(rows(a,n))]
    for i in range(n):
        k=next((k for k in range(i,n) if v[k]>>i&1),None)
        if k is None:return None
        v[i],v[k]=v[k],v[i]
        for j in range(n):
            if j!=i and v[j]>>i&1:v[j]^=v[i]
    return mat([x>>n for x in v],n)
def random_gl(rng,n):
    while True:
        a=rng.getrandbits(n*n)
        if inv(a,n) is not None:return a

def equations(a,b,n):
    ar=rows(a,n);br=rows(b,n);out=[]
    for i,j in itertools.product(range(n),repeat=2):
        mask=0
        for k in range(n):
            if ar[k]>>j&1:mask^=1<<(i*n+k)
            if br[i]>>k&1:mask^=1<<(k*n+j)
        out.append(mask)
    return out

def word(g,w,n):
    a=eye(n)
    for i in w:a=mul(a,g[i],n)
    return a

def word_bases(a,b,n):
    aa=[];bb=[];pivot={}
    for l in range(4):
        for w in itertools.product(range(len(a)),repeat=l):
            x=word(a,w,n);r=x
            while r and r.bit_length()-1 in pivot:r^=pivot[r.bit_length()-1]
            if r:
                pivot[r.bit_length()-1]=r;aa.append(x);bb.append(word(b,w,n))
                if len(aa)==min(16,n*n):return aa,bb
    return aa,bb

def combine(b,c):
    x=0
    for j,v in enumerate(b):
        if c>>j&1:x^=v
    return x

def coordinates(b,x):
    piv={}
    for j,v in enumerate(b):
        c=1<<j
        while v and v.bit_length()-1 in piv:
            y,z=piv[v.bit_length()-1];v^=y;c^=z
        if not v:raise ValueError('dependent basis')
        piv[v.bit_length()-1]=(v,c)
    c=0
    while x:
        if x.bit_length()-1 not in piv:raise ValueError('out of span')
        v,w=piv[x.bit_length()-1];x^=v;c^=w
    return c

def enc(x,n):return x.to_bytes((n*n+7)//8,'little')
def key(m,ct,n):return hashlib.sha256(b'VQC-R05-TOY-NOT-SECURE'+n.to_bytes(2,'big')+enc(m,n)+enc(ct,n)).digest()
def matrix_case(n,rng):
    s=random_gl(rng,n);si=inv(s,n);a=[random_gl(rng,n) for _ in range(3)];b=[mul(mul(s,x,n),si,n) for x in a];eq=sum([equations(x,y,n) for x,y in zip(a,b)],[]);ns,xors=null(eq,n*n)
    assert all(not ((r&s).bit_count()&1) for r in eq)
    unique=len(ns)==1 and ns[0]==s
    aa,bb=word_bases(a,b,n);assert aa and all(mul(mul(s,x,n),si,n)==y for x,y in zip(aa,bb))
    counts=Counter()
    for j in range(12):
        c=rng.randrange(1<<len(aa));m=combine(aa,c);ct=combine(bb,c);ks=key(m,ct,n);dec=mul(mul(si,ct,n),s,n);public=combine(aa,coordinates(bb,ct));kp=key(public,ct,n)
        counts['private_correct']+=dec==m;counts['public_span_recovered']+=public==m and kp==ks
        if unique:counts['conjugator_recovered']+=mul(mul(inv(ns[0],n),ct,n),ns[0],n)==m
        # IND-CPA challenge: public recovery defeats confidentiality even with AEAD. Synthetic only.
        nonce=rng.randbytes(12);bit=rng.randrange(2);messages=[b'research-message-A',b'research-message-B'];aad=b'VQC-R05-TOY'+enc(ct,n);body=AESGCM(ks).encrypt(nonce,messages[bit],aad)
        counts['private_pke']+=AESGCM(key(dec,ct,n)).decrypt(nonce,body,aad)==messages[bit];p=AESGCM(kp).decrypt(nonce,body,aad);counts['public_challenge_correct']+=messages.index(p)==bit
    return dict(n=n,unknown_bits=n*n,equations=len(eq),rank=n*n-len(ns),nullity=len(ns),elimination_row_xors=xors,unique_conjugator=unique,word_basis=len(aa),noncommuting_pairs=sum(mul(x,y,n)!=mul(y,x,n) for x,y in itertools.combinations(a,2)),**counts)

def kron(a,b,n,m):
    ar=rows(a,n);br=rows(b,m);v=[]
    for i,k in itertools.product(range(n),range(m)):
        v.append(sum(br[k]<<(j*m) for j in range(n) if ar[i]>>j&1))
    return mat(v,n*m)
def rearrange(k,n,m):
    r=rows(k,n*m);return [sum(((r[i*m+u]>>(j*m+v))&1)<<(u*m+v) for u,v in itertools.product(range(m),repeat=2)) for i,j in itertools.product(range(n),repeat=2)]
def tensor_case(n,m,r,rng):
    factors=[(random_gl(rng,n),random_gl(rng,m)) for _ in range(r)];k=0
    for a,b in factors:k^=kron(a,b,n,m)
    rr=rearrange(k,n,m);rank=len(elim(rr)[0]);assert rank<=r
    recovered=None
    if r==1:
        b=next(x for x in rr if x);a=sum(bool(x)<<i for i,x in enumerate(rr));recovered=(a,b)==factors[0] and kron(a,b,n,m)==k
        assert recovered
    control=rng.getrandbits((n*m)**2);return dict(n=n,m=m,terms=r,flattening_rank=rank,rank1_exact_recovery=recovered,random_control_rank=len(elim(rearrange(control,n,m))[0]))

def experiment():
    rng=random.Random(SEED);return {'seed':SEED,'matrix':[matrix_case(n,rng) for n in (4,8,12,16) for _ in range(6)],'tensor':[tensor_case(n,m,r,rng) for n,m in ((3,4),(4,4),(6,6),(8,8)) for r in (1,2,4) for _ in range(4)]}
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
