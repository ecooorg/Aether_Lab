import time
import numpy as np

from core_drive import ActiveInferenceDrive
from body_boundary import CausalBoundaryModule
from global_workspace import GlobalWorkspace
from translator import SemanticTranslator
from memory_store import EpisodicMemory


class ToyInteractiveWorld:
    """
    Компактная симуляционная среда для тестирования ядра ACAW-Core:
    - 'explore': открывает новые состояния (высокая информация, тратит энергию).
    - 'recharge': восстанавливает энергию агента.
    - 'probe_object': воздействие на неизвестный объект (проверка границ 'Я').
    """

    def __init__(self):
        self.rng = np.random.default_rng(7)
        self.state = np.array([0.5, 0.2, 0.1, 0.8], dtype=float)
        self.energy = 0.65
        self.object_discovered = False

    def step(self, action: str) -> tuple[np.ndarray, int, str, float]:
        external_noise = self.rng.normal(0.0, 0.04, size=4)

        if action == "recharge":
            self.energy = min(1.0, self.energy + 0.22)
            self.state = np.clip(self.state * 0.9 + np.array([0.8, 0.1, 0.1, 0.9]) * 0.1 + external_noise, 0, 1)
            obs_idx = 0
            desc = "Зона восстановления: стабильный поток энергии"
        elif action == "probe_object":
            self.energy = max(0.05, self.energy - 0.12)
            self.object_discovered = True
            self.state = np.clip(self.state + np.array([-0.15, 0.45, 0.35, -0.20]) + external_noise, 0, 1)
            obs_idx = 2
            desc = "Неизвестный объект отреагировал на касание изменением структуры"
        else:  # explore
            self.energy = max(0.05, self.energy - 0.09)
            self.state = np.clip(self.state + np.array([0.05, 0.25, -0.15, 0.10]) + external_noise, 0, 1)
            obs_idx = 1
            desc = "Новая область пространства: зафиксированы слабые сигналы"

        return self.state.copy(), obs_idx, desc, round(self.energy, 3)


def run_agent_loop(ticks: int = 8, delay: float = 0.4):
    world = ToyInteractiveWorld()
    drive = ActiveInferenceDrive()
    boundary = CausalBoundaryModule()
    workspace = GlobalWorkspace()
    translator = SemanticTranslator()
    memory = EpisodicMemory()

    prev_state = world.state.copy()
    prev_action_idx = 0
    obs_idx = 1

    print("=" * 76)
    print("ЗАПУСК ACAW-Core (Aether Causal-Active Workspace Core)")
    print("Встроенный генератор мыслей: Attention-Weighted Markov + Hebbian Learning")
    print("=" * 76)

    for tick in range(1, ticks + 1):
        # 1. Сенсомоторная оценка границ 'Я' (Causal Curiosity)
        causal_info = boundary.evaluate_causality(prev_state, prev_action_idx, world.state)
        novelty = memory.compute_novelty(world.state)

        # 2. Обновление убеждений и расчет Ожидаемой Свободной Энергии (Active Inference)
        prev_qs = drive.qs.copy()
        drive.infer_states(obs_idx)
        drive.update_world_model(prev_action_idx, prev_qs, obs_idx)
        efe_info = drive.compute_expected_free_energy(world.energy)

        # 3. Извлечение токенов внимания для генератора мыслей
        attn_tokens = translator.extract_attention_tokens(obs_idx, efe_info, causal_info, world.energy)

        # 4. Конкурентный отбор внимания и синтез мысли в Глобальном рабочем пространстве
        metrics = {
            "uncertainty": efe_info["uncertainty"],
            "energy": world.energy,
            "agency_score": causal_info["agency_score"],
            "attribution": causal_info["attribution"],
            "recommended_action": efe_info["recommended_action"],
            "novelty": novelty,
        }
        gw_result = workspace.step(attn_tokens, metrics)

        # 5. Преобразование осознанной мысли в действие
        chosen_action, chosen_idx = translator.decode_action(gw_result, efe_info)

        # 6. Запись в эпизодическую память
        memory.store(tick, world.state, gw_result["broadcast"], chosen_action, causal_info["agency_score"])

        # Вывод телеметрии одного такта сознания
        print(f"
[ТАКТ {tick:02d}] Энергия: {world.energy:.2f} | Новизна: {novelty:.2f}")
        print(f"  1. Causal Boundary : {causal_info['attribution']} (Agency={causal_info['agency_score']:.3f}, Effect={causal_info['causal_effect']:.3f})")
        print(f"  2. Active Inference: Неопределенность={efe_info['uncertainty']:.3f} | Импульс EFE -> {efe_info['recommended_action']}")
        print(f"  3. Global Workspace: Победитель={gw_result['winner']['module']} (Salience={gw_result['winner']['salience']:.2f})")
        print(f"     Поток сознания -> "{gw_result['broadcast']}"")
        print(f"  4. Итоговое действие: {chosen_action.upper()}")

        # Исполнение действия в среде
        prev_state = world.state.copy()
        prev_action_idx = chosen_idx
        _, obs_idx, _, _ = world.step(chosen_action)
        time.sleep(delay)

    print("
" + "=" * 76)
    print(f"СИМУЛЯЦИЯ ACAW-Core ЗАВЕРШЕНА. Записано эпизодов в память: {len(memory.episodes)}")
    print("=" * 76)


if __name__ == "__main__":
    run_agent_loop(ticks=8, delay=0.3)
