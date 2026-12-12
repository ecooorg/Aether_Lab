# Protecting the memory branches

Audit 3 found `ace-ledger` unprotected. A repository ruleset should forbid deleting and force-pushing it, without blocking the trusted
finalization workflow (a normal fast-forward push stays allowed). The assistant could not create it: the API proxy used in its
session refuses writes to repository settings. The owner can do it once.

Settings > Rules > Rulesets > New branch ruleset: name `protect-ledger-history`, enforcement Active, target branches `ace-ledger`
(add `ace-status` is not needed here), rules: **Restrict deletions** and **Block force pushes**. Do not enable "Require a pull request"
or "Restrict updates": the finalization workflow pushes directly.

The same ruleset body through the API (needs a token with repository administration):

```json
{"name": "protect-ledger-history", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/heads/ace-ledger"], "exclude": []}},
 "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}
```

Apply the same two rules in `ecooorg/Evolution_Lab` to `lab-ledger` and `lab-status`. The ledger's hash chain already detects an altered
history (`validate-state`), so this ruleset prevents the damage instead of only detecting it.
