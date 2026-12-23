# ConsensusFast quorum checks

This repository tests compact reporting rules for asynchronous agreement. It uses [yudduy's published protocol](https://github.com/Layr-Labs/consensus-fast-public/commit/4324f3d69b5fc155594e0782e3b9340a6e58491a) as the starting point and follows the [organizer's contract](https://github.com/Layr-Labs/consensus-fast-public/blob/4324f3d69b5fc155594e0782e3b9340a6e58491a/RULES.md). The design question is whether two authenticated reports can share the empty packet without losing the evidence that makes each decision safe.

## Findings

The independent Python model checks all 420 rules against the 21 assignments of two faults in a seven-participant committee. It also checks all 88,410 unordered rule pairs including the diagonal. For a pair that would certify different values, we need at least three incompatible participants or a conflict at an observer known to be honest. The baseline meets these finite checks.

Each of the 15 ways to combine two row symbols in column 6 fails that test when the other rules stay fixed. For example, identifying R12 and R01 leaves 110 incompatible rule pairs without enough independent evidence. All individual rules still meet the local tests. This counterexample concerns the proposed compression. It does not establish a failure of the original protocol.

## Reproduce

From a clean checkout of the pinned challenge, with this repository alongside it as `checks`, run `python3 ../checks/quorums.py`. It reads the finite table as text. The test is independent of Lean and does not certify an implementation.

For full development validation, use a non-root x86-64 Linux host with Docker and the [documented requirements](https://github.com/Layr-Labs/consensus-fast-public/blob/4324f3d69b5fc155594e0782e3b9340a6e58491a/docs/grader.md).

```sh
bash scripts/setup.sh
export PATH="$HOME/.elan/bin:$PATH"
python3 scripts/run.py --mode dev --work .work/public
python3 ../checks/report.py
```

The manual CI check uses this procedure with the public development profile. It verifies the certificate in the organizer's isolated containers before running 84 public placements. The report independently checks coverage and the weighted ceiling in nanoseconds. A local simulation measures a fixed cost model with ideal operations, a delivered-byte ledger and trusted compiler, simulator and scheduler. It does not measure production performance or establish concrete security. Only Yukon can issue an official score.

The checks reference the benchmark at a fixed public revision. No organizer sources or runner modifications are included here.

## Optional timing check

After a successful public run, `python3 ../checks/timing.py` replays the same public inputs under the organizer's simulator isolation. It checks the recorded provenance and the library before replay. It creates a separate diagnostic configuration in `.work/network` with the public trace observer enabled. It checks every latency against the public run, including initialization. The signed-off inputs and output under `.work/public` and the score remain unchanged.

The log contains timing and packet length summaries for public workloads. Each Packets record contains the scenario, placement index, last required commit time, decision times by node and transmissions through 105 ms. Each transmission lists nanoseconds, sender, payload length and the byte of a singleton control frame if present. Service records list the start, sender, enqueue time, delivered size and processing cost for messages at a receiver. They are limited to the first 32 messages for participants in executions within 12 microseconds of each scenario's maximum. These diagnostics test the model. The protocol cannot read them.
