# R04 independent-review handoff (internal preparation only)

No independent person or institution has reviewed or signed this work. No standards submission or certification. The authorship of the local experiment is not proof of novelty. Scope is fixed by the exact Git subtree IDs in README and the accompanying manifest. Reviewers should rerun drivers and check proof assumptions rather than count passing assertions as security evidence.

| Gate | Evidence | Disposition |
|---|---|---|
| Mathematical definition / exact ensembles | README, coupled_mq.py | Defined toy; no independent hard problem |
| Trapdoor advantage | Private algebraic decoder vs public subset control | Demonstrated for insecure RS toy only; no admission |
| Invariant subspace leakage | 11 recovered OV spaces, 176 fresh message preimages | REJECT balanced OV control |
| Public code structure | Exact rank-9 Schur square; all public toy decodings recover | REJECT RS control |
| Full 8-round restricted algebraic analysis | Four exact restricted truth tables and ANF histograms | SCREEN ONLY; no full-round security bound |
| Stateful and stateless signing | R01/R02 historical rollback issue and R04 toy preimages | NO-GO for VQC-authored signature |
| Quantum resources | Reversible predicate, measured logical counts | MODEL ONLY; no physical or best-attack estimate |
| KEM / PKE CCA proof | None for R04 toy | BLOCKED |
| EUF-CMA proof | None for R04 toy | BLOCKED |
| Constant time, entropy, failure handling | Not established | BLOCKED |
| Public test vectors and reproducible evidence | Deterministic seeded files, tests, manifest | Internal evidence only |
| Independent prior-art, proof and implementation review | Not performed | BLOCKED |
| Formal external standards process | No submission, eligible candidate or official decision | BLOCKED |

Review requests: verify polar-form invariant proof, characteristic-two affine-coset identity, decoder polynomial bounds, Schur-square rank, Mobius transform bit ordering and all basis-state cleanup. Verify raw counts against code, and disclose conflicting interests. In particular check the one failed OV recovery, the limited random controls, 16-variable restriction vs full input degree, tiny digest collisions, and the absence of security reductions. No recommendation to deploy. Do not treat any externally recognized constituent (e.g. SHA-256) as certification of the composed toy. No real credentials or production data should be supplied to reviewers.

Next acceptance target: a materially different candidate family with explicit average-case distribution, public and trapdoor operations and independently reviewed assumptions; reject if an equivalent-key or public structural attack invalidates the premise. Extend full-hash analyses to higher-order/multi-direction subspaces, differential and linear hull searches and sponge-specific tests with clearly bounded claims. For QTEST, compare to best documented classical attacks and state exact circuit/resource assumptions. No admission merely because screening failed to find a weakness.
