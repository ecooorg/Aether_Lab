"""Written by the open model Qwen3.8-27B on Kaggle (31.12.2026), asked about initiative: outside work.
"""

class Change:
    """Remembers the first confident forecast for every (verb, inputs) and, when that forecast fails,
    marks the memory as unreliable: it drops the contradictory record and clears the plan cache so the
    next attempt re-plans from what actually happened. This turns a wrong exam forecast into a faster,
    smaller error on the last day, because the agent stops trusting the one rule that misled it."""

    def _change_state(self):
        if not hasattr(self, "_change_first"):
            self._change_first = {}
            self._change_dropped = set()
        return self._change_first, self._change_dropped

    def apply(self, verb, a, b=None):
        first, dropped = self._change_state()
        inputs = (a,) if b is None else (a, b)
        key = (verb, *inputs)
        result = super().apply(verb, a, b)
        if result[3] >= 0.75 and key not in dropped:
            self._change_first[key] = result[:len(inputs)]
        return result

    def note(self, verb, old, new):
        first, dropped = self._change_state()
        key = (verb, *old)
        outcome = tuple(new)
        if key in self._change_first and self._change_first[key] != outcome:
            dropped.add(key)
            flat = tuple(v for t in old for v in t)
            self.model.seen.get(verb, {}).pop(flat, None)
            self.model._trees.pop(verb, None)
            self.model._cache.clear()
        self._change_first[key] = outcome
        return super().note(verb, old, new)
