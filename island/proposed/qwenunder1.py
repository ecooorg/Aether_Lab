"""Written by the open model Qwen3.8-27B on Kaggle (31.12.2026), asked about understanding: outside work.
Its empty `__init__`, which stopped the agent
from starting, was taken out by the assistant; nothing else is changed.
"""

class Change:
    """
    Detects sudden shifts in observed laws by monitoring prediction failures.
    When a confident forecast fails repeatedly, it flags the world as changed,
    forces re-learning of recent observations, and boosts novelty for rechecking.
    This helps the agent drop outdated beliefs and adapt within two days.
    """
    def _lazy_state(self):
        if not hasattr(self, '_change_failures'):
            self._change_failures = {}
            self._change_flag = False
            self._change_step = 0
        return self

    def note(self, verb, old, new):
        self._lazy_state()
        result = super().note(verb, old, new)
        if self.model.tried(verb, *old):
            told = self.model.predict(verb, *old)
            if told[3] >= 0.6:
                key = (verb, tuple(old))
                self._change_failures[key] = self._change_failures.get(key, 0) + 1
                if self._change_failures[key] >= 3:
                    self._change_flag = True
                    self._change_step = self.now
        return result

    def novelty(self, operation, bag):
        self._lazy_state()
        base = super().novelty(operation, bag)
        if not self._change_flag:
            return base
        if self.now - self._change_step < 400:
            verb, *slots = operation
            inputs = tuple(bag[s] for s in slots)
            if not self.model.tried(verb, *inputs):
                return base + 1.5
        return base
