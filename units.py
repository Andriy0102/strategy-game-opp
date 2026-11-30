import random
import json
from abc import ABC, abstractmethod


class CombatStrategy(ABC):
    name = "Standard"

    @abstractmethod
    def modify_attack_damage(self, base_damage: int) -> int:
        pass

    @abstractmethod
    def modify_incoming_damage(self, incoming_damage: int) -> int:
        pass


class StandardCombat(CombatStrategy):
    name = "Standard"

    def modify_attack_damage(self, base_damage: int) -> int:
        return base_damage

    def modify_incoming_damage(self, incoming_damage: int) -> int:
        return incoming_damage


class AggressiveCombat(CombatStrategy):
    name = "Aggressive"

    def modify_attack_damage(self, base_damage: int) -> int:
        return int(base_damage * 1.25)

    def modify_incoming_damage(self, incoming_damage: int) -> int:
        return int(incoming_damage * 1.2)


class DefensiveCombat(CombatStrategy):
    name = "Defensive"

    def modify_attack_damage(self, base_damage: int) -> int:
        if base_damage <= 0:
            return 0
        return max(1, int(base_damage * 0.8))

    def modify_incoming_damage(self, incoming_damage: int) -> int:
        if incoming_damage <= 0:
            return 0
        return max(1, int(incoming_damage * 0.75))


COMBAT_STRATEGIES = {
    "Standard": StandardCombat,
    "Aggressive": AggressiveCombat,
    "Defensive": DefensiveCombat,
}


class Unit:

    def __init__(
            self,
            name: str,
            health: int,
            attack_power: int,
            speed: int,
            x: int =0,
            y: int =0,
            defense: int = 0,
            attack_range: int = 1,
            team: str = "Good",
            combat_strategy: CombatStrategy | None = None
    ):
        self.name = name
        self.max_health = health
        self.health = health
        self.attack_power = attack_power
        self.speed = speed
        self.action_points = speed
        self.x = x
        self.y = y
        self.defense = defense
        self.attack_range = attack_range
        self.team = team
        self.is_alive = True
        self.combat_strategy = combat_strategy if combat_strategy is not None else StandardCombat()


    def set_combat_strategy(self, strategy: CombatStrategy) -> None:
        self.combat_strategy = strategy

    def __del__(self):
        print(f"[Del] Об'єкт юніта '{self.name}' знищено з пам'яті")

    def get_info(self) -> str:
        status = "Живий" if self.is_alive else "Знищений"
        return f"Юніт:{self.name} | HP: {self.health}|{self.max_health} | Позиція: ({self.x}, {self.y}) | Стан: {status}"

    def move(self, new_x: int, new_y: int, move_cost: int = 1) -> bool:
        if not self.is_alive or move_cost < 0 or self.action_points < move_cost:
             return False

        self.action_points -= move_cost
        self.x = new_x
        self.y = new_y
        return True

    def take_damage(self, damage: int, ignore_defense: bool = False )-> int:
        if not self.is_alive or damage <= 0:
            return 0

        actual_damage = damage if ignore_defense else max(1, damage - self.defense)
        actual_damage = self.combat_strategy.modify_incoming_damage(actual_damage)

        self.health -= actual_damage
        if self.health <= 0:
            self.health = 0
            self.is_alive = False
        return actual_damage

    def attack(self, target) -> int:
        if not self.is_alive or not getattr(target, "is_alive", True):
            return 0

        cost = 2
        if self.action_points < cost:
            return 0

        self.action_points -= cost
        damage = self.combat_strategy.modify_attack_damage(self.attack_power)
        dealt = target.take_damage(damage)
        return dealt if dealt is not None else damage

    def reset_turn(self):
        self.action_points = self.speed

    def heal(self, amount: int) -> int:
        if not self.is_alive or amount <= 0:
            return 0
        old_health = self.health
        self.health += amount
        if self.health > self.max_health:
            self.health = self.max_health
        return self.health - old_health

    def apply_pickup(self, pickup_type: str) -> bool:
        if not self.is_alive:
            return False
        if pickup_type == "Heal":
            self.heal(30)
            return True
        elif pickup_type == "Weapon":
            self.attack_power += 5
            return True
        elif pickup_type == "Ability":
            self.action_points = self.speed
            return True
        return False

    def special_ability(self, target=None) -> bool:
        return False

    def distance_to(self, target: "Unit") -> int:
        return abs(self.x - target.x) + abs(self.y - target.y)

    def can_attack(self, target: "Unit") -> bool:
        if not self.is_alive or not getattr(target, "is_alive", True):
            return False
        if self.team == getattr(target, "team", self.team):
            return False
        if self.action_points < 2:
            return False
        return self.distance_to(target) <= self.attack_range

    def to_dict(self) -> dict:
        return {
            "type": self.__class__.__name__,
            "name": self.name,
            "max_health": self.max_health,
            "health": self.health,
            "attack_power": self.attack_power,
            "speed": self.speed,
            "action_points": self.action_points,
            "x": self.x,
            "y": self.y,
            "defense": self.defense,
            "attack_range": self.attack_range,
            "team": self.team,
            "is_alive": self.is_alive,
            "combat_strategy": self.combat_strategy.name,
        }


class Warrior(Unit):

    def __init__(
            self,
            name: str,
            health: int = 120,
            attack_power: int = 20,
            speed: int = 3,
            x: int = 0,
            y: int = 0,
            defense: int = 5,
            attack_range: int = 1,
            team: str = "Good"
    ):
        super().__init__(name, health, attack_power, speed, x, y, defense, attack_range, team)
        self.rage_active = False

    def take_damage(self, damage: int, ignore_defense: bool = False) -> int:
        if not self.is_alive or damage <= 0:
            return 0
        if ignore_defense:
            return super().take_damage(damage, ignore_defense=True)

        reduced_damage = damage - (self.defense + 2)
        if reduced_damage < 1:
            reduced_damage = 1
        return super().take_damage(reduced_damage, ignore_defense=True)

    def attack(self, target) -> int:
        if not self.is_alive or not target.is_alive:
            return 0

        cost = 2
        if self.action_points < cost:
            return 0

        self.action_points -= cost
        if self.rage_active:
            base_damage = int(self.attack_power * 1.5)
            self.rage_active = False
        else:
            base_damage = self.attack_power

        damage = self.combat_strategy.modify_attack_damage(base_damage)
        dealt = target.take_damage(damage)
        if dealt is None:
            return damage
        return dealt

    def special_ability(self, target=None) -> bool:
        if not self.is_alive or self.action_points < 1 or self.rage_active:
            return False
        self.action_points -= 1
        self.rage_active = True
        return True

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["rage_active"] = self.rage_active
        return data


class Archer(Unit):

    def __init__(
            self,
            name: str,
            health: int = 85,
            attack_power: int = 18,
            speed: int = 4,
            x: int = 0,
            y: int = 0,
            defense: int = 1,
            attack_range: int = 3,
            team: str = "Good"
    ):
        super().__init__(name, health, attack_power, speed, x, y, defense, attack_range, team)

    def attack(self, target) -> int:
        if not self.is_alive or not target.is_alive:
            return 0
        cost = 2
        if self.action_points < cost:
            return 0

        self.action_points -= cost
        distance = abs(self.x - target.x) + abs(self.y - target.y)
        if distance >= 2:
            base_damage = self.attack_power + 5
        else:
            base_damage = self.attack_power

        damage = self.combat_strategy.modify_attack_damage(base_damage)
        dealt = target.take_damage(damage, ignore_defense=True)
        if dealt is None:
            return damage
        return dealt

    def special_ability(self, target=None) -> bool:
        if not self.is_alive or target is None or not target.is_alive:
            return False
        if self.action_points < 2:
            return False

        self.action_points -= 2
        target.take_damage(self.attack_power + 10, ignore_defense=True)
        return True


class Mage(Unit):

    def __init__(
            self,
            name: str,
            health: int = 70,
            attack_power: int = 22,
            speed: int = 3,
            x: int = 0,
            y: int = 0,
            defense: int = 0,
            attack_range: int = 2,
            team: str = "Good",
            mana: int = 40
    ):
        super().__init__(name, health, attack_power, speed, x, y, defense, attack_range, team)
        self.max_mana = mana
        self.mana = mana

    def attack(self, target) -> int:
        if not self.is_alive or not target.is_alive:
            return 0
        cost = 2
        if self.action_points < cost:
            return 0

        self.action_points -= cost
        damage = self.combat_strategy.modify_attack_damage(self.attack_power)
        dealt = target.take_damage(damage, ignore_defense=True)
        if dealt is None:
            return damage
        return dealt

    def special_ability(self, target=None) -> bool:
        if not self.is_alive or target is None or not target.is_alive:
            return False
        if self.action_points < 2 or self.mana < 20:
            return False

        self.action_points -= 2
        self.mana -= 20
        target.heal(25)
        return True

    def reset_turn(self):
        super().reset_turn()
        self.mana += 10
        if self.mana > self.max_mana:
            self.mana = self.max_mana

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["max_mana"] = self.max_mana
        data["mana"] = self.mana
        return data


class Scout(Unit):

    def __init__(
            self,
            name: str,
            health: int = 80,
            attack_power: int = 14,
            speed: int = 6,
            x: int = 0,
            y: int = 0,
            defense: int = 1,
            attack_range: int = 1,
            team: str = "Good",
            dodge_chance: float = 0.25
    ):
        super().__init__(name, health, attack_power, speed, x, y, defense, attack_range, team)
        self.dodge_chance = dodge_chance
        self.sprint_used = False

    def take_damage(self, damage: int, ignore_defense: bool = False) -> int:
        if not self.is_alive or damage <= 0:
            return 0
        if random.random() < self.dodge_chance:
            return 0
        return super().take_damage(damage, ignore_defense=ignore_defense)

    def move(self, new_x: int, new_y: int, move_cost: int = 1) -> bool:
        if move_cost > 1:
            effective_cost = move_cost - 1
        else:
            effective_cost = move_cost
        return super().move(new_x, new_y, effective_cost)

    def special_ability(self, target=None) -> bool:
        if not self.is_alive or self.sprint_used:
            return False
        self.sprint_used = True
        self.action_points += 2
        return True

    def reset_turn(self):
        super().reset_turn()
        self.sprint_used = False

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["dodge_chance"] = self.dodge_chance
        data["sprint_used"] = self.sprint_used
        return data


UNIT_CLASSES = {
    "Unit": Unit,
    "Warrior": Warrior,
    "Archer": Archer,
    "Mage": Mage,
    "Scout": Scout,
}


def _unit_from_dict(data: dict) -> Unit:
    unit_type = data.get("type", "Unit")
    unit_cls = UNIT_CLASSES.get(unit_type, Unit)

    unit = unit_cls(
        name=data["name"],
        health=data["max_health"],
        attack_power=data["attack_power"],
        speed=data["speed"],
        x=data.get("x", 0),
        y=data.get("y", 0),
        defense=data.get("defense", 0),
        attack_range=data.get("attack_range", 1),
        team=data.get("team", "Good"),
    )
    unit.health = data.get("health", unit.max_health)
    unit.action_points = data.get("action_points", unit.speed)
    unit.is_alive = data.get("is_alive", unit.health > 0)

    strategy_name = data.get("combat_strategy", "Standard")
    strategy_cls = COMBAT_STRATEGIES.get(strategy_name, StandardCombat)
    unit.set_combat_strategy(strategy_cls())

    if isinstance(unit, Warrior):
        unit.rage_active = data.get("rage_active", False)
    elif isinstance(unit, Mage):
        unit.max_mana = data.get("max_mana", unit.max_mana)
        unit.mana = data.get("mana", unit.max_mana)
    elif isinstance(unit, Scout):
        unit.dodge_chance = data.get("dodge_chance", 0.25)
        unit.sprint_used = data.get("sprint_used", False)

    return unit


class Squad:

    def __init__(self, name: str):
        self.name = name
        self.units: list[Unit] = []

    def add_unit(self, unit: Unit) -> None:
        if unit not in self.units:
            self.units.append(unit)

    def remove_unit(self, unit: Unit) -> None:
        if unit in self.units:
            self.units.remove(unit)

    def get_alive_units(self) -> list[Unit]:
        return [u for u in self.units if u.is_alive]

    def get_total_health(self) -> int:
        return sum(u.health for u in self.get_alive_units())

    def clear_dead_units(self) -> None:
        self.units = [u for u in self.units if u.is_alive]

    def move_squad(self, cost: int = 1) -> bool:
        alive = self.get_alive_units()
        if not alive:
            return False

        if all(u.action_points >= cost for u in alive):
            for u in alive:
                u.move(u.x + 1, u.y)
            return True
        return False

    def attack_target(self, target: Unit) -> int:
        total_damage = 0
        for unit in self.get_alive_units():
            if unit.action_points >= 2:
                total_damage += unit.attack(target)
        return total_damage

    def __str__(self) -> str:
        alive_count = len(self.get_alive_units())
        total_count = len(self.units)
        return f"Загін '{self.name}' [{alive_count}/{total_count} живих | Загальне HP: {self.get_total_health()}] "

    def __len__(self) -> int:
        return len(self.units)

    def __getitem__(self,index: int) -> Unit:
        return self.units[index]

    def find_by_name(self, name: str) -> Unit | None:
        target_name = name.strip().lower()
        for unit in self.units:
            if unit.name.lower() == target_name:
                return unit
        return None

    def filter_by_type(self, unit_type: type) -> list[Unit]:
        return [u for u in self.units if isinstance(u, unit_type)]

    def filter_by_health(self, min_health: int) -> list[Unit]:
        return [u for u in self.units if u.health >= min_health]

    def sort_units(self, by: str = "health", reverse: bool = True) -> list[Unit]:
        allowed_fields = ["health", "attack_power", "speed", "defense", "name"]
        if by not in allowed_fields:
            raise ValueError(f"Непідтримуване поле сортування: {by}")

        def get_sort_value(unit: Unit):
            if by == "health":
                return unit.health
            elif by == "attack_power":
                return unit.attack_power
            elif by == "speed":
                return unit.speed
            elif by == "defense":
                return unit.defense
            return unit.name

        self.units.sort(key=get_sort_value, reverse=reverse)
        return self.units

    def save_to_file(self, filepath: str) -> None:
        data = {
            "squad_name": self.name,
            "units": [u.to_dict() for u in self.units],
        }
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

    @classmethod
    def load_from_file(cls, filepath: str) -> "Squad":
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)

        squad = cls(data["squad_name"])
        for unit_data in data.get("units", []):
            unit = _unit_from_dict(unit_data)
            squad.add_unit(unit)
        return squad

    def set_squad_strategy(self, strategy_cls: type[CombatStrategy]) -> None:
        for unit in self.get_alive_units():
            unit.set_combat_strategy(strategy_cls())

    def get_total_attack_power(self) -> int:
        return sum(
            u.combat_strategy.modify_attack_damage(u.attack_power)
            for u in self.get_alive_units()
        )

    def is_defeated(self) -> bool:
        return len(self.get_alive_units()) == 0


class UnitFactory(ABC):

    UNIT_COSTS = {
        "Warrior": 50,
        "Archer": 45,
        "Mage": 60,
        "Scout": 35,
    }

    def __init__(self, team: str, gold: int = 200, spawn_x: int = 0, spawn_y: int = 0):
        self.team = team
        self.gold = gold
        self.spawn_x = spawn_x
        self.spawn_y = spawn_y

    def get_unit_cost(self, unit_type: str) -> int:
        if unit_type not in self.UNIT_COSTS:
            raise ValueError(f"Невідомий тип юніта: {unit_type}")
        return self.UNIT_COSTS[unit_type]

    @abstractmethod
    def create_unit(self, unit_type: str, name: str) -> Unit:
        pass

    def recruit_unit(self, unit_type: str, name: str) -> Unit:
        cost = self.get_unit_cost(unit_type)
        if self.gold < cost:
            raise ValueError(f"Недостатньо золота для найму {unit_type}: потрібно {cost}, є {self.gold}")
        self.gold -= cost
        return self.create_unit(unit_type, name)

    def create_squad(self, squad_name: str, unit_specs: list[tuple[str, str]]) -> Squad:
        squad = Squad(squad_name)
        for unit_type, unit_name in unit_specs:
            unit = self.recruit_unit(unit_type, unit_name)
            squad.add_unit(unit)
        return squad


class GoodBarracks(UnitFactory):

    def __init__(self, gold: int = 200, spawn_x: int = 0, spawn_y: int = 0):
        super().__init__(team="Good", gold=gold, spawn_x=spawn_x, spawn_y=spawn_y)

    def create_unit(self, unit_type: str, name: str) -> Unit:
        self.get_unit_cost(unit_type)
        unit_cls = UNIT_CLASSES[unit_type]
        unit = unit_cls(name=name, x=self.spawn_x, y=self.spawn_y, team=self.team)
        unit.max_health += 10
        unit.health += 10
        unit.defense += 1
        return unit


class EvilBarracks(UnitFactory):

    def __init__(self, gold: int = 200, spawn_x: int = 0, spawn_y: int = 0):
        super().__init__(team="Evil", gold=gold, spawn_x=spawn_x, spawn_y=spawn_y)

    def create_unit(self, unit_type: str, name: str) -> Unit:
        self.get_unit_cost(unit_type)
        unit_cls = UNIT_CLASSES[unit_type]
        unit = unit_cls(name=name, x=self.spawn_x, y=self.spawn_y, team=self.team)
        unit.attack_power += 3
        unit.speed += 1
        unit.action_points = unit.speed
        return unit


if __name__ == "__main__":
    warrior = Unit(name="Андрій", health=100, attack_power=20, speed=5, x=0, y=0 )
    enemy = Unit(name="Ворог", health=40, attack_power=10, speed=3, x=1, y=1 )

    #ТЕСТ
    print("\n Демонмстрація переміщення ")
    warrior.move(1,0)

    print("\n Демонстрація атаки ")
    warrior.attack(enemy)
    warrior.attack(enemy)

    print("\n Ластовий стан ")
    print(warrior.get_info())
    print(enemy.get_info())