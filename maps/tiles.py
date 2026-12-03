import copy


class Terrain:
    def __init__(self, name: str = "Ground", is_passable: bool = True, move_cost: int = 1, type_key: str | None = None):
        if move_cost < 1:
            raise ValueError("Move cost must be at least 1!")
        self.name = name
        self.is_passable = is_passable
        self.move_cost = move_cost
        if type_key is None:
            self.type_key = name
        else:
            self.type_key = type_key
        self.save_fields = ("name", "is_passable", "move_cost")

    def can_pass(self, unit=None) -> bool:
        return self.is_passable

    def enter_cost(self, unit=None) -> int:
        return self.move_cost

    def on_enter(self, unit=None) -> str | None:
        return None

    def clone(self) -> "Terrain":
        return copy.deepcopy(self)

    def __repr__(self):
        return f"{self.__class__.__name__}(name={self.name!r}, passable={self.is_passable}, cost={self.move_cost})"


class RiverTerrain(Terrain):
    def __init__(self, move_cost: int = 3):
        super().__init__(name="River", is_passable=True, move_cost=move_cost, type_key="River")

    def enter_cost(self, unit=None) -> int:
        if unit is not None and getattr(unit, "speed", 0) >= 4:
            reduced = self.move_cost - 1
            if reduced < 1:
                return 1
            return reduced
        return self.move_cost

    def on_enter(self, unit=None) -> str | None:
        if unit is not None and getattr(unit, "speed", 0) < 4:
            return f"{unit.name} slows down in the river"
        return None


class ForestTerrain(Terrain):
    def __init__(self, move_cost: int = 2, is_passable: bool = False):
        super().__init__(name="Forest", is_passable=is_passable, move_cost=move_cost, type_key="Forest")
        self.save_fields = ("name", "is_passable", "move_cost", "cover_bonus")
        self.cover_bonus = 3

    def can_pass(self, unit=None) -> bool:
        if unit is not None and getattr(unit, "attack_power", 0) >= 20:
            return True
        return self.is_passable

    def on_enter(self, unit=None) -> str | None:
        if unit is not None:
            return f"{unit.name} gains forest cover (protection +{self.cover_bonus})"
        return None


class TerrainLibrary:
    prototypes: dict[str, Terrain] = {
        "Ground": Terrain(name="Ground", is_passable=True, move_cost=1, type_key="Ground"),
        "River": RiverTerrain(),
        "Forest": ForestTerrain(),
        "Bridge": Terrain(name="Bridge", is_passable=True, move_cost=1, type_key="Bridge"),
    }

    @classmethod
    def register(cls, name: str, prototype: Terrain) -> None:
        cls.prototypes[name] = prototype

    @classmethod
    def get(cls, name: str) -> Terrain:
        if name in cls.prototypes:
            return cls.prototypes[name].clone()
        return cls.prototypes["Ground"].clone()

    @classmethod
    def create(cls, type_name: str, **params) -> Terrain:
        terrain = cls.get(type_name)
        for key, value in params.items():
            if value is not None and hasattr(terrain, key):
                setattr(terrain, key, value)
        return terrain


class Pickup:
    def __init__(self, name: str, value: int = 0):
        if value < 0:
            raise ValueError("Pickup cannot be negative!")
        self.name = name
        self.value = value
        self.save_fields = ("name", "value")

    def apply(self, unit) -> str:
        raise NotImplementedError("Subclasses must implement apply()")

    def clone(self, **params) -> "Pickup":
        copied = copy.deepcopy(self)
        for key, value in params.items():
            if hasattr(copied, key):
                setattr(copied, key, value)
        return copied

    def __repr__(self):
        return f"{self.__class__.__name__}(name={self.name!r}, value={self.value})"


class PickupFactory:
    creators: dict[str, type[Pickup] | Pickup] = {}

    @classmethod
    def register(cls, key: str, creator) -> None:
        cls.creators[key] = creator

    @classmethod
    def create(cls, key: str, **params) -> Pickup:
        if key not in cls.creators:
            raise ValueError(f"Unknown Pickup type: {key}")
        creator = cls.creators[key]
        if isinstance(creator, Pickup):
            return creator.clone(**params)
        return creator(**params)


class GoldPickup(Pickup):
    def __init__(self, name: str = "Gold", value: int = 50, amount: int | None = None):
        if amount is not None:
            resolved_value = amount
        else:
            resolved_value = value
        super().__init__(name=name, value=resolved_value)

    def apply(self, unit) -> str:
        if unit is not None and hasattr(unit, "gold"):
            unit.gold += self.value
        return f"{self.name}: +{self.value}"


class WeaponPickup(Pickup):
    def __init__(self, name: str = "Weapon", bonus: int = 10, value: int = 100):
        super().__init__(name=name, value=value)
        self.bonus = bonus
        self.save_fields = ("name", "value", "bonus")

    def apply(self, unit) -> str:
        if unit is not None and hasattr(unit, "attack_power"):
            unit.attack_power += self.bonus
        return f"{self.name}: +{self.bonus}"


class HealPickup(Pickup):
    def __init__(self, name: str = "Heal", heal: int = 10, value: int = 50):
        super().__init__(name=name, value=value)
        self.heal = heal
        self.save_fields = ("name", "value", "heal")

    def apply(self, unit) -> str:
        healed = self.heal
        if unit is not None and hasattr(unit, "health") and hasattr(unit, "max_health"):
            before = unit.health
            total = unit.health + self.heal
            if total > unit.max_health:
                unit.health = unit.max_health
            else:
                unit.health = total
            healed = unit.health - before
        return f"{self.name}:HP +{healed}"


class ItemPickup(Pickup):
    def __init__(self, name: str = "Speed Scroll", bonus: int = 1, value: int = 75):
        super().__init__(name=name, value=value)
        self.bonus = bonus
        self.save_fields = ("name", "value", "bonus")

    def apply(self, unit) -> str:
        if unit is not None:
            if hasattr(unit, "speed"):
                unit.speed += self.bonus
            if hasattr(unit, "action_points"):
                unit.action_points += self.bonus
        return f"{self.name}:speed +{self.bonus}"


PickupFactory.register("Gold", GoldPickup)
PickupFactory.register("GoldPickup", GoldPickup)
PickupFactory.register("Weapon", WeaponPickup)
PickupFactory.register("WeaponPickup", WeaponPickup)
PickupFactory.register("Heal", HealPickup)
PickupFactory.register("HealPickup", HealPickup)
PickupFactory.register("Item", ItemPickup)
PickupFactory.register("Ability", ItemPickup)
PickupFactory.register("ItemPickup", ItemPickup)


class Tile:
    def __init__(self, q: int = 0, r: int = 0, terrain_name: str = "Ground", is_passable: bool | None = None):
        self.position = (q, r)
        self._terrain = TerrainLibrary.get(terrain_name)
        if is_passable is not None:
            self.is_passable = is_passable
        else:
            self.is_passable = self._terrain.is_passable
        self.pickup: Pickup | None = None  # An object in a tile

    @property
    def position(self) -> tuple[int, int]:
        return self._q, self._r

    # Protect coordinates from invalid types or negative indices
    @position.setter
    def position(self, coords: tuple[int, int]):
        if not isinstance(coords, tuple) or len(coords) != 2:
            raise TypeError("Position must be a tuple of two integers")

        q, r = coords
        if not isinstance(q, int) or not isinstance(r, int):
            raise TypeError("Coordinates must be integers")
        if q < 0 or r < 0:
            raise ValueError("Coordinates cannot be negative!")

        self._q, self._r = q, r

    @property
    def q(self) -> int:
        return self._q

    @property
    def r(self) -> int:
        return self._r

    @property
    def terrain(self) -> Terrain:
        return self._terrain

    @terrain.setter
    def terrain(self, value: Terrain):
        self._terrain = value
        self.is_passable = value.is_passable

    @property
    def terrain_name(self) -> str:
        return self._terrain.name

    @terrain_name.setter
    def terrain_name(self, value: str):
        self.terrain = TerrainLibrary.get(value)

    @property
    def move_cost(self) -> int:
        return self._terrain.move_cost

    def can_enter(self, unit=None) -> bool:
        if not self.is_passable:
            return False
        return self._terrain.can_pass(unit)

    def get_enter_cost(self, unit=None) -> int:
        cost = self._terrain.enter_cost(unit)
        if cost < 1:
            return 1
        return cost

    def collect_pickup(self, unit=None) -> str | None:
        if self.pickup is None:
            return None
        result = self.pickup.apply(unit)
        self.pickup = None
        return result

    def clone(self) -> "Tile":
        copied = Tile(q=self.q, r=self.r, terrain_name="Ground", is_passable=self.is_passable)
        copied._terrain = self._terrain.clone()
        copied.is_passable = self.is_passable
        if self.pickup is not None:
            copied.pickup = self.pickup.clone()
        return copied

    def __repr__(self):
        if self.is_passable:
            passable_text = "passable"
        else:
            passable_text = "not passable"

        if self.pickup:
            pickup_text = self.pickup
        else:
            pickup_text = ""

        return f"Tile({self.q}, {self.r}) is {self.terrain_name} {passable_text}, pickup: {pickup_text}"