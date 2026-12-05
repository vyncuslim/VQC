"""Research-only quorum lock model. Not BFT, not production, not post-quantum."""
from dataclasses import dataclass
from hashlib import sha256
import sqlite3, struct
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
ZERO=bytes(32)
NETWORK=sha256(b'vqc-r04-local-synthetic-epoch-1').digest()

def H(x): return sha256(x).digest()
def num(n): return struct.pack('>Q',n)
def check32(x):
    if not isinstance(x,bytes) or len(x)!=32: raise ValueError('bad fixed-length field')
    return x
@dataclass(frozen=True)
class Proposal:
    seq:int; parent:bytes; event:bytes
    def wire(self): return b'VQC-R04/vote\x00'+NETWORK+num(self.seq)+check32(self.parent)+check32(self.event)
    def digest(self): return H(self.wire())

def status_wire(nonce,seq,head):
    return b'VQC-R04/status\x00'+NETWORK+check32(nonce)+num(seq)+check32(head)

def verified(keys, signatures, msg, q):
    if q<1 or q>len(keys): return False
    if len(signatures)!=len(set(i for i,_ in signatures)): return False
    if len(signatures)<q: return False
    try:
        for i,sig in signatures:
            keys[i].verify(sig,msg)
    except (KeyError, InvalidSignature, ValueError, TypeError): return False
    return True

def verify_cert(keys, p, sigs, q): return p.seq>0 and verified(keys,sigs,p.wire(),q)
def verify_status(keys, nonce, seq, head, sigs, q): return verified(keys,sigs,status_wire(nonce,seq,head),q)

class Witness:
    def __init__(self, path, key=None):
        self.path=path; self.key=key or Ed25519PrivateKey.generate()
        with closing(self.connect()) as c:
            c.execute('CREATE TABLE IF NOT EXISTS locks(seq INTEGER PRIMARY KEY, parent BLOB NOT NULL, event BLOB NOT NULL UNIQUE, digest BLOB NOT NULL)')
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        c.execute('PRAGMA synchronous=FULL'); return c
    @staticmethod
    def head(c):
        return c.execute('SELECT seq,digest FROM locks ORDER BY seq DESC LIMIT 1').fetchone() or (0,ZERO)
    def vote(self,p):
        wire=p.wire(); digest=p.digest()
        if not 1<=p.seq<2**63: return None
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE')
            existing=c.execute('SELECT digest FROM locks WHERE seq=?',(p.seq,)).fetchone()
            if existing:
                if existing[0]!=digest: c.rollback(); return None
            else:
                seq,head=self.head(c)
                if p.seq!=seq+1 or p.parent!=head: c.rollback(); return None
                try: c.execute('INSERT INTO locks VALUES (?,?,?,?)',(p.seq,p.parent,p.event,digest))
                except sqlite3.IntegrityError: c.rollback(); return None
            c.commit() # durable lock before releasing any signature
            return self.key.sign(wire)
        finally: c.close()
    def status(self,nonce):
        c=self.connect()
        try: seq,head=self.head(c)
        finally: c.close()
        return seq,head,self.key.sign(status_wire(nonce,seq,head))
    def snapshot(self,dest):
        src=self.connect(); dst=sqlite3.connect(dest)
        try: src.backup(dst)
        finally: src.close(); dst.close()
    def restore(self,src):
        # Simulate administrative rollback; never use on real state.
        old=sqlite3.connect(src); current=self.connect()
        try: old.backup(current)
        finally: old.close(); current.close()
