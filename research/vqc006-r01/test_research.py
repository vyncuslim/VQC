import json, random, unittest
from pathlib import Path
from research import *
RAW=json.loads((Path(__file__).parent/'raw.json').read_text())
class Tests(unittest.TestCase):
    def test_balanced_walsh(self):
        self.assertEqual(walsh(predicate,4,0),0)
        self.assertTrue(all(walsh(predicate,4,1<<i)==0 for i in range(4)))
        self.assertEqual(walsh(predicate,4,3),Fraction(1,2))
    def test_projection(self):self.assertEqual(projections(3,4,predicate),RAW['math_balanced'])
    def test_unbalanced(self):
        v=projections(2,3,lambda z:int(z==7));self.assertEqual(v,RAW['math_unbalanced']);self.assertIsNone(v['eta_projected_at_0.1'])
    def test_gf(self):
        self.assertTrue(all(MT[x][INV[x]]==1 for x in range(1,256)))
    def test_mds_inverse(self):
        for n in (2,4,8,16):
            for i in range(n):
                v=[int(j==i) for j in range(n)];self.assertEqual(mix(mix(v,mds(n)),imds(n)),v)
    def test_mds_minors(self):
        for n in (2,4,8,16):
            a=mds(n)
            for i,j in itertools.combinations(range(n),2):
                for k,l in itertools.combinations(range(n),2):self.assertNotEqual(MT[a[i][k]][a[j][l]],MT[a[i][l]][a[j][k]])
    def test_box(self):
        self.assertEqual(len(set(SBOX)),256);self.assertTrue(all(ISBOX[SBOX[x]]==x for x in range(256)));self.assertEqual(RAW['hash']['ddt_max'],4);self.assertEqual(RAW['hash']['lat_abs_max'],32)
    def test_permutation(self):
        rng=random.Random(SEED)
        for h,w in ((2,2),(4,8),(8,16)):
            for r in (1,2,3,8):
                x=rng.randbytes(h*w);self.assertEqual(perm(perm(x,h,w,r),h,w,r,True),x)
    def test_sponge_vectors(self):
        for n,v in RAW['hash']['vectors'].items():self.assertEqual(sponge(bytes(range(int(n))),32).hex(),v)
        self.assertEqual(len(sponge(b'x',64)),64);self.assertNotEqual(sponge(b'x',32),sponge(b'x\0',32));self.assertNotEqual(sponge(b'x',32),sponge(b'x',64)[:32])
    def test_pad(self):
        for r in (2,64):
            for n in range(2*r+1):
                p=pad(bytes(n),r);self.assertEqual(len(p)%r,0);self.assertTrue(p[-1]&128);self.assertEqual(p[:n],bytes(n))
    def test_active_bound(self):self.assertGreaterEqual(min(RAW['hash']['four_layer_active_sboxes']),153)
    def test_collisions(self):
        t=RAW['hash']['toy'];c=Counter(t['outputs']);self.assertEqual(len(c),t['distinct']);self.assertEqual(sum(v*(v-1)//2 for v in c.values()),t['collision_pairs']);self.assertEqual(len(set(t['seeded_messages'])),t['messages'])
    def test_reference_kem(self):
        self.assertEqual(len(RAW['protocol']['pke']),8);self.assertTrue(all(v for row in RAW['protocol']['pke'] for k,v in row.items() if k!='trial'))
    def test_reference_signatures(self):
        self.assertEqual(len(RAW['protocol']['sig']),6);self.assertTrue(all(v for row in RAW['protocol']['sig'] for k,v in row.items() if k not in ('trial','sizes')))
    def test_transaction_boundary(self):self.assertTrue(all(RAW['protocol']['transaction'].values()))
    def test_reversible(self):self.assertEqual(q_experiment(),RAW['qtest'])
if __name__=='__main__':unittest.main(verbosity=2)
