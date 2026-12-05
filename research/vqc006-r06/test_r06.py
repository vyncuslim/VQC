import ctypes as ct, itertools, json, math, random, tempfile, unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
from math_screen import parity,xor_solve,sums,mitm,graph_solve
from hash_crosscheck import build,cperm,chash,perm,sponge
from quadratic_screen import evaluate,rank
import few_time as sig, trapdoor_control as trap
from quantum_subset import build as qbuild
ROOT=Path(__file__).parent

def raw(name):return json.loads((ROOT/name).read_text())
class TestMath(unittest.TestCase):
    def test_xor_solve(self):self.assertEqual(xor_solve([(3,1),(2,1)],2)[:2],(2,2))
    def test_inconsistent_xor(self):self.assertIsNone(xor_solve([(3,1),(3,0)],2)[1])
    def test_even_arity_ambiguity(self):
        r=raw('math-raw.json')['clause']['runs'];self.assertEqual(len(r),48)
        for x in r:
            self.assertEqual(x['n']-x['rank'],int(x['k']%2==0));self.assertEqual(x['anchor_solution'],x['secret'])
            self.assertIn(x['solution'],(x['secret'],x['secret']^((1<<x['n'])-1)) if x['k']%2==0 else (x['secret'],))
    def test_fourier_balance(self):
        for k in range(3,7):
            z=[x for x in range(1<<k) if parity(x)];self.assertEqual([sum((-1)**parity(x&m) for x in z) for m in range(1,1<<k)],[0]*((1<<k)-2)+[-len(z)])
    def test_subset_exact_count(self):
        for q in (4,7,16):
            for a in itertools.product(range(q),repeat=2):
                s=sums(a,q)
                for t in range(q):
                    n,x,_=mitm(a,q,t);self.assertEqual(n,s.count(t));self.assertEqual(x is None,n==0)
    def test_universal_hash_tv(self):
        for n,q in ((2,3),(3,4),(3,8)):
            N=1<<n;cp=tv=Fraction(0);total=q**n
            for a in itertools.product(range(q),repeat=n):
                c=Counter(sums(a,q));cp+=sum(Fraction(v*v,N*N) for v in c.values());tv+=sum(abs(Fraction(c[y],N)-Fraction(1,q)) for y in range(q))/2
            cp/=total;tv/=total
            self.assertEqual(cp,Fraction(1,N)+Fraction(N-1,N*q));self.assertLessEqual(tv*tv,Fraction(q-1,4*N));self.assertGreaterEqual(tv,max(0,Fraction(q-N,q)))
    def test_subset_data(self):
        r=raw('math-raw.json')['subset']['rows'];self.assertEqual(len(r),108)
        for x in r:
            n,s,e=mitm(x['weights'],1<<x['b'],x['target']);self.assertEqual((n,s,e),(x['preimages'],x['found'],x['entries']))
    def test_graph_components(self):
        n,s,_,counts=graph_solve(3,3,[(0,1,(1,2,0))]);self.assertEqual((n,counts),(9,[3,3]));self.assertEqual(s,(0,1,0))
    def test_graph_impossible(self):self.assertEqual(graph_solve(2,3,[(0,1,(0,1,2)),(0,1,(1,2,0))])[0],0)
class TestHash(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=tempfile.TemporaryDirectory();cls.lib=build(cls.d.name)
    @classmethod
    def tearDownClass(cls):cls.d.cleanup()
    def test_c_permutation(self):
        for r in range(1,9):self.assertEqual(cperm(self.lib,bytes(range(128)),r),perm(bytes(range(128)),rounds=r))
    def test_padding_boundaries(self):
        for n in (22,23,24,86,87,88,150,151,152,214,215,216):
            for size in (1,32,64):self.assertEqual(chash(self.lib,bytes(n),size),sponge(bytes(n),size))
    def test_hash_length_domain(self):self.assertNotEqual(chash(self.lib,b'a',32),chash(self.lib,b'a',64)[:32])
    def test_invalid_c(self):
        state=(ct.c_uint8*128)();out=(ct.c_uint8*64)();self.assertEqual(self.lib.vqc_perm(state,0),0);self.assertEqual(self.lib.vqc_hash(state,1,out,65),0)
    def test_quadratic_encoding(self):
        for x in range(16):
            y=[1]+[(x>>i)&1 for i in range(4)]+[((x>>i)&(x>>j)&1) for i in range(4) for j in range(i)];self.assertEqual(evaluate(x,4),sum(v<<i for i,v in enumerate(y)))
    def test_quadratic_rank_controls(self):
        self.assertEqual(rank(evaluate(x,4) for x in range(16))[0],11);r=raw('quadratic-raw.json');self.assertEqual([x['rank'] for x in r['families']],[2081]*3);self.assertEqual(r['identity_control_rank'],529)
class TestPrimitives(unittest.TestCase):
    def test_trapdoor_exhaustive_small(self):
        pk,sk=trap.keygen(8,random.Random(1));self.assertEqual(len({trap.encrypt(pk,i) for i in range(256)}),256)
        for i in range(256):self.assertEqual(trap.decrypt(sk,trap.encrypt(pk,i)),i)
    def test_trapdoor_cpa_records(self):
        r=raw('trapdoor-raw.json')['rows'];self.assertEqual(len(r),48);self.assertTrue(all(x['public_ind_cpa_guess_correct'] and x['raw_deterministic_cpa_guess_correct'] and x['public_decapsulation_correct'] for x in r))
    def test_subset_indices(self):
        for t in (64,256):
            i=sig.indices(t,8,bytes(16),b'c',b'm');self.assertEqual(i,sorted(set(i)));self.assertEqual(len(i),8);self.assertLess(max(i),t)
    def test_signature_strict(self):
        pk,sk=sig.keygen(64,random.Random(2));s=sig.sign(sk,8,b'ctx',b'm',bytes(16));self.assertTrue(sig.verify(pk,8,b'ctx',b'm',s));self.assertFalse(sig.verify(pk,8,b'ctx',b'm',s+b'x'));self.assertFalse(sig.verify(pk,8,b'ctx',b'mx',s))
    def test_signature_exposure(self):
        r=raw('sig-raw.json')['rows'];self.assertEqual(len(r),12);self.assertTrue(all(x['fresh_message_forgery_verified'] and x['negative_reject']==4*x['valid'] for x in r))
        for x in r:self.assertEqual(Fraction(x['ideal_fixed_exposure_subset_probability']),Fraction(math.comb(x['exposed_count'],x['k']),math.comb(x['t'],x['k'])))
    def test_quantum_oracle(self):
        a=[3,2,5,7];c,flag=qbuild(a,3,3)
        for x in range(16):
            valid=sum(v for i,v in enumerate(a) if x>>i&1)%8==3
            for f in (0,1):
                y=x|(f<<flag);self.assertEqual(c.run(y),y^(int(valid)<<flag))
    def test_quantum_resource_records(self):
        for x in raw('q-raw.json')['rows']:
            self.assertEqual(x['basis_checks'],2*(1<<x['n']));self.assertEqual(x['T_total'],x['T_per_iteration']*x['grover_iterations']);self.assertEqual(x['classical_mitm_entries'],(1<<(x['n']//2))+(1<<(x['n']-x['n']//2)))
if __name__=='__main__':unittest.main(verbosity=2)
