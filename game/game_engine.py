
import os
import pygame
from .paddle import Paddle
from .ball import Ball

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None

class GameEngine:
    def __init__(self, width, height, win_score=5, asset_dir="assets"):
        self.width = int(width)
        self.height = int(height)
        self.paddle_width = 10
        self.paddle_height = 100

        # Entities
        self.player = Paddle(10, self.height // 2 - self.paddle_height // 2, self.paddle_width, self.paddle_height, speed=6)
        self.ai     = Paddle(self.width - 10 - self.paddle_width, self.height // 2 - self.paddle_height // 2, self.paddle_width, self.paddle_height, speed=5)
        self.ball   = Ball(self.width // 2 - 8, self.height // 2 - 8, 16, 16, self.width, self.height)

        # Hook sounds
        self.asset_dir = asset_dir
        paddle_path = os.path.join(asset_dir, "paddle.wav")
        wall_path   = os.path.join(asset_dir, "wall.wav")
        score_path  = os.path.join(asset_dir, "score.wav")
        self.snd_paddle = load_sound(paddle_path)
        self.snd_wall   = load_sound(wall_path)
        self.snd_score  = load_sound(score_path)

        self.ball.on_bounce_x = lambda: (self.snd_paddle.play() if self.snd_paddle else None)
        self.ball.on_bounce_y = lambda: (self.snd_wall.play() if self.snd_wall else None)

        # Scoring
        self.player_score = 0
        self.ai_score = 0
        self.WIN_SCORE = int(win_score)

        # Input state
        self.move_up = False
        self.move_down = False

        self.font = pygame.font.SysFont(None, 48)
        self.big_font = pygame.font.SysFont(None, 72)
        self.small_font = pygame.font.SysFont(None, 28)

        # Game over
        self.game_over = False
        self.winner_text = ""
        self.replay_menu = False  # show replay options when game_over

    def handle_input(self):
        keys = pygame.key.get_pressed()
        self.move_up = keys[pygame.K_w] or keys[pygame.K_UP]
        self.move_down = keys[pygame.K_s] or keys[pygame.K_DOWN]

    def handle_events(self, events):
        """Handle per-frame events (for replay menu selection)."""
        if not self.replay_menu:
            return None
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_3:
                    self.reset_match(win_score=2)  # Best of 3 -> first to 2
                    return "restart"
                elif e.key == pygame.K_5:
                    self.reset_match(win_score=3)  # Best of 5 -> first to 3
                    return "restart"
                elif e.key == pygame.K_7:
                    self.reset_match(win_score=4)  # Best of 7 -> first to 4
                    return "restart"
                elif e.key == pygame.K_ESCAPE:
                    return "exit"
        return None

    def reset_match(self, win_score):
        # update target score and reset everything
        self.WIN_SCORE = int(win_score)
        self.player_score = 0
        self.ai_score = 0
        # Reset paddles to center
        self.player.y = self.height // 2 - self.paddle_height // 2
        self.ai.y = self.height // 2 - self.paddle_height // 2
        # Reset ball
        self.ball.reset(direction=0)
        self.game_over = False
        self.replay_menu = False
        self.winner_text = ""

    def update(self):
        if self.game_over:
            # freeze physics; only menu is active (handled via handle_events)
            return

        # --- Player movement ---
        if self.move_up and not self.move_down:
            self.player.move(-self.player.speed, self.height)
        elif self.move_down and not self.move_up:
            self.player.move(self.player.speed, self.height)

        # Speed-aware AI (will struggle at higher vx)
        self.ai.auto_track(self.ball, self.height, base_speed=4, deadzone=44, fast_vx_threshold=6.0)

        # --- Ball movement ---
        self.ball.move()

        # --- Immediate collision checks (post-move, with swept resolution) ---
        self.ball.swept_collision_with_paddle(self.player.rect())
        self.ball.swept_collision_with_paddle(self.ai.rect())

        # Walls
        self.ball.bounce_walls()

        # Goals
        scorer = self.ball.check_goal()
        if scorer == "right":
            self.ai_score += 1
            if self.snd_score: self.snd_score.play()
            self.ball.reset(direction=1)   # launch right
        elif scorer == "left":
            self.player_score += 1
            if self.snd_score: self.snd_score.play()
            self.ball.reset(direction=-1)  # launch left

        # Check game over
        self.check_game_over()

    def check_game_over(self):
        if self.player_score >= self.WIN_SCORE:
            self.game_over = True
            self.winner_text = "Player Wins!"
            self.replay_menu = True
        elif self.ai_score >= self.WIN_SCORE:
            self.game_over = True
            self.winner_text = "AI Wins!"
            self.replay_menu = True

    def render(self, screen):
        screen.fill(BLACK)
        # Paddles & ball
        pygame.draw.rect(screen, WHITE, self.player.rect())
        pygame.draw.rect(screen, WHITE, self.ai.rect())
        pygame.draw.ellipse(screen, WHITE, self.ball.rect())
        pygame.draw.aaline(screen, WHITE, (self.width//2, 0), (self.width//2, self.height))

        # Clean scoreboard (single source of truth): X / target + Best of N
        best_of = self.WIN_SCORE * 2 - 1
        left_txt   = self.small_font.render(f"Player: {self.player_score} / {self.WIN_SCORE}", True, WHITE)
        right_txt  = self.small_font.render(f"AI: {self.ai_score} / {self.WIN_SCORE}", True, WHITE)
        best_txt   = self.small_font.render(f"Best of {best_of}", True, WHITE)

        screen.blit(left_txt,  (20, 20))
        screen.blit(right_txt, (self.width - 20 - right_txt.get_width(), 20))
        screen.blit(best_txt,  best_txt.get_rect(center=(self.width//2, 20)))

        if self.game_over:
            self.render_game_over(screen)
            if self.replay_menu:
                self.render_replay_menu(screen)

    def render_game_over(self, screen):
        # Dim overlay
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        # Winner text centered
        txt = self.big_font.render(self.winner_text, True, WHITE)
        rect = txt.get_rect(center=(self.width//2, self.height//2 - 60))
        screen.blit(txt, rect)

    def render_replay_menu(self, screen):
        lines = [
            "Press 3: Best of 3 (first to 2)",
            "Press 5: Best of 5 (first to 3)",
            "Press 7: Best of 7 (first to 4)",
            "Press ESC: Exit",
        ]
        y0 = self.height//2 - 10
        for i, line in enumerate(lines):
            t = self.small_font.render(line, True, WHITE)
            r = t.get_rect(center=(self.width//2, y0 + i*28))
            screen.blit(t, r)
