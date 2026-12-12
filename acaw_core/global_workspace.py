from thought_synthesizer import AttentionMarkovSynthesizer


class CognitiveModule:
    def __init__(self, name: str, bias_weight: float, synthesizer: AttentionMarkovSynthesizer):
        self.name = name
        self.bias_weight = bias_weight
        self.synthesizer = synthesizer

    def propose(self, context_tokens: list[str], metrics: dict) -> dict:
        salience = self._compute_salience(metrics)
        thought = self.synthesizer.generate(self.name, metrics, context_tokens)
        return {
            "module": self.name,
            "thought": thought,
            "salience": round(salience, 4),
        }

    def _compute_salience(self, metrics: dict) -> float:
        uncertainty = metrics.get("uncertainty", 0.5)
        energy = metrics.get("energy", 0.5)
        agency = metrics.get("agency_score", 0.5)

        if self.name == "Explorer":
            raw = 0.7 * uncertainty + 0.3 * (1.0 - agency)
        elif self.name == "Homeostat":
            raw = 1.0 - energy
        else:
            raw = 0.5 * abs(uncertainty - agency) + 0.25
        return min(1.0, max(0.0, raw * self.bias_weight))


class GlobalWorkspace:
    """
    Модуль 3 (ACAW-Core): Теория Глобального Рабочего Пространства (Global Workspace Theory).
    Реализует бутылочное горлышко внимания (Selection) и глобальную трансляцию (Broadcast)
    мысли, синтезированной цепью Маркова с весами внимания.
    """

    def __init__(self):
        self.synthesizer = AttentionMarkovSynthesizer()
        self.modules = [
            CognitiveModule(name="Explorer", bias_weight=1.15, synthesizer=self.synthesizer),
            CognitiveModule(name="Homeostat", bias_weight=1.25, synthesizer=self.synthesizer),
            CognitiveModule(name="Metacritic", bias_weight=1.0, synthesizer=self.synthesizer),
        ]
        self.current_broadcast = "Инициализация потока сознания ACAW-Core."
        self.stream_of_consciousness = []

    def step(self, context_tokens: list[str], metrics: dict) -> dict:
        proposals = [
            mod.propose(context_tokens, metrics)
            for mod in self.modules
        ]

        winner = max(proposals, key=lambda p: p["salience"])
        self.current_broadcast = f"[{winner['module']}] {winner['thought']}"
        self.stream_of_consciousness.append(self.current_broadcast)

        return {
            "winner": winner,
            "all_proposals": proposals,
            "broadcast": self.current_broadcast,
        }
