"""Synthetic VQC-005 math follow-up. No secure primitive, keys or production use."""
import itertools
import json
import random
from collections import Counter

SEED = 2026120501

def parity(x):
    return x.bit_count() & 1


def walsh(f, k):
    assert len(f) == 1 << k
    return [sum(1 - 2 * (y ^ parity(z & mask)) for z, y in enumerate(f))
            for mask in range(1 << k)]


def project(row, mask, negate):
    a, c, y = row
    for j, v in enumerate(a):
        if mask >> j & 1:
            c ^= v
    return c, y ^ negate


def exact_lpn_counts(n, k, f, s, mask, noise_numerator=1, noise_denominator=4):
    """Exact integer probability mass; noise weights sum to denominator."""
    coeff = walsh(f, k)[mask]
    negate = int(coeff < 0)
    counts = Counter()
    for public in itertools.product(range(1 << n), repeat=k+1):
        a, c = public[:-1], public[-1]
        z = sum(parity(v & s) << j for j, v in enumerate(a))
        y = f[z] ^ parity(c & s)
        for e, weight in [(0, noise_denominator-noise_numerator), (1, noise_numerator)]:
            cp, yp = project((a, c, y ^ e), mask, negate)
            counts[cp, yp ^ parity(cp & s)] += weight
    return counts


def bitwords(vectors, n):
    """Return the parity predictions of all secrets, packed across sample rows."""
    cols = [sum(((v >> j) & 1) << i for i, v in enumerate(vectors)) for j in range(n)]
    words = [0] * (1 << n)
    for s in range(1, 1 << n):
        lsb = s & -s
        words[s] = words[s ^ lsb] ^ cols[lsb.bit_length()-1]
    return words


def find_max(predictions, labels):
    # The observed label word can be zero; use an unbounded initial score.
    low = float('inf')
    winners = []
    for s in range(1, len(predictions)):
        err = (predictions[s] ^ labels).bit_count()
        if err < low:
            low, winners = err, [s]
        elif err == low:
            winners.append(s)
    return low, winners


def trial(n, m, noise, kind, rng):
    k = 2 if kind == 'BDPP' else 3
    f = [((z & 1) & ((z >> 1) & 1)) if kind == 'BDPP'
         else (z & 1) ^ (((z >> 1) & 1) & ((z >> 2) & 1))
         for z in range(1 << k)]
    co = walsh(f, k)
    mask = max(range(1 << k), key=lambda j: abs(co[j]))
    negate = int(co[mask] < 0)
    s = rng.randrange(1, 1 << n)
    rows = []
    for _ in range(m):
        a = tuple(rng.getrandbits(n) for _ in range(k)); c = rng.getrandbits(n)
        z = sum(parity(v & s) << j for j, v in enumerate(a))
        y = f[z] ^ parity(c & s) ^ int(rng.random() < noise)
        rows.append((a, c, y))
    full_y = sum(y << i for i, (_, _, y) in enumerate(rows))
    a_words = [bitwords([a[j] for a, _, _ in rows], n) for j in range(k)]
    c_words = bitwords([c for _, c, _ in rows], n)
    all_pred = [c ^ (a_words[0][i] & a_words[1][i] if k == 2 else a_words[0][i] ^ (a_words[1][i] & a_words[2][i]))
                for i, c in enumerate(c_words)]
    p_rows = [project(row, mask, negate) for row in rows]
    p_y = sum(y << i for i, (_, y) in enumerate(p_rows))
    p_words = bitwords([c for c, _ in p_rows], n)
    methods = [('full', all_pred, full_y), ('raw_c', c_words, full_y), ('best_fourier', p_words, p_y)]
    result = {}
    for name, pred, y in methods:
        score, winners = find_max(pred, y)
        result[name] = {'unique_correct': winners == [s], 'true_in_max': s in winners,
                        'ties': len(winners), 'true_errors': (pred[s] ^ y).bit_count(), 'min_errors': score}
    return {'n':n,'m':m,'noise':noise,'kind':kind,'mask':mask,'coefficient':co[mask], 'results':result}


def run():
    rng = random.Random(SEED)
    records = [trial(n, n*ratio, noise, kind, rng)
               for kind in ('BDPP','BALANCED3') for n in (6,10,14)
               for noise in (0.1,0.3) for ratio in (4,12,32) for _ in range(12)]
    summary = {}
    for x in records:
        key = f"{x['kind']}/n{x['n']}/eta{x['noise']}/ratio{x['m']//x['n']}"
        acc = summary.setdefault(key, {'trials':0,'m':x['m'],'methods':{}})
        acc['trials'] += 1
        for name, res in x['results'].items():
            d = acc['methods'].setdefault(name, dict(unique_correct=0,true_in_max=0,true_errors=0))
            for k in d: d[k] += res[k]
    return {'seed':SEED,'trials':len(records),'summary':summary,'records':records}

if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
