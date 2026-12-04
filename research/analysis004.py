"""Synthetic toy candidate cryptanalysis, not production cryptography."""
import random,json,time,statistics

def parity(x): return x.bit_count()&1

def walsh(a):
    h=1
    while h<len(a):
        for i in range(0,len(a),2*h):
            for j in range(i,i+h):
                x,y=a[j],a[j+h]; a[j],a[j+h]=x+y,x-y
        h*=2
    return a

def solve(rows,labels,n,fast):
    best,opts=-len(rows)-1,[]
    for u in range(1,1<<n):
        active=[i for i in range(n) if (u>>i)&1]; projected=[]
        for a in rows:
            z=0
            for i in active: z^=a[i]
            projected.append(z)
        if fast:
            h=[0]*(1<<n)
            for z,b in zip(projected,labels): h[z]+=1-2*b
            scores=walsh(h)
        else:
            scores=[sum(1-2*(parity(z&v)^b) for z,b in zip(projected,labels)) for v in range(1<<n)]
        score=max(scores[1:])
        if score>=best:
            hits=[(u,v) for v in range(1,1<<n) if scores[v]==score]
            if score>best: best,opts=score,hits
            else: opts.extend(hits)
    return best,opts

def perm(s,w):
    mask=(1<<w)-1
    def rol(x,k):
        k%=w; return ((x<<k)|(x>>(w-k)))&mask
    a,b,c,d=s
    for i in range(12):
        a=(a+b+0x9E3779B9*(i+1))&mask; d=rol(d^a,7)
        c=(c+d)&mask; b=rol(b^c,11)
        a=(a+b)&mask; d=rol(d^a,16)
        c=(c+d)&mask; b=rol(b^c,19)
        a,b,c,d=b,c,d,a
    return a,b,c,d

def absorb(s,block,w):
    return perm((s[0]^(block>>w),s[1]^(block&((1<<w)-1)),s[2],s[3]),w)

def toyhash(blocks,w,initial):
    # Fixed two-block input; scaled framing, not the original ARX128 byte hash.
    s=initial
    for b in (*blocks,1): s=absorb(s,b,w)
    return (*s[:2],*perm(s,w)[:2])

def collide(w,rng):
    initial=perm(tuple(rng.getrandbits(w) for _ in range(4)),w); seen={}; limit=1<<(2*w)
    step=rng.randrange(1,limit,2); offset=rng.randrange(limit)
    for i in range(min(limit,32*(1<<w))):
        x=(offset+i*step)%limit; s=absorb(initial,x,w); c=s[2:]
        if c in seen:
            y,t=seen[c]; bridge=((s[0]^t[0])<<w)|(s[1]^t[1]); a,b=(x,0),(y,bridge)
            assert a!=b and toyhash(a,w,initial)==toyhash(b,w,initial)
            return dict(tries=i+1,a=a,b=b,initial=initial,digest=toyhash(a,w,initial))
        seen[c]=(x,s)
    return None

def run():
    rng=random.Random(2026120404); math=[]; hashes=[]
    for n in (4,5,6,7,8,9):
        times=[]; baseline=[]; recovered=agreed=compared=0
        for _ in range(4):
            u,v=rng.randrange(1,1<<n),rng.randrange(1,1<<n)
            rows=[tuple(rng.getrandbits(n) for _ in range(n)) for _ in range(4*n*n)]
            labels=[parity(sum(parity(row&v)<<i for i,row in enumerate(a))&u)^int(rng.random()<.10) for a in rows]
            t=time.perf_counter(); got=solve(rows,labels,n,True); times.append(time.perf_counter()-t)
            recovered+=got[1]==[(u,v)]
            if n<=7:
                t=time.perf_counter(); ref=solve(rows,labels,n,False); baseline.append(time.perf_counter()-t)
                agreed+=got==ref; compared+=1
        math.append(dict(n=n,trials=4,recovered=recovered,agreed=agreed,compared=compared,walsh_median_s=statistics.median(times),brute_median_s=statistics.median(baseline) if baseline else None))
    for w in (4,8,12):
        ws=[collide(w,rng) for _ in range(8)]
        hashes.append(dict(word_bits=w,capacity_bits=2*w,output_bits=4*w,trials=8,collisions=sum(x is not None for x in ws),median_tries=statistics.median(x['tries'] for x in ws if x),witnesses=ws))
    return dict(seed=2026120404,math=math,hash=hashes,scope='synthetic small parameters only')

if __name__=='__main__': print(json.dumps(run(),indent=2))
