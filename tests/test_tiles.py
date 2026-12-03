import unittest
from maps import (
    Terrain,
    TerrainLibrary,
    Pickup,
    PickupFactory,
    GoldPickup,
    WeaponPickup,
    HealPickup,
    ItemPickup,
    Tile,
    MapConverter,
)
from units import Unit


def make_unit(gold: int = 0, health: int = 50, max_health: int = 100, attack_power: int = 10, speed: int = 2) -> Unit:
    unit = Unit(name="Tester", health=max_health, attack_power=attack_power, speed=speed)
    unit.health = health
    unit.action_points = speed
    unit.gold = gold
    return unit


class TerrainAndPickupTest(unittest.TestCase):
    def setUp(self):
        self.converter = MapConverter()

    def test_terrain_behavior_and_conversion(self):
        ground = TerrainLibrary.get("Ground")
        self.assertTrue(ground.can_pass())
        self.assertEqual(ground.enter_cost(), 1)

        with self.assertRaises(ValueError):
            Terrain(name="Bad", move_cost=0)

        river = TerrainLibrary.get("River")
        slow_unit = make_unit(speed=2)
        fast_unit = make_unit(speed=5)
        self.assertEqual(river.enter_cost(slow_unit), 3)
        self.assertEqual(river.enter_cost(fast_unit), 2)
        self.assertIsNotNone(river.on_enter(slow_unit))
        self.assertIsNone(river.on_enter(fast_unit))

        forest = TerrainLibrary.get("Forest")
        weak_unit = make_unit(attack_power=10)
        strong_unit = make_unit(attack_power=25)
        self.assertFalse(forest.can_pass(weak_unit))
        self.assertTrue(forest.can_pass(strong_unit))
        self.assertIn("forest cover", forest.on_enter(strong_unit))

        fallback = TerrainLibrary.get("NonExistentTerrain")
        self.assertEqual(fallback.name, "Ground")

        custom_river = TerrainLibrary.create("River", move_cost=4)
        self.assertEqual(custom_river.move_cost, 4)
        self.assertEqual(TerrainLibrary.get("River").move_cost, 3)

        river_clone = river.clone()
        river_clone.move_cost = 9
        self.assertEqual(river.move_cost, 3)

        restored = self.converter.terrain_from_dict(self.converter.terrain_to_dict(river))
        self.assertEqual(restored.name, "River")
        self.assertEqual(restored.move_cost, river.move_cost)
        self.assertEqual(self.converter.terrain_from_dict("Bridge").name, "Bridge")

    def test_pickups_apply_factory_and_conversion(self):
        unit = make_unit(gold=20, health=60, max_health=100, attack_power=10, speed=2)

        with self.assertRaises(ValueError):
            GoldPickup(amount=-5)
        with self.assertRaises(ValueError):
            PickupFactory.create("UnknownPickupType")

        gold = GoldPickup(amount=80)
        gold.apply(unit)
        self.assertEqual(unit.gold, 100)

        weapon = WeaponPickup(name="Blade", bonus=15, value=120)
        weapon.apply(unit)
        self.assertEqual(unit.attack_power, 25)

        heal = HealPickup(name="Potion", heal=50, value=50)
        heal.apply(unit)
        self.assertEqual(unit.health, 100)

        scroll = ItemPickup(name="Speed Scroll", bonus=2, value=75)
        scroll.apply(unit)
        self.assertEqual(unit.speed, 4)
        self.assertEqual(unit.action_points, 4)

        cloned_weapon = weapon.clone(bonus=99)
        self.assertEqual(cloned_weapon.bonus, 99)
        self.assertEqual(weapon.bonus, 15)

        created_gold = PickupFactory.create("Gold", amount=35)
        self.assertIsInstance(created_gold, GoldPickup)
        self.assertEqual(created_gold.value, 35)

        for pickup in (gold, weapon, heal, scroll):
            restored = self.converter.pickup_from_dict(self.converter.pickup_to_dict(pickup))
            self.assertIsInstance(restored, Pickup)
            self.assertEqual(restored.name, pickup.name)
            self.assertEqual(restored.value, pickup.value)


class TileTest(unittest.TestCase):
    def test_position_terrain_and_validation(self):
        tile = Tile(q=2, r=3, terrain_name="Ground")
        self.assertEqual(tile.position, (2, 3))
        self.assertEqual(tile.q, 2)
        self.assertEqual(tile.r, 3)
        self.assertEqual(tile.move_cost, 1)

        tile.terrain_name = "River"
        self.assertEqual(tile.terrain_name, "River")
        self.assertTrue(tile.is_passable)

        with self.assertRaises(ValueError):
            tile.position = (-1, 0)
        with self.assertRaises(TypeError):
            tile.position = "invalid"
        with self.assertRaises(TypeError):
            tile.position = (1, "2")

    def test_collect_pickup_and_clone(self):
        tile = Tile(q=1, r=1)
        self.assertIsNone(tile.collect_pickup())

        unit = make_unit(gold=10)
        tile.pickup = GoldPickup(amount=40)
        cloned_tile = tile.clone()
        cloned_tile.pickup.value = 999
        self.assertEqual(tile.pickup.value, 40)

        message = tile.collect_pickup(unit)
        self.assertIsNotNone(message)
        self.assertEqual(unit.gold, 50)
        self.assertIsNone(tile.pickup)


if __name__ == "__main__":
    unittest.main()