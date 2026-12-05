# VQC-005 R10 — logical scheduling and fault-tolerance sensitivity

Research only. Production NO-GO. Local synthetic MQ controls; no production keys, remote writes, purchase, or deployment. This round addresses R05's explicit missing logical scheduling and physical error-correction sensitivity, rather than introducing another primitive. The archived 08:00 bundle (65 manifest entries) and R09 (6 entries) were recovered and verified; prior-check.txt records all 71 checks. R05 is the direct input. Its 21 deterministic systems use seeds 120505, 120506, 120507. The real VQC and VQC-LAB worktrees were not present. The 08:00 read-only baseline metadata evidence is historical, not a new lookup; the initial 39 tests remain unrerun. Other tracks have no fresh experiments.

## Executed

Reconstruct both R05 direct and shared Grover iteration circuits from each of 21 systems. Expand each CCX using the exact 15-elementary-gate, 7-T/Td sequence in R05's unitary test. On the fixed gate order, assign every gate the earliest layer allowed by its wires. Record depth, nonempty T layers, maximum T width and T-width histogram. Assert that qubit, T and elementary counts agree with R05 for all 42 circuits. This schedule is exact for this dependency rule, not an optimized or hardware-routed schedule. T and Td are charged equally. No new unitary simulation or quantum hardware.

Evaluate 1,404 deterministic sensitivity scenarios: for n<=10 use R05's exhaustively measured solution multiplicity; for larger n use hypothetical M=1,4,16 (not measured). For each combination use p=0.0001,0.001,0.003 and F=1,4,16,64,256,1024 hypothetical factories. Known-M Grover iterations R=round(pi/(4 asin(sqrt(M/2^n)))-1/2), clipped at zero. This is an ideal known-M search; unknown M, algorithmic success probability, repetitions, and verification are not included in physical projections. Classical comparison is the mean rank of the first marked item under a uniform random ordering without replacement, (2^n+1)/(M+1), not a best known MQ solver or a wall-clock comparison.

## Explicit hardware-model assumptions

Each non-T layer costs one slot; a layer with w T/Td gates costs 5*ceil(w/F) slots, with barriers, no inter-layer buffering or pipelining, idealized synchronized supply. This is an arbitrary sensitivity model, not a published factory layout. Each factory is assigned 20 logical patches; every slot is d code cycles, each 1 microsecond. Two extra slots approximate initialization/readout; no physical routing, decoder, measurement latency, actual distillation protocol, connectivity, injection or feedforward schedule. All Q=q+20F patches exposed for C=d*(R*slots+2) cycles. Approximate per-patch-cycle logical error pL=0.1*(100p)^((d+1)/2); choose smallest odd d>=3 with Q*C*pL<=0.05. Bare rotated patch proxy Q*(2d^2-1) physical qubits. The other 0.05 budget gives required residual per-state error <=0.05/(R*T) if R*T>0; it is a target, not an achieved factory fidelity. The assumed 20-patch factory may not meet that target; these numbers are NOT executable hardware configurations, calibrated forecasts or rigorous upper/lower bounds. Union-bound reasoning is conditional on valid marginal logical-fault bounds and does not need independence; the empirical pL fit itself is not a certified bound. Real correlations, magic state failures, layout and hardware constraints can invalidate estimates. The 0.10 combined fault budget is separate from algorithmic failure. No claim about VQC security bits, Q-day, actual attacks or superiority to standardized algorithms.

References (read-only public literature): Webber et al., *The impact of hardware specifications on reaching quantum advantage in the fault tolerant regime*, https://doi.org/10.1116/5.0073075 (phenomenological surface-code scaling); Google Quantum AI, *Quantum error correction below the surface code threshold*, https://doi.org/10.1038/s41586-024-08449-y (rotated-patch count and approximate scaling). These motivate the model, not its arbitrary factory assumptions.

## Example n=m=64, seed 120505

| | Direct | Shared |
|---|---:|---:|
| Logical qubits | 191 | 2207 |
| T per iteration | 897750 | 29974 |
| Fixed-order elementary depth | 1280377 | 6633 |
| Nonempty T layers | 640640 | 3341 |
| Peak simultaneous T gates | 4 | 63 |

For hypothetical M=1,p=0.001 (3,373,259,426 Grover iterations), among six tested factory counts, the minimum modeled physical-qubit-cycle volume is direct F=4 and shared F=16. Direct d=41, 910831 patch-qubits, 16841.97 model years, 4.841e23 qubit-cycles, required magic residual <=1.6511e-17. Shared d=39, 7684607 patch-qubits, 97.954 model years, 2.375e22 qubit-cycles, required magic residual <=4.9451e-16. These are conditional sensitivity outputs only, not estimates of what real hardware can achieve. Increasing factories beyond the peak T width cannot reduce slots in this model, and can increase required distance and space-time volume. In particular shared F=64 has lower modeled time than F=16, but higher volume. The research decision is to retain multiple oracle constructions and compare logical counts AND space-time sensitivity; no candidate security admission.

## Reproduction

Extract ZIP with both R05 and R10 directories. From `research/local-20261205-r10` use `sha256sum -c SHA256SUMS`, `python -B fault_cost.py > rerun.json`, `cmp raw.json rerun.json`, `python -B -m unittest discover -v`. Requires Python 3 and NumPy (R05 import). Two complete model runs matched byte-for-byte; 10 new tests passed. The 42 circuits and 1,404 records are not 1,404 physical experiments; they are deterministic construction and arithmetic. The unit tests include assertions over the archived raw model data. R10's additive patch needs R05 already present; apply to the independent research tree only. No actual repository integration or remote changes. Research GO for screening only.
