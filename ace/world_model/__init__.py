"""Symbolic world model: facts with epistemic status, constraints, transition statistics and uncertainty."""

from .constraints import Constraint, check_all, default_constraints
from .state import Fact, State, WorldModelError
from .transitions import Prediction, Transitions
from .uncertainty import Beta, brier, calibration_table, expected_information_gain, information_gain_proxy


class WorldModel:
    """State facts plus transition statistics; serialized as one JSON document."""

    def __init__(self, state: State | None = None, transitions: Transitions | None = None):
        self.state = state or State()
        self.transitions = transitions or Transitions()

    def to_dict(self) -> dict:
        return {"schema": "ace-world-model@1", "state": self.state.to_dict(), "transitions": self.transitions.to_dict()}

    @staticmethod
    def from_dict(data: dict) -> "WorldModel":
        return WorldModel(State.from_dict(data.get("state", {})), Transitions.from_dict(data.get("transitions", {})))


__all__ = ["Beta", "Constraint", "Fact", "Prediction", "State", "Transitions", "WorldModel", "WorldModelError",
           "brier", "calibration_table", "check_all", "default_constraints", "expected_information_gain",
           "information_gain_proxy"]
