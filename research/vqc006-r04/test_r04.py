import unittest,random,json,math
from pathlib import Path
import numpy as np
import coupled_mq as mq,rs_trapdoor as rs,hash_degree as hd,mq_quantum as qq
HERE=Path(__file__).parent

def raw(s):return json.loads((HERE/(s+'-raw.json')).read_text())
class Math(unittest.TestCase):
    def test_inversion(self):
        rng=random.Random(5)
        for _ in range(100):
            n=8;cols=[rng.randrange(256) for _ in range(n)];inv=mq.inv(cols)
            if inv is not None:self.assertEqual([mq.apply(inv,x) for x in cols],[1<<i for i in range(n)])
    def test_isotropy(self):
        rng=random.Random(3);pk,o=mq.keygen(4,rng);self.assertTrue(mq.isotropic(mq.polar(pk,4),o));a=93
        f=mq.eval_map(pk,a);cols=[mq.eval_map(pk,a^b)^f for b in o]
        for u in range(16):self.assertEqual(mq.eval_map(pk,a^mq.apply(o,u)),f^mq.apply(cols,u))
    def test_recovered_signature_evidence(self):
        r=raw('mq')['rows'];self.assertEqual(sum(x['same_secret_subspace'] for x in r),11);self.assertEqual(sum(x['forged'] for x in r),176);self.assertEqual(sum(x['legit'] for x in r),192)
    def test_mq_reproduction(self):self.assertEqual(mq.experiment(),raw('mq'))
    def test_polar_invariance(self):
        rng=random.Random(31);pk,o=mq.keygen(4,rng);m=mq.polar(pk,4);a=next(mq.inv(mq.xor_mats(m,c)) for c in range(1,16) if mq.inv(mq.xor_mats(m,c)) is not None)
        for b in o:
            for p in m:self.assertIsNotNone(mq.solve(o,mq.apply(a,mq.apply(p,b))))
class Code(unittest.TestCase):
    def test_fresh_roundtrips(self):
        rng=random.Random(88);g,sk=rs.keygen(rng)
        for t in range(4):
            for _ in range(4):
                m=[rng.randrange(rs.P) for _ in range(rs.K)];y=rs.encode(g,m)
                for j in rng.sample(range(rs.N),t):y[j]=(y[j]+1)%rs.P
                self.assertEqual(rs.decode(sk,y),m);self.assertEqual(rs.public_decode(g,y)[0],m)
    def test_schur(self):self.assertEqual(rs.schur(rs.keygen(random.Random(3))[0]),9)
    def test_rs_evidence(self):
        r=raw('rs');self.assertEqual(sum(x['roundtrips'] for x in r['rows']),96);self.assertEqual(sum(x['public_recoveries'] for x in r['rows']),96);self.assertTrue(all(x['schur_rank']==9 for x in r['rows']));self.assertEqual(r['random_control_schur_ranks'],[12]*12)
    def test_rs_reproduction(self):self.assertEqual(rs.experiment(),raw('rs'))
class Hash(unittest.TestCase):
    def test_anf(self):
        a=np.array([[((x&1)&(x>>1&1)) | ((x>>2&1)<<1) for x in range(8)]],dtype=np.uint8).T
        self.assertEqual(hd.degrees(a,3),{'-1':6,'1':1,'2':1});self.assertTrue(np.array_equal(hd.anf(hd.anf(a,3),3),a))
    def test_full_width_evidence(self):
        d=raw('hash');self.assertEqual(d['inputs'],196864);self.assertEqual(d['round_evaluations'],1574912);self.assertEqual(d['scalar_crosschecks'],150)
        for c in d['cases']:
            self.assertEqual(len(c['rows']),8)
            self.assertTrue(all(sum(r['degree_histogram'].values())==1024 for r in c['rows']))
            self.assertTrue(all(r['top_degree_components']==r['degree_histogram'].get(str(c['dimension']),0) for r in c['rows']))
            self.assertTrue(all(r['balanced_bytes']==128 for r in c['rows'][:3]))
        for c in d['cases'][1:]:self.assertEqual(set(c['rows'][-1]['degree_histogram']),{'15','16'})
    def test_fresh_byte(self):
        r=hd.family(11,[(3,8)],8);self.assertTrue(all(x['balanced_bytes']==128 for x in r['rows'][:3]));self.assertEqual(sum(r['rows'][-1]['degree_histogram'].values()),1024)
class Quantum(unittest.TestCase):
    def test_oracle(self):
        pk,_=mq.keygen(4,random.Random(33));c,f=qq.build(pk,3,4)
        for x in range(256):
            for b in (0,1):self.assertEqual(c.run(x|(b<<f)),x|((b^int(mq.eval_map(pk,x)==3))<<f))
    def test_gate_counts(self):
        for r in raw('q')['rows']:
            self.assertEqual(r['T_per_iteration'],7*(r['oracle_counts']['CCX']+r['diffuser_counts']['CCX']));self.assertEqual(r['T_total'],r['T_per_iteration']*r['ideal_known_m_iterations']);self.assertGreater(r['ideal_success'],.98)
if __name__=='__main__':unittest.main(verbosity=2)
