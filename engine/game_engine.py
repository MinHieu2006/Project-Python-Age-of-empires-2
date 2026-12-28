import math
import random
from dataclasses import dataclass
from engine.buildings.castle import Castle
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.Elite_Cataphract import Elite_Cataphract


@dataclass
class ProjectileShot:
    """Represents a fired projectile (arrow) for rendering and logging."""
    shooter: object
    target: object
    origin: tuple
    impact: tuple
    hit: bool
    damage: int
    time: float


class GameEngine:
    def __init__(self, time_limit: float = 300.0, map_size=(120,120)):
        self.map_width = float(map_size[0])
        self.map_height = float(map_size[1])
        # Time management
        self.current_time = 0.0
        self.time_limit = time_limit   # max battle duration in seconds
        self.tick_count = 0
        self.last_damage_time = 0.0  # Track the last time damage was dealt
        self.no_damage_timeout = 120.0 # Seconds without damage before a draw: the march from the corner alone takes over 60 s

        # Entities in the game
        self.romans = []
        self.parthians = []
        self.castle = None
        self.shots_this_tick = []
        # Positioning and randomization
        self.rng = None  # Random number generator, initialized in setup_scenario()
        # As seen on the isometric screen: W, N, E and S are the corners of the map
        self.START_DIRECTIONS = {
            "W": (-1.0, 1.0),
            "E": (1.0, -1.0),
            "N": (-1.0, -1.0),
            "S": (1.0, 1.0),
            "NW": (-1.0, 0.0),
            "NE": (0.0, -1.0),
            "SW": (0.0, 1.0),
            "SE": (1.0, 0.0),
        }
        self.romans_start_position = "W"  # Possible values: W, E, N, S, NW, NE, SW, SE
        self.seed = None  # Optional seed for random number generation

        # Game state
        self.state = "RUNNING"  # Possible states: RUNNING, ROMANS_WIN, PARTHIANS_WIN, DRAW

    def setup_scenario(
        self,
        n_legionaries: int = 60,
        n_trebuchets: int = 3,
        n_elite_cataphracts: int = 20,
        n_cavalry_archers: int = 20,
        roman_start_position: str = None,
        seed=None,
    ):
        # Initialize the game scenario with specified numbers of units
        self.current_time = 0.0
        self.tick_count = 0
        self.last_damage_time = 0.0
        self.state = "RUNNING"
        self.shots_this_tick.clear()

        if roman_start_position is not None:
            self.romans_start_position = roman_start_position
        if seed is not None:
            self.seed = seed

        self.rng = random.Random(self.seed)  # Initialize RNG with optional seed
        direction = self.romans_start_position.upper()
        if direction not in self.START_DIRECTIONS:
            valid = ", ".join(self.START_DIRECTIONS.keys())
            raise ValueError(f"Invalid starting direction: {self.romans_start_position}. Must be one of {valid}.")

        dx, dy = self.START_DIRECTIONS[direction]
        norm = math.hypot(dx, dy)
        ux, uy = dx / norm, dy / norm  # Unit vector from Castle towards Roman start
        px, py = -uy, ux               # Perpendicular unit vector for lateral spread
        cx = self.map_width / 2.0
        cy = self.map_height / 2.0

        # Spawn Castle at the center of the battlefield
        self.castle = Castle(cx, cy)

        def spawn_pos(dist: float, lateral: float, radius: float):
            x = cx + ux * dist + px * lateral
            y = cy + uy * dist + py * lateral
            x = max(radius, min(x, self.map_width - radius))
            y = max(radius, min(y, self.map_height - radius))
            return x, y

        # The Romans start as close to the map corner (or edge) as their block fits without clamping
        cols = 10
        depth = max(1, math.ceil(n_legionaries / cols)) * 0.6 + 3.0
        half_width = max(2.7, n_trebuchets - 1.0)
        to_edge = min(half / abs(u) for half, u in ((cx, ux), (cy, uy)) if u)
        roman_dist = to_edge - depth - half_width - 1.0
        parthian_dist = min(15.0, max(8.0, roman_dist * 0.35))

        # Spawn Roman Legionaries (0.6 spacing > 0.42 so they do not start in Shield Wall)
        self.romans = []
        for i in range(n_legionaries):
            col = i % cols
            row = i // cols
            lateral = (col - (min(n_legionaries, cols) - 1) / 2.0) * 0.6
            x, y = spawn_pos(roman_dist + row * 0.6, lateral, 0.20)
            self.romans.append(Legionary(x, y, team="ROMAN"))

        # Spawn Roman Trebuchets behind Legionaries with shared deterministic RNG
        treb_dist = roman_dist + depth
        for i in range(n_trebuchets):
            lateral = (i - (n_trebuchets - 1) / 2.0) * 2.0
            x, y = spawn_pos(treb_dist, lateral, 0.50)
            self.romans.append(Trebuchet(x, y, team="ROMAN", rng=self.rng))

        # Spawn Parthian units ~10-20 tiles from the Castle, between Romans and Castle
        self.parthians = []
        for i in range(n_elite_cataphracts):
            lateral = -4.0 - (i % 5) * 0.8
            x, y = spawn_pos(parthian_dist + (i // 5) * 0.8, lateral, 0.25)
            self.parthians.append(Elite_Cataphract(x, y, team="PARTHIAN"))

        for i in range(n_cavalry_archers):
            lateral = 4.0 + (i % 5) * 0.8
            x, y = spawn_pos(parthian_dist + (i // 5) * 0.8, lateral, 0.25)
            self.parthians.append(Cavalry_Archer(x, y, team="PARTHIAN"))

    def get_alive_units(self, team: str):
        units = self.romans if team == "ROMAN" else self.parthians
        return [unit for unit in units if unit.is_alive()]

    def get_enemies(self, unit):
        # Return all alive enemy units for the given unit's team.
        if unit.team == "ROMAN":
            return self.get_alive_units("PARTHIAN")
        return self.get_alive_units("ROMAN")

    def is_valid_target(self, unit, target):
        # Check that the target exists, is alive, and belongs to the opposing team.
        if target is None or not target.is_alive():
            return False
        # Castle has no team attribute and belongs to the Parthian side.
        target_team = getattr(target, "team", "PARTHIAN")
        return target_team != unit.team

    def can_unit_reach(self, unit, target):
        # Check whether the unit can attack the target from its current position.
        if isinstance(unit, Trebuchet):
            return unit.is_unpacked() and unit.is_in_range(target)
        if isinstance(unit, Cavalry_Archer):
            return unit.is_in_range(target)
        # Melee units cannot cross the cliff ring to hit buildings.
        if getattr(target, "is_building", False):
            return False
        return unit.is_in_contact(target, tolerance=0.1)

    def resolve_pending_attack(self, unit):
        # Trebuchets resolve their own shots via Trebuchet.update().
        if isinstance(unit, Trebuchet):
            return
        if unit.pending_target is None or self.current_time < unit.is_attacking_until:
            return

        target = unit.pending_target
        unit.pending_target = None

        if not unit.is_alive() or not self.is_valid_target(unit, target):
            return

        damage_dealt = 0

        if isinstance(unit, Cavalry_Archer):
            # Heavy Cavalry Archers have 100% accuracy and fire visible projectiles.
            damage_dealt = target.receive_arrow(unit.Pierce_attack)
            self.shots_this_tick.append(
                ProjectileShot(
                    shooter=unit,
                    target=target,
                    origin=(unit.x, unit.y),
                    impact=(target.x, target.y),
                    hit=True,
                    damage=damage_dealt,
                    time=self.current_time,
                )
            )
        elif isinstance(unit, Elite_Cataphract):
            # Cataphract must touch its primary target; trample hits all enemies within 0.75 of centre (0.25 + 0.5).
            if unit.is_in_contact(target, tolerance=0.1):
                for enemy in self.get_enemies(unit):
                    if enemy is target or unit.distance(enemy) <= 0.75:
                        damage_dealt += enemy.receive_attack(melee_damage=unit.Melee_attack)
        elif isinstance(unit, Legionary):
            if unit.is_in_contact(target, tolerance=0.1):
                damage_dealt = target.receive_attack(melee_damage=unit.Melee_attack)

        if damage_dealt > 0:
            self.last_damage_time = self.current_time

    def start_unit_attack(self, unit, tick_start):
        if not unit.is_alive() or unit.target is None:
            return
        if not self.is_valid_target(unit, unit.target):
            unit.target = None
            return

        if isinstance(unit, Trebuchet):
            if not unit.is_unpacked():
                return
            attack_time = max(tick_start, unit.next_attack_time, unit.state_change_end)
            if (
                attack_time <= self.current_time
                and unit.can_attack(attack_time)
                and unit.is_in_range(unit.target)
            ):
                unit.attack(unit.target, attack_time)
                shot = unit.update(self.current_time)
                if shot is not None:
                    self.shots_this_tick.append(shot)
                    if shot.damage > 0:
                        self.last_damage_time = self.current_time
            return

        attack_time = max(tick_start, unit.next_attack_time)
        if (
            attack_time <= self.current_time
            and unit.pending_target is None
            and unit.can_attack(attack_time)
            and self.can_unit_reach(unit, unit.target)
        ):
            # Lock the unit in its attack animation; damage triggers when the animation ends.
            unit.pending_target = unit.target
            unit.next_attack_time = attack_time + unit.reload_time
            unit.is_attacking_until = attack_time + unit.attack_animation
            self.resolve_pending_attack(unit)

    def update_castle(self, tick_start):
        # Fire a volley of arrows at the closest Roman unit in range when ready.
        if self.castle is None or not self.castle.is_alive():
            return

        fire_time = max(tick_start, self.castle.next_attack_time)
        if fire_time > self.current_time or not self.castle.can_attack(fire_time):
            return

        romans_in_range = [
            unit for unit in self.get_alive_units("ROMAN")
            if self.castle.is_in_range(unit.x, unit.y)
        ]
        if not romans_in_range:
            return

        target = min(
            romans_in_range,
            key=lambda unit: math.hypot(unit.x - self.castle.x, unit.y - self.castle.y),
        )
        volley = self.castle.fire(fire_time, target.x, target.y)
        for _ in range(volley):
            if not target.is_alive():
                break
            damage = target.receive_arrow(self.castle.attack)
            if damage > 0:
                self.last_damage_time = self.current_time
            self.shots_this_tick.append(
                ProjectileShot(
                    shooter=self.castle,
                    target=target,
                    origin=(self.castle.x, self.castle.y),
                    impact=(target.x, target.y),
                    hit=True,
                    damage=damage,
                    time=self.current_time,
                )
            )
    
    def check_game_over(self):
        if self.castle and not self.castle.is_alive():
            self.state = "ROMANS_WIN"
        elif not any(isinstance(u,Trebuchet) and u.is_alive() for u in self.romans):
            self.state = "PARTHIANS_WIN"
        return "RUNNING" if self.state == "RUNNING" else self.state

    def castle_cliff_collision_fraction(self, unit, start_x, start_y, dx, dy):
        if self.castle is None:
            return 1.0

        # Castle footprint (4x4) surrounded by a 1-tile-thick impassable cliff ring (6x6 total).
        half_size = self.castle.footprint / 2.0 + 1.0
        radius = unit.unit_collision_radius
        min_x = self.castle.x - half_size - radius
        max_x = self.castle.x + half_size + radius
        min_y = self.castle.y - half_size - radius
        max_y = self.castle.y + half_size + radius

        t_enter = 0.0
        t_exit = 1.0

        for start, delta, low, high in (
            (start_x, dx, min_x, max_x),
            (start_y, dy, min_y, max_y),
        ):
            if delta == 0:
                if start <= low or start >= high:
                    return 1.0
            else:
                t1 = (low - start) / delta
                t2 = (high - start) / delta
                t_near = min(t1, t2)
                t_far = max(t1, t2)
                t_enter = max(t_enter, t_near)
                t_exit = min(t_exit, t_far)
                if t_enter >= t_exit:
                    return 1.0

        length = math.hypot(dx, dy)
        small_gap = 1e-9 / length if length > 0 else 0.0
        return max(0.0, t_enter - small_gap)

    def stop_at_collision(self, unit, start_x, start_y, destination, units):
        # Displacement from the starting position to the proposed position.
        dx = unit.x - start_x
        dy = unit.y - start_y
        length = dx**2 + dy**2
        if length == 0:
            return

        # Fraction of the proposed movement allowed before the first collision.
        fraction = self.castle_cliff_collision_fraction(unit, start_x, start_y, dx, dy)
        obstacle = self.castle if fraction < 1.0 else None
        if fraction > 0.0:
            for other in units:
                # Ignore the moving unit itself and dead units.
                if other is unit or not other.is_alive():
                    continue
                # Vector from the other unit's centre to the starting position.
                offset_x = start_x - other.x
                offset_y = start_y - other.y
                approach = offset_x * dx + offset_y * dy

                # A nonnegative dot product means movement is away or initially tangent.
                if approach >= 0:
                    continue

                # Minimum centre-to-centre distance: the sum of both collision radii.
                radius = (unit.unit_collision_radius + other.unit_collision_radius)

                # Squared starting distance minus the squared minimum distance.
                clearance = (offset_x * offset_x + offset_y * offset_y - radius * radius)

                # Positive: separated; zero: touching; negative: overlapping.
                # Stop movement towards a unit that is already touching or overlapping.
                if clearance <= 0:
                    fraction = 0
                    obstacle = other
                    break

                # Solve where the movement line first meets the combined collision circle.
                discriminant = approach * approach - length * clearance
                # A negative discriminant means no intersection; zero means grazing contact.
                if discriminant <= 0:
                    continue
                # First contact as a fraction of the proposed movement.
                contact = (-approach - math.sqrt(discriminant)) / length

                # Keep the earliest contact within the movement segment.
                if 0 <= contact <= fraction:
                    # Leave a tiny gap to avoid overlap caused by floating-point rounding.
                    small_gap = 1e-9 / math.sqrt(length)
                    fraction = max(0.0, contact - small_gap)
                    obstacle = other
        # Shorten the movement and retain the destination so the unit can retry.
        if fraction < 1.0:
            unit.x = start_x + dx * fraction
            unit.y = start_y + dy * fraction
            unit.destination = destination
            return obstacle
        return None

    def slide_along(self, unit, obstacle, wanted_x, wanted_y, destination, units):
        # Remaining movement vector that was blocked by the obstacle.
        rest_x = wanted_x - unit.x
        rest_y = wanted_y - unit.y
        rest_length = math.hypot(rest_x, rest_y)
        if rest_length < 1e-9:
            return

        # Normal direction from obstacle centre to unit centre.
        normal_x = unit.x - obstacle.x
        normal_y = unit.y - obstacle.y
        normal_length = math.hypot(normal_x, normal_y)
        if normal_length < 1e-9:
            return
        normal_x /= normal_length
        normal_y /= normal_length

        # Project remaining movement onto the tangent plane.
        towards = rest_x * normal_x + rest_y * normal_y
        slide_x = rest_x - towards * normal_x
        slide_y = rest_y - towards * normal_y

        # If moving nearly straight into the obstacle, pick a perpendicular tangent.
        if math.hypot(slide_x, slide_y) < 0.3 * rest_length:
            slide_x = -normal_y * rest_length * 0.5
            slide_y = normal_x * rest_length * 0.5

        # Try sliding to one side, falling back to the opposite side if blocked.
        start_x, start_y = unit.x, unit.y
        for side in (1, -1):
            unit.x = start_x + side * slide_x
            unit.y = start_y + side * slide_y
            self.stop_at_collision(unit, start_x, start_y, destination, units)
            if math.hypot(unit.x - start_x, unit.y - start_y) > 0.2 * rest_length:
                return
            unit.x, unit.y = start_x, start_y

    def clamp_destination(self, unit):
        radius = unit.unit_collision_radius
        target_x, target_y = unit.destination

        target_x = max(
            radius,
            min(target_x, self.map_width - radius),
        )
        target_y = max(
            radius,
            min(target_y, self.map_height - radius),
        )
        return target_x, target_y

    def move_units(self, unit, tick_start, units):
        movement_start = max(tick_start, unit.is_attacking_until)

        if isinstance(unit, Trebuchet):
            movement_start = max(movement_start, unit.state_change_end)

        movement_time = self.current_time - movement_start
        if movement_time <= 0:
            return
        destination = self.clamp_destination(unit)
        unit.destination = destination
        start_x, start_y = unit.x, unit.y
        target_x, target_y = destination
        unit.move_towards(target_x, target_y, movement_time, self.current_time)

        wanted_x, wanted_y = unit.x, unit.y
        obstacle = self.stop_at_collision(unit, start_x, start_y, destination, units)
        if obstacle is not None:
            self.slide_along(unit, obstacle, wanted_x, wanted_y, destination, units)

        # A unit that actually changed position has spent this tick moving, so it
        # may not also attack (see "units cannot move and attack at the same time").
        # A unit blocked against an obstacle has not moved and may still strike.
        unit.moved_this_tick = math.hypot(unit.x - start_x, unit.y - start_y) > 1e-9

    def step(self, delta_time: float):
        # Advance the game state by delta_time seconds
        if self.castle is None:
            raise RuntimeError("Castle not initialized. Call setup_scenario() first.")
        if self.state != "RUNNING":
            return self.state
        if delta_time <= 0:
            raise ValueError("delta_time must be positive.")
        # Clear shots from the previous tick
        self.shots_this_tick.clear()
        tick_start = self.current_time
        self.current_time += delta_time
        self.tick_count += 1
        units_alive = self.get_alive_units("ROMAN") + self.get_alive_units("PARTHIAN")
        for unit in units_alive:
            unit.moved_this_tick = False
        # 1. Resolve ongoing trebuchet actions and pending attacks finishing this tick
        for unit in units_alive:
            if isinstance(unit, Trebuchet):
                shot = unit.update(self.current_time)
                if shot is not None:
                    self.shots_this_tick.append(shot)
                    if shot.damage > 0:
                        self.last_damage_time = self.current_time
            else:
                self.resolve_pending_attack(unit)
        # 2. Start new attacks for units standing still with a target already in range.
        # A unit with an unreached destination is executing a move order: it gets its
        # chance in phase 5 instead, and only if it turned out not to have moved.
        for unit in units_alive:
            if unit.destination is None:
                self.start_unit_attack(unit, tick_start)
        # 3. Let the castle fire at Roman units in range
        self.update_castle(tick_start)
        # 4. Move units that are alive, have a destination, and are not locked in animation
        for unit in units_alive:
            if not unit.is_alive() or unit.destination is None:
                continue
            self.move_units(unit, tick_start, units_alive)
        # 5. Start attacks for units that did not move this tick: either they had no
        # destination, or they were blocked (typically pressed against their target).
        for unit in units_alive:
            if not unit.moved_this_tick:
                self.start_unit_attack(unit, self.current_time)
        # 6. Update shield wall for alive Roman Legionaries
        alive_romans = self.get_alive_units("ROMAN")
        for unit in alive_romans:
            if isinstance(unit, Legionary):
                unit.update_shield_wall(alive_romans)
        # Check for game over conditions
        self.check_game_over()
        if self.state == "RUNNING" and (self.current_time >= self.time_limit or self.current_time - self.last_damage_time >= self.no_damage_timeout):
            self.state = "DRAW"
        return self.state
