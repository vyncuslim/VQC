import json
import random
import unittest
from pathlib import Path
from ring_shear import *

class TestSieve(unittest.TestCase):
    def test_pack(self):
        for w in (1,2,32,64,128):
            x=(1<<(8*w))-1
            self.assertEqual(pack(unpack(x,w),w),x)
    def test_exhaustive_inverse(self):
        for m in MODES:
            image=[perm(x,1,m) for x in range(256)]
            self.assertEqual(len(set(image)),256)
            self.assertTrue(all(inverse(y,1,m)==x for x,y in enumerate(image)))
    def test_full_width_inverse(self):
        rng=random.Random(827)
        for w in (32,64,128):
            for m in MODES:
                for _ in range(24):
                    x=rng.getrandbits(8*w)
                    self.assertEqual(inverse(perm(x,w,m),w,m),x)
    def test_paired_each_shear(self):
        rng=random.Random(828)
        for w in (2,32,64,128):
            for i in range(8):
                for h in (0,1):
                    t=tuple(rng.getrandbits(w) for _ in range(4)); s=tuple(rng.getrandbits(w) for _ in range(4))
                    d=tuple(x^y^constant(w,i,h,j,'target') for j,(x,y) in enumerate(zip(t,shear(t,s,w,i,h,'paired'))))
                    self.assertEqual(d[0]^d[1]^d[2]^d[3],0)
    def test_rotated_each_shear(self):
        rng=random.Random(829)
        for w in (2,32,64,128):
            for i in range(8):
                for h in (0,1):
                    t=tuple(rng.getrandbits(w) for _ in range(4)); s=tuple(rng.getrandbits(w) for _ in range(4))
                    d=tuple(x^y^constant(w,i,h,j,'target') for j,(x,y) in enumerate(zip(t,shear(t,s,w,i,h,'rotated'))))
                    self.assertEqual((d[0]^d[1]^d[2]^d[3]).bit_count()%2,0)
    def test_rank_primitive(self):
        p={}
        self.assertTrue(insertion(p,0b110)); self.assertTrue(insertion(p,0b011)); self.assertFalse(insertion(p,0b101)); self.assertTrue(insertion(p,0b001))
    def test_raw_certificates(self):
        raw=json.loads(Path(__file__).with_name('raw.json').read_text())
        for row in raw['rank']:
            w=row['word_bits']; m=row['mode']; base=perm(0,w,m); p={}
            self.assertEqual(base,int(row['offset'],16))
            for x in map(lambda s:int(s,16),row['rank_witness_inputs']):
                self.assertTrue(insertion(p,perm(x,w,m)^x^base))
            self.assertEqual(len(p),row['rank'])
            self.assertEqual(row['inverse_ok'],row['checked'])
            if m=='paired':
                self.assertEqual(row['xor_matches'],row['checked'])
                self.assertLessEqual(row['rank'],6*w)
            elif m=='rotated':
                self.assertEqual(row['parity_matches'],row['checked'])
                self.assertLessEqual(row['rank'],8*w-2)
    def test_explicit_affine_invariants(self):
        rng=random.Random(831)
        for w in (1,2,5,8,32,64,128):
            for m in ('paired','rotated'):
                masks=invariant_masks(w,m); basis={}
                for mask in masks: self.assertTrue(insertion(basis,mask))
                self.assertEqual(len(masks),2*(w if m=='paired' else math.gcd(w,4)))
                base=perm(0,w,m)
                for _ in range(32):
                    x=rng.getrandbits(8*w); d=perm(x,w,m)^x^base
                    self.assertTrue(all((d&mask).bit_count()%2==0 for mask in masks))
    def test_exact_full_width_certificate(self):
        raw=json.loads(Path(__file__).with_name('raw.json').read_text())
        for row in raw['rank']:
            if row['width']<256: continue
            self.assertEqual(row['rank']+len(invariant_masks(row['word_bits'],row['mode'])),row['width'])
    def test_locality(self):
        rng=random.Random(832)
        for w in (32,64,128):
            for m in MODES:
                for rounds in (1,2,4,8):
                    for _ in range(8):
                        x=rng.getrandbits(8*w); bit=rng.randrange(8*w)
                        d=perm(x,w,m,rounds)^perm(x^(1<<bit),w,m,rounds)
                        self.assertEqual(d & ~locality_mask(w,bit,rounds,m),0)
        raw=json.loads(Path(__file__).with_name('raw.json').read_text())
        self.assertTrue(all(r['locality_violations']==0 for r in raw['diffusion']))
    def test_small_exhaustive_rank(self):
        for m in MODES:
            r=measure_rank(1,m,range(256))
            self.assertEqual(r['inverse_ok'],256)
            if m!='asymmetric': self.assertLessEqual(r['rank'],6)

if __name__=='__main__': unittest.main()
