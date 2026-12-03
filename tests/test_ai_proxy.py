from ai.ai_controller import AIController, EasyAIBehavior
from ai.ai_proxy import AIControllerProxy
from units import Unit


def test_proxy_blocks_turn_for_another_team():
    controller = AIController("easy")
    proxy = AIControllerProxy(controller, "Evil")
    proxy.set_current_team("Good")

    try:
        proxy.make_turn(True, False)
        assert False
    except PermissionError:
        assert controller.get_turn_count() == 0


def test_proxy_allows_ai_turn():
    controller = AIController("easy")
    unit = Unit("Soldier", 100, 20, 5)
    behavior = EasyAIBehavior(unit)
    controller.add_behavior(behavior)

    proxy = AIControllerProxy(controller, "Evil")
    proxy.set_current_team("Evil")
    actions = proxy.make_turn(True, False)

    assert actions == ["attack"]
    assert controller.get_turn_count() == 1


def test_proxy_blocks_turn_when_team_not_selected():
    controller = AIController("easy")
    proxy = AIControllerProxy(controller, "Evil")

    try:
        proxy.make_turn(True, False)
        assert False
    except PermissionError:
        assert controller.get_turn_count() == 0


def test_proxy_forwards_other_methods():
    controller = AIController("medium")
    proxy = AIControllerProxy(controller)

    assert proxy.get_difficulty() == "medium"