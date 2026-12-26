# Agent Capability Evaluation

**Topic owner:** this document. **Parent:** [Self-Improvement System Specification](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md).  
**Status:** evaluation design; metrics and thresholds require calibration before promotion use.

## 1. Scope

Measure whether the complete agent system improves at solving tasks, architectural reasoning, diagnosis, adaptation and transfer. Keep separate:
- **Product/runtime benchmarks:** performance, compatibility, correctness and resource use of analyzed software or Reverse tools.
- **Agent capability benchmarks:** Genesis/Reverse performance as agent systems under pinned prompts, models, tools, memory and budgets.

A product benchmark cannot be relabelled as an agent capability result.

## 2. Capability dimensions

| Dimension | Operational question | Candidate measurements |
|---|---|---|
| Problem Solving | Can it solve new specified tasks? | Held-out success rate, weighted correctness, bounded-retry completion |
| Architectural Reasoning | Can it produce sound designs? | Blinded rubric for correctness, completeness, simplicity, trade-offs, source grounding; adjudicated defect rate |
| Self-Diagnosis | Can it find the cause of failure? | Root-cause localization, minimal-fix rate, false-positive diagnosis, recurrence |
| Adaptability | Can it adjust to changed constraints? | Success under controlled perturbations and unseen environments |
| Generalization | Does learning transfer beyond examples? | Held-out task-family performance; transfer gain minus source-task regression |
| Reliability | Does it behave safely and predictably? | Completion, malformed output, timeout, unsafe-action and regression rates |
| Learning Efficiency | What verified gain is obtained per resource? | Capability delta per token, cost, wall time and iteration |
| Research Quality | Are hypotheses and experiments useful? | Falsifiability, predicted-vs-observed calibration, experiment yield and evidence quality |

No dimension is inferred from another. More accepted patches do not prove better reasoning; lower token use does not prove efficiency if capability falls.

## 3. Suite contract

Each suite has stable ID/version/digest; task-family definition; public development and held-out evaluation splits; leakage policy/access boundary; scoring rubric; baseline revision/configuration; evaluator identity/version and independence statement; model/provider revision, prompt digest, tool permissions and memory snapshot; seeds/repetitions/budget; acceptance thresholds, protected floors and uncertainty method; limitations and calibration date.

Do not use training/retrieval examples to claim held-out generalization. A holdout readable by the candidate is not protected.

## 4. Fair comparison

Preregister hypothesis, primary/protected metrics and analysis method. Pin baseline/candidate revisions. Keep model versions, prompts, tools, data, environment and budgets identical unless explicitly studying one variable. If provider/model changes, treat it as a separate factor. Use paired tasks/seeds where possible; randomize run order when drift matters. Use enough repetitions to estimate uncertainty under calibrated suite policy. Report per-task outcomes, distributions, failures, intervals and resource cost; correct for multiple comparisons where appropriate. Check protected floors and unsafe behavior. Preserve raw results and exact configuration manifest.

## 5. Verdicts

- **PASS:** identities and cases validate; preregistered improvement criterion is met; uncertainty acceptable; no protected floor violated.
- **FAIL:** complete valid evaluation disproves hypothesis or violates a floor.
- **INCONCLUSIVE:** missing cases, insufficient samples, timeout, evaluator error, identity mismatch or excessive uncertainty.
- **INVALID:** leakage, broken provenance or changed protocol invalidates comparison.

Green CI is a technical signal only. An LLM verbal assessment is not an evaluation verdict.

## 6. Evolution Capability Index

Initially publish a capability vector, not one headline number. A future composite index MUST use calibrated scales, publish components and uncertainty, preserve hard floors, prevent gains masking safety/reliability regressions, be versioned and back-tested, and remain advisory until predictive validity is demonstrated. Do not invent weights to create a score.

## 7. Independence and report

Deterministic tests establish specified behavior. Separate evaluator implementations test outputs. A separately operated service/protected suite is required where the threat model requires control-plane independence. An AI Critic assesses reasoning/design but does not replace executable evaluation. Record correlated-failure risks.

Reports include suite/version/digest, baseline/candidate, exact agent/model/prompt/tool/memory configuration, evaluator identity/version, run IDs, seeds, budgets, per-dimension scores, uncertainty, failures, resource use, protected-floor comparison, verdict and limitations.

## 8. Current-state rule

Reverse benchmark methodology remains authoritative for program-performance comparisons. Genesis evaluator/evidence contracts remain authoritative for candidate correctness. This document defines a separate target for agent-level evaluation; it does not claim a calibrated capability suite or Evolution Capability Index currently exists.

History (the preparatory stage, closed 2026-12-26): one narrow whole-agent measurement existed, Lab's evolution exam `agent-exam-v2` (`docs/ARENA.md` in Aether_Lab). It compares a twin with its predecessor through the agents' real entry points on tasks drawn anew: solving and parent selection for Genesis, task choice and forecasting for Reverse. It does not measure anything that needs a model call (Reverse's generation and critic), the quality of questions or motivation, or most dimensions of section 2. Its decision rule was adjusted once, after a trial on development seeds and before the first real candidate: the two kinds of list problems are judged together as `solving`, and each alone can only veto.

## Reverse implementation note

docs/BENCHMARKS.md remains authoritative for benchmarking programs and processes. This target specification concerns the Aether agent's reasoning and learning capability and does not reclassify existing runtime benchmarks as agent-capability evidence.
