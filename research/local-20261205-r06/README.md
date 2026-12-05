# VQC-005 local R06: growing bent-gate / quadratic-lift screening

2026-12-05 MYT. Research only; synthetic data; no secure primitive. R01-R05 ZIPs were recovered, extracted separately and their SHA-256 manifests verified. R01's public-mask projection theorem and the original checkpoint's noiseless fixed-gate lift are prior evidence. This round extends the screen to a *growing* maximally nonlinear quadratic gate, gives an exact rank-character identity and finite-sample rank bound, and quantifies the loss from noise and nonuniform rows. It does not claim original discovery of bent functions, linearization, Fourier inversion or Gaussian elimination. Original public baseline `cf619691265dedfc8ce26e8b10cedc16e6cb5f6d`, private baseline `2f6dc78d1b4e5d1c9ac0c16b2d6c802a8aed97b5`, earlier read-only private checkpoint `34b499ffcf4e3d199952e043439b93be4e12d398`. No full checkout is mounted; no network writes, no paid service, no production key. Other five tracks unchanged.

## Candidate distribution and prior-screen connection

Over F2 take nonzero secret s of length n, independent uniform public n-bit vectors a_i,b_i,c (i=1..k), independent Bernoulli(eta) noise e, and label

`y = <c,s> XOR sum_i (<a_i,s> AND <b_i,s>) XOR e`.

Search: recover s. Planted decision: distinguish this distribution from the same public vectors with independent fair labels. The gate f(z)=sum_i z_(2i) z_(2i+1) is the standard inner-product bent function on 2k bits. Each two-bit block has normalized Walsh magnitude 1/2, so tensor factorization gives magnitude 2^-k for every mask. R01's marginal projection becomes LPN with bias `(1-2*eta)*2^-k` (signed expectation, not half the expectation). Its particular Hoeffding sample sufficient bound scales by 4^k relative to an unattenuated bias, not a lower bound on all attacks. At k=16 the coefficient magnitude is 1/65536. This motivates screening whether the low Walsh magnitude actually blocks simpler algebraic recovery.

## Exact algebraic identity and rank theorem

Let D=n(n+1)/2 and x(s)=(s_i, s_i s_j for i<j). Each record is an exact noisy linear equation `<R,x(s)> = y XOR e`, with R_i=c_i+sum_l a_li b_li and R_ij=sum_l(a_li b_lj+a_lj b_li). For any dual vector v in F2^D define the symmetric n-by-n matrix M(v) with diagonal v_i and off-diagonal v_ij. Then `<R,v>=<c,v_diag>+sum_l a_l^T M(v) b_l`. Averaging (-1)^(a^T M b) over a first gives the indicator M b=0, so its expectation over b equals 2^(-rank M). Independence yields:

* If v_diag != 0, E[(-1)^<R,v>]=0 because c is uniform independent.
* If v_diag = 0, E[(-1)^<R,v>]=2^(-k rank(M(v))).

For nonzero v with zero diagonal, M is a nonzero alternating matrix, with rank at least two (a nonzero off-diagonal entry produces an invertible 2-by-2 minor). Consequently every nonzero v has Pr[<R,v>=0] <= p_k=(1+2^(-2k))/2. With m independent rows, rank deficiency implies some nonzero v in the kernel. Union bound: `Pr[rank < D] <= min(1,(2^D-1)*p_k^m)`. Hence sufficient m is the ceiling of `(D ln 2 + ln(1/epsilon))/(-ln p_k)` to make deficiency at most epsilon. Example n=64,k=16,D=2080, epsilon=2^-32: m=2113 suffices under the stated distribution. Noiseless recovery by GF2 elimination uses polynomial work in n,k (naive elimination O(m D^2) bit operations, plus coefficient generation); reading the diagonal variables yields s. This is a bound for the synthetic model, not a security parameter for any deployed algorithm. Increasing k alone does not increase its algebraic degree.

## Nonuniformity warning and exact distribution

Uniform diagonal follows from adding independent c. The off-diagonal vector represents A=sum_i(a_i b_i^T+b_i a_i^T), with zero diagonal. Each summand has rank at most 2, so rank A <= 2k. For k<n/2 and even n, the event that a uniformly sampled alternating matrix is nonsingular has probability product over j=1..n/2 of (1-2^(-(2j-1))). Proof sketch: its first column is nonzero with probability 1-2^(-(n-1)); conditional on that column, choose a basis pairing the first basis vector with a vector having pairing one, then eliminate their interactions with remaining coordinates. The remaining alternating Schur complement is uniform (conditional on fixed cross entries, its independent upper triangle has only a fixed translation). Recursion gives the product. The candidate's probability of this event is zero by the rank support bound. At n=64,k=16, this implies TV distance from a fully uniform lifted row at least about 0.4194, despite tiny single-character correlations. Thus neither a near-zero character nor full sampled rank proves uniform LPN row distribution.

For q=n(n-1)/2 and any off-diagonal dual mask, the characteristic function is 2^(-k rank(M)); inverse Walsh-Hadamard transform gives the exact distribution. The supplied code computes exact rational TV for n=3,4,5, k=1,2,3,4,8; test independently enumerates all 256 pairs for n=4 and XOR-convolves their distribution for k=1,2,3. Parseval plus Cauchy-Schwarz also gives TV <= (1/2)*sqrt((2^q-1)*2^(-4k)), capped at one; this bound need not be useful for large n. Even if rows were uniform, the lifted secret is restricted to the rank-one Veronese image. No reverse reduction from ordinary LPN or matching hardness distribution has been established.

Exact TV examples (n=5): k=1 0.84765625, k=2 0.25164794921875, k=4 0.01650404930114746, k=8 0.00006467025013989769. These are small-dimension exact calculations, not extrapolated to n=64.

## Actual tests and experiments

Standard Python, deterministic seed 2026120506. For n=8,16,32,64 and k=1,4,8,16, three trials each: 48/48 noiseless full-lift recoveries, 33,426 rows generated and individually checked against the true lift. Maximum excess above D to first full rank was 6. At n=64, k=16, three runs reached full rank with 2083,2083,2081 rows. The largest dimensions are 2080 linearized variables; no real key or actual cryptographic system is involved. The raw JSON contains every trial's parameter and aggregate result, not a transcript of every row; the deterministic generator recreates all rows.

Noise experiment: select the first full-rank basis solely by its coefficients, ignoring dependent equations and their labels. The resulting linear system recovers the exact lift iff the D selected independent noise bits are all zero; this follows from invertibility, and is asserted on every trial. Conditional on the public basis selection, the probability is exactly `(1-eta)^D`. This is not a noise-tolerant attack; corrupted dependent rows are discarded deliberately and no decoding algorithm is claimed. 768 trials (n=6,10; k=1,8; eta=1%,5%,10%; 64 per cell), aggregated across the two k values:

| n | eta | recovered / 128 | predicted probability |
|---:|---:|---:|---:|
| 6 | 1% | 102 | .809728 |
| 6 | 5% | 52 | .340562 |
| 6 | 10% | 9 | .109419 |
| 10 | 1% | 75 | .575355 |
| 10 | 5% | 6 | .059539 |
| 10 | 10% | 0 | .003043 |

No incorrect solution in these sampled runs was itself a consistent lift, but that observation is not a theorem. All 768 trials checked the exact recovery/error equivalence. Ten unit tests cover exhaustive small lift identities, the dual Fourier identity, uniform diagonal, even alternating rank, bent spectra, rank support, independent exact TV check, clean recovery, noisy basis equivalence and inconsistent equation detection. The entire seeded raw JSON was byte-identical on rerun.

## Disposition

Reject growing quadratic bent gates as evidence of a new independent hard problem or noiseless hardness; keep the noisy distribution as a comparison. The full noisy search/decision problem remains unclassified. No general noisy polynomial-time attack, novel hard problem, independent hardness reduction, KEM, signature, hash, PKE or quantum hardware result. Existing literature uses Fourier analysis and bent functions (background: Ryan O'Donnell, Analysis of Boolean Functions, https://arxiv.org/abs/2105.10386); linearization is established algebraic technique. This report is a specific derivation and reproduction package, not a comprehensive literature novelty survey or independent cryptanalytic review. Research GO for next falsifiable candidates; Production NO-GO.

## Reproduction

From this directory:

```
sha256sum -c SHA256SUMS
python -B test_bent_lift.py
python -B bent_lift.py > /tmp/r06-reproduced.json
cmp raw.json /tmp/r06-reproduced.json
```

Python version and test output in execution.txt. SHA-256 establishes file consistency, not signer authenticity. Additive patch prepared and tested only in an isolated local Git worktree; not full repository integration.
