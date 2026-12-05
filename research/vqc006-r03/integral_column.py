"""Higher-order integrals on the archived R01 SPN. Synthetic data only."""
import sys,json,random
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r01'))
from research import MT,SBOX,mds,constant,perm
MUL=np.frombuffer(b''.join(MT),dtype=np.uint8).reshape(256,256)
S=np.asarray(SBOX,dtype=np.uint8)
SEED=202612050603


def round_step(a,h,w,r):
    a=S[a ^ np.frombuffer(constant(h,w,r),dtype=np.uint8).reshape(h,w)]
    if r%2:a=a.transpose(0,2,1)
    n=a.shape[1];out=np.empty_like(a);m=mds(n)
    for i in range(n):
        out[:,i,:]=np.bitwise_xor.reduce(MUL[np.asarray(m[i],dtype=np.uint8)[None,:,None],a],axis=1)
    return out.transpose(0,2,1) if r%2 else out

def batch(data,h,w,rounds):
    a=np.asarray(data,dtype=np.uint8).reshape(-1,h,w)
    for r in range(rounds):a=round_step(a,h,w,r)
    return a

def scalar_crosscheck():
    rng=random.Random(SEED+1);checks=0
    for h,w in [(2,2),(2,4),(2,8),(2,16),(8,16)]:
        xs=[rng.randbytes(h*w) for _ in range(6)];a=np.frombuffer(b''.join(xs),dtype=np.uint8).reshape(-1,h,w)
        for r in (1,2,3,4,8):
            y=batch(a,h,w,r)
            assert all(bytes(v.reshape(-1))==perm(x,h=h,w=w,rounds=r) for x,v in zip(xs,y))
            checks+=len(xs)
    return checks

def family(h,w,seed,col,positions,max_rounds):
    rng=random.Random(seed);base=rng.randbytes(h*w)
    a=np.repeat(np.frombuffer(base,dtype=np.uint8).reshape(1,h,w),65536,axis=0)
    v=np.arange(65536,dtype=np.uint32)
    a[:,positions[0],col]=v&255;a[:,positions[1],col]=v>>8
    rows=[]
    for r in range(max_rounds):
        a=round_step(a,h,w,r)
        xor=np.bitwise_xor.reduce(a,axis=0)
        hist=[np.bincount(a[:,i,j],minlength=256) for i in range(h) for j in range(w)]
        uniform=sum(bool(np.all(x==256)) for x in hist)
        row={'round':r+1,'balanced_bytes':int(np.count_nonzero(xor==0)),'uniform_bytes':uniform,'xor_hex':xor.tobytes().hex()}
        if h==2:
            vals=a[:,0,:].astype(np.uint16)|(a[:,1,:].astype(np.uint16)<<8)
            row['columns_full_bijection']=sum(len(np.unique(vals[:,j]))==65536 for j in range(w))
        rows.append(row)
    if h==2:
        assert rows[1]['columns_full_bijection']==w
        assert rows[2]['columns_full_bijection']==w
        assert rows[3]['balanced_bytes']==h*w
    return {'h':h,'w':w,'seed':seed,'base_hex':base.hex(),'column':col,'positions':positions,'samples':65536,'complete_column':h==2,'rows':rows}

def experiment():
    cross=scalar_crosscheck();cases=[]
    for i,w in enumerate((2,4,8,16)):
        cases.append(family(2,w,SEED+i,i%w,[0,1],8))
    # Negative control: two varying bytes are NOT a complete 8-byte column.
    cases.append(family(8,16,SEED+20,3,[0,5],4))
    return {'seed':SEED,'scalar_crosschecks':cross,'input_states':sum(c['samples'] for c in cases),'round_evaluations':sum(c['samples']*len(c['rows']) for c in cases),'cases':cases}

if __name__=='__main__': print(json.dumps(experiment(),indent=2,sort_keys=True))
