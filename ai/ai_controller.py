from abc import ABC, abstractmethod
from ai.action_executor import AIActionExecutor

class AIUnitBehavior(ABC):
    def __init__(self, unit):
        self._unit = unit
        self._action = "wait"

    def get_unit(self):
        return self._unit

    def get_action(self):
        return self._action

    @abstractmethod
    def choose_action(self, enemy_in_range, resource_nearby):
        pass


class EasyAIBehavior(AIUnitBehavior):

    def choose_action(self, enemy_in_range, resource_nearby):
        if not self._unit.is_alive:
            self._action = "dead"
        elif enemy_in_range:
            self._action = "attack"
        else:
            self._action = "move"

        return self._action

class MediumAIBehavior(AIUnitBehavior):
    RETREAT_HEALTH_THRESHOLD = 25

    def choose_action(self, enemy_in_range, resource_nearby):
        if not self._unit.is_alive:
            self._action = "dead"
        elif self._unit.health <= self.RETREAT_HEALTH_THRESHOLD:
            self._action = "retreat"
        elif enemy_in_range:
            self._action = "attack"
        elif resource_nearby:
            self._action = "collect_resource"
        else:
            self._action = "move"
        return self._action

class HardAIBehavior(AIUnitBehavior):
    RETREAT_HEALTH_THRESHOLD = 10

    def choose_action(self, enemy_in_range, resource_nearby):
        if not self._unit.is_alive:
            self._action = "dead"
        elif self._unit.health <= self.RETREAT_HEALTH_THRESHOLD:
            self._action = "retreat"
        elif enemy_in_range:
            self._action = "attack"
        elif resource_nearby:
            self._action = "collect_resource"
        else:
            self._action = "move"
        return self._action

STRATEGIES = {"easy": EasyAIBehavior, "medium": MediumAIBehavior, "hard": HardAIBehavior}


class AIController:
    def __init__(self, difficulty="easy"):

        if difficulty in STRATEGIES:
            self._difficulty = difficulty
        else:
            self._difficulty = "easy"

        self._strategy_class = STRATEGIES[self._difficulty]
        self._turn_count = 0
        self._behaviors = []

    def add_behavior(self, behavior):
        if not isinstance(behavior, self._strategy_class):
            raise ValueError(f"Difficulty '{self._difficulty}' requires {self._strategy_class.__name__}")
        self._behaviors.append(behavior)

    def remove_behavior(self, behavior):
        if behavior in self._behaviors:
            self._behaviors.remove(behavior)

    def get_behavior_count(self):
        return len(self._behaviors)

    def set_strategy(self, strategy_class):
        if strategy_class not in STRATEGIES.values():
            raise ValueError("Unknown AI strategy")
        self._strategy_class = strategy_class

        for difficulty, current_strategy in STRATEGIES.items():
            if current_strategy is strategy_class:
                self._difficulty = difficulty
                break

        self._behaviors = [strategy_class(behavior.get_unit()) for behavior in self._behaviors]

    def get_strategy(self):
        return self._strategy_class

    def set_difficulty(self, difficulty):
        if difficulty not in STRATEGIES:
            return

        self.set_strategy(STRATEGIES[difficulty])

    def get_difficulty(self):
        return self._difficulty

    def get_enemy_squad_size(self):
        if self._difficulty == "easy":
            return 3
        elif self._difficulty == "medium":
            return 5
        else:
            return 7

    def make_turn(self, enemy_in_range, resource_nearby):
        self._turn_count += 1
        actions = []
        for behavior in self._behaviors:
            action = behavior.choose_action(enemy_in_range, resource_nearby)
            actions.append(action)
        return actions

    def execute_turn(self, game_map, enemies):
        self._turn_count += 1
        executor = AIActionExecutor(game_map)
        actions = []

        for behavior in self._behaviors:
            unit = behavior.get_unit()
            target = executor.find_nearest_enemy(unit, enemies)
            enemy_in_range = (target is not None and executor.can_attack(unit, target))
            
            resource_nearby = executor.has_resource_nearby(unit)
            action = behavior.choose_action(enemy_in_range, resource_nearby)
            executor.execute(unit, action, target)
            actions.append(action)

        return actions

    def get_turn_count(self):
        return self._turn_count

    def get_behavior_class(self):
        return self._strategy_class