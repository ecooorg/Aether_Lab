# Cross-arena continuity proof

The monitor is read-only with respect to both agents' live cores and twin trees.
It reads workflow, Lab and receipt evidence, then writes one operational
checkpoint to `Aether-data/arena/continuity/state.json` and uploads a report.
The only evolutionary write path remains accepted-patch application into
`twin/`; the checkpoint is monitoring data, not an evolutionary change.

## Direction contract

- Genesis authors proposals for `Aether_Reverse/twin/`.
- Reverse authors proposals for `Aether_Genesis/twin/`.
- Lab evaluates both directions on its hidden anchor and writes round results
  to `Aether-data/arena/results/`.
- The corresponding twin-apply workflow records the processed round in
  the target's `twin/APPLIED.json`.

Each agent must ultimately use exactly one project-specific evolution
mechanism for both cross-evolution and self-evolution. The mechanisms must
remain different. Cross-evolution changes only the target twin; self-evolution
is disabled during the current trial. A separate arena patch generator or a
shadow self-evolution loop is not an approved second mechanism.

## Cadence and freshness limits

| Check | Schedule / maximum age |
|---|---:|
| Genesis proposal author | hourly; 90 minutes |
| Reverse proposal author | hourly; 90 minutes |
| Lab round | every 6 hours; 420 minutes |
| Twin apply | every 2 hours; 180 minutes |
| Continuity monitor | every 5 minutes |

GitHub Actions cron is best-effort, not a real-time scheduler. The monitor
therefore uses freshness windows rather than assuming a run starts at an exact
minute.

## GREEN evidence

Each direction is GREEN only when all of the following are true:

1. Its latest completed author workflow succeeded within 90 minutes and
   uploaded an `arena-patch-report` artifact. The report exists even when no
   candidate passes the public development filter.
2. The latest Lab round result for that direction is no older than 420 minutes.
3. The latest completed Lab workflow succeeded within 420 minutes.
4. The latest completed target twin-apply workflow succeeded within 180 minutes.
5. The exact Lab round has a matching receipt in the target's
   `twin/APPLIED.json`. If Lab accepted a patch, the receipt must say
   `applied` and name one of the accepted patches. If none were accepted,
   the receipt must say `none_accepted`.

Overall GREEN requires both directions GREEN. Missing tokens, inaccessible
GitHub evidence, stale results, missing receipts, or failed workflows are
UNKNOWN/RED and never GREEN. The monitor uploads a JSON report artifact and
writes a readable Actions job summary. A non-GREEN report fails the monitor
workflow so GitHub Actions can surface it.

## Interpretation and limits

A successful author run plus a report proves that the proposal stage executed;
it does not prove that a useful patch was produced. A Lab rejection is a valid
completed evaluation, not a system failure. The receipt proves that the round
was handled by the target twin-apply process; the monitor does not claim that
every accepted patch was applied when a round contains several accepted
candidates, because the current applier intentionally applies at most one
best candidate per round.

The monitor persists a five-minute checkpoint in
`Aether-data/arena/continuity/state.json`. Each checkpoint records status,
the start of the current GREEN streak, the number of consecutive checks,
elapsed GREEN seconds, resets, and the monitor run ID. A gap greater than
10 minutes or any non-GREEN result resets the streak. The file's Git history
is the audit trail; the state is rewritten every five minutes.

This is an operational continuity gate, not an immediate pass. The 72-hour
qualification starts only after the monitor first reports GREEN and requires
uninterrupted GREEN evidence for 72 hours. `qualified_72h` becomes true only
after that duration. Keep the live core locked during this test.

## Arbiters

- Lab is the automated technical arbiter and owns the hidden-anchor verdict.
- The AI assistant is an analytical reviewer of reports, diffs, regressions,
  and evidence when the owner asks for a review. This is not an autonomous
  GitHub approval identity and is not represented as an automated gate here.
- The owner remains the final authority for promotion beyond the twin stage.

Owner and AI review decisions must not be inferred from a Lab verdict. They
remain explicit human/assistant reviews outside this monitor until a separate,
authenticated approval integration is deliberately configured.
