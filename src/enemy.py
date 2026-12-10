import math
import pygame
from src.settings import (
    COLOR_DANGER,
    COLOR_ENEMY,
    ENEMY_ALERT_SPEED,
    ENEMY_ALERT_TIME,
    ENEMY_SPEED,
)


class Enemy(pygame.sprite.Sprite):
    def __init__(self, waypoints: list[tuple[int, int]]) -> None:
        super().__init__()
        self.radius = 16
        size = self.radius * 2 + 4
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        center = size // 2
        pygame.draw.circle(self.image, COLOR_ENEMY, (center, center), self.radius)
        pygame.draw.circle(self.image, (255, 220, 220), (center, center), 5)

        self.waypoints = waypoints
        self.wp_index = 0
        start_x, start_y = waypoints[0]
        self.rect = self.image.get_rect(center=(start_x, start_y))
        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)

        self.alert_timer = 0.0
        self.target_pos: tuple[float, float] | None = None

    def hear_echo(self, echo_x: float, echo_y: float, echo_radius: float) -> None:
        dist = math.hypot(echo_x - self.pos_x, echo_y - self.pos_y)
        if dist <= echo_radius + 45.0:
            self.alert_timer = ENEMY_ALERT_TIME
            self.target_pos = (echo_x, echo_y)

    def update(self, dt: float, walls: list[pygame.Rect]) -> None:
        if self.alert_timer > 0.0:
            self.alert_timer = max(0.0, self.alert_timer - dt)
            if self.alert_timer == 0.0:
                self.target_pos = None

        if self.target_pos is not None:
            goal_x, goal_y = self.target_pos
            speed = ENEMY_ALERT_SPEED
        else:
            goal_x, goal_y = self.waypoints[self.wp_index]
            speed = ENEMY_SPEED

        dx = goal_x - self.pos_x
        dy = goal_y - self.pos_y
        dist = math.hypot(dx, dy)

        if dist < 6.0:
            if self.target_pos is not None:
                self.target_pos = None
            else:
                self.wp_index = (self.wp_index + 1) % len(self.waypoints)
            return

        vx = (dx / dist) * speed
        vy = (dy / dist) * speed

        self.pos_x += vx * dt
        self.rect.centerx = round(self.pos_x)
        for wall in walls:
            if self.rect.colliderect(wall):
                if vx > 0.0:
                    self.rect.right = wall.left
                elif vx < 0.0:
                    self.rect.left = wall.right
                self.pos_x = float(self.rect.centerx)

        self.pos_y += vy * dt
        self.rect.centery = round(self.pos_y)
        for wall in walls:
            if self.rect.colliderect(wall):
                if vy > 0.0:
                    self.rect.bottom = wall.top
                elif vy < 0.0:
                    self.rect.top = wall.bottom
                self.pos_y = float(self.rect.centery)

    def draw_alert_ring(self, surface: pygame.Surface) -> None:
        if self.alert_timer > 0.0:
            pygame.draw.circle(surface, COLOR_DANGER, self.rect.center, self.radius + 7, 2)