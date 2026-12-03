import unittest
from maps import (
    Map,
    Base,
    Lane,
    SpawnPoint,
    Tile,
    GoldPickup,
    WeaponPickup,
    HealPickup,
    ItemPickup,
    MapEditor,
    MapValidator,
    MapTheme,
    MapBuilder,
)


class MapEditorTest(unittest.TestCase):
    def setUp(self):
        self.editor = MapEditor(width=5, height=5)

    def test_set_tile(self):
        new_tile = Tile(q=1, r=1, terrain_name="River", is_passable=True)
        self.assertTrue(self.editor.set_tile(1, 1, new_tile))

        tile = self.editor.map.get_tile((1, 1))
        self.assertIsNotNone(tile)
        self.assertEqual(tile.terrain_name, "River")
        self.assertTrue(tile.can_enter())
        self.assertFalse(self.editor.set_tile(99, 99, new_tile))

    def test_set_pickups_and_blocked_tile(self):
        gold = GoldPickup(amount=100)
        weapon = WeaponPickup(name="Axe", bonus=10)
        heal = HealPickup(name="Heal", heal=25)
        item = ItemPickup(name="Shield", bonus=1)

        self.assertTrue(self.editor.set_pickup(0, 0, gold))
        self.assertTrue(self.editor.set_pickup(1, 0, weapon))
        self.assertTrue(self.editor.set_pickup(2, 0, heal))
        self.assertTrue(self.editor.set_pickup(3, 0, item))

        self.assertEqual(self.editor.map.get_tile((0, 0)).pickup.value, gold.value)
        self.assertEqual(self.editor.map.get_tile((1, 0)).pickup.bonus, weapon.bonus)
        self.assertEqual(self.editor.map.get_tile((2, 0)).pickup.heal, heal.heal)
        self.assertEqual(self.editor.map.get_tile((3, 0)).pickup.bonus, item.bonus)

        self.assertTrue(self.editor.set_pickup(0, 0, None))
        self.assertIsNone(self.editor.map.get_tile((0, 0)).pickup)

        blocked_tile = Tile(q=2, r=3, terrain_name="Forest", is_passable=False)
        self.editor.set_tile(2, 3, blocked_tile)
        self.assertFalse(self.editor.set_pickup(2, 3, gold))
        self.assertFalse(self.editor.set_pickup(99, 99, gold))

    def test_undo_redo_and_stack_clear(self):
        self.assertIsNone(self.editor.undo())
        self.assertIsNone(self.editor.redo())

        river_tile = Tile(q=1, r=1, terrain_name="River", is_passable=True)
        self.editor.set_tile(1, 1, river_tile)
        self.assertEqual(self.editor.map.get_tile((1, 1)).terrain_name, "River")

        self.assertIsNotNone(self.editor.undo())
        self.assertEqual(self.editor.map.get_tile((1, 1)).terrain_name, "Ground")

        self.assertIsNotNone(self.editor.redo())
        self.assertEqual(self.editor.map.get_tile((1, 1)).terrain_name, "River")

        self.editor.undo()
        self.editor.set_pickup(0, 0, GoldPickup(amount=50))
        self.assertEqual(len(self.editor.redo_stack), 0)

    def test_apply_theme_and_undo(self):
        custom_tile = Tile(q=0, r=0, terrain_name="River", is_passable=True)
        self.editor.set_tile(0, 0, custom_tile)

        theme = MapTheme(name="Volcano")
        self.editor.apply_theme(theme, replace_ground_only=True)

        self.assertEqual(self.editor.theme.name, "Volcano")
        self.assertEqual(self.editor.map.get_tile((0, 0)).terrain_name, "River")
        self.assertEqual(self.editor.map.get_tile((1, 1)).terrain_name, theme.get_terrain("Ground").name)

        self.editor.undo()
        self.assertEqual(self.editor.theme.name, "DefaultTheme")
        self.assertEqual(self.editor.map.get_tile((1, 1)).terrain_name, "Ground")

    def test_add_validator_create_level_and_builder(self):
        errors = MapValidator.validate(self.editor.map)
        self.assertGreater(len(errors), 0)
        with self.assertRaises(ValueError):
            self.editor.create_level()

        self.assertTrue(self.editor.add_base(Base("Good", (0, 0), (0, 1))))
        self.assertTrue(self.editor.add_base(Base("Evil", (4, 4), (4, 3))))
        self.assertFalse(self.editor.add_base(Base("Extra", (1, 1), (1, 2))))
        self.assertFalse(self.editor.add_base(Base("BadSamePos", (2, 2), (2, 2))))

        lane = Lane("Middle")
        lane.add_tile(self.editor.map.get_tile((2, 2)))
        lane.add_tile(self.editor.map.get_tile((3, 2)))
        self.assertTrue(self.editor.add_lane(lane))
        self.assertTrue(self.editor.add_spawn_point(SpawnPoint((1, 1), "Gold")))

        level_map = self.editor.create_level()
        self.assertIsInstance(level_map, Map)
        self.assertEqual(level_map.width, 5)

        bad_builder = MapBuilder(width=5, height=5)
        with self.assertRaises(ValueError):
            bad_builder.with_lane("OutOfBounds", [(99, 99)])
        with self.assertRaises(ValueError):
            bad_builder.build(validate=True)

        builder = MapBuilder(width=7, height=5)
        builder.with_river_column(col_q=3, bridge_rows=[2])
        builder.with_forest_zone([(1, 1), (5, 3)], passable=True)
        builder.with_base("Good", spawn_position=(0, 2), shop_position=(0, 1))
        builder.with_base("Evil", spawn_position=(6, 2), shop_position=(6, 3))
        builder.with_lane("Main", [(q, 2) for q in range(7)], has_bridge=True)
        builder.with_spawn_point((2, 2), "Heal", respawn_delay=2, spawn_immediately=True)

        built_map = builder.build(validate=True)
        self.assertEqual(built_map.get_tile((3, 0)).terrain_name, "River")
        self.assertEqual(built_map.get_tile((3, 2)).terrain_name, "Bridge")
        self.assertIsInstance(built_map.get_tile((2, 2)).pickup, HealPickup)


if __name__ == "__main__":
    unittest.main()