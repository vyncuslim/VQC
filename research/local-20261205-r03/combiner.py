"""Local synthetic counterexamples; not a deployable KEM/signature protocol."""
import hashlib
import hmac
import itertools
import json
import random
import subprocess
import tempfile
from pathlib import Path

SEED = 2026120503
DOMAIN = b'VQC-R03 experimental transcript v1'

def frame(*items):
    return b''.join(len(x).to_bytes(4, 'big') + x for x in items)

def unframe(data, count):
    out = []
    for _ in range(count):
        if len(data) < 4: raise ValueError('short header')
        n = int.from_bytes(data[:4], 'big')
        if n > len(data)-4: raise ValueError('short field')
        out.append(data[4:4+n]); data = data[4+n:]
    if data: raise ValueError('trailing bytes')
    return tuple(out)

def weak_dec(c):
    # Two legal wire encodings per payload. Public, deliberately insecure.
    if len(c) != 33 or c[0] not in (0,1): raise ValueError('invalid weak ciphertext')
    return hashlib.sha256(b'weak-mock' + c[1:]).digest()

def xor(a,b):
    if len(a)!=32 or len(b)!=32: raise ValueError('key length')
    return bytes(x^y for x,y in zip(a,b))

def combine(mode, keys, ciphertexts, pks, suite=b'MLKEM768+MOCK', context=b'lab'):
    a,b = keys
    if len(a)!=32 or len(b)!=32: raise ValueError('key length')
    if mode=='xor': return xor(a,b)
    if mode=='hash_keys': return hashlib.sha256(a+b).digest()
    if mode!='bound': raise ValueError('unknown mode')
    # HKDF-SHA256 extract/one-block expand. Experimental encoding, no CCA proof.
    prk=hmac.digest(bytes(32),frame(a,b),'sha256')
    info=frame(DOMAIN,suite,context,*pks,*ciphertexts)
    return hmac.digest(prk,info+b'\x01','sha256')

def cli(*args, check=True):
    p=subprocess.run(['openssl',*map(str,args)],capture_output=True,timeout=30)
    if check and p.returncode: raise RuntimeError(p.stderr.decode(errors='replace'))
    return p

def kem_trials(n=24):
    rng=random.Random(SEED); rows=[]
    with tempfile.TemporaryDirectory(prefix='vqc-r03-') as d:
        d=Path(d); sk=d/'sk.pem'; pk=d/'pk.pem'; ct=d/'ct'; ss=d/'ss'; dec=d/'dec'
        cli('genpkey','-algorithm','ML-KEM-768','-out',sk)
        cli('pkey','-in',sk,'-pubout','-out',pk)
        for i in range(n):
            cli('pkeyutl','-encap','-pubin','-inkey',pk,'-out',ct,'-secret',ss)
            strong_ct=ct.read_bytes(); strong_key=ss.read_bytes()
            weak_ct=b'\0'+rng.randbytes(32); alt=b'\1'+weak_ct[1:]
            # Alternate *combined* ciphertext is legal in a normal challenge-exclusion game.
            # The strong component is unchanged and only its local decapsulator sees it.
            cli('pkeyutl','-decap','-inkey',sk,'-in',ct,'-secret',dec)
            recv=dec.read_bytes(); assert recv==strong_key
            pks=(pk.read_bytes(),b'public-mock-v1')
            cstar=(strong_ct,weak_ct); query=(strong_ct,alt)
            assert cstar!=query and weak_dec(weak_ct)==weak_dec(alt)
            result={}
            for mode in ('xor','hash_keys','bound'):
                challenge=combine(mode,(strong_key,weak_dec(weak_ct)),cstar,pks)
                oracle=combine(mode,(recv,weak_dec(alt)),query,pks)
                result[mode]={'real_key_equal':hmac.compare_digest(challenge,oracle),
                              'random_control_equal':hmac.compare_digest(rng.randbytes(32),oracle)}
            rows.append({'trial':i,'ciphertext_bytes':len(strong_ct),'roundtrip':True,
                         'distinct_tuple':True,'weak_secret_unchanged':True,'modes':result})
    return rows

def signature_trials(n=8):
    rows=[]
    # Independent ephemeral keys per algorithm; fresh signature per pair and mode.
    with tempfile.TemporaryDirectory(prefix='vqc-r03-sig-') as d:
        d=Path(d); msg=d/'msg'; sig=d/'sig'
        for alg in ('ML-DSA-65','SLH-DSA-SHA2-128f'):
            sk=d/'sk'; pk=d/'pk'
            cli('genpkey','-algorithm',alg,'-out',sk)
            cli('pkey','-in',sk,'-pubout','-out',pk)
            for i in range(n):
                # Two distinct contexts/messages whose raw concatenation is equal.
                x=b'event-'+str(i).encode()+b':'; a=(x,b'admin'); b=(x+b'a',b'dmin')
                for mode,encode in [('concat',lambda t:b''.join(t)),('framed',lambda t:frame(DOMAIN,*t))]:
                    msg.write_bytes(encode(a)); cli('pkeyutl','-sign','-rawin','-inkey',sk,'-in',msg,'-out',sig)
                    def verify(t):
                        msg.write_bytes(encode(t))
                        return cli('pkeyutl','-verify','-rawin','-pubin','-inkey',pk,'-in',msg,'-sigfile',sig,check=False).returncode==0
                    rows.append({'algorithm':alg,'trial':i,'mode':mode,'original_accept':verify(a),
                                 'alternate_accept':verify(b),'same_bytes':encode(a)==encode(b)})
    return rows

def framing_trials():
    strings=[b'']+[bytes(x) for k in range(1,5) for x in itertools.product(b'ab',repeat=k)]
    pairs=list(itertools.product(strings,repeat=2))
    plain={b''.join(p) for p in pairs}; encoded={frame(*p) for p in pairs}
    assert all(unframe(frame(*p),2)==p for p in pairs)
    return dict(pairs=len(pairs),concat_unique=len(plain),framed_unique=len(encoded))

def main():
    print(json.dumps({'seed':SEED,'provider':cli('version').stdout.decode().strip(),
                      'kem':kem_trials(),'signature':signature_trials(),'framing':framing_trials(),
                      'scope':'synthetic only; provider keys and random challenges not logged'},indent=2))
if __name__=='__main__': main()
