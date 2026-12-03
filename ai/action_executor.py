class AIActionExecutor:
    def __init__(self, game_map):
        self._game_map = game_map

    def get_distance(self, unit, target):
        return abs(unit.x - target.x) + abs(unit.y - target.y)

    def find_nearest_enemy(self, unit, enemies):
        alive_enemies = [enemy for enemy in enemies
            if enemy.is_alive and enemy.team != unit.team]

        if not alive_enemies:
            return None

        return min(alive_enemies, key=lambda enemy: self.get_distance(unit, enemy))

    def can_attack(self, unit, target):
        if target is None:
            return False

        if not unit.is_alive or not target.is_alive:
            return False

        if unit.team == target.team:
            return False

        if unit.action_points < 2:
            return False

        attack_range = getattr(unit, "attack_range", 1)

        return self.get_distance(unit, target) <= attack_range

    def has_resource_nearby(self, unit):
        current_position = (unit.x, unit.y)
        tile = self._game_map.get_tile(current_position)

        if tile is not None and tile.pickup is not None:
            return True

        for position in self._game_map.get_neighbors(current_position):
            tile = self._game_map.get_tile(position)

            if tile is not None and tile.pickup is not None:
                return True

        return False

    def execute(self, unit, action, target=None):
        if action == "attack":
            return self._attack(unit, target)

        if action == "move":
            return self._move(unit, target)

        if action == "retreat":
            return self._retreat(unit, target)

        if action == "collect_resource":
            return self._collect_resource(unit)

        if action == "dead":
            return False

        return False

    def _attack(self, unit, target):
        if not self.can_attack(unit, target):
            return False
        damage = unit.attack(target)

        return damage > 0

    def _get_available_neighbors(self, unit):
        current_position = (unit.x, unit.y)
        available = []

        for position in self._game_map.get_neighbors(current_position):
            tile = self._game_map.get_tile(position)

            if tile is None:
                continue

            if not self._game_map.can_move_to(position, unit):
                continue

            if tile.get_enter_cost(unit) > unit.action_points:
                continue

            available.append(position)

        return available

    def _move(self, unit, target):
        neighbors = self._get_available_neighbors(unit)

        if not neighbors:
            return False

        if target is not None:
            destination = min(neighbors, key=lambda position: abs(position[0] - target.x) + abs(position[1] - target.y))
        else:
            destination = neighbors[0]

        return self._move_to(unit, destination)

    def _retreat(self, unit, target):
        if target is None:
            return False
        neighbors = self._get_available_neighbors(unit)

        if not neighbors:
            return False
        destination = max(neighbors, key=lambda position: abs(position[0] - target.x) + abs(position[1] - target.y))

        return self._move_to(unit, destination)

    def _collect_resource(self, unit):
        current_position = (unit.x, unit.y)
        current_tile = self._game_map.get_tile(current_position)

        if current_tile is not None and current_tile.pickup is not None:
            return self._game_map.take_pickup(current_position, unit) is not None

        for position in self._get_available_neighbors(unit):
            tile = self._game_map.get_tile(position)

            if tile is not None and tile.pickup is not None:
                if self._move_to(unit, position):
                    return self._game_map.take_pickup(position, unit) is not None

        return False



    def _move_to(self, unit, position):
        tile = self._game_map.get_tile(position)
        if tile is None:
            return False

        move_cost = tile.get_enter_cost(unit)

        return unit.move(position[0], position[1], move_cost)