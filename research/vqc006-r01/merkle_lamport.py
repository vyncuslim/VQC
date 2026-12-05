"""Experimental finite-use stateful signature from existing hash primitives.
NOT XMSS, NOT a new trapdoor, NOT production-safe. Synthetic research only.
"""
import hashlib,hmac,sqlite3,tempfile,random,json
from pathlib import Path
from contextlib import closing
SEED=202612050602
D=b'VQC006-Merkle-Lamport-research-v1'
def frame(*p):return b''.join(len(x).to_bytes(4,'big')+x for x in p)
def H(tag,*p):return hashlib.sha256(frame(D,tag,*p)).digest()
def enc(i):return i.to_bytes(4,'big')
def digest(context,msg,bits):
    if not 1<=bits<=256:raise ValueError('bits')
    return tuple((H(b'message',enc(bits),context,msg)[i//8]>>(7-i%8))&1 for i in range(bits))
def secret(seed,index,j,bits,b):return hmac.digest(seed,frame(D,b'secret',enc(bits),enc(index),enc(j),bytes([b])),'sha256')
def commit(x):return H(b'commit',x)
def leaf(index,pairs,bits):return H(b'leaf',enc(bits),enc(index),b''.join(x for pair in pairs for x in pair))
def node(a,b):return H(b'node',a,b)
class Tree:
    def __init__(self,seed,height=4,bits=256):
        if not 1<=height<=8 or not 1<=bits<=256:raise ValueError('parameters')
        self.seed=seed;self.height=height;self.bits=bits
        self.levels=[[leaf(i,[(commit(secret(seed,i,j,bits,0)),commit(secret(seed,i,j,bits,1))) for j in range(bits)],bits) for i in range(1<<height)]]
        for _ in range(height):
            p=self.levels[-1];self.levels.append([node(p[i],p[i+1]) for i in range(0,len(p),2)])
        self.root=self.levels[-1][0]
    def path(self,index):return tuple(self.levels[i][(index>>i)^1] for i in range(self.height))
    def sign_leaf(self,index,context,msg):
        if not 0<=index<1<<self.height:raise ValueError('leaf')
        b=digest(context,msg,self.bits)
        pairs=[(secret(self.seed,index,j,self.bits,x),commit(secret(self.seed,index,j,self.bits,1-x))) for j,x in enumerate(b)]
        return enc(index)+b''.join(z for pair in pairs for z in pair)+b''.join(self.path(index))
def verify(root,height,bits,context,msg,sig):
    if not 1<=height<=8 or not 1<=bits<=256 or len(root)!=32 or len(sig)!=4+64*bits+32*height:return False
    index=int.from_bytes(sig[:4],'big')
    if index>=1<<height:return False
    p=[]
    for j,b in enumerate(digest(context,msg,bits)):
        a=commit(sig[4+64*j:36+64*j]);o=sig[36+64*j:68+64*j];p.append((a,o) if not b else (o,a))
    v=leaf(index,p,bits);off=4+64*bits
    for i in range(height):
        other=sig[off+32*i:off+32*(i+1)];v=node(other,v) if index>>i&1 else node(v,other)
    return hmac.compare_digest(v,root)
def init_db(path,root):
    with closing(sqlite3.connect(path)) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS state(root BLOB PRIMARY KEY,next INTEGER NOT NULL)');c.execute('INSERT OR IGNORE INTO state VALUES(?,0)',(root,))
def reserve(path,root,height):
    with closing(sqlite3.connect(path)) as c,c:
        c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT next FROM state WHERE root=?',(root,)).fetchone()
        if r is None or r[0]>=1<<height:raise ValueError('missing or exhausted state')
        c.execute('UPDATE state SET next=? WHERE root=?',(r[0]+1,root));return r[0]
def sign_once(tree,db,context,msg,fail=False):
    i=reserve(db,tree.root,tree.height) # commit before releasing any signature
    if fail:raise RuntimeError('simulated interruption: leaf burned')
    return tree.sign_leaf(i,context,msg)
def copydb(source,dest):
    with closing(sqlite3.connect(source)) as s,closing(sqlite3.connect(dest)) as d:s.backup(d)
def attack_reused(root,height,bits,context,msg1,sig1,msg2,sig2):
    """Public-data-only forgery search for a reduced-bit toy after leaf reuse."""
    if sig1[:4]!=sig2[:4]:raise ValueError('different leaves')
    a,b=digest(context,msg1,bits),digest(context,msg2,bits)
    # Every disclosed value comes from a valid original signature, never the seed.
    for i in range(100000):
        m=b'forged-'+enc(i)
        if m in (msg1,msg2):continue
        c=digest(context,m,bits)
        if all(z in (x,y) for x,y,z in zip(a,b,c)):
            fields=b''.join((sig1 if z==x else sig2)[4+64*j:68+64*j] for j,(x,z) in enumerate(zip(a,c)))
            sig=sig1[:4]+fields+sig1[4+64*bits:]
            if verify(root,height,bits,context,m,sig):return {'attempts':i+1,'forged':True,'different_message':True,'overlap':sum(x==y for x,y in zip(a,b))}
    return {'attempts':100000,'forged':False}
def experiment():
    rng=random.Random(SEED);ctx=b'local synthetic';rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);t=Tree(rng.randbytes(32),4,256);db=d/'state.db';init_db(db,t.root)
        for i in range(15):
            if i==7:
                try:sign_once(t,db,ctx,b'burn',True)
                except RuntimeError:pass
            msg=enc(i);s=sign_once(t,db,ctx,msg);bad=bytearray(s);bad[9]^=1
            rows.append({'index':int.from_bytes(s[:4],'big'),'bytes':len(s),'valid':verify(t.root,t.height,t.bits,ctx,msg,s),'wrong_context_rejected':not verify(t.root,t.height,t.bits,b'wrong',msg,s),'wrong_message_rejected':not verify(t.root,t.height,t.bits,ctx,msg+b'x',s),'altered_rejected':not verify(t.root,t.height,t.bits,ctx,msg,bad),'truncated_rejected':not verify(t.root,t.height,t.bits,ctx,msg,s[:-1])})
        try:sign_once(t,db,ctx,b'overflow');exhaustion=False
        except ValueError:exhaustion=True
        toy=Tree(rng.randbytes(32),2,8);db2=d/'toy.db';snap=d/'snapshot.db';init_db(db2,toy.root);copydb(db2,snap)
        m1=b'first';m2=b'second';s1=sign_once(toy,db2,ctx,m1);copydb(snap,db2);s2=sign_once(toy,db2,ctx,m2)
        atk=attack_reused(toy.root,toy.height,toy.bits,ctx,m1,s1,m2,s2)
        return {'seed':SEED,'full_bits':256,'height':4,'signatures':rows,'burned_index':7,'exhaustion_rejected':exhaustion,'toy_reuse':{'bits':8,'same_index':s1[:4]==s2[:4],'originals_valid':verify(toy.root,2,8,ctx,m1,s1) and verify(toy.root,2,8,ctx,m2,s2),'attack':atk}}
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
