import unittest,json
from pathlib import Path
from merkle_lamport import *
R=json.loads((Path(__file__).parent/'signature-raw.json').read_text())
class Tests(unittest.TestCase):
    def test_reproducible(self):self.assertEqual(experiment(),R)
    def test_full_signatures(self):self.assertEqual(len(R['signatures']),15);self.assertTrue(all(v for r in R['signatures'] for k,v in r.items() if k not in ('index','bytes')))
    def test_burn_and_limit(self):self.assertEqual([r['index'] for r in R['signatures']],list(range(7))+list(range(8,16)));self.assertTrue(R['exhaustion_rejected'])
    def test_rollback_forgery(self):self.assertTrue(R['toy_reuse']['same_index']);self.assertTrue(R['toy_reuse']['originals_valid']);self.assertTrue(R['toy_reuse']['attack']['forged'])
    def test_invalid(self):
        t=Tree(bytes(32),2,8);s=t.sign_leaf(0,b'c',b'm');self.assertFalse(verify(t.root,2,8,b'c',b'm',enc(9)+s[4:]));self.assertFalse(verify(t.root,2,8,b'c',b'm',s+b'x'))
if __name__=='__main__':unittest.main(verbosity=2)
