import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)
sys.path.insert(0,os.path.join(ROOT_DIR, "visualisation","gui"))

import pygame
from visualisation.gui.main_map import main
from visualisation.gui.map import tiles_to_screen, world_to_screen
from engine.game_engine import GameEngine
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet
from ai.roman.BEDLAMCrassus import BEDLAMCrassus
from ai.parthian.BEDLAMSurena import BEDLAMSurena


STEP = 0.1
SHOT_LIFETIME = 0.25

def to_screen(x, y, camera_x, camera_y, zoom):
    world_x , world_y = tiles_to_screen(x,y)
    return world_to_screen(world_x , world_y, camera_x, camera_y, zoom)

def run_visual_test():
    engine = GameEngine(time_limit = 300.0)
    engine.setup_scenario(roman_start_position="N")

    roman_ai = BEDLAMCrassus()
    parthian_ai = BEDLAMSurena()

    units = engine.romans + engine.parthians
    accmulator= [0.0]
    speed = [1.0]
    recent_shots = []

    def update(dt):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_1]:
            speed[0] = 1.0
        elif keys[pygame.K_2]:
            speed[0] = 2.0
        elif keys[pygame.K_3]:
            speed[0] = 3.0
        accmulator[0] += dt * speed[0]
        while accmulator[0] >= STEP and engine.state == "RUNNING":
            roman_ai.decide(engine)
            parthian_ai.decide(engine)
            engine.step(STEP)
            accmulator[0] -= STEP

            for shot in engine.shots_this_tick:
                recent_shots.append((shot, engine.current_time + SHOT_LIFETIME))
        units[:] = [u for u in units if u.is_alive()]
        recent_shots[:] = [(s,exp) for s, exp in recent_shots if exp > engine.current_time]
    font_cache = [None, False]  # [font_object, tried_loading]

    def draw_overlay(screen, camera_x, camera_y, zoom): 
        # Draw the 6x6 impassable cliff ring boundary around the castle.
        cx, cy = engine.castle.x, engine.castle.y
        half_cliff = engine.castle.footprint / 2.0 + 1.0  # 3.0 tiles
        cliff_corners = [
            to_screen(cx - half_cliff, cy - half_cliff, camera_x, camera_y, zoom),
            to_screen(cx + half_cliff, cy - half_cliff, camera_x, camera_y, zoom),
            to_screen(cx + half_cliff, cy + half_cliff, camera_x, camera_y, zoom),
            to_screen(cx - half_cliff, cy + half_cliff, camera_x, camera_y, zoom),
        ]
        pygame.draw.polygon(screen, (220, 180, 80), cliff_corners, 2)

        # Draw unit HP bars, Shield Wall rings, and unpacked Trebuchet rings.
        for unit in units:
            sx, sy = to_screen(unit.x, unit.y, camera_x, camera_y, zoom)
            r = max(3, int(9 * zoom))

            if isinstance(unit, Legionary) and unit.shield_wall:
                pygame.draw.circle(screen, (255, 215, 0), (int(sx), int(sy)), r + 2, 2)
            elif isinstance(unit, Trebuchet) and unit.is_unpacked():
                pygame.draw.circle(screen, (255, 255, 255), (int(sx), int(sy)), r + 3, 2)

            # Small HP bar above each unit.
            bar_w = max(10, int(16 * zoom))
            ratio = unit.hp / unit.max_hp
            bx, by = int(sx - bar_w // 2), int(sy - r - 6)
            pygame.draw.rect(screen, (60, 0, 0), (bx, by, bar_w, 3))
            pygame.draw.rect(screen, (0, 220, 80), (bx, by, int(bar_w * ratio), 3))

        # Draw active arrows and trebuchet shots.
        for shot, _ in recent_shots:
            ox, oy = to_screen(shot.origin[0], shot.origin[1], camera_x, camera_y, zoom)
            ix, iy = to_screen(shot.impact[0], shot.impact[1], camera_x, camera_y, zoom)
            is_treb = isinstance(shot.shooter, Trebuchet)
            color = (255, 140, 40) if is_treb else (255, 255, 130)
            width = 3 if is_treb else 1
            pygame.draw.line(screen, color, (ox, oy), (ix, iy), width)

        # Draw Castle HP bar at top-left (always works even without pygame.font).
        pygame.draw.rect(screen, (40, 40, 40), (10, 10, 260, 16))
        castle_ratio = engine.castle.hp / engine.castle.max_hp
        pygame.draw.rect(screen, (220, 70, 70), (10, 10, int(260 * castle_ratio), 16))
        pygame.draw.rect(screen, (255, 255, 255), (10, 10, 260, 16), 1)

        if not font_cache[1]:
            font_cache[1] = True
            try:
                font_cache[0] = pygame.font.SysFont(None, 24)
            except Exception:
                font_cache[0] = None

        if font_cache[0] is not None:
            lines = [
                f"Time: {engine.current_time:.1f}s | Speed: x{speed[0]:.0f} (keys 1/2/4) | State: {engine.state}",
                f"Castle HP: {engine.castle.hp}/{engine.castle.max_hp}",
                f"Romans (BEDLAM): {len(engine.get_alive_units('ROMAN'))} | Parthians (BEDLAM): {len(engine.get_alive_units('PARTHIAN'))}",
            ]
            for i, text in enumerate(lines):
                surf = font_cache[0].render(text, True, (255, 255, 255))
                screen.blit(surf, (10, 34 + i * 22))
    main(unites=units, mise_a_jour=update, dessiner=draw_overlay)


if __name__ == "__main__":
    run_visual_test()