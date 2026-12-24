# SIIE four-lane evidence continuity

## Purpose

This document defines evidence continuity for the four independent SIIE directions. Legacy `arena_target/APPLIED.json` receipts and `arena-patch@1` outcomes are retired and MUST NOT be interpreted as SIIE evidence.

## Required lane identity

Every lane receipt binds:

- executor: `genesis` or `reverse`;
- target: `twin_genesis` or `twin_revers`;
- package ID and task ID;
- executor workflow run and artifact name;
- source repository and pinned source commit;
- parent and candidate tree SHA-256;
- Lab evaluator revision and version;
- static verdict and, when separately authorized, sandbox measurement receipt.

The four lane keys are `genesis_to_twin_genesis`, `genesis_to_twin_revers`, `reverse_to_twin_genesis`, and `reverse_to_twin_revers`.

## Verdict semantics

- `REJECTED`: integrity, provenance, policy or static checks failed.
- `VALIDATED_FOR_SANDBOX`: independent static validation passed; no claim of behavioral improvement.
- `MEASURED`: a separate isolated evaluator completed baseline and candidate measurements with complete receipts.
- `IMPROVED` / `NOT_IMPROVED`: the behavior exam's answer about one candidate tree; `REFUSED`: that tree was judged before.
- `PASSED` / `FAILED`: the post-check of a twin after a promotion.
- `INCONCLUSIVE`: evidence is missing, stale, resource-limited or statistically insufficient.

Missing or unverifiable evidence is never GREEN. A successful author workflow is not a Lab verdict. A static verdict is not a behavioral acceptance. A measured improvement is not promotion authority.

## Qualification and authority

The first controlled run must include all four lanes and four unique candidate receipts. Lab evaluates each lane independently and stores the verdicts in private Aether-data. Any missing lane prevents a complete four-lane result.

No verdict or continuity interval authorizes modification of live agent code, enabling self-evolution, bypassing Stage gates or deployment. Promotion requires separate safety evidence and explicit Owner authorization.
