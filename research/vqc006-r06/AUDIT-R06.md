# VQC-006 R06 independent review handoff

This is an internal research handoff, not an independent audit, certification, or NIST submission. No reviewer signed this package. All data are synthetic. Do not deploy any candidate. Retain all earlier negative results. Public baseline 633db48, private 7e9179a, both R05 research branches; no main changes, no remote writes in R06.

| Gate | Evidence | Disposition |
|---|---|---|
| Baseline integrity | 83 manifest entries; five archived Git tree IDs | PASS (archive, not full checkout) |
| MATH | math_screen.py; math-raw.json; README proofs | reject exact parity/graph families; subset sum existing control only |
| HASH conformance | hash_ref.c; hash_crosscheck.py; hash-raw.json | PASS fixed experimental implementation crosschecks |
| HASH analysis | quadratic_screen.py; quadratic-raw.json | PASS three restricted exact rank certificates; full security blocked |
| HASH memory smoke | hash_smoke.c; sanitizer.txt | PASS exercised calls only; not full safety proof |
| KEM/PKE | trapdoor_control.py; trapdoor-raw.json | FAIL security admission (known-broken control) |
| SIG | few_time.py; sig-raw.json | FAIL security admission (toy public disclosures enable forgery) |
| QTEST | quantum_subset.py; q-raw.json | PASS specified clean logical basis oracle; physical and best-attack analyses incomplete |
| Reproduction | reproduce.sh, execution logs | 6/6 driver outputs identical; 99 tests pass |
| External review | no independent reviewer | BLOCKED |
| Production / standards | no admitted primitive or proof | NO-GO |

Independent reviewers should verify:
1. Fourier-inversion claim precisely requires all proper marginals uniform and all-false excluded. Check the even-arity complement ambiguity and that the separately supplied anchor is not counted as public recovery.
2. Check the universal modular family collision probability for arbitrary modulus, expectation vs probability, and statistical distance bounds; do not infer a computational indistinguishability proof.
3. Confirm graph-label propagation solves the explicit exact constraints, not approximate optimization. Account for inverse table preprocessing.
4. Rebuild C11 from source with OpenSSL EVP, inspect framing/padding, initialization, overflow and side-channel issues. Run crosschecks independently and on additional architectures if available. Static tables are not constant time.
5. Reconstruct all degree<=2 witness matrices and verify GF(2) ranks and identity control. No inference to unselected variables or general algebraic security. Check the transpose MDS active-box argument separately from probability multiplication.
6. Reproduce known-broken Merkle-Hellman and few-time subset controls; verify public solvers do not read private keys. Never assign security bits to these toys. Review actual proof obligations for IND-CPA, IND-CCA, EUF-CMA with future candidates.
7. Independently validate reversible modular addition, compute/uncompute, clean ancillas, logical counts, and compare with best known classical and quantum algorithms, not just Grover. No physical hardware claims.
8. Confirm raw files, seed provenance, source hash, reproducibility, dependency licenses and independent prior-art clearance before any public security assertion.

Required next gates: nontrivial candidate definition with plausible average-case hardness and no trivial public solver; formal reduction or explicitly justified assumption; complete construction, negative tests, optimized attack estimates; independent qualified review. A later production release must be separately authorized and pass substantially stronger security engineering and review. No remote submission or contact was performed.
