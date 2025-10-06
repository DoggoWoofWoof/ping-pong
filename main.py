
import pygame
from game.game_engine import GameEngine

def main():
    # Initialize audio first (recommended)
    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
    except Exception:
        pass
    pygame.init()
    try:
        pygame.mixer.init()
    except Exception:
        # continue silently if mixer isn't available
        pass

    WIDTH, HEIGHT = 800, 600
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Ping Pong - Pygame Version")
    clock = pygame.time.Clock()
    FPS = 60

    engine = GameEngine(WIDTH, HEIGHT, win_score=5, asset_dir="assets")
    running = True
    exit_after_game_over = False
    exit_timer_ms = 0

    while running:
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        # Let engine process input and (if game over) replay menu choices
        engine.handle_input()
        if engine.replay_menu:
            action = engine.handle_events(events)
            if action == "exit":
                # Give a short final look at the screen, then quit
                if not exit_after_game_over:
                    exit_after_game_over = True
                    exit_timer_ms = pygame.time.get_ticks()
            elif action == "restart":
                # Restarted; clear exit flag
                exit_after_game_over = False
                exit_timer_ms = 0

        engine.update()
        engine.render(screen)
        pygame.display.flip()

        if exit_after_game_over:
            elapsed = pygame.time.get_ticks() - exit_timer_ms
            if elapsed >= 500:  # brief grace period
                running = False

        clock.tick(FPS)

    pygame.time.wait(200)
    pygame.quit()

if __name__ == "__main__":
    main()
