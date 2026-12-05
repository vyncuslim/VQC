import json,unittest,random,hashlib,tempfile,pathlib,sys
from fractions import Fraction as F
from math_boundary import inverse_response,noise,walsh,signbit,experiment as math_experiment
from code_kem import keygen,encaps,decaps,public_attack,errors,syndrome,remainder,SEED,GENERATOR
from hash_screen import integral,perm,sponge
from signature_reference import parse,pack,SIZES,DOMAIN,transcript
from signature_anchor import experiment as anchor_experiment
from quantum_oracle import build

def raw(name):return json.loads((pathlib.Path(__file__).parent/(name+'-raw.json')).read_text())
class MathTests(unittest.TestCase):
    def test_dictator(self):
        for rho in (F(1,5),F(3,5),F(4,5)):
            self.assertEqual(inverse_response([1,-1,1,-1],rho)[0],rho)
    def test_parity(self):
        for k in range(2,6):
            h=[signbit(x) for x in range(1<<k)];rho=F(3,5)
            self.assertEqual(inverse_response(h,rho)[0],rho**k)
    def test_channel(self):self.assertEqual(math_experiment(),raw('math'))
    def test_limits(self):
        with self.assertRaises(ValueError):inverse_response([1,-1],F(0))
class HashTests(unittest.TestCase):
    def test_two_round_integral(self):
        r=integral(bytes(range(128)),42,2);self.assertEqual(r['bijective_bytes'],128);self.assertEqual(r['xor_zero_bytes'],128)
    def test_three_round_integral(self):self.assertEqual(integral(bytes(range(128)),42,3)['xor_zero_bytes'],128)
    def test_inverse_and_vectors(self):
        for n in (0,1,64,128):
            r=next(x for x in raw('hash')['vectors'] if x['length']==n);m=bytes(range(n));self.assertEqual(sponge(m,32).hex(),r['vqc256']);self.assertEqual(sponge(m,64).hex(),r['vqc512']);self.assertEqual(hashlib.sha3_256(m).hexdigest(),r['sha3_256'])
        x=bytes(range(128));self.assertEqual(perm(perm(x),invert=True),x)
    def test_reduced_round_evidence(self):
        rows=raw('hash')['cases'];self.assertEqual(len(rows),12);self.assertTrue(all(r['xor_zero_bytes']==128 for r in rows if r['rounds']<=3));self.assertTrue(all(r['bijective_bytes']==128 for r in rows if r['rounds']==2))
class CodeTests(unittest.TestCase):
    def test_distance(self):
        cols=[remainder(1<<i) for i in range(15)];self.assertEqual(len({syndrome(cols,e) for e in [0]+errors(1)+errors(2)}),121)
    def test_correctness_and_public_attack(self):
        rng=random.Random(SEED);pk,sk=keygen(rng);ctx=b'test'
        for _ in range(16):
            ct,k=encaps(pk,rng,ctx);self.assertEqual(decaps(sk,ct,ctx),k);self.assertEqual(public_attack(pk,ct,ctx)[0],k);self.assertNotEqual(decaps(sk,ct,b'other'),k)
    def test_rejection(self):
        pk,sk=keygen(random.Random(SEED));self.assertEqual(decaps(sk,b'bad'),decaps(sk,b'bad'));self.assertNotEqual(decaps(sk,b'bad'),decaps(sk,b'other'))
    def test_rejected_candidate(self):
        rows=raw('code')['rows'];self.assertEqual(sum(r['all_valid_roundtrips'] for r in rows),1680);self.assertEqual(sum(r['public_key_recoveries'] for r in rows),1680);self.assertTrue(all(r['max_trials']==105 and r['rejection_context_check'] for r in rows))
class SigTests(unittest.TestCase):
    def test_parse(self):
        sigs=[bytes(n) for n in SIZES];p=pack(sigs);self.assertEqual(parse(p),sigs)
        for bad in (p+b'\0',p[:-1],b'\0'+p[1:3]+b'\0'+p[4:],p[:4]+b'!'+p[5:]):
            with self.assertRaises(ValueError):parse(bad)
    def test_real_reference_evidence(self):
        rows=raw('sig')['rows'];self.assertEqual(len(rows),8);self.assertTrue(all(x['valid'] and len(x['negative'])==12 and all(x['negative'].values()) for x in rows))
    def test_anchor(self):
        rows=anchor_experiment();self.assertEqual(rows,raw('anchor'));self.assertTrue(all(x['second_rejected'] for x in rows if x['case']!='both_restore'));self.assertTrue(next(x for x in rows if x['case']=='both_restore')['forgery']['forged'])
class QuantumTests(unittest.TestCase):
    def test_oracle(self):
        r=raw('q');pk=bytes.fromhex(r['public_key']);c,f=build(pk,r['ciphertext']);rng=random.Random(120506)
        for e in errors()+[rng.randrange(32768) for _ in range(256)]:
            for b in (0,1):self.assertEqual(c.run(e|(b<<f)),e|((b^int(e.bit_count()==2 and syndrome(pk,e)==r['ciphertext']))<<f))
    def test_counts(self):
        r=raw('q');c,_=build(bytes.fromhex(r['public_key']),r['ciphertext']);self.assertEqual(c.counts(),r['oracle']);self.assertEqual(c.q,r['qubits']);self.assertEqual(c.depth(),r['oracle_abstract_depth']);self.assertEqual(r['T_per_iteration'],7*r['iteration_gates']['CCX']);self.assertEqual(r['basis_checks'],65536)
if __name__=='__main__':unittest.main(verbosity=2)
