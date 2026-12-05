# VQC-006 R02 | External review readiness dossier (NOT AN AUDIT)

Status: prepared for an independent academic reviewer. No reviewer commissioned, no outside signature, no NIST/ISO submission or approval. Do not label this an independent audit. VQC-006 R01/R02 are experiments, and this package knowingly contains broken toy algorithms.

## Scope and reviewer procedure

1. Authenticate repository source and compare the R01 tree to the recorded subtree ID. Review R02 SHA256SUMS, raw JSON, scripts and execution log; hashes alone do not prove security. Obtain a separate authenticated snapshot before assessing any GitHub branch.
2. Reproduce using `sh reproduce.sh` in a new environment and retain the actual environment and outputs. Inspect the source before executing; use only synthetic keys and disposable directories.
3. Independently examine the noise-operator argument (rho strictly positive, balanced h, full pointwise constraints); try to extend or refute the boundary under multi-sample or adaptive models. Verify related literature and originality; no novelty assertion.
4. Re-derive the two- and three-round integral invariants from the R01 permutation. Analyze higher-round differential and linear hulls, integral trails, invariants, algebraic degree, sponge domain separation, capacity and generic security models. Do not infer a security level from state size or avalanche.
5. Validate the toy code keygen, error weight, distance, decapsulation and public enumeration. Confirm its rejection, not safety. Review KEM failure behavior, secret independence, ciphertext binding, side channels and the formal IND-CCA game for any future candidate. Require a non-toy code provider before making comparison claims.
6. Review strict signature encoding, key pinning, suite/epoch binding and fresh-message EUF-CMA reduction. Independently test malformed inputs, alternate key encodings, replay semantics and key substitution. For stateful experiments, require genuinely separate custody of monotonic state and failure/recovery tests, including correlated rollback; no claim of distributed consensus.
7. Validate quantum reversible circuit, ancilla clearing, compute/uncompute and diffuser phase; evaluate alternative classical decoders and quantum search domains, circuit optimizations, error-correction and physical layout assumptions. No claim of a measured quantum attack runtime.

## Findings register

| ID | Finding | Disposition |
|---|---|---|
| M-01 | No independent average-case hardness established. One-shot simulator bound does not rule out other reductions. | OPEN, no candidate admission |
| H-01 | Exact reduced-round integral distinguisher at 2/3 rounds. | Reject reduced rounds; full design unadmitted |
| H-02 | Full sponge differential/linear/algebraic/quantum security unknown. | OPEN |
| K-01 | Toy BCH public search recovers every valid key. | REJECTED candidate |
| K-02 | No independent secure VQC KEM; no HQC execution or complete IND-CCA/QROM proof. | OPEN |
| S-01 | Standard stateless AND reference has strict local schema only. | Reference only; no certification |
| S-02 | Both signing-state databases can be rolled back; OTS reuse permits forgery in toy. | BLOCK production, require independent monotonic custody |
| S-03 | No original reusable secure trapdoor signature or complete quantum unforgeability proof. | OPEN |
| Q-01 | Exact logical resource counts are for a small reversible control; no physical compilation. | OPEN full candidate assessment |
| G-01 | No independent audit, conformance lab or approved standard. | BLOCK production |

## Standards preparation matrix

Official references checked 2026-12-05:
- NIST PQC project, https://csrc.nist.gov/Projects/Post-Quantum-Cryptography : FIPS 203/204/205 are published; HQC and Falcon have ongoing standardization.
- NIST PQC standardization process, https://csrc.nist.gov/Projects/post-quantum-cryptography/post-quantum-cryptography-standardization : HQC selected 2025-03-11; no claim that VQC is in this process.
- NIST SP 800-227 final (2025-09-18), https://csrc.nist.gov/pubs/sp/800/227/final : reference for KEM use and security expectations.
- NIST historical submission specifications, https://csrc.nist.gov/Projects/Post-Quantum-Cryptography/Post-Quantum-Cryptography-Standardization/Submission-Requirements/Algo-Specs-%28PQC%29 : use as readiness rubric only. These historical rules do not indicate a presently open submission window.
- NIST historical minimum acceptability, https://csrc.nist.gov/projects/post-quantum-cryptography/post-quantum-cryptography-standardization/minimum-acceptability-requirements : original deadline 2017-11-30; no right to nominate a new candidate now implied.
- Additional signatures round 3, https://csrc.nist.gov/projects/pqc-dig-sig/round-3-additional-signatures : review concerns existing admitted candidates, not an admission route for VQC.

| Requirement | Status / evidence |
|---|---|
| Written algorithms, notation, parameters and rationale | PARTIAL: research specs in README and R01, no accepted secure design |
| Reference implementation | PARTIAL: Python research sources, toy and standard controls; no stable production primitive |
| Known-answer test values | PARTIAL: deterministic experimental hash vectors and raw test records, not ACVP/CAVP vectors |
| Performance/memory on specified reference platform | MISSING: no independent benchmark for a candidate |
| Claimed classical/quantum security strength | NOT CLAIMED: no defensible parameter security target yet |
| Cryptanalysis and reduction evidence | PARTIAL: explicit conditional proofs and counterexamples, not comprehensive |
| Optimized constant-time implementation / side-channel testing | MISSING |
| Independent reproductions, review report and reviewer signature | NOT PERFORMED |
| IP/license and legal statements signed by authorized rights holders | NOT PROVIDED; do not sign or grant rights on anyone's behalf |
| External application / acceptance / standard | NOT SUBMITTED; not certified |

The historical NIST requirements are for public-key submissions and are not a standalone approval path for a custom hash. FIPS algorithm use does not establish module validation or certify this experimental composition. Separate protocol standards, validation and implementation review are needed. Do not submit the deliberately broken toy as a secure scheme. Seek academic review of the research findings first. The adult legal custodian and rights holders must approve any external submission or license commitment.

## Draft independent reviewer request (not sent)

We request an independent technical review of the specified VQC-006 research checkpoint, focusing on the stated mathematical boundaries, integral distinguishers, and reproducibility of synthetic counterexamples. The code is research-only and includes intentionally insecure controls. We do not claim a novel proven post-quantum primitive, a security category, or production readiness. Please report any incorrect assumptions, missing prior art, stronger attacks, reproducibility discrepancies and limitations, with reproducible evidence. A separate signed review report should specify the exact source commit, scope, environment, findings, and conflicts of interest. No approval is implied by receipt or review.

## Dependency and supply-chain scope

`environment.txt` records actual Python, cryptography, OpenSSL and SQLite versions. The standard library and these local dependencies are used; no downloaded packages or paid services this round. This is a direct dependency inventory, not a comprehensive SBOM, CVE scan, provenance attestation or software assurance certification. Review native provider implementations and build provenance separately before making implementation-security claims. All secrets are ephemeral or deliberately public synthetic values. No production data or customer endpoints are touched.
