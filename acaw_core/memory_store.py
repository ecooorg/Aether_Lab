import numpy as np


class EpisodicMemory:
    """
    Эпизодическая память ядра ACAW-Core.
    Хранит векторные слепки пережитых состояний и осознанных мыслей,
    а также вычисляет субъективную новизну текущего опыта.
    """

    def __init__(self, capacity: int = 50):
        self.capacity = capacity
        self.episodes = []

    def compute_novelty(self, state_vec: np.ndarray) -> float:
        if not self.episodes:
            return 1.0
        distances = [float(np.linalg.norm(state_vec - ep["state"])) for ep in self.episodes]
        min_dist = min(distances)
        return round(min(1.0, min_dist / 1.5), 4)

    def store(self, tick: int, state_vec: np.ndarray, broadcast: str, action: str, agency: float):
        if len(self.episodes) >= self.capacity:
            self.episodes.pop(0)
        self.episodes.append({
            "tick": tick,
            "state": state_vec.copy(),
            "broadcast": broadcast,
            "action": action,
            "agency": agency,
        })
