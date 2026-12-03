import sys
from pathlib import Path
import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent))

from game import Game


def main() -> None:
    pygame.init()
    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
    game = Game()
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()