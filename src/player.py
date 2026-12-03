import math
import pygame
from settings import (
    BONE_COLOR,
    HEAD_FOLLOW_SPEED,
    HEAD_HITBOX_RADIUS,
    INITIAL_HP,
    JOINT_COLOR,
    NUM_VERTEBRAE,
    SEGMENT_LENGTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


class Leg:
    def __init__(self, side: int, anchor_idx: int, is_front: bool) -> None:
        self.side = side
        self.anchor_idx = anchor_idx
        self.is_front = is_front
        self.foot = pygame.Vector2(0, 0)
        self.step_start = pygame.Vector2(0, 0)
        self.step_target = pygame.Vector2(0, 0)
        self.stepping = False
        self.step_progress = 0.0
        self.upper_len = 34.0 if is_front else 38.0
        self.lower_len = 36.0 if is_front else 42.0

    def get_ideal_pos(self, anchor: pygame.Vector2, angle: float) -> pygame.Vector2:
        perp = pygame.Vector2(-math.sin(angle), math.cos(angle)) * self.side
        forward = pygame.Vector2(math.cos(angle), math.sin(angle))
        forward_offset = 18.0 if self.is_front else -10.0
        spread = 56.0 if self.is_front else 62.0
        return anchor + perp * spread + forward * forward_offset

    def update(self, dt: float, anchor: pygame.Vector2, angle: float) -> None:
        ideal = self.get_ideal_pos(anchor, angle)
        if not self.stepping:
            if self.foot.distance_to(ideal) > 48.0:
                self.stepping = True
                self.step_progress = 0.0
                self.step_start = self.foot.copy()
                self.step_target = ideal
        else:
            self.step_progress = min(1.0, self.step_progress + dt * 8.5)
            t = self.step_progress
            smooth = t * t * (3.0 - 2.0 * t)
            self.foot = self.step_start.lerp(self.step_target, smooth)
            if self.step_progress >= 1.0:
                self.stepping = False

    def solve_ik(self, shoulder: pygame.Vector2, body_angle: float) -> pygame.Vector2:
        to_foot = self.foot - shoulder
        dist = max(1.0, min(to_foot.length(), self.upper_len + self.lower_len - 1.0))
        a = self.upper_len
        b = self.lower_len
        cos_angle = max(-1.0, min(1.0, (a * a + dist * dist - b * b) / (2.0 * a * dist)))
        bend_angle = math.acos(cos_angle)
        base_angle = math.atan2(to_foot.y, to_foot.x)
        bend_dir = -self.side if self.is_front else self.side
        joint_angle = base_angle + bend_dir * bend_angle
        return shoulder + pygame.Vector2(math.cos(joint_angle), math.sin(joint_angle)) * a

    def draw(self, surface: pygame.Surface, anchor: pygame.Vector2, body_angle: float) -> None:
        perp = pygame.Vector2(-math.sin(body_angle), math.cos(body_angle)) * self.side
        shoulder = anchor + perp * 10.0
        elbow = self.solve_ik(shoulder, body_angle)

        pygame.draw.line(surface, BONE_COLOR, shoulder, elbow, 3)
        pygame.draw.line(surface, BONE_COLOR, elbow, self.foot, 2)
        pygame.draw.circle(surface, JOINT_COLOR, (int(shoulder.x), int(shoulder.y)), 3)
        pygame.draw.circle(surface, BONE_COLOR, (int(elbow.x), int(elbow.y)), 3)

        # Пальцы лапы
        foot_dir = (self.foot - elbow)
        if foot_dir.length_squared() > 0:
            foot_dir = foot_dir.normalize()
            for spread in (-0.45, 0.0, 0.45):
                c, s = math.cos(spread), math.sin(spread)
                toe_vec = pygame.Vector2(
                    foot_dir.x * c - foot_dir.y * s,
                    foot_dir.x * s + foot_dir.y * c,
                )
                pygame.draw.line(surface, BONE_COLOR, self.foot, self.foot + toe_vec * 9, 2)


class SkeletonPlayer(pygame.sprite.Sprite):
    def __init__(self) -> None:
        super().__init__()
        self.image = pygame.Surface((HEAD_HITBOX_RADIUS * 2, HEAD_HITBOX_RADIUS * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
        self.spine: list[pygame.Vector2] = []
        self.angles: list[float] = []
        self.legs: list[Leg] = []
        self.hp = INITIAL_HP
        self.invuln_timer = 0.0
        self.reset()

    def reset(self) -> None:
        center = pygame.Vector2(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        self.spine = [
            pygame.Vector2(center.x - i * SEGMENT_LENGTH, center.y)
            for i in range(NUM_VERTEBRAE)
        ]
        self.angles = [0.0] * NUM_VERTEBRAE
        self.legs = [
            Leg(-1, 4, True),
            Leg(1, 4, True),
            Leg(-1, 13, False),
            Leg(1, 13, False),
        ]
        for leg in self.legs:
            anc = self.spine[leg.anchor_idx]
            leg.foot = leg.get_ideal_pos(anc, 0.0)
            leg.step_target = leg.foot.copy()
        self.hp = INITIAL_HP
        self.invuln_timer = 0.0
        self.rect.center = (int(self.spine[0].x), int(self.spine[0].y))

    def update(self, dt: float, target_pos: tuple[int, int]) -> None:
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        target = pygame.Vector2(
            max(20, min(WINDOW_WIDTH - 20, target_pos[0])),
            max(20, min(WINDOW_HEIGHT - 20, target_pos[1])),
        )
        head = self.spine[0]
        to_target = target - head
        dist = to_target.length()
        if dist > 2.0:
            step = min(dist, HEAD_FOLLOW_SPEED * dt)
            head += to_target.normalize() * step
            self.angles[0] = math.atan2(to_target.y, to_target.x)

        for i in range(1, NUM_VERTEBRAE):
            prev = self.spine[i - 1]
            curr = self.spine[i]
            delta = prev - curr
            d = delta.length()
            if d > 0.001:
                self.angles[i] = math.atan2(delta.y, delta.x)
                self.spine[i] = prev - delta.normalize() * SEGMENT_LENGTH

        for leg in self.legs:
            anc = self.spine[leg.anchor_idx]
            leg.update(dt, anc, self.angles[leg.anchor_idx])

        self.rect.center = (int(self.spine[0].x), int(self.spine[0].y))

    def take_damage(self) -> bool:
        if self.invuln_timer > 0.0:
            return False
        self.hp = max(0, self.hp - 1)
        self.invuln_timer = 0.9
        return True

    def draw(self, surface: pygame.Surface) -> None:
        if self.invuln_timer > 0.0 and int(self.invuln_timer * 16) % 2 == 0:
            return

        # Лапы
        for leg in self.legs:
            anc = self.spine[leg.anchor_idx]
            leg.draw(surface, anc, self.angles[leg.anchor_idx])

        # Позвоночник и рёбра
        for i in range(NUM_VERTEBRAE - 1):
            p1 = self.spine[i]
            p2 = self.spine[i + 1]
            pygame.draw.line(surface, BONE_COLOR, p1, p2, 3)

        for i in range(1, NUM_VERTEBRAE):
            pos = self.spine[i]
            ang = self.angles[i]
            perp = pygame.Vector2(-math.sin(ang), math.cos(ang))

            # Рёбра в туловище (сегменты 3..14)
            if 3 <= i <= 14:
                rib_len = 18.0 - abs(i - 8) * 1.3
                curve = pygame.Vector2(-math.cos(ang), -math.sin(ang)) * 5.0
                left_end = pos + perp * rib_len + curve
                right_end = pos - perp * rib_len + curve
                pygame.draw.line(surface, BONE_COLOR, pos, left_end, 2)
                pygame.draw.line(surface, BONE_COLOR, pos, right_end, 2)

            radius = max(2, int(5 - i * 0.14))
            pygame.draw.circle(surface, BONE_COLOR, (int(pos.x), int(pos.y)), radius)

        # Череп
        head = self.spine[0]
        ang = self.angles[0]
        fwd = pygame.Vector2(math.cos(ang), math.sin(ang))
        perp = pygame.Vector2(-math.sin(ang), math.cos(ang))
        nose = head + fwd * 20
        back_left = head - fwd * 8 + perp * 11
        back_right = head - fwd * 8 - perp * 11
        pygame.draw.polygon(surface, BONE_COLOR, [nose, back_left, back_right])
        eye_l = head + fwd * 3 + perp * 4
        eye_r = head + fwd * 3 - perp * 4
        pygame.draw.circle(surface, (15, 18, 25), (int(eye_l.x), int(eye_l.y)), 2)
        pygame.draw.circle(surface, (15, 18, 25), (int(eye_r.x), int(eye_r.y)), 2)