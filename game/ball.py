
import pygame
import random

class Ball:
    """Axis-aligned rectangle 'ball' with robust X-swept collision vs vertical paddles.
    Provides hooks on velocity changes for sound effects.
    """
    def __init__(self, x, y, width, height, screen_width, screen_height):
        self.spawn_x = x
        self.spawn_y = y
        self.x = float(x)
        self.y = float(y)
        self.width = int(width)
        self.height = int(height)
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)

        # Slightly faster than the previous 'slow' build, but still friendly
        self.velocity_x = float(random.choice([-280, 280]) / 60.0)
        self.velocity_y = float(random.choice([-200, 200]) / 60.0)

        self._prev_x = self.x
        self._prev_y = self.y

        self.speedup = 1.02
        self.max_speed = 700.0 / 60.0

        # Sound hooks (to be assigned by GameEngine)
        self.on_bounce_x = None  # paddle hit
        self.on_bounce_y = None  # wall bounce

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    def move(self):
        # store previous position for swept collision
        self._prev_x, self._prev_y = self.x, self.y
        self.x += self.velocity_x
        self.y += self.velocity_y

    def _overlap_1d(self, a_min, a_max, b_min, b_max) -> bool:
        return (a_min <= b_max) and (b_min <= a_max)

    def _play_bounce_x(self):
        if self.on_bounce_x:
            try: self.on_bounce_x()
            except Exception: pass

    def _play_bounce_y(self):
        if self.on_bounce_y:
            try: self.on_bounce_y()
            except Exception: pass

    def swept_collision_with_paddle(self, paddle_rect: pygame.Rect) -> bool:
        """Detect & resolve collision along X direction for high speeds.
        Returns True if collision occurred and velocity_x was flipped.
        """
        hit = False
        prev_left   = self._prev_x
        prev_right  = self._prev_x + self.width
        new_left    = self.x
        new_right   = self.x + self.width
        top         = self.y
        bottom      = self.y + self.height

        # vertical overlap required for any hit
        if not self._overlap_1d(top, bottom, paddle_rect.top, paddle_rect.bottom):
            return False

        # moving right -> crossing the paddle's left edge
        if self.velocity_x > 0:
            if prev_right <= paddle_rect.left and new_right >= paddle_rect.left:
                # place ball flush to the left side
                self.x = paddle_rect.left - self.width
                self.velocity_x = -min(abs(self.velocity_x) * self.speedup, self.max_speed)
                hit = True

        # moving left -> crossing the paddle's right edge
        elif self.velocity_x < 0:
            if prev_left >= paddle_rect.right and new_left <= paddle_rect.right:
                # place ball flush to the right side
                self.x = paddle_rect.right
                self.velocity_x = min(abs(self.velocity_x) * self.speedup, self.max_speed)
                hit = True

        # Fallback (rare): still overlapping after move
        if not hit and self.rect().colliderect(paddle_rect):
            # Resolve minimally along X
            overlap_left  = abs((paddle_rect.left) - (self.x + self.width))
            overlap_right = abs((paddle_rect.right) - (self.x))
            if overlap_left < overlap_right:
                self.x = paddle_rect.left - self.width
                self.velocity_x = -abs(self.velocity_x)
            else:
                self.x = paddle_rect.right
                self.velocity_x = abs(self.velocity_x)
            hit = True

        if hit:
            self._play_bounce_x()
        return hit

    def bounce_walls(self):
        # Top
        if self.y <= 0 and self.velocity_y < 0:
            self.y = 0
            self.velocity_y *= -1
            self._play_bounce_y()
        # Bottom
        if self.y + self.height >= self.screen_height and self.velocity_y > 0:
            self.y = self.screen_height - self.height
            self.velocity_y *= -1
            self._play_bounce_y()

    def check_goal(self):
        if self.x + self.width < 0:
            return "right"  # right player scores
        if self.x > self.screen_width:
            return "left"   # left player scores
        return None

    def reset(self, direction: int = 0):
        self.x = float(self.spawn_x)
        self.y = float(self.spawn_y)
        self._prev_x, self._prev_y = self.x, self.y
        # launch toward the player who conceded (direction: -1 left, +1 right, 0 random)
        dirx = random.choice([-1, 1]) if direction == 0 else (1 if direction > 0 else -1)
        self.velocity_x = float(dirx * 260 / 60.0)
        self.velocity_y = float(random.choice([-180, 180]) / 60.0)
