"""VQC-006 R01: synthetic research only. No production primitives or keys."""
import hashlib, itertools, json, random, statistics, subprocess, tempfile, sqlite3
from collections import Counter
from contextlib import closing
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag
SEED=202612050601

def parity(x): return x.bit_count()&1
def predicate(z): return parity(z&3)^int((z&12)==12)
def walsh(f,k,t): return Fraction(sum((-1)**(f(z)^parity(t&z)) for z in range(1<<k)),1<<k)
def projections(n,k,f):
    # Exact conditional distributions for every public projected vector and fixed nonzero s.
    coeff=[walsh(f,k,t) for t in range(1<<k)]
    t=max(range(1,1<<k),key=lambda t:abs(coeff[t])); rows=[]
    for s in range(1,1<<n):
        counts=[[0,0] for _ in range(1<<n)]
        for a in itertools.product(range(1<<n),repeat=k):
            c=0; z=0
            for j,v in enumerate(a):
                z|=parity(v&s)<<j
                if (t>>j)&1: c^=v
            counts[c][f(z)^parity(c&s)^int(coeff[t]<0)]+=1
        for c,(zero,one) in enumerate(counts):
            observed=Fraction(zero-one,zero+one)
            predicted=(coeff[t]+(-1)**parity(c&s)*coeff[0])*(-1 if coeff[t]<0 else 1)
            assert observed==predicted
        rows.append({'s':s,'counts':counts})
    return {'n':n,'k':k,'walsh':[str(v) for v in coeff],'t':t,'rows':rows,'eta_projected_at_0.1':str((1-Fraction(4,5)*abs(coeff[t]))/2) if not coeff[0] else None}

# Hash candidate: inverse S-box plus alternating Cauchy MDS on an 8x16 byte grid.
# Known algebraic building blocks; no claim of a new secure permutation.
def mul(a,b):
    c=0
    for _ in range(8):
        if b&1:c^=a
        a=((a<<1)^ (0x11b if a&128 else 0))&255;b>>=1
    return c
MT=tuple(bytes(mul(a,b) for b in range(256)) for a in range(256))
def powgf(a,n):
    z=1
    while n:
        if n&1:z=MT[z][a]
        a=MT[a][a];n>>=1
    return z
INV=tuple(powgf(x,254) if x else 0 for x in range(256))
def rot8(x,r):return ((x<<r)|(x>>(8-r)))&255
SBOX=tuple(rot8(INV[x],3)^0xa7 for x in range(256)); ISBOX=tuple(SBOX.index(x) for x in range(256))
@lru_cache(None)
def mds(n):return tuple(tuple(INV[i^(n+j)] for j in range(n)) for i in range(n))
@lru_cache(None)
def imds(n):
    a=[list(row)+[int(i==j) for j in range(n)] for i,row in enumerate(mds(n))]
    for j in range(n):
        i=next(i for i in range(j,n) if a[i][j]);a[i],a[j]=a[j],a[i];c=INV[a[j][j]];a[j]=[MT[c][v] for v in a[j]]
        for i in range(n):
            if i!=j:
                c=a[i][j];a[i]=[v^MT[c][w] for v,w in zip(a[i],a[j])]
    return tuple(tuple(row[n:]) for row in a)
def mix(v,mat):
    out=[]
    for row in mat:
        z=0
        for a,b in zip(row,v):z^=MT[a][b]
        out.append(z)
    return out
@lru_cache(None)
def constant(h,w,r):return hashlib.shake_256(f'VQC006/experimental/{h}/{w}/{r}'.encode()).digest(h*w)
def perm(data,h=8,w=16,rounds=8,invert=False):
    if len(data)!=h*w or h not in (2,4,8,16) or w not in (2,4,8,16) or rounds<1:raise ValueError('parameters')
    a=list(data)
    for r in reversed(range(rounds)) if invert else range(rounds):
        c=constant(h,w,r)
        if not invert:a=[SBOX[x^y] for x,y in zip(a,c)]
        n=h if r%2==0 else w;mat=imds(n) if invert else mds(n)
        groups=[list(range(j,h*w,w)) for j in range(w)] if r%2==0 else [list(range(i*w,(i+1)*w)) for i in range(h)]
        for g in groups:
            for j,v in zip(g,mix([a[j] for j in g],mat)):a[j]=v
        if invert:a=[ISBOX[x]^y for x,y in zip(a,c)]
    return bytes(a)
def frame(*parts): return b''.join(len(p).to_bytes(4,'big')+p for p in parts)
def pad(data,rate):
    n=rate-len(data)%rate
    return data+(b'\x81' if n==1 else b'\x01'+bytes(n-2)+b'\x80')
def sponge(data,outlen=32,h=8,w=16,rounds=8):
    if not 1<=outlen<=64:raise ValueError('output length')
    rate=h*w//2;state=bytes(h*w);msg=pad(frame(b'VQC006-HASH-experimental-v1',outlen.to_bytes(2,'big'),data),rate)
    for i in range(0,len(msg),rate):state=perm(bytes(a^b for a,b in zip(state[:rate],msg[i:i+rate]))+state[rate:],h,w,rounds)
    result=b''
    while len(result)<outlen:
        result+=state[:rate]
        if len(result)<outlen:state=perm(state,h,w,rounds)
    return result[:outlen]
def hash_experiment():
    rng=random.Random(SEED);ddt=max(max(Counter(SBOX[x]^SBOX[x^a] for x in range(256)).values()) for a in range(1,256))
    lat=max(abs(sum((-1)**(parity(a&x)^parity(b&SBOX[x])) for x in range(256))) for a in range(1,256) for b in range(1,256))
    inputs=[(rng.randbytes(128),rng.randrange(1024)) for _ in range(24)];rows=[]
    for rounds in (1,2,3,4,6,8):
        weights=[];active=[]
        for x,bit in inputs:
            v=bytearray(x);v[bit//8]^=1<<(bit%8);a=perm(x,rounds=rounds);b=perm(v,rounds=rounds)
            assert perm(a,rounds=rounds,invert=True)==x
            weights.append(sum((i^j).bit_count() for i,j in zip(a,b)));active.append(sum(i!=j for i,j in zip(a,b)))
        rows.append({'rounds':rounds,'weights':weights,'active_bytes':active,'inverse_ok':len(inputs),'mean_bits':statistics.mean(weights)})
    # Small outputs only; reduced state and reduced rounds are deliberate toy controls.
    messages=rng.sample(range(1<<24),2048);vals=[sponge(i.to_bytes(3,'big'),2,2,2,2).hex() for i in messages];bins=Counter(vals)
    active4=[1+sum(rows[j]['active_bytes'][i] for j in range(3)) for i in range(len(inputs))];assert min(active4)>=153
    return {'ddt_max':ddt,'lat_abs_max':lat,'wide':rows,'four_layer_active_sboxes':active4,'toy':{'seeded_messages':messages,'messages':len(vals),'distinct':len(bins),'collision_pairs':sum(v*(v-1)//2 for v in bins.values()),'outputs':vals},'vectors':{str(n):sponge(bytes(range(n)),32).hex() for n in (0,1,63,64,65,127,128)}}

# Standard-algorithm reference protocol, not a new KEM/PKE or certification.
def cli(*args,check=True):
    p=subprocess.run(['openssl',*map(str,args)],capture_output=True,timeout=20)
    if check and p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
    return p
def keypair(d,alg,prefix):
    sk=d/(prefix+'.sk');pk=d/(prefix+'.pk');cli('genpkey','-algorithm',alg,'-out',sk);cli('pkey','-in',sk,'-pubout','-out',pk);return sk,pk
def encaps(d,pk):
    ct=d/'ct';ss=d/'ss';cli('pkeyutl','-encap','-pubin','-inkey',pk,'-out',ct,'-secret',ss);return ct.read_bytes(),ss.read_bytes()
def decaps(d,sk,c):
    ct=d/'recvct';ss=d/'recvss';ct.write_bytes(c);cli('pkeyutl','-decap','-inkey',sk,'-in',ct,'-secret',ss);return ss.read_bytes()
def derive(ss,aad):return HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=frame(b'VQC006-reference-key',aad)).derive(ss)
def aad_for(pk,context,event,ct):return frame(b'VQC006-reference-envelope',b'ML-KEM-768/AES256-GCM',pk,context,event,ct)
def open_envelope(d,sk,pk,context,event,ct,nonce,sealed):
    if len(ct)!=1088 or len(nonce)!=12 or len(sealed)<16:raise ValueError('invalid lengths')
    aad=aad_for(pk,context,event,ct);return AESGCM(derive(decaps(d,sk,ct),aad)).decrypt(nonce,sealed,aad)
def store(db,event,payload,fail=False):
    with closing(sqlite3.connect(db)) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS events(id BLOB PRIMARY KEY,payload BLOB)')
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM events WHERE id=?',(event,)).fetchone():return False
        c.execute('INSERT INTO events VALUES(?,?)',(event,payload))
        if fail:raise RuntimeError('injected transaction interruption')
        return True
def expect_reject(fn):
    try:fn();return False
    except (InvalidTag,ValueError,RuntimeError):return True
def flip(b,i=0):return b[:i]+bytes([b[i]^1])+b[i+1:]
def sign(d,sk,m):
    p=d/'msg';s=d/'sig';p.write_bytes(m);cli('pkeyutl','-sign','-rawin','-inkey',sk,'-in',p,'-out',s);return s.read_bytes()
def verify(d,pk,m,s):
    p=d/'msg';f=d/'sig';p.write_bytes(m);f.write_bytes(s);return cli('pkeyutl','-verify','-rawin','-pubin','-inkey',pk,'-in',p,'-sigfile',f,check=False).returncode==0
def verify_and(d,pks,epoch,msg,sigs):
    if len(pks)!=2 or len(sigs)!=2:return False
    m=frame(b'VQC006-dual-signature',epoch.to_bytes(4,'big'),*tuple(p.read_bytes() for p in pks),msg)
    return all(verify(d,p,m,s) for p,s in zip(pks,sigs))
def protocol_experiment():
    rows=[];srows=[];rng=random.Random(SEED)
    with tempfile.TemporaryDirectory(prefix='vqc006-') as tmp:
        d=Path(tmp);sk,pk=keypair(d,'ML-KEM-768','recipient');other,_=keypair(d,'ML-KEM-768','other');pub=pk.read_bytes();db=d/'replay.db';snapshot=d/'snapshot.db'
        with closing(sqlite3.connect(db)) as c,closing(sqlite3.connect(snapshot)) as old:
            c.execute('CREATE TABLE events(id BLOB PRIMARY KEY,payload BLOB)');c.commit();c.backup(old)
        for i in range(8):
            ct,ss=encaps(d,pk);event=i.to_bytes(4,'big');context=b'research';msg=rng.randbytes(64);nonce=__import__('os').urandom(12);aad=aad_for(pub,context,event,ct);sealed=AESGCM(derive(ss,aad)).encrypt(nonce,msg,aad)
            get=lambda a=sk,b=pub,c=context,e=event,x=ct,n=nonce,z=sealed:open_envelope(d,a,b,c,e,x,n,z)
            p=get();assert p==msg
            first=store(db,event,p);replay=store(db,event,p)
            row={'trial':i,'correct':p==msg,'first':first,'replay_rejected':not replay,'wrong_recipient':expect_reject(lambda:get(a=other)),'changed_ct':expect_reject(lambda:get(x=flip(ct,i))),'changed_context':expect_reject(lambda:get(c=b'other')),'changed_event':expect_reject(lambda:get(e=b'x')),'changed_nonce':expect_reject(lambda:get(n=flip(nonce))),'changed_body':expect_reject(lambda:get(z=flip(sealed))),'truncated_ct':expect_reject(lambda:get(x=ct[:-1]))}
            rows.append(row)
            if i==0:first_envelope=(context,event,ct,nonce,sealed)
        # Recovery demonstration for a transaction failure; rollback of the entire DB remains a vulnerability.
        crash=expect_reject(lambda:store(db,b'pending',b'x',True));after=store(db,b'pending',b'x');
        with closing(sqlite3.connect(snapshot)) as old,closing(sqlite3.connect(db)) as current:old.backup(current)
        ctx,evt,ct0,nonce0,body0=first_envelope;recovered=open_envelope(d,sk,pub,ctx,evt,ct0,nonce0,body0);rollback_replay=store(db,evt,recovered)
        a,ap=keypair(d,'ML-DSA-65','sig-a');b,bp=keypair(d,'SLH-DSA-SHA2-128f','sig-b');pks=(ap,bp)
        for i in range(6):
            msg=rng.randbytes(32);m=frame(b'VQC006-dual-signature',(1).to_bytes(4,'big'),ap.read_bytes(),bp.read_bytes(),msg);sigs=(sign(d,a,m),sign(d,b,m))
            srows.append({'trial':i,'valid':verify_and(d,pks,1,msg,sigs),'wrong_epoch_rejected':not verify_and(d,pks,2,msg,sigs),'missing_rejected':not verify_and(d,pks,1,msg,sigs[:1]),'altered_message_rejected':not verify_and(d,pks,1,flip(msg),sigs),'altered_first_rejected':not verify_and(d,pks,1,msg,(flip(sigs[0]),sigs[1])),'altered_second_rejected':not verify_and(d,pks,1,msg,(sigs[0],flip(sigs[1]))),'swapped_rejected':not verify_and(d,pks,1,msg,sigs[::-1]),'sizes':[len(s) for s in sigs]})
    return {'provider':cli('version').stdout.decode().strip(),'pke':rows,'sig':srows,'transaction':{'injected_error':crash,'retry_after_error':after,'restored_db_replay_accepted_expected_failure':rollback_replay}}

# Reversible compute/uncompute for the new balanced predicate, clean scratch.
def row_circuit(n,a,target,scratch):
    g=[]
    for mask,q in zip(a,scratch):
        g.extend(('CX',i,q) for i in range(n) if mask>>i&1)
    return g+[('CX',scratch[0],target),('CX',scratch[1],target),('CCX',scratch[2],scratch[3],target)]+g[::-1]
def run_circuit(x,gates):
    for g in gates:
        if g[0]=='X':x^=1<<g[1]
        elif g[0]=='CX':x^=((x>>g[1])&1)<<g[2]
        elif g[0]=='CCX':x^=((x>>g[1])&(x>>g[2])&1)<<g[3]
        else:raise ValueError(g)
    return x
def oracle(n,rows):
    m=len(rows);scratch=list(range(n,n+4));marks=list(range(n+4,n+4+m));work=list(range(n+4+m,n+4+m+max(0,m-2)));out=n+4+m+len(work);g=[]
    for (a,label),q in zip(rows,marks):
        g.extend(row_circuit(n,a,q,scratch))
        if not label:g.append(('X',q)) # mark equality
    if m==1: middle=[('CX',marks[0],out)]
    elif m==2:middle=[('CCX',marks[0],marks[1],out)]
    else:
        f=[('CCX',marks[0],marks[1],work[0])]
        for i in range(2,m-1):f.append(('CCX',work[i-2],marks[i],work[i-1]))
        middle=f+[('CCX',work[-1],marks[-1],out)]+f[::-1]
    return g+middle+g[::-1],out,out+1

def q_experiment():
    rng=random.Random(SEED);data=[]
    for n,m in [(4,1),(4,2),(6,4),(8,5),(32,64),(64,128),(128,256)]:
        rows=[([rng.getrandbits(n) for _ in range(4)],rng.randrange(2)) for _ in range(m)];g,out,q=oracle(n,rows);checked=0;solutions=0
        if n<=8:
            for x in range(1<<n):
                ok=all(predicate(sum(parity(a&x)<<i for i,a in enumerate(ms)))==y for ms,y in rows);solutions+=ok
                for b in (0,1):assert run_circuit(x|(b<<out),g)==x|((b^ok)<<out);checked+=1
        counts=Counter(t[0] for t in g);data.append({'n':n,'m':m,'qubits':q,'gate_counts':dict(counts),'T_if_7_per_CCX':7*counts['CCX'],'checked_basis_states':checked,'solutions':solutions if n<=8 else None})
    return data
if __name__=='__main__':
    print(json.dumps({'seed':SEED,'math_balanced':projections(3,4,predicate),'math_unbalanced':projections(2,3,lambda z:int(z==7)),'hash':hash_experiment(),'protocol':protocol_experiment(),'qtest':q_experiment()},indent=2,sort_keys=True))
