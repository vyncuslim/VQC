# VQC-006 R05: independent review handoff

**Not an independent audit, certification, or standards submission.** The author of this research package prepared this checklist; no external party has signed or reviewed it. No security strength is assigned. All candidate structures are deliberately experimental and synthetic.

| Track | Evidence | Admission decision |
| --- | --- | --- |
| MATH | matrix_tensor.py / matrix-raw.json; exact linear system and tensor rearrangement | reject tested simultaneous conjugation and separable tensors; general noncommutative/tensor hardness remains open |
| HASH | hash_screen.py / hash-raw.json; rank-2048 certificate; selected masks/deltas | exact affine identities excluded for archived permutation; full security NOT established |
| KEM | public word basis recovery and private correctness | reject toy; no OW-CPA or IND-CCA candidate |
| SIG | signature_stateless.py / sig-raw.json; leaf exposure | reject finite random-leaf one-time wrapper; no EUF-CMA candidate |
| PKE | public challenge identification | reject toy even at IND-CPA; no CCA claim |
| QTEST | quantum_compare.py / q-raw.json | exact clean reversible toy predicate, no physical estimate or general quantum security |
| AUDIT | README, sources, tests, raw JSON, manifest, reproducibility | internal handoff ready; independent review pending |

Reviewer checklist:
1. Independently verify SHA256SUMS and recovered baseline Git tree IDs, then rerun all four R05 drivers in a clean environment and compare raw outputs. Review deterministic seed distributions and implementation assumptions.
2. Verify GF(2) equation bit ordering and rank/nullspace proof against direct matrix multiplication; confirm public KEM attack is solely public-data driven, not a key-generation side channel. Review the tensor reshape identity and limit claims to known separable coordinates.
3. Independently recompute rank 2048 using a distinct GF(2) elimination implementation. Check anchor and mask conventions; confirm only exact affine identities are excluded. Review statistical masks, deltas, ideal-reference thresholds and limitations; extend differential/linear hull, integral, algebraic, preimage and collision analyses before any admission.
4. Verify signature parser and leaf-use model; inspect reuse exposure, distinguish from a demonstrated full-size forgery. Check ideal occupancy assumptions and actual nonce-selection distribution; do not promote random leaf selection as a safe many-time scheme.
5. Independently validate reversible circuit truth table and clean scratch, then check resource model and compare to best classical/quantum algorithms. No physical resource or security bits claim.
6. Novelty search and external review of any future independent hardness hypothesis are mandatory; require exact parameter distributions, correctness, reduction or explicit assumptions, negative tests, side-channel analysis, security models, and externally reviewed specification before production. R05 does not satisfy these gates. No paid external review authorized or initiated.

Next experiment: prioritize a mathematically specified candidate where a secret trapdoor has an efficient algorithm but no public linear-span/centralizer/flattening reduction is known; make no originality claim until literature and independent reviewer checks. Continue full-round hash structural search separately. If no candidate survives, retain counterexamples and do not force a production release.
