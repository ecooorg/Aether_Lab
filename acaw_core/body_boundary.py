import numpy as np


class CausalBoundaryModule:
    """
    Модуль 2 (ACAW-Core): Causal Curiosity и отделение «Я» от внешней среды (Self-Other Distinction).
    Использует прямую модель (Forward Model) для предсказания последствий своих действий
    и рассчитывает индекс каузальной агентности (Agency Score / Empowerment).
    """

    def __init__(self, state_dim: int = 4, action_dim: int = 3):
        self.state_dim = state_dim
        self.action_dim = action_dim
        rng = np.random.default_rng(42)
        self.weights = rng.normal(0.0, 0.1, size=(state_dim + action_dim, state_dim))
        self.causal_history = []
        self.agency_score = 0.5

    def _encode_action(self, action_idx: int) -> np.ndarray:
        vec = np.zeros(self.action_dim, dtype=float)
        vec[action_idx] = 1.0
        return vec

    def predict_next_state(self, state_vec: np.ndarray, action_idx: int) -> np.ndarray:
        inp = np.concatenate([state_vec, self._encode_action(action_idx)])
        delta = np.tanh(inp @ self.weights)
        return state_vec + 0.25 * delta

    def evaluate_causality(
        self,
        prev_state: np.ndarray,
        action_idx: int,
        actual_next_state: np.ndarray,
        lr: float = 0.15,
    ) -> dict:
        predicted_with_action = self.predict_next_state(prev_state, action_idx)

        counterfactual_preds = [
            self.predict_next_state(prev_state, a)
            for a in range(self.action_dim)
            if a != action_idx
        ]
        mean_counterfactual = np.mean(counterfactual_preds, axis=0)

        prediction_error = float(np.linalg.norm(actual_next_state - predicted_with_action))
        causal_effect = float(np.linalg.norm(predicted_with_action - mean_counterfactual))

        inp = np.concatenate([prev_state, self._encode_action(action_idx)])
        error_vec = actual_next_state - predicted_with_action
        self.weights += lr * np.outer(inp, error_vec)

        instant_agency = causal_effect / (causal_effect + prediction_error + 1e-6)
        self.agency_score = 0.8 * self.agency_score + 0.2 * instant_agency
        self.causal_history.append(instant_agency)

        is_self_caused = causal_effect > prediction_error

        return {
            "agency_score": round(self.agency_score, 4),
            "causal_effect": round(causal_effect, 4),
            "prediction_error": round(prediction_error, 4),
            "attribution": "SELF_CAUSED" if is_self_caused else "EXTERNAL_ANOMALY",
        }
