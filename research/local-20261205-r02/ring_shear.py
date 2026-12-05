"""VQC-005 R02 experimental permutations: structural sieve only; never use for security."""
import hashlib
import json
import random
import math
from functools import lru_cache

SEED = 2026120502
ROUNDS = 8
MODES = ('paired', 'rotated', 'asymmetric')


def rot(x, k, w):
    k %= w
    return ((x << k) | (x >> (w-k))) & ((1 << w)-1)


@lru_cache(None)
def constant(w, r, half, j, kind):
    tag = f'VQC-R02/{w}/{r}/{half}/{j}/{kind}'.encode('ascii')
    return int.from_bytes(hashlib.sha256(tag).digest(), 'little') & ((1 << w)-1)


def nonlinear(x, w):
    return (x & rot(x, 1, w)) ^ rot(x, 2, w) ^ rot(x, 3, w)


def shear(target, source, w, r, half, mode):
    f = [nonlinear(v ^ constant(w,r,half,j,'source'), w) for j,v in enumerate(source)]
    shift = 0 if mode == 'paired' else 1
    return tuple(v ^ f[j] ^ (0 if mode == 'asymmetric' and j == 0 else rot(f[(j+1)%4],shift,w))
                 ^ constant(w,r,half,j,'target') for j,v in enumerate(target))


def unpack(x, w):
    return tuple((x >> (j*w)) & ((1 << w)-1) for j in range(8))


def pack(a, w):
    return sum(v << (j*w) for j,v in enumerate(a))


def perm(x, w, mode, rounds=ROUNDS):
    a = unpack(x,w)
    l,r = a[:4],a[4:]
    for i in range(rounds):
        l = shear(l,r,w,i,0,mode)
        r = shear(r,l,w,i,1,mode)
    return pack(l+r,w)


def inverse(x,w,mode,rounds=ROUNDS):
    a = unpack(x,w)
    l,r = a[:4],a[4:]
    for i in reversed(range(rounds)):
        r = shear(r,l,w,i,1,mode)
        l = shear(l,r,w,i,0,mode)
    return pack(l+r,w)


def aggregates(x,w):
    a=unpack(x,w)
    return (a[0]^a[1]^a[2]^a[3],a[4]^a[5]^a[6]^a[7])


def parities(x,w):
    return tuple(v.bit_count()&1 for v in aggregates(x,w))


def invariant_masks(w,mode):
    # m_j = rot(m_(j-1), -shift) on each half, m_0 periodic under rot(4*shift).
    if mode == 'asymmetric': return []
    shift = 0 if mode == 'paired' else 1
    period=math.gcd(w,4*shift)
    out=[]
    for h in (0,1):
        for k in range(period):
            m0=sum(1<<j for j in range(k,w,period))
            m=pack((0,)* (4*h)+tuple(rot(m0,-j*shift,w) for j in range(4))+(0,)*(4*(1-h)),w)
            out.append(m)
    return out


def locality_mask(w,bit,rounds,mode):
    # Each shear depends only on input positions shifted left by 0..3 (+1 for secondary rotated edge).
    span=min(w,2*rounds*(3 if mode=='paired' else 4)+1)
    lane=rot((1<<span)-1,bit%w,w)
    return pack((lane,)*8,w)


def insertion(basis,v):
    while v:
        k=v.bit_length()-1
        if k in basis:
            v ^= basis[k]
        else:
            basis[k]=v
            return True
    return False


def measure_rank(w,mode,inputs,rounds=ROUNDS):
    # For every affine invariant mask m: <m, P(x) xor x> = <m, P(0)>.
    # The span of these differences yields exact certificates when full rank,
    # or when a proven upper bound is attained.
    base=perm(0,w,mode,rounds)
    basis={}; witnesses=[]; checked=0; inverse_ok=0; xor_matches=0; parity_matches=0
    for x in inputs:
        y=perm(x,w,mode,rounds); d=y^x^base
        checked+=1
        inverse_ok+=inverse(y,w,mode,rounds)==x
        xor_matches+=aggregates(d,w)==(0,0)
        parity_matches+=parities(d,w)==(0,0)
        if insertion(basis,d): witnesses.append(hex(x))
    return dict(width=8*w,word_bits=w,mode=mode,rounds=rounds,checked=checked,rank=len(basis),
                affine_invariant_dimension_upper=8*w-len(basis),inverse_ok=inverse_ok,
                xor_matches=xor_matches,parity_matches=parity_matches,offset=hex(base),rank_witness_inputs=witnesses)


def sampled_diffusion(w,mode,inputs,rounds):
    weights=[]; violations=0
    for x,bit in inputs:
        d=perm(x,w,mode,rounds)^perm(x^(1<<bit),w,mode,rounds)
        weights.append(d.bit_count())
        violations+=bool(d & ~locality_mask(w,bit,rounds,mode))
    return dict(width=8*w,mode=mode,rounds=rounds,weights=weights,locality_violations=violations,
                support_bound=locality_mask(w,0,rounds,mode).bit_count())


def run():
    rng=random.Random(SEED)
    ranks=[]; diffusion=[]
    for w in (1,2,32,64,128):
        b=8*w
        inputs=list(range(1<<b)) if w==1 else [rng.getrandbits(b) for _ in range(2*b+128)]
        for mode in MODES:
            ranks.append(measure_rank(w,mode,inputs))
        if w>=32:
            pairs=[(rng.getrandbits(b),rng.randrange(b)) for _ in range(128)]
            for mode in MODES:
                for rounds in ((1,2,4,8,16,32) if mode=='asymmetric' else (1,2,4,8)):
                    diffusion.append(sampled_diffusion(w,mode,pairs,rounds))
    return dict(seed=SEED,scope='synthetic permutation screening; no hash or security approval',rank=ranks,diffusion=diffusion)

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
