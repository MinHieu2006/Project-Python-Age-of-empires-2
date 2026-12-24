import math

from engine.combat.combat import calculate_damage


class BaseUnit:
    """Base class for all combat units in the simulation.

    Provides shared attributes and behaviour for continuous movement,
    circular collision geometry, combat damage calculation, and attack timers.
    """

    def __init__(
        self,
        x: float,
        y: float,
        team: str,
        hp: int,
        melee_attack: int = 0,
        pierce_attack: int = 0,
        melee_armour: int = 0,
        pierce_armour: int = 0,
        attack_range: float = 0.0,
        speed: float = 1.0,
        reload_time: float = 2.0,
        attack_animation: float = 1.0,
        collision_radius: float = 0.20,
    ):
        """Initialize a unit at (x, y) with its combat and movement stats."""
        # Continuous map coordinates (in tiles) and faction ("ROMAN" or "PARTHIAN")
        self.x = float(x)
        self.y = float(y)
        self.team = team

        # Health points (current HP is stored privately and clamped at >= 0 via properties)
        self.max_hp = int(hp)
        self._hp = int(hp)

        # Combat and movement statistics (in map tiles and in-game seconds)
        self.Melee_attack = melee_attack
        self.Pierce_attack = pierce_attack
        self.Melee_armour = melee_armour
        self.Pierce_armour = pierce_armour
        self.range = attack_range
        self.speed = speed
        self.reload_time = reload_time
        self.attack_animation = attack_animation

        # Circular collision geometry (no overlap / no pushing)
        self.unit_collision_radius = float(collision_radius)
        self.collision_diameter = float(collision_radius) * 2.0

        # Attack scheduling timers (in simulation seconds)
        self.next_attack_time = 0.0     # Earliest time the next attack can start
        self.is_attacking_until = 0.0   # End of current attack animation (movement locked)

        # Orders and pending combat state managed by AI and GameEngine
        self.destination = None         # (x, y) coordinates the unit is moving towards
        self.target = None              # Current enemy unit or building to engage
        self.pending_target = None      # Target awaiting damage at the end of attack animation
        self.moved_this_tick = False    # Set by the engine: a unit that moved cannot attack

    @property
    def HP(self) -> int:
        """Current health points (uppercase alias for compatibility)."""
        return self._hp

    @HP.setter
    def HP(self, value: int):
        # Clamp HP so it never drops below zero
        self._hp = max(0, int(value))

    @property
    def hp(self) -> int:
        """Current health points (lowercase alias for compatibility)."""
        return self._hp

    @hp.setter
    def hp(self, value: int):
        # Clamp HP so it never drops below zero
        self._hp = max(0, int(value))

    # Return True if the unit still has positive HP.
    def is_alive(self) -> bool:    
        return self._hp > 0
    
    #Return effective melee armour.
    def get_melee_armour(self) -> int:
        return self.Melee_armour

    #Return effective pierce armour.
    def get_pierce_armour(self) -> int:
        
        return self.Pierce_armour

    #Return the Euclidean centre-to-centre distance to another entity.
    def distance(self, other) -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def distance_to(self, other) -> float:
        #Alias for distance(other).
        return self.distance(other)

    #Return the Euclidean distance from this unit to raw map coordinates.
    def distance_to_coords(self, target_x: float, target_y: float) -> float:
        return math.hypot(self.x - target_x, self.y - target_y)

    #Return True if this unit's collision circle touches another alive unit.
    def is_in_contact(self, other, tolerance: float = 0.05) -> bool:
        if not self.is_alive() or not other.is_alive():
            return False
        # Edge-to-edge gap between the two collision circles
        gap = self.distance(other) - self.unit_collision_radius - other.unit_collision_radius
        return gap <= tolerance

    # Deduct already-computed damage (at least 1) from HP without reapplying armour.
    def take_damage(self, damage: int) -> int:
        actual_damage = max(1, int(damage))
        self.HP = self.HP - actual_damage
        return actual_damage

    # Apply armour mitigation via combat.py and deduct resulting damage from HP.
    def receive_attack(self, melee_damage: int = 0, pierce_damage: int = 0, bonus: int = 0) -> int:
        total_damage = calculate_damage(
            melee_attack=melee_damage,
            pierce_attack=pierce_damage,
            melee_armor=self.get_melee_armour(),
            pierce_armor=self.get_pierce_armour(),
            bonus=bonus,
        )
        return self.take_damage(total_damage)

    # Shortcut method for taking arrow (pierce) damage.
    def receive_arrow(self, pierce_attack: int) -> int:
        return self.receive_attack(pierce_damage=pierce_attack)

    # Return True if the unit is alive and its reload cooldown has elapsed.
    def can_attack(self, current_time: float) -> bool:
        return self.is_alive() and current_time >= self.next_attack_time

    # Return True while the unit is locked in an attack animation and cannot move.
    def is_busy_attacking(self, current_time: float) -> bool:
        return current_time < self.is_attacking_until

    def attack(self, target, current_time: float = 0.0):
        """Perform an immediate melee attack on target and update attack/reload timers.

        Returns the damage dealt, or None if the attack cannot be performed.
        """
        if not self.is_alive() or not target.is_alive() or not self.can_attack(current_time):
            return None
        damage = target.receive_attack(melee_damage=self.Melee_attack)
        # Reload time is measured from the start of the attack
        self.next_attack_time = current_time + self.reload_time
        self.is_attacking_until = current_time + self.attack_animation
        return damage

    def move_towards(self, target_x: float, target_y: float, delta_time: float, current_time: float = 0.0):
        """Move continuously towards (target_x, target_y) over delta_time seconds.

        Does nothing if the unit is dead or currently locked in an attack animation.
        Clears self.destination once the target coordinates are reached.
        """
        if not self.is_alive() or self.is_busy_attacking(current_time):
            return

        distance = self.distance_to_coords(target_x, target_y)
        if distance == 0:
            return

        move_distance = self.speed * delta_time
        if move_distance >= distance:
            # Snap directly to the destination if reachable within this step
            self.x = target_x
            self.y = target_y
            self.destination = None
        else:
            # Advance along the normalized direction vector
            ratio = move_distance / distance
            self.x += (target_x - self.x) * ratio
            self.y += (target_y - self.y) * ratio
