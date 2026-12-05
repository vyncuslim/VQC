"""Experimental public permutations, not a hash or deployable cryptography."""
import hashlib, json, random
from functools import lru_cache
import numpy as np
SEED=2026120507
PRESENT=(12,5,6,11,9,0,10,13,3,14,15,8,4,7,1,2)

def ddt(s):
    return [[sum(s[x]^s[x^a]==b for x in range(16)) for b in range(16)] for a in range(16)]

def lat(s):
    return [[sum((-1)**(((a&x).bit_count()+(b&s[x]).bit_count())%2) for x in range(16)) for b in range(16)] for a in range(16)]

def choose():
    rng=random.Random(SEED)
    for trial in range(1,10001):
        s=list(range(16)); rng.shuffle(s); d=ddt(s)
        if max(max(row) for row in d[1:])>4: continue
        l=lat(s)
        if max(abs(v) for row in l[1:] for v in row[1:])>8: continue
        return tuple(s),trial
    raise RuntimeError('no box')
CANDIDATE,TRIAL=choose()
BOXES={'candidate':CANDIDATE,'present_control':PRESENT}

def axes(n):
    k=n.bit_length()-1
    assert 2**k==n and k>=2
    return tuple((i,i+1) for i in range(0,k-1,2))+(((k-1,0),) if k%2 else ())

@lru_cache(None)
def groups(n,axis):
    a,b=axis; m=(1<<a)|(1<<b)
    return tuple((i,i|(1<<a),i|(1<<b),i|m) for i in range(n) if not i&m)

@lru_cache(None)
def const(n,layer):
    return int.from_bytes(hashlib.shake_256(f'VQC-R07/{n}/{layer}'.encode()).digest(n//8),'little')

def transform(x,n,mode,layers,invert=False):
    s=BOXES[mode]; inv=tuple(s.index(i) for i in range(16)); ax=axes(n)
    for r in (reversed(range(layers)) if invert else range(layers)):
        if not invert: x ^= const(n,r)
        y=0; t=inv if invert else s
        for g in groups(n,ax[r%len(ax)]):
            v=t[sum(((x>>p)&1)<<j for j,p in enumerate(g))]
            for j,p in enumerate(g): y |= ((v>>j)&1)<<p
        x=y
        if invert: x ^= const(n,r)
    return x

def support(n,bit,layers):
    active={bit}; ax=axes(n)
    for r in range(layers):
        active={p for g in groups(n,ax[r%len(ax)]) if active.intersection(g) for p in g}
    return sum(1<<p for p in active)

def table16(mode,layers):
    n=16; x=np.arange(1<<n,dtype=np.uint32); s=np.array(BOXES[mode],dtype=np.uint32); ax=axes(n)
    for r in range(layers):
        x=x^const(n,r); y=np.zeros_like(x)
        for g in groups(n,ax[r%len(ax)]):
            v=s[sum(((x>>p)&1)<<j for j,p in enumerate(g))]
            for j,p in enumerate(g): y|=((v>>j)&1)<<p
        x=y
    return x

def fwht(x):
    v=np.array(x,dtype=np.int64,copy=True); h=1
    while h<len(v):
        z=v.reshape(-1,2*h); a=z[:,:h].copy(); b=z[:,h:].copy(); z[:,:h]=a+b; z[:,h:]=a-b; h*=2
    return v

def exact16(mode,layers):
    y=table16(mode,layers); x=np.arange(len(y),dtype=np.uint32); diff=[]; linear=[]
    for bit in range(16):
        counts=np.bincount(y^y[x^(1<<bit)],minlength=len(y)); a=int(counts.argmax()); diff.append({'input_mask':1<<bit,'max_count':int(counts[a]),'output_mask':a,'nonzero_outputs':int(np.count_nonzero(counts))})
        vals=fwht(1-2*((y>>bit)&1).astype(np.int64)); vals[0]=0; a=int(np.abs(vals).argmax()); linear.append({'output_mask':1<<bit,'input_mask':a,'coefficient':int(vals[a])})
    # Fixed 8-bit message, 8-bit output truncated toy: exact collision pair counts, not a sponge.
    out=np.bincount(y[:256]&255,minlength=256)
    return dict(mode=mode,layers=layers,permutation=len(np.unique(y))==len(y),differential_rows=diff,linear_columns=linear,truncation=dict(distinct=int(np.count_nonzero(out)),collision_pairs=int(np.sum(out*(out-1)//2)),max_bucket=int(out.max()),counts=out.tolist()))

def path_trial(n,mode,trials=16384):
    """Independent random synthetic input pairs, fixed input bit 0, target bit n-1."""
    assert (n.bit_length()-1)%2==0
    rng=np.random.default_rng(SEED+n)
    x=rng.integers(0,2,size=(trials,n),dtype=np.uint8); y=x.copy(); y[:,0]^=1
    box=np.array(BOXES[mode],dtype=np.uint8); survival=[]; single=[]
    for r,axis in enumerate(axes(n)):
        c=np.array([(const(n,r)>>p)&1 for p in range(n)],dtype=np.uint8)
        g=np.array(groups(n,axis)); shifts=np.arange(4,dtype=np.uint8)
        def layer(v):
            z=(v^c)[:,g]; a=np.sum(z<<shifts,axis=2,dtype=np.uint8); o=(box[a][:,:,None]>>shifts)&1
            out=np.empty_like(v); out[:,g]=o; return out
        x=layer(x); y=layer(y); d=x^y; t=(1<<(2*(r+1)))-1
        count=np.count_nonzero(d,axis=1); survival.append(int(np.count_nonzero((count==1)&(d[:,t]==1)))); single.append(int(np.count_nonzero(count==1)))
    return dict(n=n,mode=mode,trials=trials,seed=SEED+n,exact_target_prefix_counts=survival,single_difference_counts=single)

def run():
    rng=random.Random(SEED); wide=[]; exact=[]; boxes={}
    for mode,s in BOXES.items():
        d=ddt(s); l=lat(s); boxes[mode]={'sbox':s,'ddt':d,'lat':l,'max_ddt':max(max(row) for row in d[1:]),'max_abs_lat':max(abs(v) for row in l[1:] for v in row[1:]),'single_to_single':[(a,b,d[a][b]) for a in (1,2,4,8) for b in (1,2,4,8) if d[a][b]]}
        for layers in (1,2,4,8): exact.append(exact16(mode,layers))
    for n in (256,512,1024):
        pairs=[(rng.getrandbits(n),rng.randrange(n)) for _ in range(64)]
        for mode in BOXES:
            for layers in (1,2,3,4,5,8,12):
                weights=[]; violations=0; inv=0; possible=[]
                for x,bit in pairs:
                    y=transform(x,n,mode,layers); z=transform(x^(1<<bit),n,mode,layers); d=y^z; m=support(n,bit,layers)
                    weights.append(d.bit_count()); violations+=bool(d&~m); inv+=transform(y,n,mode,layers,True)==x; possible.append(m.bit_count())
                wide.append(dict(n=n,mode=mode,layers=layers,weights=weights,support_sizes=possible,violations=violations,inverse_ok=inv))
    return dict(seed=SEED,selection_trial=TRIAL,boxes=boxes,exact16=exact,wide=wide,path_trials=[path_trial(n,m) for n in (256,1024) for m in BOXES])

if __name__=='__main__': print(json.dumps(run(),indent=2))
