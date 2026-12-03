import math
import random
import pygame
from settings import ACCENT_COLOR, DANGER_COLOR, WINDOW_HEIGHT, WINDOW_WIDTH


class PickupOrb(pygame.sprite.Sprite):
    def __init__(self, value: int = 10) -> None:
        super().__init__()
        self.value = value
        self.radius = 11
        self.image = pygame.Surface((self.radius * 2 + 6, self.radius * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(
            self.image,
            ACCENT_COLOR,
            (self.radius + 3, self.radius + 3),
            self.radius,
        )
        pygame.draw.circle(
            self.image,
            (220, 252, 231),
            (self.radius + 3, self.radius + 3),
            4,
        )
        margin = 60
        self.rect = self.image.get_rect(
            center=(
                random.randint(margin, WINDOW_WIDTH - margin),
                random.randint(margin + 50, WINDOW_HEIGHT - margin),
            )
        )
        self.pulse_phase = random.uniform(0.0, math.tau)

    def update(self, dt: float) -> None:
        self.pulse_phase = (self.pulse_phase + dt * 4.0) % math.tau


class HazardOrb(pygame.sprite.Sprite):
    def __init__(self, speed_scale: float = 1.0) -> None:
        super().__init__()
        self.radius = 14
        self.image = pygame.Surface((self.radius * 2 + 6, self.radius * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(
            self.image,
            DANGER_COLOR,
            (self.radius + 3, self.radius + 3),
            self.radius,
        )
        pygame.draw.circle(
            self.image,
            (127, 29, 29),
            (self.radius + 3, self.radius + 3),
            6,
        )

        edge = random.choice(["top", "bottom", "left", "right"])
        if edge == "top":
            pos = pygame.Vector2(random.uniform(40, WINDOW_WIDTH - 40), -20)
        elif edge == "bottom":
            pos = pygame.Vector2(random.uniform(40, WINDOW_WIDTH - 40), WINDOW_HEIGHT + 20)
        elif edge == "left":
            pos = pygame.Vector2(-20, random.uniform(68, WINDOW_HEIGHT - 40))
        else:
            pos = pygame.Vector2(WINDOW_WIDTH + 20, random.uniform(68, WINDOW_HEIGHT - 40))

        target = pygame.Vector2(
            random.uniform(120, WINDOW_WIDTH - 120),
            random.uniform(120, WINDOW_HEIGHT - 120),
        )
        direction = target - pos
        if direction.length_squared() == 0:
            direction = pygame.Vector2(1, 0)
        self.velocity = direction.normalize() * random.uniform(110.0, 190.0) * speed_scale
        self.pos = pos
        self.rect = self.image.get_rect(center=(int(self.pos.x), int(self.pos.y)))

    def update(self, dt: float) -> None:
        self.pos += self.velocity * dt
        self.rect.center = (int(self.pos.x), int(self.pos.y))
        if (
            self.pos.x < -80
            or self.pos.x > WINDOW_WIDTH + 80
            or self.pos.y < -80
            or self.pos.y > WINDOW_HEIGHT + 80
        ):
            self.kill()