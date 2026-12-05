"""Synthetic direct-sum binary code screen. Never use as a real KEM."""
import random, json, math
from collections import defaultdict
SEED=2026120508

def bits(x):
    while x:
        b=x&-x; yield b.bit_length()-1; x^=b

def syndrome(cols, e):
    s=0
    for i in bits(e): s^=cols[i]
    return s

class Basis:
    def __init__(self, cols):
        self.pivots={}; self.indices=[]
        for i,v in enumerate(cols):
            residual,c=self.reduce(v)
            if residual:
                j=len(self.indices); self.indices.append(i)
                self.pivots[residual.bit_length()-1]=(residual,c^(1<<j))
    def reduce(self,v):
        c=0
        # A missing pivot may occur above usable pivots: preserve it as residual.
        residual=0
        while v:
            p=v.bit_length()-1
            if p in self.pivots:
                a,b=self.pivots[p]; v^=a; c^=b
            else:
                residual|=1<<p; v^=1<<p
        return residual,c
    def coords(self,v):
        r,c=self.reduce(v)
        if r: raise ValueError('outside column span')
        return c

def components(cols):
    basis=Basis(cols); coords=[basis.coords(v) for v in cols]
    parent=list(range(len(cols)))
    def root(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def join(a,b): parent[root(a)]=root(b)
    for i,c in enumerate(coords):
        for j in bits(c): join(i,basis.indices[j])
    groups=defaultdict(list)
    for i in range(len(cols)): groups[root(i)].append(i)
    return basis,coords,sorted(groups.values(),key=lambda g:g[0])

def exact_dp(cols, target):
    # syndrome -> (minimum weight, count of minimum solutions, one mask)
    dp={0:(0,1,0)}; work=0
    for i,v in enumerate(cols):
        nxt=dp.copy()
        for s,(w,count,mask) in dp.items():
            work+=1; u=s^v; old=nxt.get(u); candidate=(w+1,count,mask|(1<<i))
            if old is None or w+1<old[0]: nxt[u]=candidate
            elif w+1==old[0]: nxt[u]=(old[0],old[1]+count,old[2])
        dp=nxt
    if target not in dp: raise ValueError('unreachable syndrome')
    return (*dp[target],work)

def decode(cols,target,max_rank=16):
    b,c,groups=components(cols); t=b.coords(target)
    weight=0; count=1; answer=0; work=0
    for g in groups:
        mask=0
        for i in g: mask|=c[i]
        js=list(bits(mask))
        if len(js)>max_rank: raise ValueError('component exceeds experiment cap')
        def compact(v): return sum(((v>>j)&1)<<k for k,j in enumerate(js))
        w,m,e,u=exact_dp([compact(c[i]) for i in g],compact(t&mask))
        weight+=w; count*=m; work+=u
        for j in bits(e): answer|=1<<g[j]
    assert syndrome(cols,answer)==target
    return weight,count,answer,work

def scramble(cols,rank,rng):
    cols=list(cols)
    for _ in range(8*rank):
        a,b=rng.sample(range(rank),2)
        cols=[v^(((v>>a)&1)<<b) for v in cols]
    order=list(range(len(cols))); rng.shuffle(order)
    return [cols[i] for i in order],order

def block_instance(blocks,rng,r=6,w=12):
    if not (2<=r<w<=2**r-1): raise ValueError('bad parameters')
    cols=[]
    for j in range(blocks):
        # All-ones column joins every basis element, so each block is connected.
        v=[1<<i for i in range(r)]+[(1<<r)-1]
        v+=rng.sample([x for x in range(1,1<<r) if x not in v],w-len(v))
        cols.extend(x<<(j*r) for x in v)
    public,order=scramble(cols,blocks*r,rng)
    return public,[i//w for i in order]

def dense_control(rank,n,rng):
    # Systematic random control, not claimed uniform over all full-rank matrices.
    cols=[1<<i for i in range(rank)]+[rng.randrange(1,1<<rank) for _ in range(n-rank)]
    return scramble(cols,rank,rng)[0]

def same_partition(groups,labels):
    return {frozenset(g) for g in groups}=={frozenset(i for i,x in enumerate(labels) if x==j) for j in set(labels)}

def experiments():
    out=[]
    for blocks in [2,4,8,16,32]:
        for trial in range(4):
            seed=SEED+100*blocks+trial; rng=random.Random(seed)
            cols,labels=block_instance(blocks,rng); rank=6*blocks; n=len(cols)
            b,c,g=components(cols); dense=dense_control(rank,n,rng); db,dc,dg=components(dense)
            assert len(b.indices)==len(db.indices)==rank
            row={'blocks':blocks,'n':n,'rank':rank,'seed':seed,'partition_exact':same_partition(g,labels),'groups':g,'dense_component_sizes':sorted(map(len,dg)), 'dense_max_rank':max(sum(i in h for i in db.indices) for h in dg),'cases':[]}
            for kind in ['zero','one_per_block','two_per_block','uniform_syndrome']:
                planted=None
                if kind=='uniform_syndrome': s=rng.getrandbits(rank)
                else:
                    k={'zero':0,'one_per_block':1,'two_per_block':2}[kind]
                    planted=sum(1<<i for j in range(blocks) for i in rng.sample([i for i,x in enumerate(labels) if x==j],k)); s=syndrome(cols,planted)
                w,m,e,work=decode(cols,s)
                assert planted is None or w<=planted.bit_count()
                global_ok=None
                if rank<=12:
                    gw,gm,ge,_=exact_dp(cols,s); global_ok=(w,m)==(gw,gm); assert global_ok
                row['cases'].append({'kind':kind,'syndrome_hex':hex(s),'min_weight':w,'min_count':m,'solution_hex':hex(e),'dp_transitions':work,'planted_hex':None if planted is None else hex(planted),'planted_recovered':None if planted is None else e==planted,'global_dp_agrees':global_ok})
            out.append(row)
    return {'seed':SEED,'instances':out}

if __name__=='__main__': print(json.dumps(experiments(),indent=2,sort_keys=True))
