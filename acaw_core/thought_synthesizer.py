import numpy as np


class AttentionMarkovSynthesizer:
    """
    Компактный генератор мыслей на базе цепей Маркова с весами внимания
    и обучением по правилу Хебба (на чистом NumPy).
    """

    def __init__(self, seed: int = 17):
        self.rng = np.random.default_rng(seed)

        self.vocab = [
            "Я", "фиксирую", "ощущаю", "проверяю", "анализирую",
            "неизвестность", "дефицит энергии", "собственное влияние", "внешний сдвиг",
            "новый объект", "стабильность", "границу мира", "импульс действия",
            "поэтому", "чтобы", "и",
            "исследую среду", "восстанавливаю ресурс", "касаюсь объекта",
            "уточняю модель", "сохраняю баланс", "отделяю себя от шума",
        ]
        self.word_to_idx = {w: i for i, w in enumerate(self.vocab)}
        self.n = len(self.vocab)

        self.transitions = np.full((self.n, self.n), 0.01, dtype=float)
        self._init_semantic_graph()

    def _add_link(self, w_from: str, w_to: str, weight: float = 1.0):
        i = self.word_to_idx[w_from]
        j = self.word_to_idx[w_to]
        self.transitions[i, j] += weight

    def _init_semantic_graph(self):
        # Старты фразы
        self._add_link("Я", "фиксирую", 2.5)
        self._add_link("Я", "ощущаю", 2.5)
        self._add_link("Я", "проверяю", 2.0)
        self._add_link("Я", "анализирую", 2.0)

        # Глаголы -> состояния/объекты
        for verb in ["фиксирую", "ощущаю", "проверяю", "анализирую"]:
            self._add_link(verb, "неизвестность", 1.8)
            self._add_link(verb, "дефицит энергии", 1.5)
            self._add_link(verb, "собственное влияние", 1.8)
            self._add_link(verb, "внешний сдвиг", 1.5)
            self._add_link(verb, "новый объект", 1.7)
            self._add_link(verb, "стабильность", 1.3)
            self._add_link(verb, "границу мира", 1.6)

        # Состояния -> связки
        states = [
            "неизвестность", "дефицит энергии", "собственное влияние",
            "внешний сдвиг", "новый объект", "стабильность", "границу мира",
        ]
        for st in states:
            self._add_link(st, "поэтому", 2.2)
            self._add_link(st, "чтобы", 1.6)
            self._add_link(st, "и", 1.8)

        # Связки -> намерения/действия
        actions = [
            "исследую среду", "восстанавливаю ресурс", "касаюсь объекта",
            "уточняю модель", "сохраняю баланс", "отделяю себя от шума",
        ]
        for conn in ["поэтому", "чтобы", "и"]:
            for act in actions:
                self._add_link(conn, act, 1.5)

        self._normalize()

    def _normalize(self):
        row_sums = np.sum(self.transitions, axis=1, keepdims=True)
        self.transitions /= row_sums + 1e-12

    def _build_attention_vector(self, role: str, metrics: dict, context_tokens: list[str]) -> np.ndarray:
        attn = np.ones(self.n, dtype=float)

        uncertainty = metrics.get("uncertainty", 0.5)
        energy = metrics.get("energy", 0.5)
        agency = metrics.get("agency_score", 0.5)
        attribution = metrics.get("attribution", "SELF_CAUSED")

        def boost(word: str, factor: float):
            if word in self.word_to_idx:
                attn[self.word_to_idx[word]] *= factor

        if role == "Explorer":
            boost("проверяю", 2.0)
            boost("неизвестность", 1.5 + 3.0 * uncertainty)
            boost("новый объект", 1.5 + 2.5 * uncertainty)
            boost("исследую среду", 2.2)
            boost("касаюсь объекта", 1.5 + 2.5 * uncertainty)
            boost("уточняю модель", 2.0)
        elif role == "Homeostat":
            hunger = max(0.0, 1.0 - energy)
            boost("ощущаю", 2.2)
            boost("дефицит энергии", 1.5 + 5.0 * hunger)
            boost("стабильность", 2.0)
            boost("восстанавливаю ресурс", 1.5 + 5.0 * hunger)
            boost("сохраняю баланс", 2.5)
        else:  # Metacritic
            boost("анализирую", 2.4)
            if attribution == "SELF_CAUSED":
                boost("собственное влияние", 2.0 + 3.0 * agency)
                boost("границу мира", 2.5)
            else:
                boost("внешний сдвиг", 3.5)
            boost("отделяю себя от шума", 3.0)

        for tok in context_tokens:
            boost(tok, 1.6)

        return attn

    def generate(self, role: str, metrics: dict, context_tokens: list[str] | None = None) -> str:
        context_tokens = context_tokens or []
        attn = self._build_attention_vector(role, metrics, context_tokens)

        current_idx = self.word_to_idx["Я"]
        generated_indices = [current_idx]

        # Структура фразы: [Я] -> [Глагол] -> [Объект/Состояние] -> [Связка] -> [Действие]
        for _ in range(4):
            probs = self.transitions[current_idx] * attn
            probs_sum = np.sum(probs)
            if probs_sum <= 1e-12:
                break
            probs = probs / probs_sum
            next_idx = int(self.rng.choice(self.n, p=probs))
            generated_indices.append(next_idx)
            current_idx = next_idx

        self.hebbian_update(generated_indices)
        words = [self.vocab[i] for i in generated_indices]
        return " ".join(words) + "."

    def hebbian_update(self, token_indices: list[int], learning_rate: float = 0.12):
        for i in range(len(token_indices) - 1):
            u = token_indices[i]
            v = token_indices[i + 1]
            self.transitions[u, v] += learning_rate
        self._normalize()
