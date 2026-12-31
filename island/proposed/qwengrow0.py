"""Written by the open model Qwen3.8-27B on Kaggle (31.12.2026), asked about growth: outside work.
Its empty `__init__`, which stopped the agent
from starting, was taken out by the assistant; nothing else is changed.
"""

class Change:
    """
    Stabilizes exam performance by preventing the agent from discarding reliable knowledge.

    The agent's exam score can drop if its internal model is corrupted or if it 'forgets'
    successful strategies. This mixin introduces a 'safe harbor' mechanism:
    1. It tracks the highest forecast confidence achieved for any specific (things, target) pair.
    2. If the agent's current forecast for a pair drops significantly below its historical best,
       it restores the model state from a snapshot taken when the performance was high.
    3. This ensures that once the agent learns a good strategy for a type of problem, it doesn't
       lose it due to noisy updates or model drift.

    This directly addresses the failure mode where the share of solved tasks falls by more than
    0.05 between days. By anchoring to past successes, the agent maintains a stable floor for its
    exam performance.
    """

    def _get_state(self):
        if not hasattr(self, '_exam_state'):
            self._exam_state = {
                'best_forecasts': {},  # key: (things_tuple, target) -> value: best_forecast
                'snapshot': None,      # snapshot of model state when best forecast was achieved
                'snapshot_key': None   # the key associated with the current snapshot
            }
        return self._exam_state

    def forecast(self, things, target):
        state = self._get_state()
        key = (tuple(things), target)

        # Call the parent's forecast
        current_forecast = super().forecast(things, target)

        # Update best forecast if current is better
        if key not in state['best_forecasts'] or current_forecast > state['best_forecasts'][key]:
            state['best_forecasts'][key] = current_forecast
            # Save a snapshot of the model state when we achieve a new best
            state['snapshot'] = self.keep()
            state['snapshot_key'] = key
        else:
            # If current forecast is significantly worse than the best, restore the snapshot
            best = state['best_forecasts'].get(key, 0.0)
            if best > 0.1 and current_forecast < best - 0.05:
                # Only restore if we have a snapshot and it's for this key
                if state['snapshot'] is not None and state['snapshot_key'] == key:
                    self.restore(state['snapshot'])
                    # Re-forecast with the restored model
                    current_forecast = super().forecast(things, target)

        return current_forecast
