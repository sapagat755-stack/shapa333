import random
import pygame
from src.enemy import Enemy
from src.player import Player
from src.settings import (
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_CRYSTAL,
    COLOR_DANGER,
    COLOR_ECHO,
    COLOR_TEXT,
    COLOR_WALL,
    CRYSTAL_POINTS,
    ECHO_COOLDOWN_MS,
    ECHO_EXPAND_SPEED,
    ECHO_MAX_RADIUS,
    FPS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SOUNDS_DIR,
    SURVIVAL_POINTS_PER_SEC,
    WINDOW_TITLE,
    load_save_data,
    save_game_data,
)


class EchoWave:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.radius = 14.0
        self.active = True

    def update(self, dt: float) -> None:
        self.radius += ECHO_EXPAND_SPEED * dt
        if self.radius >= ECHO_MAX_RADIUS:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        progress = min(1.0, self.radius / ECHO_MAX_RADIUS)
        alpha = max(15, int(230 * (1.0 - progress)))
        ring_size = ECHO_MAX_RADIUS * 2 + 12
        ring_surf = pygame.Surface((ring_size, ring_size), pygame.SRCALPHA)
        center = ring_size // 2
        pygame.draw.circle(
            ring_surf,
            (*COLOR_ECHO, alpha),
            (center, center),
            int(self.radius),
            3,
        )
        surface.blit(ring_surf, (int(self.x - center), int(self.y - center)))


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.audio_ready = False
        try:
            pygame.mixer.init()
            self.audio_ready = True
        except pygame.error:
            self.audio_ready = False

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.SysFont("Arial", 20)
        self.font_med = pygame.font.SysFont("Arial", 28)
        self.font_big = pygame.font.SysFont("Arial", 48, bold=True)

        self.save_data = load_save_data()
        self.high_score = int(self.save_data.get("high_score", 0))
        self.music_volume = float(self.save_data.get("music_volume", 0.4))
        self.sfx_volume = float(self.save_data.get("sfx_volume", 0.6))
        self.control_mode = str(self.save_data.get("control_mode", "keys"))
        self.settings_index = 0

        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self._load_audio()
        self._apply_volumes()

        self.state = "MENU"
        self.running = True
        self.walls = self._build_walls()
        self.crystal_rect = pygame.Rect(0, 0, 20, 20)
        self.echo_waves: list[EchoWave] = []
        self.last_echo_ms = -ECHO_COOLDOWN_MS
        self.score_accumulator = 0.0
        self.reset_match()

    def _load_audio(self) -> None:
        if not self.audio_ready:
            return
        sfx_files = {
            "echo": SOUNDS_DIR / "echo_pulse.wav",
            "pickup": SOUNDS_DIR / "pickup.wav",
            "alarm": SOUNDS_DIR / "alarm.wav",
        }
        for name, path in sfx_files.items():
            if path.exists():
                try:
                    self.sounds[name] = pygame.mixer.Sound(str(path))
                except pygame.error:
                    pass

        music_path = SOUNDS_DIR / "ambient_bg.mp3"
        if music_path.exists():
            try:
                pygame.mixer.music.load(str(music_path))
                pygame.mixer.music.play(-1)
            except pygame.error:
                pass

    def _apply_volumes(self) -> None:
        if not self.audio_ready:
            return
        try:
            pygame.mixer.music.set_volume(self.music_volume)
        except pygame.error:
            pass
        for sound in self.sounds.values():
            sound.set_volume(self.sfx_volume)

    def _play_sfx(self, name: str) -> None:
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()

    def _build_walls(self) -> list[pygame.Rect]:
        thickness = 32
        return [
            pygame.Rect(0, 0, SCREEN_WIDTH, thickness),
            pygame.Rect(0, SCREEN_HEIGHT - thickness, SCREEN_WIDTH, thickness),
            pygame.Rect(0, 0, thickness, SCREEN_HEIGHT),
            pygame.Rect(SCREEN_WIDTH - thickness, 0, thickness, SCREEN_HEIGHT),
            pygame.Rect(280, 140, 36, 260),
            pygame.Rect(540, 320, 280, 36),
            pygame.Rect(940, 130, 36, 320),
        ]

    def _spawn_crystal(self) -> None:
        for _ in range(50):
            x = random.randint(80, SCREEN_WIDTH - 100)
            y = random.randint(110, SCREEN_HEIGHT - 80)
            candidate = pygame.Rect(x, y, 20, 20)
            if not any(candidate.colliderect(wall) for wall in self.walls):
                self.crystal_rect = candidate
                return
        self.crystal_rect = pygame.Rect(640, 220, 20, 20)

    def reset_match(self) -> None:
        self.player = Player(110, 360)
        self.enemies = pygame.sprite.Group(
            Enemy([(420, 160), (820, 160), (820, 560), (420, 560)]),
            Enemy([(1060, 200), (1060, 560)]),
        )
        self.echo_waves.clear()
        self.last_echo_ms = -ECHO_COOLDOWN_MS
        self.score_accumulator = 0.0
        self._spawn_crystal()

    def _trigger_echo(self) -> None:
        now = pygame.time.get_ticks()
        if now - self.last_echo_ms < ECHO_COOLDOWN_MS:
            return
        self.last_echo_ms = now
        wave = EchoWave(self.player.pos_x, self.player.pos_y)
        self.echo_waves.append(wave)
        self._play_sfx("echo")
        for enemy in self.enemies:
            enemy.hear_echo(wave.x, wave.y, ECHO_MAX_RADIUS)

    def _persist_settings_and_score(self) -> None:
        if self.player.score > self.high_score:
            self.high_score = self.player.score
        self.save_data = {
            "high_score": self.high_score,
            "music_volume": round(self.music_volume, 2),
            "sfx_volume": round(self.sfx_volume, 2),
            "control_mode": self.control_mode,
        }
        save_game_data(self.save_data)

    def _adjust_setting(self, delta: int) -> None:
        step = 0.1 * delta
        if self.settings_index == 0:
            self.music_volume = min(1.0, max(0.0, round(self.music_volume + step, 2)))
        elif self.settings_index == 1:
            self.sfx_volume = min(1.0, max(0.0, round(self.sfx_volume + step, 2)))
        elif self.settings_index == 2:
            self.control_mode = "mouse" if self.control_mode == "keys" else "keys"
        self._apply_volumes()
        self._persist_settings_and_score()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._persist_settings_and_score()
                self.running = False
                return

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == "PLAYING":
                    self._trigger_echo()

            if event.type == pygame.KEYDOWN:
                if self.state == "MENU":
                    if event.key == pygame.K_RETURN:
                        self.reset_match()
                        self.state = "PLAYING"
                    elif event.key == pygame.K_s:
                        self.state = "SETTINGS"
                elif self.state == "SETTINGS":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                        self.state = "MENU"
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        self.settings_index = (self.settings_index - 1) % 3
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.settings_index = (self.settings_index + 1) % 3
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self._adjust_setting(-1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self._adjust_setting(1)
                elif self.state == "PLAYING":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "PAUSED"
                    elif event.key == pygame.K_SPACE:
                        self._trigger_echo()
                elif self.state == "PAUSED":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "PLAYING"
                    elif event.key == pygame.K_q:
                        self._persist_settings_and_score()
                        self.state = "MENU"
                elif self.state == "GAME_OVER":
                    if event.key == pygame.K_RETURN:
                        self.reset_match()
                        self.state = "PLAYING"
                    elif event.key == pygame.K_q:
                        self.state = "MENU"

    def update(self, dt: float) -> None:
        if self.state != "PLAYING":
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, self.walls, self.control_mode)
        self.enemies.update(dt, self.walls)

        for wave in self.echo_waves:
            wave.update(dt)
        self.echo_waves = [w for w in self.echo_waves if w.active]

        self.score_accumulator += SURVIVAL_POINTS_PER_SEC * dt
        if self.score_accumulator >= 1.0:
            earned = int(self.score_accumulator)
            self.player.score += earned
            self.score_accumulator -= earned

        if self.player.rect.colliderect(self.crystal_rect):
            self.player.score += CRYSTAL_POINTS
            self._play_sfx("pickup")
            self._spawn_crystal()

        if pygame.sprite.spritecollideany(self.player, self.enemies):
            if self.player.invuln_timer <= 0.0:
                self.player.take_damage(25)
                self._play_sfx("alarm")
                if self.player.hp <= 0:
                    self._persist_settings_and_score()
                    self.state = "GAME_OVER"

    def _draw_centered(self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int) -> None:
        surf = font.render(text, True, color)
        self.screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, y))

    def draw(self) -> None:
        self.screen.fill(COLOR_BG)

        if self.state == "MENU":
            self._draw_centered("ECHOES IN THE DARK", self.font_big, COLOR_ACCENT, 160)
            self._draw_centered("ENTER — Начать игру", self.font_med, COLOR_TEXT, 280)
            self._draw_centered("S — Настройки", self.font_med, COLOR_TEXT, 330)
            self._draw_centered(f"Рекорд: {self.high_score}", self.font_med, COLOR_CRYSTAL, 410)

        elif self.state == "SETTINGS":
            self._draw_centered("НАСТРОЙКИ", self.font_big, COLOR_ACCENT, 130)
            items = [
                f"Громкость музыки: {int(self.music_volume * 100)}%",
                f"Громкость звуков: {int(self.sfx_volume * 100)}%",
                f"Управление: {'Мышь' if self.control_mode == 'mouse' else 'WASD / Стрелки'}",
            ]
            for idx, label in enumerate(items):
                color = COLOR_CRYSTAL if idx == self.settings_index else COLOR_TEXT
                prefix = "> " if idx == self.settings_index else "  "
                self._draw_centered(prefix + label, self.font_med, color, 250 + idx * 55)
            self._draw_centered("Вверх/Вниз — выбор, Влево/Вправо — изменить", self.font_small, COLOR_TEXT, 450)
            self._draw_centered("ESC — Назад в меню", self.font_small, COLOR_ACCENT, 490)

        elif self.state in ("PLAYING", "PAUSED", "GAME_OVER"):
            for wall in self.walls:
                pygame.draw.rect(self.screen, COLOR_WALL, wall)

            pygame.draw.rect(self.screen, COLOR_CRYSTAL, self.crystal_rect, border_radius=4)

            for wave in self.echo_waves:
                wave.draw(self.screen)

            for enemy in self.enemies:
                enemy.draw_alert_ring(self.screen)
            self.enemies.draw(self.screen)
            self.screen.blit(self.player.image, self.player.rect)

            hud_hp = self.font_small.render(f"HP: {self.player.hp}", True, COLOR_DANGER)
            hud_score = self.font_small.render(f"Очки: {self.player.score}", True, COLOR_CRYSTAL)
            hud_best = self.font_small.render(f"Рекорд: {max(self.high_score, self.player.score)}", True, COLOR_TEXT)
            hud_hint = self.font_small.render("SPACE / ЛКМ — Эхо | ESC — Пауза", True, COLOR_ACCENT)

            self.screen.blit(hud_hp, (48, 44))
            self.screen.blit(hud_score, (150, 44))
            self.screen.blit(hud_best, (300, 44))
            self.screen.blit(hud_hint, (SCREEN_WIDTH - hud_hint.get_width() - 48, 44))

            if self.state == "PAUSED":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((10, 15, 24, 180))
                self.screen.blit(overlay, (0, 0))
                self._draw_centered("ПАУЗА", self.font_big, COLOR_ACCENT, 220)
                self._draw_centered("ESC — Продолжить", self.font_med, COLOR_TEXT, 320)
                self._draw_centered("Q — Выйти в меню", self.font_med, COLOR_TEXT, 370)

            elif self.state == "GAME_OVER":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                overlay.fill((10, 15, 24, 200))
                self.screen.blit(overlay, (0, 0))
                self._draw_centered("GAME OVER", self.font_big, COLOR_DANGER, 200)
                self._draw_centered(f"Итоговый счёт: {self.player.score}", self.font_med, COLOR_CRYSTAL, 280)
                self._draw_centered("ENTER — Играть снова", self.font_med, COLOR_TEXT, 340)
                self._draw_centered("Q — В главное меню", self.font_med, COLOR_TEXT, 390)

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()