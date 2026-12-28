# Documentation map

Read `AGENTS.md` first. Shared Core v8 defines the four-repository synchronization contract.

| Topic | Authoritative document |
|---|---|
| Local execution queue | [NEXT.md](../NEXT.md) — sole local task queue |
| Self-improvement architecture | [SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md](SELF_IMPROVEMENT_SYSTEM_SPECIFICATION.md) |
| Model routing | [AI_MODEL_ORCHESTRATION.md](AI_MODEL_ORCHESTRATION.md) |
| Agent roles | [AI_AGENT_ROLES_AND_RESPONSIBILITIES.md](AI_AGENT_ROLES_AND_RESPONSIBILITIES.md) |
| Lifecycle | [SELF_IMPROVEMENT_LIFECYCLE.md](SELF_IMPROVEMENT_LIFECYCLE.md) |
| Capability evaluation | [CAPABILITY_EVALUATION.md](CAPABILITY_EVALUATION.md) |
| Evolution memory | [EVOLUTION_MEMORY_AND_KNOWLEDGE.md](EVOLUTION_MEMORY_AND_KNOWLEDGE.md) |
| Documentation compliance | [DOCUMENTATION_COMPLIANCE.md](DOCUMENTATION_COMPLIANCE.md) |
| Requirements registry | [SELF_IMPROVEMENT_REQUIREMENTS.json](SELF_IMPROVEMENT_REQUIREMENTS.json) |
| Requirement-to-code/test matrix | [SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md](SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md) |
| Four-repository synchronization | [SELF_IMPROVEMENT_SYNC.md](SELF_IMPROVEMENT_SYNC.md), [SELF_IMPROVEMENT_SYNC.json](SELF_IMPROVEMENT_SYNC.json) |
| Architecture of the Lab | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Tournament of prototypes | [tournament/README.md](../tournament/README.md) |
| Data layout, stores and restore | [data/README.md](../data/README.md) |

Aether-data is the private operational data and archival store; Lab's public repository contains only explicitly approved public documentation and fixtures.

Shared normative documents define cross-project target behavior. Project-specific documents in this index define only the bounded local contracts they own. Implementation status is repository-specific and requires exact code, tests and exact-SHA CI evidence. Historical Lab documents are preserved only in private Aether-data/archive/superseded-docs/Aether_Lab/ and archive/documentation-cleanup/; do not use them as current status or instructions.

**Current program:** the [agent development strategy](https://github.com/ecooorg/Aether/blob/main/docs/AGENT_DEVELOPMENT_STRATEGY.md) and its [plan](https://github.com/ecooorg/Aether/blob/main/docs/DEVELOPMENT_PLAN.md). The shared self-improvement documents above are general rules; for the agent Aether the documents of the program are more exact and count first.
