import pygame
import sys

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

BG_COLOR = (30, 30, 40)
BLACK = (20, 20, 20)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Задание 1: Светофор")
clock = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BG_COLOR)

    pygame.draw.rect(screen, BLACK, (360, 150, 80, 300), border_radius=15)
    pygame.draw.circle(screen, RED, (400, 200), 25)
    pygame.draw.circle(screen, YELLOW, (400, 280), 25)
    pygame.draw.circle(screen, GREEN, (400, 360), 25)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()