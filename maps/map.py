import random
from .tiles import Tile, Pickup, PickupFactory, WeaponPickup, HealPickup, ItemPickup


class TurnObserver:
    def __init__(self, is_active: bool = True):
        self.is_active = is_active
        self.turns_processed = 0

    def enable(self) -> None:
        self.is_active = True

    def disable(self) -> None:
        self.is_active = False

    def handle_turn(self, game_map: "Map", turn_number: int, generator: random.Random | None = None) -> str | None:
        if not self.is_active:
            return None
        self.turns_processed += 1
        return self.on_turn_start(game_map, turn_number, generator=generator)

    def on_turn_start(self, game_map: "Map", turn_number: int, generator: random.Random | None = None) -> str | None:
        raise NotImplementedError("Subclasses must implement on_turn_start()")


class Map:
    def __init__(self, width: int, height: int, default_terrain: str = "Ground", default_ispassable: bool = True):
        self._width = width
        self._height = height
        # Basic map generation
        self._grid: list[list[Tile]] = [[Tile(q=q, r=r, terrain_name=default_terrain, is_passable=default_ispassable) for q in range(width)] for r in range(height)]

        # Collections for game architecture
        self.lanes: list["Lane"] = []
        self.bases: list["Base"] = []
        self.spawn_points: list["SpawnPoint"] = []
        self.observers: list[TurnObserver] = []

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    def attach_observer(self, observer: TurnObserver) -> None:
        if observer not in self.observers:
            self.observers.append(observer)

    def detach_observer(self, observer: TurnObserver) -> None:
        if observer in self.observers:
            self.observers.remove(observer)

    def notify_turn_start(self, turn_number: int, generator: random.Random | None = None) -> list[str]:
        events = []
        for observer in list(self.observers):
            message = observer.handle_turn(self, turn_number, generator=generator)
            if message:
                events.append(message)
        return events

    # Checks if the given coordinates are within the map boundaries
    def is_valid_position(self, position: tuple[int, int]) -> bool:
        q, r = position
        return 0 <= q < self._width and 0 <= r < self._height

    # Get title if it has valid passion
    def get_tile(self, position: tuple[int, int]) -> Tile | None:
        if not self.is_valid_position(position):
            return None
        q, r = position
        return self._grid[r][q]

    def set_tile_at(self, tile: Tile) -> None:
        if not self.is_valid_position(tile.position):
            raise ValueError(f"Tile position out of bounds: {tile.position}")
        self._grid[tile.r][tile.q] = tile

    # Check that can unit move or not
    def can_move_to(self, position: tuple[int, int], unit=None) -> bool:
        tile = self.get_tile(position)
        if tile is None:
            return False
        return tile.can_enter(unit)

    def take_pickup(self, position: tuple[int, int], unit=None) -> Pickup | str | None:
        tile = self.get_tile(position)
        if not tile or not tile.pickup:
            return None

        if unit is not None:
            return tile.collect_pickup(unit)

        item = tile.pickup
        tile.pickup = None
        return item

    # Return 6 neighbors of hex
    def get_neighbors(self, position: tuple[int, int]) -> list[tuple[int, int]]:
        if not self.is_valid_position(position):
            return []

        q, r = position
        horizontal = [(-1, 0), (1, 0)]

        if r % 2 == 0:
            vertical = [(-1, -1), (0, -1), (-1, 1), (0, 1)]
        else:
            vertical = [(0, -1), (1, -1), (0, 1), (1, 1)]

        neighbors = [(q + delta_q, r + delta_r) for delta_q, delta_r in vertical + horizontal]
        return [cell for cell in neighbors if self.is_valid_position(cell)]

    def add_lane(self, lane: "Lane") -> None:
        self.lanes.append(lane)

    def add_base(self, base: "Base") -> None:
        if len(self.bases) >= 2:
            raise ValueError("Map can only have 2 bases (Good and Evil)!")
        self.bases.append(base)

    def add_spawn_point(self, spawn_point: "SpawnPoint") -> None:
        self.spawn_points.append(spawn_point)
        self.attach_observer(spawn_point)

    def get_base_by_team(self, team: str) -> "Base | None":
        for base in self.bases:
            if base.team == team:
                return base
        return None

    def __repr__(self):
        return f"Map({self.width}, {self.height})"


class Lane:
    def __init__(self, name: str, has_bridge: bool = False):
        self.name = name  # "Top", "Middle", "Bottom"
        self.has_bridge = has_bridge
        self.tiles: list[Tile] = []  # Ordered list of line tiles

    def add_tile(self, tile: Tile) -> None:
        self.tiles.append(tile)

    def get_total_move_cost(self, unit=None) -> int:
        return sum(tile.get_enter_cost(unit) for tile in self.tiles)

    def get_next_tile(self, current_position: tuple[int, int]) -> Tile | None:
        target = tuple(current_position)
        for step, tile in enumerate(self.tiles):
            if tile.position == target and step + 1 < len(self.tiles):
                return self.tiles[step + 1]
        return None

    def is_connected(self, game_map: Map) -> bool:
        if not self.tiles:
            return False
        if not game_map.is_valid_position(self.tiles[0].position):
            return False
        for step in range(len(self.tiles) - 1):
            start = self.tiles[step].position
            end = self.tiles[step + 1].position
            if not game_map.is_valid_position(end) or end not in game_map.get_neighbors(start):
                return False
        return True

    def __repr__(self):
        return f"Lane({self.name}, bridge={self.has_bridge}, tiles_count={len(self.tiles)})"


class Shop:
    def __init__(self, catalog: list[tuple[Pickup, int]] | None = None):
        if catalog is not None:
            self.catalog = list(catalog)
        else:
            self.catalog = [(WeaponPickup(), 100), (HealPickup(), 50), (ItemPickup(), 75)]

    def add_item(self, pickup: Pickup, price: int) -> None:
        if price < 0:
            raise ValueError("Price cannot be negative!")
        self.catalog.append((pickup, price))

    def buy(self, item_name: str, unit) -> str | None:
        if unit is None or not hasattr(unit, "gold"):
            return None

        for pickup, price in self.catalog:
            if pickup.name == item_name:
                if unit.gold < price:
                    return None
                unit.gold -= price
                return pickup.clone().apply(unit)
        return None

    def __repr__(self):
        return f"Shop(items_count={len(self.catalog)})"


class Base:
    def __init__(self, team: str, spawn_position: tuple[int, int], shop_position: tuple[int, int], shop: Shop | None = None):
        self.team = team
        self.spawn_position = tuple(spawn_position)
        self.shop_position = tuple(shop_position)
        if shop is not None:
            self.shop = shop
        else:
            self.shop = Shop()

    def is_at_spawn(self, position: tuple[int, int]) -> bool:
        return tuple(position) == self.spawn_position

    def is_at_shop(self, position: tuple[int, int]) -> bool:
        return tuple(position) == self.shop_position

    def is_valid_on_map(self, game_map: Map) -> bool:
        spawn_tile = game_map.get_tile(self.spawn_position)
        shop_tile = game_map.get_tile(self.shop_position)
        if spawn_tile is None or shop_tile is None:
            return False
        return spawn_tile.can_enter() and shop_tile.can_enter()

    def buy_item(self, item_name: str, buyer_position: tuple[int, int], unit) -> str | None:
        if not self.is_at_shop(buyer_position):
            return None
        return self.shop.buy(item_name, unit)

    def __repr__(self):
        return f"Base(team={self.team}, spawn={self.spawn_position}, shop={self.shop_position})"


class SpawnPoint(TurnObserver):
    def __init__(self, position: tuple[int, int], item_type: str, chance: float = 1.0, respawn_delay: int = 0, is_fixed: bool = False, is_active: bool = True):
        super().__init__(is_active=is_active)
        self.position = tuple(position)
        self.item_type = item_type
        self.chance = chance
        self.respawn_delay = respawn_delay
        self.is_fixed = is_fixed
        self.cooldown_remaining = 0
        self.had_pickup = False

    @property
    def chance(self) -> float:
        return self._chance

    @chance.setter
    def chance(self, value: float):
        if not 0.0 <= value <= 1.0:
            raise ValueError("Chance must be between 0.0 and 1.0!")
        self._chance = value

    @property
    def respawn_delay(self) -> int:
        return self._respawn_delay

    @respawn_delay.setter
    def respawn_delay(self, value: int):
        if value < 0:
            raise ValueError("Respawn delay cannot be negative!")
        self._respawn_delay = value

    def can_spawn(self, tile: Tile | None, generator: random.Random | None = None) -> bool:
        if tile is None or not tile.can_enter() or tile.pickup is not None:
            return False
        if self.cooldown_remaining > 0:
            return False
        if generator is not None:
            active_generator = generator
        else:
            active_generator = random
        return active_generator.random() <= self.chance

    def spawn(self, game_map: Map, generator: random.Random | None = None) -> Pickup | None:
        tile = game_map.get_tile(self.position)
        if not self.can_spawn(tile, generator):
            return None

        pickup = PickupFactory.create(self.item_type)
        tile.pickup = pickup
        self.had_pickup = True
        return pickup

    def on_turn_start(self, game_map: Map, turn_number: int, generator: random.Random | None = None) -> str | None:
        tile = game_map.get_tile(self.position)
        if tile is None:
            return None

        if tile.pickup is not None:
            self.had_pickup = True
            return None

        if self.had_pickup and self.cooldown_remaining == 0 and self.respawn_delay > 0:
            self.had_pickup = False
            self.cooldown_remaining = self.respawn_delay
            return f"[Respawn] {self.item_type} at {self.position} collected; will reappear in {self.cooldown_remaining} turn(s)"

        if self.cooldown_remaining > 0:
            self.cooldown_remaining -= 1

        if self.cooldown_remaining == 0:
            spawned = self.spawn(game_map, generator=generator)
            if spawned is not None:
                return f"[Respawn] {spawned.name} appeared at {self.position} (turn {turn_number})"

        return None

    def __repr__(self):
        return f"SpawnPoint(pos={self.position}, type={self.item_type}, fixed={self.is_fixed})"