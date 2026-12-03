import json
import math
import pygame
from enemy import HazardOrb, PickupOrb
from player import SkeletonPlayer
from settings import (
    ACCENT_COLOR,
    BASE_SPAWN_INTERVAL,
    BG_COLOR,
    DANGER_COLOR,
    DIFFICULTY_STEP_POINTS,
    FPS,
    GAME_TITLE,
    HIGHSCORE_FILE,
    MIN_SPAWN_INTERVAL,
    MUTED_TEXT_COLOR,
    PANEL_COLOR,
    SOUNDS_DIR,
    SPEED_SCALE_PER_LEVEL,
    TEXT_COLOR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


class Game:
    STATE_MENU = "MENU"
    STATE_PLAYING = "PLAYING"
    STATE_PAUSED = "PAUSED"
    STATE_GAME_OVER = "GAME_OVER"

    def __init__(self) -> None:
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = self.STATE_MENU

        self.font_title = pygame.font.SysFont(None, 54)
        self.font_ui = pygame.font.SysFont(None, 28)
        self.font_small = pygame.font.SysFont(None, 22)

        self.player = SkeletonPlayer()
        self.pickups = pygame.sprite.Group()
        self.hazards = pygame.sprite.Group()

        self.score = 0
        self.high_score = self._load_high_score()
        self.spawn_timer = 0.0
        self.sounds = self._load_sounds()
        self._start_music_if_present()
        self._spawn_pickup()

    def _load_high_score(self) -> int:
        if not HIGHSCORE_FILE.exists():
            return 0
        try:
            data = json.loads(HIGHSCORE_FILE.read_text(encoding="utf-8"))
            return int(data.get("high_score", 0))
        except (OSError, ValueError, TypeError):
            return 0

    def _save_high_score(self) -> None:
        try:
            HIGHSCORE_FILE.write_text(
                json.dumps({"high_score": self.high_score}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _load_sounds(self) -> dict[str, pygame.mixer.Sound | None]:
        result: dict[str, pygame.mixer.Sound | None] = {
            "pickup": None,
            "damage": None,
            "gameover": None,
        }
        if pygame.mixer.get_init() is None:
            return result
        mapping = {
            "pickup": SOUNDS_DIR / "pickup.wav",
            "damage": SOUNDS_DIR / "damage.wav",
            "gameover": SOUNDS_DIR / "gameover.wav",
        }
        for key, path in mapping.items():
            if path.exists():
                try:
                    result[key] = pygame.mixer.Sound(str(path))
                except pygame.error:
                    result[key] = None
        return result

    def _start_music_if_present(self) -> None:
        if pygame.mixer.get_init() is None:
            return
        music_path = SOUNDS_DIR / "music.ogg"
        if music_path.exists():
            try:
                pygame.mixer.music.load(str(music_path))
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
            except pygame.error:
                pass

    def _play_sound(self, name: str) -> None:
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass

    def _difficulty_level(self) -> int:
        return max(0, self.score // DIFFICULTY_STEP_POINTS)

    def _speed_scale(self) -> float:
        return 1.0 + self._difficulty_level() * SPEED_SCALE_PER_LEVEL

    def _spawn_interval(self) -> float:
        interval = BASE_SPAWN_INTERVAL - self._difficulty_level() * 0.15
        return max(MIN_SPAWN_INTERVAL, interval)

    def _spawn_pickup(self) -> None:
        if len(self.pickups) < 2:
            self.pickups.add(PickupOrb(value=10))

    def start_new_game(self) -> None:
        self.player.reset()
        self.pickups.empty()
        self.hazards.empty()
        self.score = 0
        self.spawn_timer = 0.0
        self._spawn_pickup()
        self.state = self.STATE_PLAYING

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == self.STATE_PLAYING:
                        self.state = self.STATE_PAUSED
                    elif self.state == self.STATE_PAUSED:
                        self.state = self.STATE_PLAYING
                elif event.key == pygame.K_p:
                    if self.state == self.STATE_PLAYING:
                        self.state = self.STATE_PAUSED
                    elif self.state == self.STATE_PAUSED:
                        self.state = self.STATE_PLAYING
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.state in (self.STATE_MENU, self.STATE_GAME_OVER):
                        self.start_new_game()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state in (self.STATE_MENU, self.STATE_GAME_OVER):
                    self.start_new_game()

    def update(self, dt: float) -> None:
        if self.state != self.STATE_PLAYING:
            return

        mouse_pos = pygame.mouse.get_pos()
        self.player.update(dt, mouse_pos)
        self.pickups.update(dt)
        self.hazards.update(dt)

        self.spawn_timer += dt
        if self.spawn_timer >= self._spawn_interval():
            self.spawn_timer = 0.0
            self.hazards.add(HazardOrb(speed_scale=self._speed_scale()))
            self._spawn_pickup()

        collected = pygame.sprite.spritecollide(self.player, self.pickups, dokill=True)
        for orb in collected:
            self.score += orb.value
            if self.score > self.high_score:
                self.high_score = self.score
            self._play_sound("pickup")
            self._spawn_pickup()

        hits = pygame.sprite.spritecollide(self.player, self.hazards, dokill=True)
        if hits:
            if self.player.take_damage():
                self._play_sound("damage")
                if self.player.hp <= 0:
                    self._save_high_score()
                    self._play_sound("gameover")
                    self.state = self.STATE_GAME_OVER

    def _draw_hud(self) -> None:
        pygame.draw.rect(self.screen, PANEL_COLOR, (0, 0, WINDOW_WIDTH, 48))
        level = self._difficulty_level() + 1
        hud_text = (
            f"Score: {self.score}    |    "
            f"High Score: {self.high_score}    |    "
            f"HP: {self.player.hp}    |    "
            f"Level: {level}"
        )
        surf = self.font_ui.render(hud_text, True, TEXT_COLOR)
        self.screen.blit(surf, (18, 14))

        hint = self.font_small.render("P / Esc — Пауза", True, MUTED_TEXT_COLOR)
        self.screen.blit(hint, (WINDOW_WIDTH - hint.get_width() - 18, 16))

    def _draw_overlay(self, title: str, subtitle: str, accent: tuple[int, int, int]) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 16, 175))
        self.screen.blit(overlay, (0, 0))

        title_surf = self.font_title.render(title, True, accent)
        sub_surf = self.font_ui.render(subtitle, True, TEXT_COLOR)
        ctrl_surf = self.font_small.render(
            "Управляй скелетом мышью • Собирай зелёные сферы • Избегай красных",
            True,
            MUTED_TEXT_COLOR,
        )

        self.screen.blit(
            title_surf,
            title_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 55)),
        )
        self.screen.blit(
            sub_surf,
            sub_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 5)),
        )
        self.screen.blit(
            ctrl_surf,
            ctrl_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 50)),
        )

    def draw(self) -> None:
        self.screen.fill(BG_COLOR)

        step = 50
        grid_color = (20, 23, 32)
        for x in range(0, WINDOW_WIDTH, step):
            pygame.draw.line(self.screen, grid_color, (x, 48), (x, WINDOW_HEIGHT), 1)
        for y in range(48, WINDOW_HEIGHT, step):
            pygame.draw.line(self.screen, grid_color, (0, y), (WINDOW_WIDTH, y), 1)

        for orb in self.pickups:
            pulse = int(math.sin(orb.pulse_phase) * 2)
            pygame.draw.circle(
                self.screen,
                ACCENT_COLOR,
                orb.rect.center,
                orb.radius + pulse,
                1,
            )
        self.pickups.draw(self.screen)
        self.hazards.draw(self.screen)
        self.player.draw(self.screen)
        self._draw_hud()

        if self.state == self.STATE_MENU:
            self._draw_overlay(
                GAME_TITLE,
                "Нажми Enter или кликни, чтобы начать",
                ACCENT_COLOR,
            )
        elif self.state == self.STATE_PAUSED:
            self._draw_overlay(
                "PAUSED",
                "Нажми P или Esc, чтобы продолжить",
                TEXT_COLOR,
            )
        elif self.state == self.STATE_GAME_OVER:
            self._draw_overlay(
                "GAME OVER",
                f"Счёт: {self.score} • Рекорд: {self.high_score} — Enter или клик для рестарта",
                DANGER_COLOR,
            )

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()