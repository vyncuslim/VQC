import json,tempfile
from test_quorum import Lab,proposal,exhaustive
from quorum import *
from itertools import combinations
# Exhaust every pair of exact-size quorums and each exact-size restore set with actual local signed votes.
def run(n,q,f):
    qs=list(combinations(range(n),q)); rr=list(combinations(range(n),f)); cases=forks=0
    for a,b,r in __import__('itertools').product(qs,qs,rr):
        with tempfile.TemporaryDirectory() as d:
            l=Lab(d,n); p=proposal(); v=proposal(tag=b'B')
            assert verify_cert(l.keys,p,l.vote(p,a),q)
            for i in r:l.restore(i)
            got=verify_cert(l.keys,v,l.vote(v,b),q)
            assert got==(set(a)&set(b)<=set(r)); cases+=1; forks+=got
    expected=exhaustive(n,q,f); assert (cases,forks)==(expected['cases'],expected['possible_forks'])
    return {**expected,'actual_cases':cases,'actual_forks':forks}
if __name__=='__main__':print(json.dumps([run(*x) for x in [(3,2,0),(3,2,1),(4,3,0),(4,3,1),(4,3,2)]],indent=2))
