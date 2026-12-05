"""Exact restricted Boolean ANF for full archived 8-round permutation, not full-degree proof."""
import sys,json,random,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r03'))
from integral_column import round_step,batch,scalar_crosscheck
SEED=202612050644

def anf(a,k):
    v=np.array(a,dtype=np.uint8,copy=True);assert len(v)==1<<k
    for i in range(k):
        b=1<<i;z=v.reshape(-1,2*b,v.shape[-1]);z[:,b:,:]^=z[:,:b,:]
    return v

def degrees(a,k):
    v=anf(a,k);w=np.array([i.bit_count() for i in range(1<<k)],dtype=np.uint8);out=np.zeros(v.shape[1]*8,dtype=np.int16)-1
    for d in range(k+1):
        selected=v[w==d];union=np.bitwise_or.reduce(selected,axis=0);bits=np.unpackbits(union,bitorder='little');out[bits.astype(bool)]=d
    return {str(d):int(np.count_nonzero(out==d)) for d in range(-1,k+1) if np.count_nonzero(out==d)}

def family(seed,pos,k=16):
    rng=random.Random(seed);base=rng.randbytes(128);a=np.repeat(np.frombuffer(base,dtype=np.uint8).reshape(1,8,16),1<<k,axis=0);v=np.arange(1<<k,dtype=np.uint32)
    for i,(r,c) in enumerate(pos):a[:,r,c]^=((v>>(8*i))&255).astype(np.uint8)
    rows=[]
    for r in range(8):
        a=round_step(a,8,16,r);b=a.reshape(-1,128);x=np.bitwise_xor.reduce(b,axis=0);h=degrees(b,k);assert sum(h.values())==1024
        assert np.array_equal(anf(b,k)[-1],x)
        rows.append(dict(round=r+1,degree_histogram=h,balanced_bytes=int(np.count_nonzero(x==0)),top_degree_components=int(np.unpackbits(x).sum()),xor_hex=x.tobytes().hex()))
    return dict(seed=seed,base_hex=base.hex(),positions=pos,dimension=k,inputs=1<<k,rows=rows)

def experiment():
    cases=[family(SEED,[(0,0)],8),family(SEED+1,[(0,0),(4,0)]),family(SEED+2,[(1,1),(1,10)]),family(SEED+3,[(2,2),(6,11)])]
    ctr=[]
    for k in (8,16):
        v=np.frombuffer(b''.join(hashlib.shake_256(b'VQC-R04-control'+bytes([k])+i.to_bytes(2,'little')).digest(128) for i in range(1<<k)),dtype=np.uint8).reshape(-1,128)
        ctr.append(dict(k=k,degree_histogram=degrees(v,k)))
    return dict(seed=SEED,cases=cases,scalar_crosschecks=scalar_crosscheck(),controls=ctr,inputs=sum(c['inputs'] for c in cases),round_evaluations=sum(c['inputs']*8 for c in cases))
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
