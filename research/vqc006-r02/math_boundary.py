"""Exact one-shot independent-BSC simulator bounds; synthetic only."""
import itertools, json
from fractions import Fraction as F

def signbit(x): return 1-2*(x.bit_count()&1)
def walsh(h):
    n=len(h)
    if not n or n&(n-1): raise ValueError('power of two')
    return [F(sum(v*signbit(x&t) for x,v in enumerate(h)),n) for t in range(n)]
def inverse_response(h,rho):
    if not 0<rho<=1 or any(x not in (-1,1) for x in h): raise ValueError('input')
    w=walsh(h)
    g=[sum(w[t]*signbit(x&t)/rho**t.bit_count() for t in range(len(h))) for x in range(len(h))]
    bound=1/max(abs(v) for v in g)
    return bound,[bound*v for v in g]
def noise(h,rho):
    k=(len(h)-1).bit_length(); q=(1-rho)/2
    return [sum(v*(1-q)**(k-(x^y).bit_count())*q**((x^y).bit_count()) for y,v in enumerate(h)) for x in range(len(h))]
def experiment():
    rows=[]
    # All 70 balanced 3-input truth tables, five rational input correlations.
    for pos in itertools.combinations(range(8),4):
        h=[1 if i in pos else -1 for i in range(8)];w=walsh(h);deg=min(t.bit_count() for t in range(1,8) if w[t]);dictator=any(h==[sgn*signbit(x&(1<<j)) for x in range(8)] for j in range(3) for sgn in (-1,1))
        for rho in map(F,['1','4/5','3/5','2/5','1/5']):
            b,g=inverse_response(h,rho)
            assert all(-1<=v<=1 for v in g) and noise(g,rho)==[b*v for v in h]
            assert b<=rho**deg and (rho==1 or (b==rho)==dictator)
            rows.append({'positive':list(pos),'rho':str(rho),'bound':str(b),'min_degree':deg,'dictator':dictator})
    # Explicit 4-input correlation-immune degree-two example from prior R01.
    h=[(-1)**(((x&3).bit_count()&1)^int(x&12==12)) for x in range(16)]
    examples=[]
    for rho in map(F,['4/5','3/5','2/5','1/5']):
        b,g=inverse_response(h,rho);assert noise(g,rho)==[b*v for v in h];examples.append({'rho':str(rho),'lambda_max':str(b),'output_eta':str((1-b)/2)})
    return {'balanced_truth_tables':70,'exact_channels':len(rows),'rows':rows,'examples':examples}
if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,indent=2))
