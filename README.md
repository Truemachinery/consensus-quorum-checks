# ConsensusFast quorum checks

This repository tests compact reporting rules for asynchronous agreement. It uses [yudduy's published protocol](https://github.com/Layr-Labs/consensus-fast-public/commit/4324f3d69b5fc155594e0782e3b9340a6e58491a) as the starting point and follows the [organizer's contract](https://github.com/Layr-Labs/consensus-fast-public/blob/4324f3d69b5fc155594e0782e3b9340a6e58491a/RULES.md). The design question is whether two authenticated reports can share the empty packet without losing the evidence that makes each decision safe.

## Findings

The independent Python model checks all 420 rules against the 21 assignments of two faults in a seven-participant committee. It also checks all 88,410 unordered rule pairs including the diagonal. For a pair that would certify different values, we need at least three incompatible participants or a conflict at an observer known to be honest. The baseline meets these finite checks.

Each of the 15 ways to combine two row symbols in column 6 fails that test when the other rules stay fixed. For example, identifying R12 and R01 leaves 110 incompatible rule pairs without enough independent evidence. All individual rules still meet the local tests. This counterexample concerns the proposed compression. It does not establish a failure of the original protocol.

## Canonical report experiment

When the last participant first hears a single follower, can it send the same report as at an early local checkpoint? This choice names an existing five-member group. It preserves all message meanings and leaves the checks on the receiver unchanged. The hypothesis is that a shorter announcement may unblock the first acknowledgement sooner.

An independent projection test finds the exact same decision label for all 16 affected entries without a primary mark. Of the 97 affected entries with the mark, 35 replacements are individually compatible with all original entries and 62 fail that check. None of those 97 replacements is present verbatim. This is a reason to check for a performance regression. The implementation does not insert any of them or relax any check. A structural test alone cannot establish which entries are reached or whether the protocol completes.

## Early reserve votes

Participants 4 and 5 can already vote for participant 1 when its eligible advertisement comes first and a local checkpoint has arrived. In the early variant they vote as soon as that advertisement leads. Participant 2 retains its checkpoint requirement. The rule consumes only the eligible local prefix. It cannot tell whether another participant is faulty. The published primary path, all message meanings, the receiver criteria and the fallback are unchanged.

The reason to try this is queueing. In the [public control replay](https://github.com/Truemachinery/consensus-quorum-checks/actions/runs/51407832633), the reserve sometimes starts a 40,000 ns service at 101,318,640 ns and waits until 101,358,880 ns for the next message, a 240 ns gap. Sending earlier can close that gap even for a longer message. It might also increase queue contention or move a vote away from a later primary. The candidate must be tested across all behaviors.

## Reproduce

From a clean checkout of the pinned challenge, with this repository alongside it as `checks`, run `python3 ../checks/quorums.py`. It reads the finite table as text. The test is independent of Lean and does not certify an implementation.

For the unmodified baseline skip both edit scripts. For a candidate, run either the canonical pair shown below or just `python3 ../checks/early.py` in a fresh copy of the original challenge. For full development validation, use a non-root x86-64 Linux host with Docker and the [documented requirements](https://github.com/Layr-Labs/consensus-fast-public/blob/4324f3d69b5fc155594e0782e3b9340a6e58491a/docs/grader.md).

```sh
python3 ../checks/projections.py
python3 ../checks/canonical.py
bash scripts/setup.sh
export PATH="$HOME/.elan/bin:$PATH"
python3 scripts/run.py --mode dev --work .work/public
python3 ../checks/report.py
```

The manual CI check uses this procedure with the public development profile. It verifies the certificate in the organizer's isolated containers before running 84 public placements. The report independently checks coverage and the weighted ceiling in nanoseconds. A local simulation measures a fixed cost model with ideal operations, a delivered-byte ledger and trusted compiler, simulator and scheduler. It does not measure production performance or establish concrete security. Only Yukon can issue an official score.

The checks reference the benchmark at a fixed public revision. The edit script checks the digest of the pinned participant source and changes only the selected participant decision and its comment. The harness stays at the pinned revision.

## Optional timing check

After a successful public run, `python3 ../checks/timing.py` replays the same public inputs under the organizer's simulator isolation. It checks the recorded provenance and the library before replay. It creates a separate diagnostic configuration in `.work/network` with the public trace observer enabled. It checks every latency against the public run, including initialization. The signed-off inputs and output under `.work/public` and the score remain unchanged.

The log contains timing and packet length summaries for public workloads. Each Packets record contains the scenario, placement index, last required commit time, decision times by node and transmissions through 105 ms. Each transmission lists nanoseconds, sender, payload length and the byte of a singleton control frame if present. Service records list the start, sender, enqueue time, delivered size and processing cost for messages at a receiver. They are limited to the first 32 messages for participants in executions within 12 microseconds of each scenario's maximum. These diagnostics test the model. The protocol cannot read them.

## Sensitivity checks on other public inputs

The optional `python3 ../checks/timing.py --sensitivity` runs the timing replay and then a separate, unscored comparison. It uses the same four behaviors, 21 placements each, same verified library, isolation and costs, and validates all records using the organizer’s aggregator. Each of the 12 additional sets has 84 executions. A result on these inputs has no official standing.

Four direct simulator seeds (1003, 1183, 1246 and 1287) come from yudduy’s public discussion of [entry c000ed94](https://github.com/Layr-Labs/consensus-fast-public/commit/4324f3d69b5fc155594e0782e3b9340a6e58491a). They give examples of closely packed networks and were selected for that purpose by the earlier solver. Eight more public master seeds from 31001 through 31008 were fixed before this comparison and use the public scenario derivation. Report these two groups separately. The study is exploratory and small. It cannot predict a private run.

### Results for the first reserve policy

The [paired control](https://github.com/Truemachinery/consensus-quorum-checks/actions/runs/51411035959) and [earlier reserve votes](https://github.com/Truemachinery/consensus-quorum-checks/actions/runs/51411009782) both passed the development certificate and all public scenarios. The isolated replay matched all 84 control and all 84 candidate latencies. The control measured 121,615,440 ns. Changing when to vote improved nine placements, left 73 unchanged and slowed two of them. The combined result increased to 332,310,608 ns. That regression repeated in direction on all 12 additional input sets.

The receive times explained the difference. In the ten short reserve windows studied ahead of time, the earlier send changed nine acknowledgment times and left one unchanged, matching the model exactly. In two other public placements, a later primary advertisement could previously change which vote was sent. Committing to a reserve on the first message cost over 900 ms in both of these cases. This version was held back.

### Primary pacing experiment

`python3 ../checks/priority.py` applies the earlier vote change and shortens the second pacing interval at the primary from 97.5 μs to 20 μs. The first reserve rule can work as intended on missing-primary paths, but a healthy primary gets more room on the initial uplink. The choice uses one poll period of pacing. In a simple reference schedule the last of six copies of the 81-byte primary payload clears a remote downlink 205,620 ns after the origin plus propagation. The earliest competing first arrival in the model is 207,440 ns after the origin plus propagation. The check ignores queue contention, service from other traffic and the effects of partial delivery. There is no assumption of ordered delivery in the participant code. This experiment tests whether the change in overlap can avoid a split vote without losing the observed reserve benefit.
