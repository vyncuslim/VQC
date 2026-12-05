"""Fixed full-width 8-round differential/linear screen; no cryptographic proof."""
import sys,json,random,math,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r03'))
from integral_column import batch,scalar_crosscheck
from research import SBOX
from matrix_tensor import elim
SEED=202612050651
N=4096
MASKS=32
DELTAS=[(0,), (0,128), (0,1023)]
def perm(a):return batch(a,8,16,8).reshape(-1,128)
def random_bytes(rng,n):return np.frombuffer(rng.randbytes(n*128),np.uint8).reshape(n,128).copy()
def count_bits(a):return np.unpackbits(a,axis=1,bitorder='little')
def summary(a,b):
    diff=a^b;bits=count_bits(diff);counts=bits.sum(axis=0);weights=bits.sum(axis=1);return dict(samples=len(a),mean_changed_bits=float(weights.mean()),min_weight=int(weights.min()),max_weight=int(weights.max()),bit_flip_count_min=int(counts.min()),bit_flip_count_max=int(counts.max()),bit_flip_counts=[int(c) for c in counts],max_abs_bias=float(np.max(np.abs(counts.astype(float)/len(a)-0.5))),zero_differences=int(np.count_nonzero(weights==0)),distinct_output_differences=len(set(map(bytes,diff))))
def parity(a,mask):return np.unpackbits(a[:,[p//8 for p in mask]],axis=1,bitorder='little')[:,[8*j+p%8 for j,p in enumerate(mask)]].sum(axis=1)%2

def experiment():
    rng=random.Random(SEED);out=[];cross=scalar_crosscheck()
    # Fixed a priori delta list; independent pseudorandom input batches.
    for delta in DELTAS:
        x=random_bytes(rng,N);y=x.copy()
        for i in delta:y[:,i//8]^=1<<(i%8)
        a,b=perm(x),perm(y);assert not np.any(np.all(a==b,axis=1))
        out.append(dict(delta_bits=delta,observed=summary(a,b),independent_uniform_control=summary(random_bytes(rng,N),random_bytes(rng,N))))
    # 32 fixed mask pairs: alternating weights 1 and 4, fixed seed independent of samples.
    mr=random.Random(SEED+1);masks=[(sorted(mr.sample(range(1024),1 if i%2==0 else 4)),sorted(mr.sample(range(1024),1 if i%2==0 else 4))) for i in range(MASKS)]
    x=random_bytes(rng,8192);a=perm(x);b=random_bytes(rng,len(x));lin=[]
    for u,v in masks:
        inp=parity(x,u);z=inp^parity(a,v);ctr=inp^parity(b,v);lin.append(dict(input_mask=u,output_mask=v,samples=len(x),equal=int((z==0).sum()),control_equal=int((ctr==0).sum()),correlation=float(1-2*z.mean()),control_correlation=float(1-2*ctr.mean())))
    # Exact byte S-box DDT and LAT; conditional characteristic products only, not hull bounds.
    s=np.array(SBOX,dtype=np.uint8);v=np.arange(256,dtype=np.uint8);ddt_max=max(int(np.bincount(s^s[v^a],minlength=256).max()) for a in range(1,256));p=np.array([i.bit_count()%2 for i in range(256)],dtype=np.int16);lat=(1-2*p[np.bitwise_and.outer(v,v)]) @ (1-2*p[np.bitwise_and.outer(v,s)]).T;lat_max=int(np.max(np.abs(lat[1:,1:])))
    # Exact rank certificate on finite witness pairs; if full rank, rules out EVERY exact affine relation globally.
    witness=random_bytes(random.Random(SEED+2),2304);zero=np.zeros((1,128),dtype=np.uint8);base=perm(zero)[0];out_w=perm(witness);joint=[int.from_bytes(a.tobytes(),'little')|(int.from_bytes((b^base).tobytes(),'little')<<1024) for a,b in zip(witness,out_w)];basis,ops=elim(joint);rank=len(basis)
    certificate=dict(seed=SEED+2,samples=len(witness),anchor_zero=True,rank=rank,ambient_dimension=2048,row_xors=ops,full_rank=rank==2048,witness_sha256=hashlib.sha256(witness.tobytes()+out_w.tobytes()).hexdigest())
    return dict(seed=SEED,affine_certificate=certificate,scalar_crosschecks=cross,differentials=out,linear=lin,permutation_inputs=len(DELTAS)*2*N+len(x)+len(witness)+1,round_evaluations=8*(len(DELTAS)*2*N+len(x)+len(witness)+1),ddt_max=ddt_max,lat_max=lat_max,nominal_ideal_screen_alpha=0.01,ideal_hoeffding_bit_bias=math.sqrt(math.log(2*len(DELTAS)*1024/0.01)/(2*N)),ideal_hoeffding_linear_correlation=math.sqrt(2*math.log(2*MASKS/0.01)/len(x)))
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
