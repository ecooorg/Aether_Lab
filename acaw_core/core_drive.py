import numpy as np


class ActiveInferenceDrive:
    """
    Модуль 1 (ACAW-Core): Ядро мотивации и воли (в стиле pymdp / Active Inference).
    Вычисляет Ожидаемую свободную энергию (Expected Free Energy, G) для каждого
    возможного действия как сумму Прагматической ценности (выживание/гомеостаз)
    и Эпистемической ценности (любопытство/снижение энтропии модели мира).
    """

    def __init__(self, num_states: int = 3, num_actions: int = 3):
        self.num_states = num_states
        self.num_actions = num_actions

        self.qs = np.array([0.34, 0.33, 0.33], dtype=float)
        self.C = np.array([1.5, 0.2, -2.0], dtype=float)

        self.B = np.zeros((num_actions, num_states, num_states), dtype=float)
        self.B[0] = np.array([
            [0.6, 0.3, 0.2],
            [0.3, 0.5, 0.3],
            [0.1, 0.2, 0.5],
        ])
        self.B[1] = np.array([
            [0.85, 0.65, 0.30],
            [0.10, 0.25, 0.40],
            [0.05, 0.10, 0.30],
        ])
        self.B[2] = np.array([
            [0.50, 0.20, 0.10],
            [0.30, 0.40, 0.30],
            [0.20, 0.40, 0.60],
        ])

        self.A = np.array([
            [0.80, 0.15, 0.05],
            [0.15, 0.70, 0.25],
            [0.05, 0.15, 0.70],
        ], dtype=float)

    def infer_states(self, obs_index: int) -> np.ndarray:
        likelihood = self.A[obs_index]
        posterior = likelihood * self.qs
        posterior /= np.sum(posterior) + 1e-12
        self.qs = posterior
        return self.qs

    def update_world_model(self, action: int, prev_qs: np.ndarray, obs_index: int, lr: float = 0.08):
        obs_vec = np.eye(self.num_states)[obs_index]
        outer = np.outer(obs_vec, prev_qs)
        self.B[action] = (1.0 - lr) * self.B[action] + lr * outer
        self.B[action] /= np.sum(self.B[action], axis=0, keepdims=True) + 1e-12

    def compute_expected_free_energy(self, energy_level: float) -> dict:
        action_names = ["explore", "recharge", "probe_object"]
        efe_details = {}

        dynamic_C = self.C.copy()
        if energy_level < 0.35:
            dynamic_C[0] += 2.5
            dynamic_C[2] -= 2.5

        for a in range(self.num_actions):
            qs_next = self.B[a] @ self.qs
            qo_next = self.A @ qs_next

            pragmatic_value = float(np.sum(qo_next * dynamic_C))

            entropy_qo = -float(np.sum(qo_next * np.log(qo_next + 1e-12)))
            cond_entropy = 0.0
            for s in range(self.num_states):
                a_col = self.A[:, s]
                cond_entropy += qs_next[s] * (-float(np.sum(a_col * np.log(a_col + 1e-12))))
            epistemic_value = entropy_qo - cond_entropy

            G = -pragmatic_value - epistemic_value
            efe_details[action_names[a]] = {
                "G": round(G, 4),
                "pragmatic": round(pragmatic_value, 4),
                "epistemic": round(epistemic_value, 4),
            }

        best_action = min(efe_details.keys(), key=lambda k: efe_details[k]["G"])
        uncertainty = -float(np.sum(self.qs * np.log(self.qs + 1e-12))) / np.log(self.num_states)

        return {
            "recommended_action": best_action,
            "uncertainty": round(uncertainty, 4),
            "efe_table": efe_details,
        }
