import unittest, tempfile, itertools, os, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from quorum import *

def proposal(seq=1,parent=ZERO,tag=b'A'): return Proposal(seq,parent,H(tag))
class Lab:
    def __init__(self,root,n=4):
        self.root=Path(root); self.w=[Witness(self.root/f'w{i}.db') for i in range(n)]
        self.keys={i:w.key.public_key() for i,w in enumerate(self.w)}
        for i,w in enumerate(self.w): w.snapshot(self.root/f'initial{i}.db')
    def restore(self,i): self.w[i].restore(self.root/f'initial{i}.db')
    def vote(self,p,ids=None):
        return [(i,s) for i in (range(len(self.w)) if ids is None else ids) if (s:=self.w[i].vote(p)) is not None]
    def status(self,nonce,seq,head):
        return [(i,sig) for i,w in enumerate(self.w) for s,h,sig in [w.status(nonce)] if (s,h)==(seq,head)]

def exhaustive(n,q,f):
    qs=list(itertools.combinations(range(n),q)); rs=list(itertools.combinations(range(n),f)); total=forks=0; example=None
    for a,b,r in itertools.product(qs,qs,rs):
        total+=1
        if set(a)&set(b)<=set(r):
            forks+=1
            if example is None: example=dict(first=a,second=b,rolled_back=r)
    return dict(n=n,q=q,f=f,cases=total,possible_forks=forks,example=example)

class Test(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.lab=Lab(self.tmp.name); self.a=proposal(); self.b=proposal(tag=b'B')
    def tearDown(self): self.tmp.cleanup()
    def test_01_certificate(self): self.assertTrue(verify_cert(self.lab.keys,self.a,self.lab.vote(self.a),3))
    def test_02_fork_one_restore(self):
        self.assertTrue(verify_cert(self.lab.keys,self.a,self.lab.vote(self.a,[0,1,2]),3)); self.lab.restore(1)
        self.assertEqual(len(self.lab.vote(self.b)),2)
    def test_03_two_restore_breaks(self):
        self.assertTrue(verify_cert(self.lab.keys,self.a,self.lab.vote(self.a,[0,1,2]),3)); self.lab.restore(0); self.lab.restore(1)
        self.assertTrue(verify_cert(self.lab.keys,self.b,self.lab.vote(self.b),3))
    def test_04_weak_2of3(self):
        with tempfile.TemporaryDirectory() as d:
            l=Lab(d,3); self.assertTrue(verify_cert(l.keys,self.a,l.vote(self.a,[0,1]),2)); l.restore(1)
            self.assertTrue(verify_cert(l.keys,self.b,l.vote(self.b),2))
    def test_05_fresh_stale_cert(self):
        old=self.lab.vote(self.a); b=proposal(2,self.a.digest(),b'B'); self.lab.vote(b)
        nonce=H(b'challenge'); self.assertTrue(verify_cert(self.lab.keys,self.a,old,3)); self.assertFalse(verify_status(self.lab.keys,nonce,1,self.a.digest(),self.lab.status(nonce,1,self.a.digest()),3))
        self.assertTrue(verify_status(self.lab.keys,nonce,2,b.digest(),self.lab.status(nonce,2,b.digest()),3))
    def test_06_challenge_replay(self):
        self.lab.vote(self.a); n=H(b'old'); sigs=self.lab.status(n,1,self.a.digest()); self.assertTrue(verify_status(self.lab.keys,n,1,self.a.digest(),sigs,3)); self.assertFalse(verify_status(self.lab.keys,H(b'new'),1,self.a.digest(),sigs,3))
    def test_07_duplicate_identity(self):
        sigs=self.lab.vote(self.a,[0]); self.assertFalse(verify_cert(self.lab.keys,self.a,sigs*3,3))
    def test_08_mutated_proposal(self): self.assertFalse(verify_cert(self.lab.keys,self.b,self.lab.vote(self.a),3))
    def test_09_bad_parent(self): self.lab.vote(self.a); self.assertEqual(self.lab.vote(proposal(2,ZERO,b'B')),[])
    def test_10_replayed_event_new_seq(self): self.lab.vote(self.a); self.assertEqual(self.lab.vote(proposal(2,self.a.digest(),b'A')),[])
    def test_11_concurrent_conflict(self):
        w=self.lab.w[0]; attempts=[self.a,self.b]*16
        with ThreadPoolExecutor(max_workers=8) as ex: result=list(ex.map(w.vote,attempts))
        winners={p.digest() for p,s in zip(attempts,result) if s}; self.assertEqual(len(winners),1); self.assertEqual(sum(s is not None for s in result),16)
    def test_12_reopen_lock(self):
        w=self.lab.w[0]; self.assertIsNotNone(w.vote(self.a)); new=Witness(w.path,w.key); self.assertIsNone(new.vote(self.b)); self.assertIsNotNone(new.vote(self.a))
    def test_13_fail_closed_partition(self):
        self.lab.vote(self.a,[0,1]); self.lab.vote(self.b,[2,3]); n=H(b'fresh')
        self.assertFalse(verify_status(self.lab.keys,n,1,self.a.digest(),self.lab.status(n,1,self.a.digest()),3)); self.assertFalse(verify_status(self.lab.keys,n,1,self.b.digest(),self.lab.status(n,1,self.b.digest()),3))
    def test_14_fresh_one_restore(self):
        self.lab.vote(self.a); self.lab.restore(0); n=H(b'fresh'); self.assertTrue(verify_status(self.lab.keys,n,1,self.a.digest(),self.lab.status(n,1,self.a.digest()),3)); self.assertFalse(verify_status(self.lab.keys,n,0,ZERO,self.lab.status(n,0,ZERO),3))
    def test_15_model(self):
        self.assertEqual(exhaustive(4,3,1)['possible_forks'],0); self.assertGreater(exhaustive(3,2,1)['possible_forks'],0); self.assertGreater(exhaustive(4,3,2)['possible_forks'],0)
    def test_16_unknown_signer(self):
        s=self.lab.vote(self.a); self.assertFalse(verify_cert(self.lab.keys,self.a,[(99,s[0][1]),*s[1:3]],3))
    def test_17_gap(self): self.assertEqual(self.lab.vote(proposal(2,ZERO,b'B')),[])
    def test_18_partial_quorum_rollback(self):
        self.lab.vote(self.a,[0,1,2]); self.lab.restore(0); n=H(b'fresh'); self.assertFalse(verify_status(self.lab.keys,n,1,self.a.digest(),self.lab.status(n,1,self.a.digest()),3)); self.assertFalse(verify_status(self.lab.keys,n,0,ZERO,self.lab.status(n,0,ZERO),3))

    def test_19_commit_before_sign_failure(self):
        w=self.lab.w[0]; real=w.key
        class BrokenSigner:
            def sign(self,wire): raise RuntimeError('synthetic signer interruption')
        w.key=BrokenSigner()
        with self.assertRaises(RuntimeError): w.vote(self.a)
        recovered=Witness(w.path,real)
        self.assertIsNone(recovered.vote(self.b)); self.assertIsNotNone(recovered.vote(self.a))

if __name__=='__main__': unittest.main(verbosity=2)
