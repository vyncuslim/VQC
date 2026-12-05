import json,math,random,unittest
from pathlib import Path
from matrix_tensor import *
from hash_screen import summary,parity
from signature_stateless import Tree,sign,check,birthday
from quantum_compare import build
import numpy as np
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/'matrix-raw.json').read_text());H=json.loads((HERE/'hash-raw.json').read_text());S=json.loads((HERE/'sig-raw.json').read_text());Q=json.loads((HERE/'q-raw.json').read_text())
class Tests(unittest.TestCase):
    def test_inverse(self):
        rng=random.Random(71)
        for n in (2,3,5,8):
            for _ in range(10):
                a=random_gl(rng,n);self.assertEqual(mul(a,inv(a,n),n),eye(n));self.assertEqual(mul(inv(a,n),a,n),eye(n))
    def test_nullspace_exhaustive(self):
        rng=random.Random(72)
        for n in range(1,9):
            for _ in range(5):
                rs=[rng.getrandbits(n) for i in range(n)];ns,_=null(rs,n);got={combine(ns,i) for i in range(1<<len(ns))};want={x for x in range(1<<n) if all(not (r&x).bit_count()%2 for r in rs)};self.assertEqual(got,want)
    def test_equation_masks(self):
        rng=random.Random(73)
        for n in range(2,5):
            for _ in range(20):
                a,b,x=[rng.getrandbits(n*n) for i in range(3)];v=mul(x,a,n)^mul(b,x,n);self.assertEqual(v,sum(((r&x).bit_count()%2)<<i for i,r in enumerate(equations(a,b,n))))
    def test_public_word_coordinates(self):
        rng=random.Random(74)
        for n in (2,4,6):
            a=[random_gl(rng,n) for _ in range(3)];s=random_gl(rng,n);b=[mul(mul(s,x,n),inv(s,n),n) for x in a];aa,bb=word_bases(a,b,n)
            for _ in range(20):
                c=rng.randrange(1<<len(aa));self.assertEqual(coordinates(bb,combine(bb,c)),c);self.assertEqual(combine(aa,c),mul(mul(inv(s,n),combine(bb,c),n),s,n))
    def test_tensor_rearrangement(self):
        rng=random.Random(75)
        for n,m in [(2,3),(4,5)]:
            a,b=random_gl(rng,n),random_gl(rng,m);rr=rearrange(kron(a,b,n,m),n,m);self.assertEqual(rr,[b if a>>i&1 else 0 for i in range(n*n)])
    def test_tensor_raw(self):
        self.assertEqual(len(M['tensor']),48);self.assertTrue(all(x['flattening_rank']<=x['terms'] for x in M['tensor']));self.assertEqual(sum(x['rank1_exact_recovery'] is True for x in M['tensor']),16)
    def test_matrix_raw(self):
        self.assertEqual(len(M['matrix']),24);self.assertTrue(all(x['nullity']==1 for x in M['matrix']));self.assertEqual(sum(x['public_challenge_correct'] for x in M['matrix']),288)
    def test_hash_summary(self):
        a=np.zeros((4,128),np.uint8);b=a.copy();b[:,0]=1;r=summary(a,b);self.assertEqual(r['mean_changed_bits'],1);self.assertEqual(r['bit_flip_counts'][0],4);self.assertEqual(r['distinct_output_differences'],1)
    def test_hash_masks(self):
        a=np.array([[1,2],[0,3],[1,0]],dtype=np.uint8);self.assertEqual(parity(a,[0,9]).tolist(),[0,1,1])
    def test_hash_raw(self):
        self.assertEqual(H['ddt_max'],4);self.assertEqual(H['lat_max'],32);self.assertEqual(H['affine_certificate']['rank'],2048);self.assertTrue(all(x['observed']['zero_differences']==0 for x in H['differentials']));self.assertEqual(H['round_evaluations'],8*H['permutation_inputs'])
    def test_stateless_signature(self):
        t=Tree(b'A'*32,2,256);ctx=b'local';msg=b'hello';nonce=b'B'*16;s=sign(t,nonce,ctx,msg);self.assertTrue(check(t.root,2,256,ctx,msg,s));self.assertEqual(s,sign(t,nonce,ctx,msg));self.assertFalse(check(t.root,2,256,ctx,msg+b'x',s));self.assertFalse(check(t.root,2,256,ctx,msg,s[:-1]));self.assertFalse(check(t.root,2,256,ctx,msg,bytes([s[0]^1])+s[1:]));self.assertFalse(check(t.root,2,256,ctx,msg,b''))
    def test_birthday(self):
        self.assertAlmostEqual(birthday(2,2),1/4);self.assertAlmostEqual(birthday(2,3),1-4*3*2/4**3);self.assertEqual(birthday(2,5),1);self.assertEqual(birthday(128,1),0)
    def test_signature_raw(self):
        for r in S['runs']:
            self.assertEqual(r['reused_signatures'],r['signatures']-r['distinct_leaves']);self.assertTrue(all(x['valid'] and all(x[k] for k in ('tamper_rejected','wrong_context_rejected','wrong_message_rejected','truncated_rejected')) for x in r['records']));self.assertTrue(r['collision_pairs']>0)
    def test_oracle_all_basis(self):
        rng=random.Random(76)
        for n in (2,3,4,5):
            for _ in range(5):
                rows=[rng.getrandbits(n) for j in range(n)];c,flag=build(rows,n)
                for x in range(1<<n):
                    valid=x!=0 and all(not (r&x).bit_count()%2 for r in rows)
                    for f in (0,1):
                        inp=x|(f<<flag);self.assertEqual(c.run(inp),inp^(int(valid)<<flag))
    def test_q_raw(self):
        self.assertEqual(sum(x['basis_checks'] for x in Q['rows']),132128)
        for x in Q['rows']:self.assertEqual(x['T_total'],x['T_per_iteration']*x['ideal_known_M_iterations']);self.assertEqual(x['marked'],(1<<x['nullity'])-1)
if __name__=='__main__':unittest.main(verbosity=2)
