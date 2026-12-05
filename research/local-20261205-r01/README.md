# VQC-005 local R01: dense Fourier projection and noisy recovery

Research checkpoint, 2026-12-05 MYT. Synthetic data only, no new cryptographic primitive. Research GO for screening; Production NO-GO. No remote writes. Source checkout from previous execution was not present in the local container. Read-only references: public `cf619691265dedfc8ce26e8b10cedc16e6cb5f6d`; private original `2f6dc78d1b4e5d1c9ac0c16b2d6c802a8aed97b5`; inspected later private checkpoint `34b499ffcf4e3d199952e043439b93be4e12d398`, particularly `research/overnight-20261205/math/VQC-005-MATH.md`. The last checkpoint's BDPP marginal at effective noise 1/4+eta/2 is generalized below, rather than rerun unchanged. This is an additive local patch, not a change to either repository.

## General dense nonlinear gate with a linear mask

Let s be uniform in the nonzero vectors of F_2^n, a_1,...,a_k,c independent uniform vectors, e an independent Bernoulli(eta) bit (0 <= eta < 1/2), and f any public Boolean function on k bits. A sample consists of (a_1,...,a_k,c,y), where z_j=<a_j,s> and y=f(z) XOR <c,s> XOR e. All rows are independent conditional on s. Search: recover s; planted decision: distinguish from the same public vectors with independent fair labels. The gate f is fixed and publicly computable.

For mask t in F_2^k, define the normalized Walsh coefficient w_t = E_z[(-1)^(f(z) XOR <t,z>)]. Set c'=c XOR (XOR of a_j with t_j=1), and y'=y XOR 1[w_t<0]. The transform is invertible on the public vectors before dropping a, and c' is independent uniform conditional on every a. For each nonzero s, z is uniform. The residual y' XOR <c',s> is independent of c' and has mean sign (1-2 eta)|w_t|. Hence (c',y') is **exactly standard LPN** with effective noise eta_t=(1-(1-2 eta)|w_t|)/2, conditionally independent across rows. In the null case the projected labels remain independent fair bits. An LPN search/decision solver at eta_t therefore gives an algorithm for this dense family. This is an algorithmic reduction from the gate problem to LPN; it does not establish LPN hardness in the reverse direction. When w_t=0 the projection is uninformative; choose the largest absolute coefficient. Parseval gives sum_t w_t^2=1 and max_t |w_t| >= 2^(-k/2). Enumerating a truth table costs exponential time in k, so the argument is especially relevant to fixed, small k; it is not a practical bound for arbitrary growing gates. The nonzero-s condition is essential. No claim that the Walsh identity is original.

BDPP uses f(z)=z_0 AND z_1, w_0=1/2, recovering the old formula. The new example BALANCED3 uses f(z)=z_0 XOR (z_1 AND z_2), w_0=0, w_1=1/2. Simply discarding the nonlinear public vectors gives completely uninformative LPN noise 1/2, but replacing c by c XOR a_0 gives ordinary LPN at noise 1/4+eta/2. Therefore balancing the nonlinear predicate does not remove the reduction. More generally, all nonzero Walsh coefficients give corresponding projections. This is not a general efficient classical attack on LPN.

## Full-record maximum likelihood

For fixed distinct nonzero s,t over F_2, the pair (<c,s>,<c,t>) is uniform on F_2^2. Conditional on a and e, each wrong candidate agrees with the true label with probability 1/2; correct s agrees with probability 1-eta. The correct conditional likelihood for a known fixed noise rate is monotonic in agreement, so exhaustive maximum agreement is maximum likelihood over the specified nonzero prior. For m independent rows, delta=1/2-eta>0, threshold m(1/2+delta/2): Hoeffding bounds the correct-score lower tail and each wrong-score upper tail by exp(-m delta^2/2). Union bound gives failure (including ties) <= 2^n exp(-m delta^2/2); sufficient m >= 2(n ln 2+ln(1/epsilon))/delta^2. The analogous bound for the selected projection replaces delta with delta |w_t|. These are sufficient sample bounds, not lower bounds, and the exhaustive solver costs exponentially many candidates. A coefficient of magnitude 1/2 inflates this particular bound by a factor of four. It does not prove that practical attacks need precisely four times as many samples.

## Measured results

Python 3.13.5, standard library. Seed 2026120501. n in {6,10,14}; eta in {0.1,0.3}; m/n in {4,12,32}; 12 trials per cell; 432 planted trials total, 216 per predicate. Each compares full-record maximum agreement, unmodified c-only projection, and best Walsh projection on identical rows. Unique correct means the true secret is the only score maximizer. Ties or incorrect solutions are counted as failures. No selection on test results; all trials in raw.json.

| Gate | eta | m/n | Trials | Full | Raw c | Walsh |
|---|---:|---:|---:|---:|---:|---:|
| BDPP | .10 | 4 | 36 | 35 | 13 | 13 |
| BDPP | .10 | 12 | 36 | 36 | 32 | 32 |
| BDPP | .10 | 32 | 36 | 36 | 36 | 36 |
| BDPP | .30 | 4 | 36 | 6 | 2 | 2 |
| BDPP | .30 | 12 | 36 | 32 | 6 | 6 |
| BDPP | .30 | 32 | 36 | 35 | 16 | 16 |
| BALANCED3 | .10 | 4 | 36 | 35 | 0 | 7 |
| BALANCED3 | .10 | 12 | 36 | 36 | 0 | 31 |
| BALANCED3 | .10 | 32 | 36 | 36 | 0 | 36 |
| BALANCED3 | .30 | 4 | 36 | 3 | 0 | 1 |
| BALANCED3 | .30 | 12 | 36 | 32 | 0 | 8 |
| BALANCED3 | .30 | 32 | 36 | 36 | 1 | 25 |

These descriptive results show that information discarded by the projection matters at small sample sizes. The raw balanced projection is statistically independent of s, so its single success is consistent with guessing. No real keys, optimized LPN solver, quantum execution or asymptotic comparison was performed. The 8 tests include exact probability-mass checks across all 16 two-bit predicates, all 3 nonzero two-bit secrets, all four masks and three rational noise settings (576 configurations), exact checks for three selected three-bit predicates, Parseval over all 256 three-bit predicates, null projection, wrong-candidate fairness and scoring. All eight passed, and the entire seeded experiment was byte-identical on a second run.

Disposition: reject the balanced-gate modification as evidence of independent mathematical hardness; keep both predicates as controls. No secure candidate admitted. The general LPN projection is a screening theorem for the specified family only, not a proof that every nonlinear dense construction is insecure. Future work needs a genuinely different distribution and a matched-distribution hardness reduction, not just more complicated Boolean gates. Other five VQC tracks were not newly executed in this local checkpoint; their previous evidence remains unchanged. No total across possibly overlapping old test suites is asserted.

Adjacent literature: Blum, Kalai and Wasserman, *Noise-Tolerant Learning, the Parity Problem, and the Statistical Query Model* (JACM 2003, DOI 10.1145/792538.792543), https://arxiv.org/abs/cs/0010022; O'Donnell, *Analysis of Boolean Functions*, https://arxiv.org/abs/2105.10386. These are background, not independent review or exhaustive novelty search.

Reproduce from this directory:

```sh
python3 -B -m unittest -v test_dense_fourier.py
python3 -B dense_fourier.py > reproduced.json
cmp raw.json reproduced.json
sha256sum -c SHA256SUMS
```

The byte-identical check is for the same Python runtime. This implementation is experimental, non-constant-time, and unsuitable for production.
