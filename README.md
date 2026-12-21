# Vynalth Quantum Cryptography (VQC)

Independent Mathematical Foundation — VQC-003, research only.

VQC is an exploratory cryptography research initiative by Vynalth AI. Its aim is to investigate mathematical problems and cryptographic primitives resistant to classical and quantum attacks, with efficient implementation and public scrutiny.

| Track | Objective |
| --- | --- |
| VQC-MATH | Investigate independent computational hardness assumptions |
| VQC-KEM | Key encapsulation and establishment |
| VQC-PKE | Public-key encryption with authenticated ciphertexts |
| VQC-SIG | Reusable post-quantum digital signatures |
| VQC-HASH | Independent mathematical transformations and hash functions |
| VQC-QTEST | Classical and quantum resource analysis |

## Status: EXPERIMENTAL / NO-GO

No VQC candidate is approved for production or claimed to be quantum-secure. The R1NP candidate reduces to rank-one-constrained noisy parity and is not established as a novel hardness assumption. Small instances were recovered in experiments. ARX128 is a deliberately small experimental permutation/sponge, not a secure hash. Existing NIST-standard primitives are controls, not VQC inventions. No absolute security claim is made.

Public specifications, reproducibility, negative results, assumptions and independent cryptanalysis are required. Never use these prototypes for credentials, communications, or real secrets. No deployment or paid infrastructure is authorized.

## Research roadmap

1. Define precise search and decisional problems and relate them to existing literature.
2. Investigate algebraic, statistical, classical and quantum attacks.
3. Develop formal reductions for KEM/PKE (IND-CCA), signatures (EUF-CMA), and hash security.
4. Reproduce experiments, evaluate resource costs and low-power performance.
5. Publish independently reviewed specifications before considering release.

See [research notes](research/VQC-003.md). Standards for comparison: [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final).

No software license has been selected yet; public visibility does not itself grant a license.

## Latest research checkpoint — VQC-006 R127

[Research update through R127](research/VQC-Research-Update-2026-12-21.md). Bounded quorum model; safety assertions held under assumptions, but liveness remains unresolved. [Historical R66 update](research/VQC-006-R66.md). Research GO / **PRODUCTION NO-GO**. Original primitive security remains unproven. Earlier tracks and negative findings remain applicable.
