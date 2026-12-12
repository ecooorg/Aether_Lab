class SemanticTranslator:
    """
    Семантический мост ACAW-Core (Grounding Layer):
    Переводит числовые выходы Active Inference (EFE) и Causal Curiosity
    в семантические токены внимания для генератора мыслей и преобразует
    победившую мысль обратно в исполняемое действие.
    """

    ACTION_TO_IDX = {
        "explore": 0,
        "recharge": 1,
        "probe_object": 2,
    }

    IDX_TO_ACTION = {v: k for k, v in ACTION_TO_IDX.items()}

    def extract_attention_tokens(self, obs_idx: int, efe_data: dict, causal_data: dict, energy: float) -> list[str]:
        tokens = []
        if energy < 0.45:
            tokens.append("дефицит энергии")
            tokens.append("восстанавливаю ресурс")
        if efe_data["uncertainty"] > 0.55:
            tokens.append("неизвестность")
            tokens.append("исследую среду")
        if obs_idx == 2:
            tokens.append("новый объект")
            tokens.append("касаюсь объекта")
        if causal_data["attribution"] == "SELF_CAUSED":
            tokens.append("собственное влияние")
        else:
            tokens.append("внешний сдвиг")
        return tokens

    def decode_action(self, workspace_result: dict, efe_data: dict) -> tuple[str, int]:
        winner_mod = workspace_result["winner"]["module"]
        thought_text = workspace_result["winner"]["thought"]
        rec_action = efe_data["recommended_action"]

        if "восстанавливаю ресурс" in thought_text or winner_mod == "Homeostat":
            chosen = "recharge"
        elif "касаюсь объекта" in thought_text:
            chosen = "probe_object"
        elif "исследую среду" in thought_text:
            chosen = "explore"
        elif winner_mod == "Explorer":
            chosen = "probe_object" if efe_data["uncertainty"] > 0.55 else "explore"
        else:
            chosen = rec_action

        return chosen, self.ACTION_TO_IDX[chosen]
