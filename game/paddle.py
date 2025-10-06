
import pygame
import random

class Paddle:
    def __init__(self, x, y, width, height, speed=5):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.speed = speed  # human speed
        # AI imperfection state
        self._react_cooldown = 0

    def move(self, dy, screen_height):
        self.y += dy
        self.y = max(0, min(self.y, screen_height - self.height))

    def rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

    def auto_track(self, ball, screen_height, base_speed=4, deadzone=44, fast_vx_threshold=6.0):
        """Speed-aware AI:
        - Solid at low ball speeds (tracks with base_speed).
        - When ball is fast, increases hesitation and reduces tracking speed, making late reactions.
        - Only tracks when ball is clearly threatening (coming toward AI and past 55% width).
        """
        center_y = self.y + self.height / 2
        ball_center_y = ball.y + ball.height / 2
        vx = ball.velocity_x
        speed_x = abs(vx)

        threatening = (vx > 0) and (ball.x > ball.screen_width * 0.55)

        # Apply reaction cooldown (hesitation)
        if self._react_cooldown > 0:
            self._react_cooldown -= 1
            threatening = False  # skip reacting this frame

        # Occasional random hesitation to avoid perfection
        import random as _r
        if _r.random() < 0.015:
            # Longer hesitation when ball is fast
            extra = 12 if speed_x >= fast_vx_threshold else 6
            self._react_cooldown = _r.randint(4, 10) + extra

        # Choose behavior based on speed
        if speed_x >= fast_vx_threshold:
            # Ball is fast: track slower and with bigger deadzone -> likely to miss
            track_speed = max(1, base_speed - 2)
            dz = deadzone + 20
        else:
            # Normal tracking
            track_speed = base_speed
            dz = deadzone

        if threatening:
            if ball_center_y < center_y - dz:
                self.y = max(0, self.y - track_speed)
            elif ball_center_y > center_y + dz:
                self.y = min(screen_height - self.height, self.y + track_speed)
        else:
            # Gentle drift back toward center
            mid = screen_height / 2
            if center_y < mid - dz:
                self.y = min(screen_height - self.height, self.y + 2)
            elif center_y > mid + dz:
                self.y = max(0, self.y - 2)
