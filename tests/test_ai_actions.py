from ai.ai_controller import AIController, EasyAIBehavior, MediumAIBehavior
from maps.map import Map
from maps.tiles import WeaponPickup
from units import Unit


def test_ai_executes_attack():
    game_map = Map(5, 5)
    ai_unit = Unit("AI Soldier", 100, 20, 5, 0, 0, team="Evil")
    enemy = Unit("Enemy", 100, 10, 5, 1, 0, team="Good")

    ai = AIController("easy")
    ai.add_behavior(EasyAIBehavior(ai_unit))
    actions = ai.execute_turn(game_map, [enemy])

    assert actions == ["attack"]
    assert enemy.health == 80
    assert ai_unit.action_points == 3


def test_ai_executes_move():
    game_map = Map(5, 5)
    ai_unit = Unit("AI Soldier", 100, 20, 5, 0, 0, team="Evil")
    enemy = Unit("Enemy", 100, 10, 5, 3, 0, team="Good")
    ai = AIController("easy")
    ai.add_behavior(EasyAIBehavior(ai_unit))
    actions = ai.execute_turn(game_map, [enemy])

    assert actions == ["move"]
    assert (ai_unit.x, ai_unit.y) == (1, 0)
    assert ai_unit.action_points == 4


def test_ai_collects_resource():
    game_map = Map(5, 5)
    ai_unit = Unit("AI Soldier", 100, 20, 5, 1, 1, team="Evil")
    game_map.get_tile((1, 1)).pickup = WeaponPickup(bonus=10)
    ai = AIController("medium")
    ai.add_behavior(MediumAIBehavior(ai_unit))
    actions = ai.execute_turn(game_map, [])

    assert actions == ["collect_resource"]
    assert ai_unit.attack_power == 30
    assert game_map.get_tile((1, 1)).pickup is None


def test_ai_executes_retreat():
    game_map = Map(5, 5)
    ai_unit = Unit("AI Soldier", 20, 20, 5, 1, 1, team="Evil")
    enemy = Unit("Enemy", 100, 10, 5, 1, 2, team="Good")
    ai = AIController("medium")
    ai.add_behavior(MediumAIBehavior(ai_unit))
    actions = ai.execute_turn(game_map, [enemy])

    assert actions == ["retreat"]
    assert (ai_unit.x, ai_unit.y) == (2, 0)