import json

from .map import Map, Lane, Shop, Base, SpawnPoint
from .tiles import Tile, Terrain, TerrainLibrary, Pickup, PickupFactory


class MapConverter:
    def __init__(self, terrain_library: type[TerrainLibrary] | None = None, pickup_factory: type[PickupFactory] | None = None):
        if terrain_library is not None:
            self.terrain_library = terrain_library
        else:
            self.terrain_library = TerrainLibrary

        if pickup_factory is not None:
            self.pickup_factory = pickup_factory
        else:
            self.pickup_factory = PickupFactory

    def pack_fields(self, obj, field_names: tuple[str, ...]) -> dict:
        params = {}
        for field_name in field_names:
            params[field_name] = getattr(obj, field_name)
        return params

    def terrain_to_dict(self, terrain: Terrain) -> dict:
        return {
            "type": terrain.type_key,
            "params": self.pack_fields(terrain, terrain.save_fields),
        }

    def terrain_from_dict(self, data) -> Terrain:
        if isinstance(data, str):
            return self.terrain_library.get(data)
        type_name = data.get("type", "Ground")
        params = data.get("params", {})
        return self.terrain_library.create(type_name, **params)

    def pickup_to_dict(self, pickup: Pickup) -> dict:
        return {
            "type": pickup.__class__.__name__,
            "params": self.pack_fields(pickup, pickup.save_fields),
        }

    def pickup_from_dict(self, data: dict) -> Pickup:
        p_type = data.get("type", "GoldPickup")
        params = data.get("params", {})
        return self.pickup_factory.create(p_type, **params)

    def tile_to_dict(self, tile: Tile) -> dict:
        pickup_data = None
        if tile.pickup is not None:
            pickup_data = self.pickup_to_dict(tile.pickup)

        return {
            "q": tile.q,
            "r": tile.r,
            "terrain": self.terrain_to_dict(tile.terrain),
            "is_passable": tile.is_passable,
            "pickup": pickup_data,
        }

    def tile_from_dict(self, data: dict) -> Tile:
        if "terrain" in data:
            terrain_data = data["terrain"]
        else:
            terrain_data = "Ground"
        terrain_obj = self.terrain_from_dict(terrain_data)

        passable = data.get("is_passable")
        if passable is None:
            passable = terrain_obj.is_passable

        tile = Tile(q=data["q"], r=data["r"], terrain_name=terrain_obj.name, is_passable=passable)
        tile.terrain = terrain_obj
        if data.get("pickup"):
            tile.pickup = self.pickup_from_dict(data["pickup"])
        return tile

    def shop_to_dict(self, shop: Shop) -> dict:
        catalog_list = []
        for pickup, price in shop.catalog:
            catalog_list.append({
                "item": self.pickup_to_dict(pickup),
                "price": price,
            })
        return {"catalog": catalog_list}

    def shop_from_dict(self, data: dict) -> Shop:
        items = []
        for entry in data.get("catalog", []):
            pickup = self.pickup_from_dict(entry["item"])
            items.append((pickup, entry["price"]))
        return Shop(catalog=items)

    def base_to_dict(self, base: Base) -> dict:
        return {
            "team": base.team,
            "spawn_position": list(base.spawn_position),
            "shop_position": list(base.shop_position),
            "shop": self.shop_to_dict(base.shop),
        }

    def base_from_dict(self, data: dict) -> Base:
        shop_data = data.get("shop")
        if isinstance(shop_data, dict):
            shop_obj = self.shop_from_dict(shop_data)
        else:
            shop_obj = None
        return Base(team=data["team"], spawn_position=tuple(data["spawn_position"]), shop_position=tuple(data["shop_position"]), shop=shop_obj)

    def spawn_point_to_dict(self, point: SpawnPoint) -> dict:
        return {
            "position": list(point.position),
            "item_type": point.item_type,
            "chance": point.chance,
            "respawn_delay": point.respawn_delay,
            "is_fixed": point.is_fixed,
            "cooldown_remaining": point.cooldown_remaining,
            "had_pickup": point.had_pickup,
        }

    def spawn_point_from_dict(self, data: dict) -> SpawnPoint:
        point = SpawnPoint(position=tuple(data["position"]), item_type=data.get("item_type", "Gold"), chance=data.get("chance", 1.0), respawn_delay=data.get("respawn_delay", 0), is_fixed=data.get("is_fixed", False))
        point.cooldown_remaining = data.get("cooldown_remaining", 0)
        point.had_pickup = data.get("had_pickup", False)
        return point

    def lane_to_dict(self, lane: Lane) -> dict:
        return {
            "name": lane.name,
            "has_bridge": lane.has_bridge,
            "tiles": [list(tile.position) for tile in lane.tiles],
        }

    def lane_from_dict(self, data: dict, game_map: Map) -> Lane:
        lane = Lane(name=data["name"], has_bridge=data.get("has_bridge", False))
        for position in data.get("tiles", []):
            tile = game_map.get_tile(tuple(position))
            if tile is None:
                raise ValueError(f"Lane '{lane.name}' references invalid tile position {position}")
            lane.add_tile(tile)
        return lane

    def map_to_dict(self, game_map: Map) -> dict:
        tiles_list = []
        for r in range(game_map.height):
            for q in range(game_map.width):
                tile = game_map.get_tile((q, r))
                if tile is not None:
                    tiles_list.append(self.tile_to_dict(tile))

        return {
            "width": game_map.width,
            "height": game_map.height,
            "tiles": tiles_list,
            "bases": [self.base_to_dict(base) for base in game_map.bases],
            "spawn_points": [self.spawn_point_to_dict(point) for point in game_map.spawn_points],
            "lanes": [self.lane_to_dict(lane) for lane in game_map.lanes],
        }

    def map_from_dict(self, data: dict) -> Map:
        game_map = Map(width=data["width"], height=data["height"])

        for tile_data in data.get("tiles", []):
            tile = self.tile_from_dict(tile_data)
            game_map.set_tile_at(tile)

        for base_data in data.get("bases", []):
            game_map.add_base(self.base_from_dict(base_data))

        for point_data in data.get("spawn_points", []):
            game_map.add_spawn_point(self.spawn_point_from_dict(point_data))

        for lane_data in data.get("lanes", []):
            lane = self.lane_from_dict(lane_data, game_map)
            game_map.add_lane(lane)

        return game_map


class Storage:
    def __init__(self, indent: int | None = 4, converter: MapConverter | None = None):
        self.indent = indent
        if converter is not None:
            self.converter = converter
        else:
            self.converter = MapConverter()

    def save_data(self, data: dict, filename: str) -> None:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=self.indent)

    def load_data(self, filename: str) -> dict:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_map_to_file(self, map_obj: Map, filename: str) -> None:
        data = self.converter.map_to_dict(map_obj)
        self.save_data(data, filename)

    def load_map_from_file(self, filename: str) -> Map:
        data = self.load_data(filename)
        return self.converter.map_from_dict(data)