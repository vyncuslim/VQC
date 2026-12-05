# VQC-005 local R02 — Wide-state ring-shear screening

2026-12-05 MYT. Research only; never use these experimental permutations for security. No remote writes, no paid resources, no production keys. Prior local R01 ZIP recovered and its five-file SHA-256 manifest verified. R01's Fourier/LPN findings are preserved, not rerun here. Read-only inspection of private checkpoint `34b499ffcf4e3d199952e043439b93be4e12d398`, `research/overnight-20261205/hash/HASH005-STUDY.md`, confirmed the previous Boolean Feistel toy rotation study. This additive patch targets genuinely wider states and different structural invariants, not a repeat of that experiment. Original repository baselines remain public `cf619691265dedfc8ce26e8b10cedc16e6cb5f6d`, private `2f6dc78d1b4e5d1c9ac0c16b2d6c802a8aed97b5`. The local work directory is not a full checkout of either repository.

## Candidate construction

State consists of two four-lane vectors A,B of w-bit words (b=8w bits). In each round first update A by XORing a function of B, then B by XORing a function of the updated A. In a shear, define F_j=f(S_j XOR k_j), with f(x)=(x AND rot_1(x)) XOR rot_2(x) XOR rot_3(x); all rotations are cyclic left shifts modulo w. k_j and c_j are public deterministic constants sampled from SHA-256 of the ASCII tag in source (SHA-256 is a constant generator only, not a VQC invention). For target T and source S, update T_j <- T_j XOR F_j XOR rot_d(F_(j+1 mod 4)) XOR c_j. In paired mode d=0; in rotated mode d=1. In asymmetric mode d=1 but the second contribution is omitted for j=0 in both shears. Each shear is self-inverse when its source is fixed. Invert by reversing rounds and applying B then A shear. This is a research comparison of familiar triangular/Feistel-style ideas, not a claim of mathematical novelty. There is no variable-length hash or sponge API in this patch.

## Exact affine-invariant certificate

For a linear mask m over four target lanes, the coefficient of F_j in its inner product with the shear's change is m_j XOR rot_(-d)(m_(j-1)). If these vanish, the change in the masked inner product is just the known constant contribution, irrespective of f and source constants. Therefore m_j=rot_(-jd)(m_0), with m_0 fixed by rot_(4d). The invariant subspace supplied by this construction has dimension gcd(w,4d) per half (with gcd(w,0)=w), or 2*gcd(w,4d) across both halves. These relations hold for any number of rounds and any source nonlinear function, as long as the contribution pattern is unchanged. The offset is computable from P(0). Distinct constant injection alone cannot fix the paired or rotated design. At the tested powers of two w>=32, paired mode has at least 2w affine invariants and rotated mode at least 8, not merely the two aggregate bit-parity invariants.

To certify exact dimensions for the eight-round permutations, let D(x)=P(x) XOR x XOR P(0). Every affine-invariant mask lies in the orthogonal complement of span{D(x)}. Row reduction on actual witness inputs supplies a lower bound on rank. When rank plus the proven invariant dimension equals b, equality follows without assuming representative random samples. For asymmetric mode a rank-b set of witnesses directly rules out any nonzero mask of this particular affine form. It does not rule out other linear approximations, differential trails, nonlinear invariants, reduced-round attacks or collisions. Raw JSON preserves an independent-input list for every rank certificate. Small w=1,2 has extra degeneracies and is not used to extrapolate dimensions.

| State bits | Paired rank / exact invariant dimension | Rotated rank / exact invariant dimension | Asymmetric rank / exact invariant dimension |
|---:|---:|---:|---:|
| 256 | 192 / 64 | 248 / 8 | 256 / 0 |
| 512 | 384 / 128 | 504 / 8 | 512 / 0 |
| 1024 | 768 / 256 | 1016 / 8 | 1024 / 0 |

All nine full-width certificates attain equality; no extrapolation to a different round count. Small exhaustive 8-bit ranks: 0,0,8. Sampled 16-bit ranks: 6,6,8; these are only lower bounds on rank. Across all sizes, 13,152 forward/inverse checks succeeded, including 11,904 at 256/512/1024 bits. The 8-bit permutation is exhaustively checked; larger widths are sampled, with invertibility also following algebraically.

## Full-width locality distinguisher

A single flipped bit at position p (in any lane) can only influence positions p through p+3 in the paired nonlinear contribution and p through p+4 in the rotated contribution. XOR/AND cannot move a difference outside the union of the operand supports. A shear can enlarge the forward position interval by at most 3 or 4, respectively. In r rounds there are 2r shears. Thus possible output bit positions in every lane belong to the cyclic interval p..p+6r (paired) or p..p+8r (rotated and asymmetric). This proof is independent of constants or data. At w=128, r=8, the paired support has at most 8*49=392 positions in the 1024-bit state; the other two modes have at most 8*65=520. At least 632 or 504 output positions, respectively, are provably unchanged for every one-bit input difference. For an ideal uniformly selected permutation and a fixed distinct input pair, the probability of a nonzero output XOR confined to a prescribed K-position set is (2^K-1)/(2^b-1). Here that is approximately 2^-632 or 2^-504. A two-query structural distinguisher of this particular eight-round permutation follows; this is not a collision attack on an instantiated hash and does not by itself imply an attack on every sponge using it.

Measured Hamming distance across 128 shared seeded bit flips per width/mode/round setting; mean/min/max at 1024 bits:

| Mode | Rounds | Mean | Min | Max |
|---|---:|---:|---:|---:|
| Paired | 8 | 144.39 | 119 | 169 |
| Rotated | 8 | 232.27 | 195 | 271 |
| Asymmetric | 8 | 116.15 | 40 | 209 |
| Asymmetric | 16 | 233.70 | 78 | 408 |
| Asymmetric | 32 | 314.46 | 110 | 546 |

For a uniform random permutation the expected distance of distinct outputs is b*2^(b-1)/(2^b-1), approximately b/2=512. All 5,376 sampled bit-flip checks across 256/512/1024 bits and round counts 1/2/4/8 (plus 16/32 for asymmetric) obeyed the proved locality bound. At 16 and 32 rounds the locality bound itself is trivial at these widths; the poor mean is descriptive evidence only, not a rigorous additional distinguisher estimate. A sample mean near 512 would not prove security either. This is a full-width permutation study, not full-width hash collision or preimage testing.

## Disposition and scope

REJECT paired and rotated (exact affine invariants, independent of rounds); REJECT the tested 8-round asymmetric design (rigorous locality distinguisher even though the affine screen passes). HOLD only as a negative control; 16/32-round asymmetric diffusion is still poor at 1024 bits. No admitted VQC hash. Do not infer a claimed sponge capacity from state width; even an ideal sponge's generic security argument requires the permutation model, not just large b or c. Reference: Keccak team's [sponge and duplex construction](https://keccak.team/sponge_duplex.html) and [design and security rationale](https://keccak.team/keccak_strengths.html). These references inform the screening methodology, not a claim of novelty or security. Next design should use nonlocal bit mixing and explicitly screen update-network kernel and propagation radius before more expensive differential/linear tests.

Other five tracks: no new experiments this round; R01 math evidence and prior six-track checkpoint retained. No full-state differential/linear table, physical quantum resource estimate, new trapdoor, formal IND-CCA proof, production key or independent audit. No secure candidate approved. Research GO for rejection/screening; Production NO-GO.

## Reproduce

Python 3.13.5 standard library, seed 2026120502, no packages or external services. Run in this directory:

```sh
sha256sum -c SHA256SUMS
python3 -B ring_shear.py > reproduced.json
cmp raw.json reproduced.json
python3 -B -m unittest -v test_ring_shear.py
```

11/11 unit test methods passed, including rank certificates, proof-condition checks and locality checks; second complete seeded run was byte-identical. Exact measured raw counts and rank-witness inputs in raw.json; test log in execution.txt. Byte reproducibility applies to this runtime, not a promise for all future PRNG implementations. Timings are not a benchmark. SHA-256 manifests are integrity checks, not independent signatures. No remote GitHub operation other than read-only inspection occurred.
