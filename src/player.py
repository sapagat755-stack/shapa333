import math
import pygame
from src.settings import COLOR_ACCENT, COLOR_TEXT, PLAYER_MAX_HP, PLAYER_SPEED


class Player(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int) -> None:
        super().__init__()
        self.radius = 15
        size = self.radius * 2 + 4
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        center = size // 2
        pygame.draw.circle(self.image, COLOR_ACCENT, (center, center), self.radius)
        pygame.draw.circle(self.image, COLOR_TEXT, (center, center), self.radius, 2)
        pygame.draw.circle(self.image, (10, 15, 24), (center - 4, center - 3), 2)
        pygame.draw.circle(self.image, (10, 15, 24), (center + 4, center - 3), 2)

        self.rect = self.image.get_rect(center=(x, y))
        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)
        self.hp = PLAYER_MAX_HP
        self.score = 0
        self.invuln_timer = 0.0

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        walls: list[pygame.Rect],
        control_mode: str = "keys",
    ) -> None:
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        vx = 0.0
        vy = 0.0

        if control_mode == "mouse":
            mouse_x, mouse_y = pygame.mouse.get_pos()
            dx = mouse_x - self.pos_x
            dy = mouse_y - self.pos_y
            dist = math.hypot(dx, dy)
            if dist > 6.0:
                vx = (dx / dist) * PLAYER_SPEED
                vy = (dy / dist) * PLAYER_SPEED
        else:
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                vy -= 1.0
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                vy += 1.0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                vx -= 1.0
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                vx += 1.0
            length = math.hypot(vx, vy)
            if length > 0.0:
                vx = (vx / length) * PLAYER_SPEED
                vy = (vy / length) * PLAYER_SPEED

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

    def take_damage(self, amount: int) -> None:
        if self.invuln_timer <= 0.0:
            self.hp = max(0, self.hp - amount)
            self.invuln_timer = 0.8