# VQC research update — 2026-12-21

**RESEARCH GO / PRODUCTION NO-GO.** R127 is a bounded abstract two-slot state model, not a cryptographic or distributed implementation. Standard algorithms are controls, not VQC inventions.

- R127: 8,074 reachable states, 18,289 transition instances, 64 quorum/fault combinations; modeled safety assertions held. **66 nonterminal deadlocks** demonstrate a liveness limitation. In 1,024 availability cases, only 44 permit honest-only quorum progress; structural counts, not probabilities.
- Prior R126 implementation regression: 13/13, reported exit 0; this does not validate the new abstract model implementation or real distributed behavior.
- Embedded laboratory: reported host KATs include 3,805 hash cases, 4 Ed25519 cases, 15 SLH-DSA and 30 selected ML-KEM/ML-DSA cases. Six PQ profiles cross-compiled but were not linked into delivered UF2s. Not certification or on-device PQ validation.
- Prior HW-002: reported 145/145 on each RP2040 and RP2350. HW-003 reported 304 valid UART frames and 304 corrupted frames rejected. HW-004 host simulation reported 100,000/100,000 scheduling cases; distinguish simulation, physical tests, and later display milestones from security verification.

Pending: certified view changes, delayed/reordered network messages, durable independent quorum state and rollback, actual on-device PQC stack/RAM/flash/timing validation, independent cryptanalysis and formal approval. No real secrets, deployment, certification, or production claims. This update summarizes archived evidence, not newly run hardware or cryptographic tests.
