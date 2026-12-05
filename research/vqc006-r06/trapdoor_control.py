"""Known broken Merkle-Hellman control: synthetic data, no secure construction."""
import hashlib, json, math, random
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from math_screen import mitm
SEED=202612050608

def keygen(n,rng):
    w=[];total=0
    for _ in range(n):
        v=total+rng.randrange(1,33);w.append(v);total+=v
    q=total+rng.randrange(1,1024)
    while math.gcd(a:=rng.randrange(1,q),q)!=1:pass
    return tuple((a*v)%q for v in w),(tuple(w),q,pow(a,-1,q))

def encrypt(pk,s):return sum(v for i,v in enumerate(pk) if s>>i&1)
def decrypt(sk,c):
    w,q,ai=sk;x=c*ai%q;s=0
    for i in reversed(range(len(w))):
        if x>=w[i]:x-=w[i];s|=1<<i
    if x:raise ValueError('not an encoded sum')
    return s

def key(s,c,n):
    return hashlib.sha256(b'VQC006/R06/broken-knapsack/control\0'+n.to_bytes(2,'big')+s.to_bytes((n+7)//8,'big')+c.to_bytes(16,'big')).digest()

def experiment():
    rng=random.Random(SEED);rows=[]
    for n in (12,16,20,24):
        for j in range(3):
            pk,sk=keygen(n,rng)
            for i in range(4):
                s=rng.getrandbits(n);c=encrypt(pk,s);private=decrypt(sk,c);assert private==s
                count,found,entries=mitm(pk,sum(pk)+1,c);assert count==1 and found==s
                k=key(s,c,n);other=key(found,c,n);nonce=rng.randbytes(12);aad=c.to_bytes(16,'big');bit=rng.randrange(2);messages=(b'synthetic message A',b'synthetic message B');ct=AESGCM(k).encrypt(nonce,messages[bit],aad)
                honest=AESGCM(key(private,c,n)).decrypt(nonce,ct,aad);public=AESGCM(other).decrypt(nonce,ct,aad)
                assert honest==public==messages[bit]
                # The raw PKE is deterministic; two challenge ciphertexts are distinguishable by re-encryption.
                raw_m0,raw_m1=0,1;raw=encrypt(pk,[raw_m0,raw_m1][bit]);rawguess=int(raw==encrypt(pk,raw_m1));assert rawguess==bit
                rows.append({'n':n,'key':j,'trial':i,'private_greedy_steps':n,'public_mitm_entries':entries,'unique':count==1,'private_decapsulation_correct':private==s,'public_decapsulation_correct':found==s,'honest_pke_correct':honest==messages[bit],'public_ind_cpa_guess_correct':public==messages[bit],'raw_deterministic_cpa_guess_correct':rawguess==bit})
    return {'seed':SEED,'rows':rows,'disposition':'known-broken control; no new trapdoor, IND-CPA fails and therefore IND-CCA fails'}
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
