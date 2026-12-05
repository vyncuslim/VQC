import itertools, json, unittest
from pathlib import Path
from combiner import *

class Tests(unittest.TestCase):
    def test_frame_roundtrip(self):
        for a,b in itertools.product((b'',b'a',b'ab',b'\0'),repeat=2): self.assertEqual(unframe(frame(a,b),2),(a,b))
    def test_frame_truncated(self):
        for x in (b'',b'\0',frame(b'a')[:-1]):
            with self.assertRaises(ValueError): unframe(x,1)
    def test_frame_trailing(self):
        with self.assertRaises(ValueError): unframe(frame(b'a')+b'\0',1)
    def test_weak_alias(self):
        self.assertEqual(weak_dec(b'\0'+bytes(32)),weak_dec(b'\1'+bytes(32)))
    def test_weak_malformed(self):
        for x in (bytes(32),b'\2'+bytes(32),bytes(34)):
            with self.assertRaises(ValueError): weak_dec(x)
    def test_xor_counterexample_both_orders(self):
        a,b=bytes(32),bytes([1])*32
        for k in ((a,b),(b,a)):
            self.assertEqual(combine('xor',k,(b'a',b'b'),(b'p',b'q')),combine('xor',k,(b'a',b'c'),(b'p',b'q')))
    def test_hash_counterexample(self):
        k=(bytes(32),bytes([1])*32)
        self.assertEqual(combine('hash_keys',k,(b'a',b'b'),(b'p',b'q')),combine('hash_keys',k,(b'a',b'c'),(b'p',b'q')))
    def test_bound_each_field(self):
        k=(bytes(32),bytes([1])*32); c=(b'a',b'b'); p=(b'p',b'q'); base=combine('bound',k,c,p)
        variants=[(k,(b'A',b'b'),p,{}),(k,(b'a',b'B'),p,{}),(k,c,(b'P',b'q'),{}),(k,c,(b'p',b'Q'),{}),(k,c,p,{'suite':b'alt'}),(k,c,p,{'context':b'alt'}),(k[::-1],c,p,{})]
        for a,b,d,kw in variants: self.assertNotEqual(base,combine('bound',a,b,d,**kw))
    def test_bound_stable(self):
        args=((bytes(32),bytes(32)),(b'a',b'b'),(b'p',b'q'))
        self.assertEqual(combine('bound',*args),combine('bound',*args))
    def test_wrong_mode(self):
        with self.assertRaises(ValueError): combine('invalid',(bytes(32),bytes(32)),(b'a',b'b'),(b'p',b'q'))
    def test_wrong_key_length(self):
        with self.assertRaises(ValueError): combine('bound',(b'a',bytes(32)),(b'a',b'b'),(b'p',b'q'))
    def test_framing_exhaustive(self):
        f=framing_trials(); self.assertEqual(f['pairs'],961); self.assertEqual(f['framed_unique'],961); self.assertLess(f['concat_unique'],961)
    def test_raw_kem(self):
        r=json.loads(Path('raw.json').read_text())['kem']; self.assertEqual(len(r),24)
        for row in r:
            self.assertTrue(row['roundtrip'] and row['distinct_tuple'] and row['weak_secret_unchanged'])
            self.assertEqual(row['ciphertext_bytes'],1088)
            for m,case in row['modes'].items():
                self.assertEqual(case['real_key_equal'],m!='bound'); self.assertFalse(case['random_control_equal'])
    def test_raw_signatures(self):
        r=json.loads(Path('raw.json').read_text())['signature']; self.assertEqual(len(r),32)
        for row in r:
            self.assertTrue(row['original_accept']); self.assertEqual(row['same_bytes'],row['mode']=='concat'); self.assertEqual(row['alternate_accept'],row['mode']=='concat')
if __name__=='__main__': unittest.main(verbosity=2)
