"""Integral screen against the earlier VQC-006 wide sponge permutation."""
import sys, pathlib, random, json, math, hashlib
from collections import Counter
from functools import reduce
from operator import xor
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'vqc006-r01'))
from research import perm, sponge
SEED=202612050603

def integral(base,position,rounds):
    a=bytearray(base);bins=[Counter() for _ in range(len(base))]
    for x in range(256):
        a[position]=x
        out=perm(bytes(a),rounds=rounds)
        for j,y in enumerate(out):bins[j][y]+=1
    return {'bijective_bytes':sum(len(c)==256 for c in bins),'xor_zero_bytes':sum(reduce(xor,(x for x,k in c.items() if k%2),0)==0 for c in bins),'distinct_per_byte':[len(c) for c in bins]}
def experiment():
    rng=random.Random(SEED);cases=[]
    for j in (0,63,127):
        base=rng.randbytes(128)
        for r in (2,3,4,8):
            case=integral(base,j,r)
            if r==2:assert case['bijective_bytes']==case['xor_zero_bytes']==128
            cases.append({'position':j,'rounds':r,'base':base.hex(),**case})
    vectors=[]
    for n in (0,1,63,64,65,127,128,129,256):
        m=bytes(i%256 for i in range(n))
        vectors.append({'length':n,'vqc256':sponge(m,32).hex(),'vqc512':sponge(m,64).hex(),'sha3_256':hashlib.sha3_256(m).hexdigest(),'sha3_512':hashlib.sha3_512(m).hexdigest()})
    # Single output byte for ideal random 1024-bit permutation, 256 distinct inputs.
    # p=256! * (2^1016)^256 / (2^1024 falling factorial 256); correction < 2^-1000.
    return {'seed':SEED,'cases':cases,'vectors':vectors,'ideal_single_byte_log2_approx':math.lgamma(257)/math.log(2)-2048}
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
