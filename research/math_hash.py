"""Synthetic research only: intentionally tiny, unreviewed candidates. Never use for security."""
import random, hashlib, json, time, statistics, struct
MASK=(1<<32)-1

def parity(x): return x.bit_count() & 1

def outer(u,v,n):
    return sum((v << (i*n)) for i in range(n) if (u>>i)&1)

def sample(n,m,noise,rng):
    u,v=(rng.randrange(1,1<<n) for _ in range(2))
    z=outer(u,v,n)
    rows=[rng.getrandbits(n*n) for _ in range(m)]
    labels=[parity(a&z) ^ int(rng.random()<noise) for a in rows]
    return u,v,z,rows,labels

def eliminate(rows, labels, d):
    piv={}
    for a,b in zip(rows,labels):
        while a:
            j=a.bit_length()-1
            if j not in piv:
                piv[j]=(a,b); break
            t,c=piv[j]; a^=t; b^=c
        else:
            if b: return None
    if len(piv)!=d: return None
    x=0
    for j in sorted(piv):
        a,b=piv[j]; x |= (b^parity(a&x))<<j
    return x

def factor(z,n):
    rows=[(z>>(i*n))&((1<<n)-1) for i in range(n)]
    v=next((r for r in rows if r),0)
    if not v or any(r not in (0,v) for r in rows): return None
    u=sum((r!=0)<<i for i,r in enumerate(rows))
    return u,v

def search(rows,labels,n):
    best=-1; out=[]
    # Exhaustive maximum-agreement attack on small rank-one secrets.
    for u in range(1,1<<n):
        for v in range(1,1<<n):
            z=outer(u,v,n)
            score=sum(parity(a&z)==b for a,b in zip(rows,labels))
            if score>best: best,out=score,[(u,v)]
            elif score==best: out.append((u,v))
    return best,out

def subset_attack(rows,labels,n,rng,trials=500):
    d=n*n; best=-1; candidate=None
    for _ in range(trials):
        ids=rng.sample(range(len(rows)),d)
        z=eliminate([rows[i] for i in ids],[labels[i] for i in ids],d)
        if z is None: continue
        uv=factor(z,n)
        if uv is None: continue
        score=sum(parity(a&z)==b for a,b in zip(rows,labels))
        if score>best: best,candidate=score,uv
    return candidate

def rol(x,k): return ((x<<k)|(x>>(32-k)))&MASK

def ror(x,k): return ((x>>k)|(x<<(32-k)))&MASK

def permute(s,rounds=12):
    a,b,c,d=s
    for i in range(rounds):
        a=(a+b+(0x9E3779B9*(i+1)))&MASK; d=rol(d^a,7)
        c=(c+d)&MASK; b=rol(b^c,11)
        a=(a+b)&MASK; d=rol(d^a,16)
        c=(c+d)&MASK; b=rol(b^c,19)
        a,b,c,d=b,c,d,a
    return a,b,c,d

def invert(s,rounds=12):
    a,b,c,d=s
    for i in reversed(range(rounds)):
        a,b,c,d=d,a,b,c
        b=ror(b,19)^c; c=(c-d)&MASK
        d=ror(d,16)^a; a=(a-b)&MASK
        b=ror(b,11)^c; c=(c-d)&MASK
        d=ror(d,7)^a; a=(a-b-0x9E3779B9*(i+1))&MASK
    return a,b,c,d

def toyhash(m,rounds=12):
    # 128-bit state, 64-bit capacity/rate; output 128 bits. Research only.
    t=b'VQC003/ARX128\0'+len(m).to_bytes(8,'big')+m+b'\x80'
    t+=b'\0'*(-len(t)%8)
    a,b,c,d=(0,0,0,0)
    for i in range(0,len(t),8):
        x,y=struct.unpack('>II',t[i:i+8]); a,b,c,d=permute((a^x,b^y,c,d),rounds)
    out=struct.pack('>II',a,b)
    a,b,c,d=permute((a,b,c,d),rounds)
    return out+struct.pack('>II',a,b)

def run():
    rng=random.Random(2026120403)
    results={'seed':2026120403,'math':[],'hash':{},'model':'toy synthetic only'}
    for n in (3,4,5,6):
        exact=noisy=subset=0; times=[]
        for _ in range(8):
            u,v,z,rows,labels=sample(n,4*n*n,0,rng)
            exact+=eliminate(rows,labels,n*n)==z and factor(z,n)==(u,v)
            u,v,z,rows,labels=sample(n,4*n*n,.10,rng)
            t=time.perf_counter(); score,opts=search(rows,labels,n); times.append(time.perf_counter()-t)
            noisy+=opts==[(u,v)]
            subset+=subset_attack(rows,labels,n,rng)==(u,v)
        results['math'].append({'n':n,'trials':8,'noise_free_linearization_recovered':exact,'noisy_exhaustive_unique_recovered':noisy,'noisy_subset_recovered':subset,'exhaustive_candidates':((1<<n)-1)**2,'exhaustive_seconds_median':statistics.median(times)})
    inverse=0; diff={str(r):[] for r in (1,2,4,12)}
    for _ in range(256):
        s=tuple(rng.getrandbits(32) for _ in range(4)); inverse+=invert(permute(s))==s
        m=rng.randbytes(32); t=bytearray(m); bit=rng.randrange(256); t[bit//8]^=1<<(bit%8)
        for r in (1,2,4,12): diff[str(r)].append((int.from_bytes(toyhash(m,r),'big')^int.from_bytes(toyhash(t,r),'big')).bit_count())
    witnesses=[]
    for trial in range(8):
        seen={}
        for j in range(100000):
            m=struct.pack('>II',trial,j); h=toyhash(m); short=h[:2]
            if short in seen:
                other=seen[short]; witnesses.append({'trial':trial,'attempts':j+1,'a':other.hex(),'b':m.hex(),'prefix':short.hex(),'full_collision':toyhash(other)==h});break
            seen[short]=m
    results['hash']={'inverse_pass':inverse,'inverse_total':256,'avalanche_average_changed_bits':{r:statistics.mean(v) for r,v in diff.items()},'avalanche_trials_per_round_count':256,'truncated_16bit_collision_witnesses':witnesses,'capacity_bits':64,'state_bits':128,'output_bits':128}
    return results

if __name__=='__main__': print(json.dumps(run(),indent=2))
