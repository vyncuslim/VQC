"""DELIBERATELY INSECURE BCH(15,7,5) toy syndrome KEM. No production use.
No assertion of CCA security. The small public domain is trivially searchable.
"""
from itertools import combinations
import hashlib, hmac, random, json
N=15; R=8; T=2; GENERATOR=0x1d1 # x^8+x^7+x^6+x^4+1
SEED=202612050602

def remainder(x):
    while x.bit_length()>8:x^=GENERATOR<<(x.bit_length()-9)
    return x
def errors(weight=2): return [sum(1<<i for i in p) for p in combinations(range(N),weight)]
def syndrome(columns,e):
    z=0
    for i,c in enumerate(columns):
        if e>>i&1:z^=c
    return z
def xor_transform(v,ops):
    for a,b in ops:
        if v>>a&1:v^=1<<b
    return v
def frame(*parts):return b''.join(len(p).to_bytes(4,'big')+p for p in parts)
def keygen(rng):
    cols=[remainder(1<<i) for i in range(N)];p=list(range(N));rng.shuffle(p);ops=[tuple(rng.sample(range(R),2)) for _ in range(8*R)]
    pk=bytes(xor_transform(cols[i],ops) for i in p);tab={syndrome(pk,e):e for e in errors()}
    if len(tab)!=105:raise AssertionError('distance')
    return pk,(pk,tab,rng.randbytes(32))
def derive(pk,ct,e,ctx):return hashlib.sha256(frame(b'VQC006-BCH-TOY',pk,ct,e.to_bytes(2,'big'),ctx)).digest()
def encaps(pk,rng,ctx=b''):
    e=rng.choice(errors());ct=bytes([syndrome(pk,e)]);return ct,derive(pk,ct,e,ctx)
def decaps(sk,ct,ctx=b''):
    pk,tab,z=sk
    if len(ct)==1 and ct[0] in tab:return derive(pk,ct,tab[ct[0]],ctx)
    return hmac.digest(z,frame(b'VQC006-BCH-TOY-reject',pk,ct,ctx),'sha256')
def public_attack(pk,ct,ctx=b''):
    for k,e in enumerate(errors(),1):
        if bytes([syndrome(pk,e)])==ct:return derive(pk,ct,e,ctx),k,e
    raise ValueError('no weight-two solution')
def experiment():
    rng=random.Random(SEED);rows=[]
    base=[remainder(1<<i) for i in range(N)]
    clean=[0]+errors(1)+errors(2)
    assert len({syndrome(base,e) for e in clean})==121
    # Exactly determine the code minimum distance by enumerating all 128 codewords.
    def encode(m):
        z=0
        for i in range(7):
            if m>>i&1:z^=GENERATOR<<i
        return z
    weights=[encode(m).bit_count() for m in range(1,128)];assert min(weights)==5
    for i in range(16):
        pk,sk=keygen(rng);ctx=b'toy-'+bytes([i]);seen=set();counts=[]
        for e in errors():
            ct=bytes([syndrome(pk,e)]);k=derive(pk,ct,e,ctx);assert decaps(sk,ct,ctx)==k
            recovered,checks,er=public_attack(pk,ct,ctx);assert recovered==k and er==e
            seen.add(ct);counts.append(checks)
        invalid=[bytes([j]) for j in range(256) if bytes([j]) not in seen];assert len(invalid)==151
        rejection=all(decaps(sk,c,ctx)==decaps(sk,c,ctx) and decaps(sk,c,ctx)!=decaps(sk,c,ctx+b'!') for c in invalid)
        rows.append({'instance':i,'public_key':pk.hex(),'all_valid_roundtrips':len(seen),'public_key_recoveries':len(counts),'min_trials':min(counts),'max_trials':max(counts),'sum_trials':sum(counts),'invalid_length_one':len(invalid),'rejection_context_check':rejection})
    return {'seed':SEED,'distance':min(weights),'codewords':128,'unique_weight_le_2':121,'rows':rows}
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
