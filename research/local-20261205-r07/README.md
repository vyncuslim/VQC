# VQC-005 R07: tensor-axis substitution permutation screening

Research only, 2026-12-05 MYT. No remote write, production keys, paid resources or deployment. All six prior local ZIP manifests were verified on extraction. R02 ring-shear study is the direct predecessor: its 1024-bit asymmetric eight-round construction had a provable 520-position maximum support and poor measured diffusion. R07 tries nonlocal coordinate mixing instead. The actual VQC/VQC-LAB repository worktrees are not mounted; this additive patch is tested in a separate local tree only. Original baselines public `cf619691265dedfc8ce26e8b10cedc16e6cb5f6d`, private `2f6dc78d1b4e5d1c9ac0c16b2d6c802a8aed97b5`; previous private checkpoint `34b499ffcf4e3d199952e043439b93be4e12d398` was read in the preceding conversation, not fetched again here.

## Construction and prior art

A state contains N=2^k bits indexed by k-bit coordinates. Each layer XORs a public SHAKE256-derived mask, then applies a four-bit permutation in parallel to every group obtained by varying two specified index bits while fixing all others. The schedule uses disjoint index-bit pairs, then for odd k adds (k-1,0), and repeats. Inversion follows by reversing layers, applying inverse S-box and XORing the same mask. The candidate S-box is the first seeded shuffled permutation meeting maximum nontrivial DDT count <=4 and absolute Walsh coefficient <=8; found at trial 55. The comparison uses the published PRESENT S-box in the same tensor schedule, **not** the PRESENT cipher. Both S-boxes have exact DDT maximum 4 and absolute LAT maximum 8. The candidate has seven nonzero single-bit-to-single-bit DDT entries; the control has none. This is a research variant of known substitution-permutation networks, not a new established cryptographic family. SHAKE is only a public constant generator.

Reference: Bogdanov et al., PRESENT: An Ultra-Lightweight Block Cipher, CHES 2007, https://www.iacr.org/archive/ches2007/47270450/47270450.pdf (section 4.3 explicitly considers single-bit differential transitions). For generic sponge security versus structural permutation analysis see https://keccak.team/keccak_strengths.html. No variable-length hash or sponge is implemented; state width is not a security level or capacity claim.

## Exact support and one-sweep differential result

After r layers a single flipped bit can affect at most min(N,4^r) bits, since each active group has four outputs. For the first disjoint-axis layers the structural dependency cone has exactly 4^r positions (not a guarantee that each changes); the final overlapping pair for odd k expands it to N. Thus global connectivity is reached in four layers at 256 bits and five at 512/1024 bits. For 1024 bits, before five layers the old locality type of distinguisher still applies (at four layers only 256 positions can change). This is a dependency result, not proof of good diffusion.

For N=4^d, the first d layers vary fresh disjoint pairs. Fix the input XOR to bit index 0, target output XOR to bit N-1. A single-bit difference at every stage is necessary: a new group intersects the previous active coordinate subcube in exactly one bit, so distinct active bits enter distinct groups, and a bijective S-box cannot map a nonzero input difference to zero. The number of changed bits is consequently nondecreasing during this sweep. To reach the target, each local transition must be 1 -> 8 (in nibble notation). Under a uniformly random full input, before each layer the three other inputs in the active group are uniform independent of the previously touched coordinate block: earlier layers act separately and bijectively on these disjoint blocks, and constants are fixed. The prior transition event depends only on the touched blocks; the active input bit itself may be biased, but the local derivative for input difference 1 is unchanged when that active bit is flipped. Therefore the conditional probability of the required local transition is exactly DDT[1,8]/16 at each stage. For the candidate this is 1/4, so the full fixed differential has probability 4^(-d)=1/N, for any fixed masks in this first sweep. For the control the probability is zero. This argument does not cover later repeated axes or the overlapping 512-bit sweep.

At 16 bits exhaustive evaluation gives 4096/65536 for the candidate and 0/65536 for the control, agreeing with the formula. At 256 bits the prediction is 1/256, observed 59/16384 (expected 64); at 1024 bits prediction 1/1024, observed 13/16384 (expected 16). Control 0/16384 at both widths. Four paired seeded experiment sets use 65,536 evaluated input pairs total (32,768 input draws, reused across the two modes); no actual cryptographic secrets are involved. For an ideal uniform permutation the fixed distinct input pair has the specified nonzero XOR with probability 1/(2^N-1). The one-sweep candidate therefore has a strong structural differential. This is not an attack on full-round PRESENT or SHAKE, and does not establish a differential probability for 12 layers.

## Measurements

Across 42 settings (three full widths, two S-boxes, seven layer counts), 64 shared seeded input/bit pairs per setting: 2688 inverse checks and 2688 support checks passed. At 1024 bits the sample mean changed bits (64 pairs per setting):

| Layers | Candidate | PRESENT-box control | Structural support |
|---:|---:|---:|---:|
| 1 | 1.95 | 2.41 | 4 |
| 2 | 3.73 | 5.84 | 16 |
| 3 | 7.52 | 14.67 | 64 |
| 4 | 13.98 | 36.28 | 256 |
| 5 | 27.75 | 91.86 | 1024 |
| 8 | 157.16 | 433.58 | 1024 |
| 12 | 441.64 | 510.06 | 1024 |

Ideal permutation mean is approximately 512, not a security test. The candidate's weak diffusion survives well beyond global connectivity. At 16 bits, for each of eight configurations, the complete 65536-element permutation table was evaluated; 16 single-bit input DDT rows and 16 single-bit output Walsh columns (all input masks) were analyzed exactly. This is 128 rows and 128 columns total, not a full-state DDT/LAT for every mask. Largest count/absolute Walsh among examined rows/columns:

| Layers | Candidate DDT / LAT | Control DDT / LAT |
|---:|---:|---:|
| 1 | 16384 / 32768 | 16384 / 32768 |
| 2 | 4096 / 16384 | 1024 / 8192 |
| 4 | 750 / 11104 | 42 / 2800 |
| 8 | 16 / 2712 | 14 / 1224 |

The 8-bit-input/8-bit-output truncation toy at 4 layers had 328 collision pairs versus control 132; at 8 layers 145 versus 136. An independent random 8-bit function on 256 inputs would have expected 127.5 unordered colliding pairs (a uniform permutation's truncated outputs have a slightly different expectation). This is an exact toy enumeration, not a full-width hash collision test. At one layer the tested truncation is bijective, which is not evidence of security.

## Decision

Reject the seeded S-box candidate for the one-sweep design; do not admit the 12-layer variant merely because its average diffusion improves. The PRESENT-box comparison is a control only. Screening on DDT maximum and LAT maximum alone misses a known low-weight transition criterion. The one-sweep differential proof provides a direct rejection criterion before expensive wide-state testing. Retain the tensor network as a research comparison, not a secure primitive. Other five tracks unchanged. No novel hard problem, full differential/linear trail bound, collision-resistant hash, security reduction, independent audit or production approval. Research GO / Production NO-GO.

## Reproduce

Python 3.13.5, NumPy 2.3.5 already installed, no package downloads; seed 2026120507, path seeds recorded in raw.json. `sha256sum -c SHA256SUMS`; `python -B tensor_spn.py > reproduced.json`; `cmp raw.json reproduced.json`; `python -B -m unittest -v test_tensor_spn.py`. Two seeded executions produced byte-identical JSON. Eleven tests passed. The manifests are integrity checks, not an independent signature. Raw JSON stores exact counts, S-box tables, sampled weights and seeds, not every full input state (deterministically regenerated by source).
