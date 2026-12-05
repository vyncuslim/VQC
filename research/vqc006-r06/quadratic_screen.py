"""Exact restricted-degree polynomial identity certificate on the full permutation.
Not a general degree-2 attack or security proof. Finite witness rank certificate only.
"""
import hashlib, json, random, tempfile
from hash_crosscheck import build,cperm,perm
SEED=202612050607

def evaluate(v,m):
    # 1, m linear coordinates, then products x_i*x_j, 0<=j<i<m.
    out=1|(v<<1);base=1+m
    for i in range(m):
        if (v>>i)&1:out|=(v&((1<<i)-1))<<(base+i*(i-1)//2)
    return out

def select(x,positions):
    n=int.from_bytes(x,'little');return sum(((n>>p)&1)<<i for i,p in enumerate(positions))

def rank(rows):
    basis={};ops=0
    for a in rows:
        while a:
            i=a.bit_length()-1
            if i not in basis:basis[i]=a;break
            a^=basis[i];ops+=1
    return len(basis),ops

def experiment():
    rng=random.Random(SEED);families=[('prefix',list(range(32)),list(range(32))),('strided',list(range(0,1024,32)),list(range(16,1024,32))),('seeded-random',sorted(rng.sample(range(1024),32)),sorted(rng.sample(range(1024),32)))];rows=[]
    with tempfile.TemporaryDirectory() as d:
        lib=build(d)
        for label,ix,ox in families:
            w=[];h=hashlib.sha256();cross=0
            for i in range(2400):
                x=rng.randbytes(128);p=cperm(lib,x,8)
                if i<16:assert perm(x)==p;cross+=1
                h.update(x+p);z=select(x,ix)|(select(p,ox)<<32);w.append(evaluate(z,64))
            r,ops=rank(w);rows.append({'family':label,'input_bits':ix,'output_bits':ox,'witnesses':len(w),'rank':r,'columns':2081,'witness_sha256':h.hexdigest(),'row_xors':ops,'scalar_crosschecks':cross})
    # Positive control: output 32 bits equal input 32 bits gives degree-1 relations.
    control=[evaluate(x|(x<<32),64) for x in (rng.getrandbits(32) for _ in range(2400))]
    cr,co=rank(control);assert cr<=1+32+32*31//2
    return {'seed':SEED,'families':rows,'identity_control_rank':cr,'identity_control_columns':2081,'identity_control_row_xors':co}
if __name__=='__main__': print(json.dumps(experiment(),indent=2,sort_keys=True))
