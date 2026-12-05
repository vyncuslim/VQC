"""Experimental stateless random-leaf Merkle-Lamport control, NOT SLH-DSA.
Reuse is unavoidable at finite size; no claim of EUF-CMA or production entropy.
"""
import hashlib,json,math,random,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r01'))
from merkle_lamport import Tree,verify,digest,frame
SEED=202612050652
DOMAIN=b'VQC-R05-stateless-research'
def index_for(root,nonce,ctx,msg,height):return int.from_bytes(hashlib.sha256(frame(DOMAIN,b'index',root,nonce,ctx,msg)).digest(),'big')% (1<<height)
def context_for(root,nonce,ctx):return frame(DOMAIN,b'signed',root,nonce,ctx)
def sign(tree,nonce,ctx,msg):
    if len(nonce)!=16:raise ValueError('nonce')
    i=index_for(tree.root,nonce,ctx,msg,tree.height);return nonce+tree.sign_leaf(i,context_for(tree.root,nonce,ctx),msg)
def check(root,height,bits,ctx,msg,sig):
    if len(sig)<20:return False
    nonce=sig[:16];i=int.from_bytes(sig[16:20],'big')
    return i==index_for(root,nonce,ctx,msg,height) and verify(root,height,bits,context_for(root,nonce,ctx),msg,sig[16:])
def birthday(h,q):
    n=1<<h
    if q>n:return 1.0
    return -math.expm1(sum(math.log1p(-i/n) for i in range(q)))
def experiment():
    rng=random.Random(SEED);runs=[];ctx=b'synthetic research';
    # Full digest, small tree, deterministic nonce draws only for reproducibility.
    for height in (4,6,8):
        t=Tree(rng.randbytes(32),height,256);records=[];seen={};repeated=[];n=64
        for j in range(n):
            nonce=rng.randbytes(16);msg=j.to_bytes(4,'big');sig=sign(t,nonce,ctx,msg);idx=int.from_bytes(sig[16:20],'big');d=digest(context_for(t.root,nonce,ctx),msg,t.bits)
            if idx in seen:repeated.append(sum(a!=b for a,b in zip(seen[idx],d)))
            else:seen[idx]=d
            bad=bytearray(sig);bad[40]^=1
            records.append(dict(index=idx,valid=check(t.root,height,256,ctx,msg,sig),tamper_rejected=not check(t.root,height,256,ctx,msg,bytes(bad)),wrong_context_rejected=not check(t.root,height,256,b'wrong',msg,sig),wrong_message_rejected=not check(t.root,height,256,ctx,msg+b'x',sig),truncated_rejected=not check(t.root,height,256,ctx,msg,sig[:-1])))
        counts=Counter(x['index'] for x in records);assert all(x['valid'] for x in records)
        runs.append(dict(height=height,leaves=1<<height,signatures=n,signature_bytes=len(sig),distinct_leaves=len(counts),reused_signatures=n-len(counts),collision_pairs=sum(v*(v-1)//2 for v in counts.values()),exposed_both_values_relative_to_first=repeated,records=records,ideal_collision_probability=birthday(height,n)))
    return dict(seed=SEED,runs=runs,ideal_occupancy=[dict(height=h,signatures=q,collision_probability=birthday(h,q),union_bound=min(1,q*(q-1)/(2*(1<<h)))) for h in (16,32,64,128) for q in (100,1000,10000)])
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
