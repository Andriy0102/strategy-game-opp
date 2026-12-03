from .map import Map, Lane, Base, SpawnPoint, Shop
from .tiles import Tile, TerrainLibrary, Terrain, Pickup


class MapTheme:
    def __init__(self, name: str, terrains: type[TerrainLibrary] | None = None, loot_kinds: list[str] | None = None):
        self.name = name
        if terrains is not None:
            self.terrains = terrains
        else:
            self.terrains = TerrainLibrary
        if loot_kinds is not None:
            self.loot_kinds = loot_kinds
        else:
            self.loot_kinds = ["Gold", "Weapon", "Heal", "Ability"]

    def get_terrain(self, name: str) -> Terrain:
        return self.terrains.get(name)

    def __repr__(self):
        return f"MapTheme(name={self.name}, loot_kinds={self.loot_kinds})"


class MapValidator:
    @staticmethod
    def validate(game_map: Map) -> list[str]:
        errors = []
        if not MapValidator.check_bases(game_map):
            errors.append("Invalid bases: Map must contain 2 valid bases ('Good' and 'Evil') with distinct spawn and shop positions.")
        if not MapValidator.check_lanes(game_map):
            errors.append("Invalid lanes: Map must contain at least one connected path/lane.")
        if not MapValidator.check_spawn_points(game_map):
            errors.append("Invalid spawn points: Some spawn points are out of bounds or on non-enterable terrain.")
        return errors

    @staticmethod
    def check_bases(game_map: Map) -> bool:
        teams = [base.team for base in game_map.bases]
        if len(game_map.bases) != 2 or "Good" not in teams or "Evil" not in teams:
            return False
        for base in game_map.bases:
            if base.spawn_position == base.shop_position:
                return False
            if not base.is_valid_on_map(game_map):
                return False
        return True

    @staticmethod
    def check_lanes(game_map: Map) -> bool:
        if len(game_map.lanes) == 0:
            return False
        for lane in game_map.lanes:
            if not lane.tiles or not lane.is_connected(game_map):
                return False
            for tile in lane.tiles:
                if not tile.can_enter():
                    return False
        return True

    @staticmethod
    def check_spawn_points(game_map: Map) -> bool:
        for spawn_point in game_map.spawn_points:
            if not game_map.is_valid_position(spawn_point.position):
                return False
            tile = game_map.get_tile(spawn_point.position)
            if tile is None or not tile.can_enter():
                return False
        return True


class EditorCommand:
    def description(self) -> str:
        raise NotImplementedError("Subclasses must implement description()")

    def execute(self) -> bool:
        raise NotImplementedError("Subclasses must implement execute()")

    def undo(self) -> None:
        raise NotImplementedError("Subclasses must implement undo()")


class SetTileCommand(EditorCommand):
    def __init__(self, game_map: Map, q: int, r: int, new_tile: Tile):
        self.game_map = game_map
        self.q = q
        self.r = r
        self.new_tile = new_tile.clone()
        self.previous_tile: Tile | None = None

    def description(self) -> str:
        return f"SetTile({self.q}, {self.r} -> {self.new_tile.terrain_name})"

    def execute(self) -> bool:
        current_tile = self.game_map.get_tile((self.q, self.r))
        if current_tile is None:
            return False

        self.previous_tile = current_tile.clone()
        current_tile.terrain = self.new_tile.terrain.clone()
        current_tile.is_passable = self.new_tile.is_passable
        if self.new_tile.pickup is not None:
            current_tile.pickup = self.new_tile.pickup.clone()
        else:
            current_tile.pickup = None
        return True

    def undo(self) -> None:
        if self.previous_tile is None:
            return
        current_tile = self.game_map.get_tile((self.q, self.r))
        if current_tile is None:
            return

        current_tile.terrain = self.previous_tile.terrain.clone()
        current_tile.is_passable = self.previous_tile.is_passable
        if self.previous_tile.pickup is not None:
            current_tile.pickup = self.previous_tile.pickup.clone()
        else:
            current_tile.pickup = None


class SetPickupCommand(EditorCommand):
    def __init__(self, game_map: Map, q: int, r: int, pickup: Pickup | None):
        self.game_map = game_map
        self.q = q
        self.r = r
        if pickup is not None:
            self.pickup = pickup.clone()
        else:
            self.pickup = None
        self.previous_pickup: Pickup | None = None
        self.executed = False

    def description(self) -> str:
        if self.pickup is not None:
            name = self.pickup.name
        else:
            name = "None"
        return f"SetPickup({self.q}, {self.r} -> {name})"

    def execute(self) -> bool:
        tile = self.game_map.get_tile((self.q, self.r))
        if tile is None or not tile.can_enter():
            return False

        if tile.pickup is not None:
            self.previous_pickup = tile.pickup.clone()
        else:
            self.previous_pickup = None

        if self.pickup is not None:
            tile.pickup = self.pickup.clone()
        else:
            tile.pickup = None

        self.executed = True
        return True

    def undo(self) -> None:
        if not self.executed:
            return
        tile = self.game_map.get_tile((self.q, self.r))
        if tile is None:
            return

        if self.previous_pickup is not None:
            tile.pickup = self.previous_pickup.clone()
        else:
            tile.pickup = None


class ApplyThemeCommand(EditorCommand):
    def __init__(self, editor: "MapEditor", new_theme: MapTheme, replace_ground_only: bool = True):
        self.editor = editor
        self.new_theme = new_theme
        self.replace_ground_only = replace_ground_only
        self.previous_theme: MapTheme | None = None
        self.tile_backups: list[tuple[int, int, Terrain, bool]] = []

    def description(self) -> str:
        return f"ApplyTheme({self.new_theme.name})"

    def execute(self) -> bool:
        self.previous_theme = self.editor.theme
        previous_ground_name = self.previous_theme.get_terrain("Ground").name
        new_ground = self.new_theme.get_terrain("Ground")
        self.tile_backups.clear()

        for r in range(self.editor.map.height):
            for q in range(self.editor.map.width):
                tile = self.editor.map.get_tile((q, r))
                if tile is None:
                    continue
                if not self.replace_ground_only or tile.terrain_name == previous_ground_name:
                    self.tile_backups.append((q, r, tile.terrain.clone(), tile.is_passable))
                    tile.terrain = new_ground.clone()
                    tile.is_passable = new_ground.is_passable

        self.editor.theme = self.new_theme
        return True

    def undo(self) -> None:
        if self.previous_theme is not None:
            self.editor.theme = self.previous_theme
        for q, r, terrain, is_passable in self.tile_backups:
            tile = self.editor.map.get_tile((q, r))
            if tile is not None:
                tile.terrain = terrain.clone()
                tile.is_passable = is_passable


class MapEditor:
    def __init__(self, width: int = 10, height: int = 10, theme: MapTheme | None = None, existing_map: Map | None = None):
        if theme is not None:
            self.theme = theme
        else:
            self.theme = MapTheme("DefaultTheme")

        if existing_map is not None:
            self.map = existing_map
        else:
            self.map = Map(width, height, default_terrain=self.theme.get_terrain("Ground").name)

        self.undo_stack: list[EditorCommand] = []
        self.redo_stack: list[EditorCommand] = []

    def execute(self, command: EditorCommand) -> bool:
        if command.execute():
            self.undo_stack.append(command)
            self.redo_stack.clear()
            return True
        return False

    def undo(self) -> str | None:
        if not self.undo_stack:
            return None
        command = self.undo_stack.pop()
        command.undo()
        self.redo_stack.append(command)
        return command.description()

    def redo(self) -> str | None:
        if not self.redo_stack:
            return None
        command = self.redo_stack.pop()
        command.execute()
        self.undo_stack.append(command)
        return command.description()

    def set_tile(self, q: int, r: int, new_tile: Tile) -> bool:
        command = SetTileCommand(self.map, q, r, new_tile)
        return self.execute(command)

    def set_pickup(self, q: int, r: int, pickup: Pickup | None) -> bool:
        command = SetPickupCommand(self.map, q, r, pickup)
        return self.execute(command)

    def add_lane(self, lane: Lane) -> bool:
        self.map.add_lane(lane)
        return True

    def add_base(self, base: Base) -> bool:
        try:
            self.map.add_base(base)
            return True
        except ValueError:
            return False

    def add_spawn_point(self, spawn_point: SpawnPoint) -> bool:
        try:
            self.map.add_spawn_point(spawn_point)
            return True
        except ValueError:
            return False

    def apply_theme(self, theme: MapTheme, replace_ground_only: bool = True) -> MapTheme:
        command = ApplyThemeCommand(self, theme, replace_ground_only=replace_ground_only)
        self.execute(command)
        return self.theme

    def create_level(self) -> Map:
        errors = MapValidator.validate(self.map)
        if errors:
            raise ValueError("Level validation failed:\n" + "\n".join(errors))
        return self.map


class MapBuilder:
    def __init__(self, width: int = 9, height: int = 5, theme: MapTheme | None = None):
        if theme is not None:
            self.theme = theme
        else:
            self.theme = MapTheme("DefaultTheme")
        self.game_map = Map(width, height, default_terrain=self.theme.get_terrain("Ground").name)

    def with_terrain_cells(self, positions: list[tuple[int, int]], terrain_name: str, is_passable: bool | None = None) -> "MapBuilder":
        for q, r in positions:
            tile = self.game_map.get_tile((q, r))
            if tile is not None:
                tile.terrain = self.theme.get_terrain(terrain_name)
                if is_passable is not None:
                    tile.is_passable = is_passable
        return self

    def with_river_column(self, col_q: int, bridge_rows: list[int] | None = None) -> "MapBuilder":
        if bridge_rows is not None:
            bridges = set(bridge_rows)
        else:
            bridges = set()

        for r in range(self.game_map.height):
            tile = self.game_map.get_tile((col_q, r))
            if tile is None:
                continue
            if r in bridges:
                terrain_name = "Bridge"
            else:
                terrain_name = "River"
            tile.terrain = self.theme.get_terrain(terrain_name)
        return self

    def with_forest_zone(self, positions: list[tuple[int, int]], passable: bool = True) -> "MapBuilder":
        return self.with_terrain_cells(positions, "Forest", is_passable=passable)

    def with_base(self, team: str, spawn_position: tuple[int, int], shop_position: tuple[int, int], shop: Shop | None = None) -> "MapBuilder":
        base = Base(team=team, spawn_position=spawn_position, shop_position=shop_position, shop=shop)
        self.game_map.add_base(base)
        return self

    def with_lane(self, name: str, coords: list[tuple[int, int]], has_bridge: bool = False) -> "MapBuilder":
        lane = Lane(name=name, has_bridge=has_bridge)
        for pos in coords:
            tile = self.game_map.get_tile(pos)
            if tile is None:
                raise ValueError(f"Lane '{name}' references invalid position {pos}")
            lane.add_tile(tile)
        self.game_map.add_lane(lane)
        return self

    def with_spawn_point(self, position: tuple[int, int], item_type: str, chance: float = 1.0, respawn_delay: int = 2, is_fixed: bool = True, spawn_immediately: bool = True) -> "MapBuilder":
        spawn_point = SpawnPoint(position=position, item_type=item_type, chance=chance, respawn_delay=respawn_delay, is_fixed=is_fixed)
        self.game_map.add_spawn_point(spawn_point)
        if spawn_immediately:
            spawn_point.spawn(self.game_map)
        return self

    def build(self, validate: bool = True) -> Map:
        if validate:
            errors = MapValidator.validate(self.game_map)
            if errors:
                raise ValueError("Map build validation failed:\n" + "\n".join(errors))
        return self.game_map