class AIControllerProxy:
    def __init__(self, controller, ai_team="Evil"):
        self._controller = controller
        self._ai_team = ai_team
        self._current_team = None

    def set_current_team(self, team):
        self._current_team = team


    def make_turn(self, enemy_in_range, resource_nearby):
        if self._current_team != self._ai_team:
            raise PermissionError("AI can not be act during another team`s turn")
        return self._controller.make_turn(enemy_in_range, resource_nearby)

    def __getattr__(self, name):
        return getattr(self._controller, name)