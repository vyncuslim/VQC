"""Known HORS-like exact-k subset-revelation toy; NEVER production. All keys synthetic."""
import hashlib, hmac, json, math, random
from fractions import Fraction
SEED=202612050609

def frame(*parts):return b''.join(len(p).to_bytes(4,'big')+p for p in parts)
def h(x):return hashlib.sha256(x).digest()
def indices(t,k,nonce,ctx,msg):
    assert t in (64,256) and 0<k<=t
    s=set();counter=0
    while len(s)<k:
        for b in h(frame(b'VQC006/R06/few-time/indices',nonce,ctx,msg,counter.to_bytes(4,'big'))):
            s.add(b%t)
            if len(s)==k:break
        counter+=1
    return sorted(s)
def commit(i,s):return h(frame(b'VQC006/R06/few-time/commit',i.to_bytes(2,'big'),s))
def keygen(t,rng):
    sk=tuple(rng.randbytes(32) for _ in range(t));return tuple(commit(i,s) for i,s in enumerate(sk)),sk

def sign(sk,k,ctx,msg,nonce):return nonce+b''.join(sk[i] for i in indices(len(sk),k,nonce,ctx,msg))
def verify(pk,k,ctx,msg,sig):
    if len(sig)!=16+32*k:return False
    ids=indices(len(pk),k,sig[:16],ctx,msg)
    return all(hmac.compare_digest(commit(i,sig[16+32*j:48+32*j]),pk[i]) for j,i in enumerate(ids))

def exposed_from_public(t,k,ctx,msg,sig):
    return {i:sig[16+32*j:48+32*j] for j,i in enumerate(indices(t,k,sig[:16],ctx,msg))}

def forge(pk,k,ctx,exposed,rng,limit=50000):
    # Only public signature elements; no private key or signing oracle.
    for attempt in range(1,limit+1):
        msg=b'unsigned control '+attempt.to_bytes(4,'big');nonce=rng.randbytes(16);ids=indices(len(pk),k,nonce,ctx,msg)
        if all(i in exposed for i in ids):
            return attempt,msg,nonce+b''.join(exposed[i] for i in ids)
    return limit,None,None

def experiment():
    rng=random.Random(SEED);rows=[];ctx=b'research';k=8
    for t,q in ((64,8),(256,24)):
        for j in range(6):
            pk,sk=keygen(t,rng);exposed={};valid=neg=0
            for i in range(q):
                msg=b'signed control '+i.to_bytes(4,'big');sig=sign(sk,k,ctx,msg,rng.randbytes(16));assert verify(pk,k,ctx,msg,sig);valid+=1
                for m,c,s in ((msg+b'!',ctx,sig),(msg,b'wrong',sig),(msg,ctx,sig[:-1]),(msg,ctx,sig[:16]+bytes([sig[16]^1])+sig[17:])):
                    assert not verify(pk,k,c,m,s);neg+=1
                exposed.update(exposed_from_public(t,k,ctx,msg,sig))
            u=len(exposed);p=Fraction(math.comb(u,k),math.comb(t,k));attempt,m,fs=forge(pk,k,ctx,exposed,rng)
            ok=m is not None and verify(pk,k,ctx,m,fs);assert ok
            rows.append({'t':t,'k':k,'signed':q,'trial':j,'valid':valid,'negative_reject':neg,'exposed_count':u,'ideal_fixed_exposure_subset_probability':str(p),'attempts':attempt,'fresh_message_forgery_verified':ok,'signature_bytes':16+32*k})
    return {'seed':SEED,'rows':rows,'disposition':'subset-revelation control rejected for these parameters; no claim about SLH-DSA or full HORS security'}
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
