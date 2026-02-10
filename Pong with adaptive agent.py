#!/usr/bin/env python
# coding: utf-8

# In[3]:


import pygame
import sys
import random


# In[4]:


# initialize pygame
pygame.init()


# In[5]:


# constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PADDLE_WIDTH = 15
PADDLE_HEIGHT = 90
BALL_SIZE = 15
PADDLE_SPEED = 7
BALL_SPEED_X = 6
BALL_SPEED_Y = 6


# In[6]:


# colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)


# In[7]:


class Paddle:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.speed = PADDLE_SPEED

    def move_up(self, dt):
        if self.rect.top > 0:
            self.rect.y -= self.speed * dt * 60

    def move_down(self, dt):
        if self.rect.bottom < SCREEN_HEIGHT:
            self.rect.y += self.speed * dt * 60

    def draw(self, screen):
        pygame.draw.rect(screen, WHITE, self.rect)        


# In[8]:


class Ball:
    def __init__(self):
        self.rect = pygame.Rect(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, BALL_SIZE, BALL_SIZE)
        self.reset_ball()

    def reset_ball(self):
        self.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)
        self.speed_x = BALL_SPEED_X * random.choice([-1, 1])
        self.speed_y = BALL_SPEED_Y * random.choice([-1, 1])

    def move(self, dt):
        # move using delta time
        self.x += self.speed_x * dt * 60
        self.y += self.speed_y * dt * 60

        # sync rect (integers)
        self.rect.x = int(self.x)
        self.rect.y = int(self.y)

        # bounce off top/bottom
        if self.rect.top <= 0 or self.rect.bottom >= SCREEN_HEIGHT:
            self.speed_y *= -1

    def draw(self, screen):
        pygame.draw.rect(screen, WHITE, self.rect)


# In[12]:


class PongGame:
    def __init__(self):
        self.screen = pygame.display.set_mode(
            (SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Pong Game")
        self.clock = pygame.time.Clock()

        # Create game objects
        self.left_paddle = Paddle(
            30, SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2)
        self.right_paddle = Paddle(
            SCREEN_WIDTH - 30 - PADDLE_WIDTH,
            SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2)
        self.ball = Ball()

        # Scores
        self.left_score = 0
        self.right_score = 0
        self.player_streak = 0

        # --- agent memory ---
        self.player_hit_history = []
        self.font = pygame.font.Font(None, 74)
        self.small_font = pygame.font.Font(None, 36)

        # Game state
        self.game_state = "menu" # "menu", "playing", "paused"
        
        # --- AI personality ---
        self.ai_mode = "adaptive"
    
    def handle_collision(self):

        # LEFT PADDLE
        if self.ball.rect.colliderect(self.left_paddle.rect):
            if self.ball.speed_x < 0:  # moving toward left paddle
                self.ball.speed_x *= -1

                # push ball outside paddle
                self.ball.rect.left = self.left_paddle.rect.right
                self.ball.x = float(self.ball.rect.x)  # sync float

                # change angle based on hit position
                hit_pos = (
                    self.ball.rect.centery - self.left_paddle.rect.centery
                ) / (PADDLE_HEIGHT / 2)

                self.ball.speed_y += hit_pos * 2
                
                # --- agent observes player behavior ---
                self.player_hit_history.append(self.ball.rect.centery)
                
            # prevent infinite growth
            if len(self.player_hit_history) > 50:
                 self.player_hit_history.pop(0)

        # RIGHT PADDLE
        if self.ball.rect.colliderect(self.right_paddle.rect):
            if self.ball.speed_x > 0:  # moving toward right paddle
                self.ball.speed_x *= -1

                # push ball outside paddle
                self.ball.rect.right = self.right_paddle.rect.left
                self.ball.x = float(self.ball.rect.x)  # sync float

                # change angle based on hit position
                hit_pos = (
                    self.ball.rect.centery - self.right_paddle.rect.centery
                ) / (PADDLE_HEIGHT / 2)

                self.ball.speed_y += hit_pos * 2

        # LIMIT BALL SPEED
        max_speed = 12
        if abs(self.ball.speed_y) > max_speed:
            self.ball.speed_y = max_speed if self.ball.speed_y > 0 else -max_speed


    def check_scoring(self):
        # Check if ball went off screen
        if self.ball.rect.left <= 0:
            self.right_score += 1
            self.ball.reset_ball()
            self.player_streak = 0

        elif self.ball.rect.right >= SCREEN_WIDTH:
            self.left_score += 1
            self.ball.reset_ball()
            self.player_streak += 1

    def handle_input(self, dt):
        keys = pygame.key.get_pressed()

        if self.game_state == "playing":
            # Left paddle controls (W/S)
            if keys[pygame.K_w]:
                self.left_paddle.move_up(dt)
            if keys[pygame.K_s]:
                self.left_paddle.move_down(dt)

            # Right paddle controls (UP/DOWN arrows)

    def update_ai(self, dt):

        # --- uh oh mode ---
        if self.player_streak >= 3:
            self.ai_mode = "aggressive"
        
        # --- dynamic personality switching ---
        score_diff = self.right_score - self.left_score
            
        if score_diff < -2:
            self.ai_mode = "aggressive"
        
        elif score_diff > 2:
            self.ai_mode = "lazy"
        
        else:
            self.ai_mode = "adaptive"

        # distance from paddle to ball
        distance_x = self.right_paddle.rect.x - self.ball.rect.x

        # avoid divide-by-zero
        if self.ball.speed_x == 0:
            return

        # estimate time until ball reaches paddle
        time_to_reach = distance_x / self.ball.speed_x

        # predict future Y position
        predicted_y = self.ball.rect.y + (self.ball.speed_y * time_to_reach)

        paddle_center = self.right_paddle.rect.centery

        # --- adaptive positioning based on player tendencies ---
        if len(self.player_hit_history) > 10:
            
            avg_hit = sum(self.player_hit_history) / len(self.player_hit_history)
            
            # bias paddle toward where player usually sends the ball
            paddle_center += (avg_hit - paddle_center) * 0.15

        ai_buffer = 15   # slightly larger buffer feels more human

        if predicted_y > paddle_center + ai_buffer:
            self.right_paddle.move_down(dt)

        elif predicted_y < paddle_center - ai_buffer:
            self.right_paddle.move_up(dt)

    def draw_menu(self):
        self.screen.fill(BLACK)

        title_text = self.font.render("PONG", True, WHITE)
        title_rect = title_text.get_rect(
            center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)

        start_text = self.small_font.render(
            "Press SPACE to Start", True, WHITE)
        start_rect = start_text.get_rect(
            center=(SCREEN_WIDTH // 2, 250))
        self.screen.blit(start_text, start_rect)

        controls_text = [
            "Controls:",
            "Left Player: W (Up) / S (Down)",
            "Right Player: Arrow Keys",
            "Press R to restart during game",
            "Press ESC to return to menu"
        ]

        for i, text in enumerate(controls_text):
            rendered_text = self.small_font.render(
                text, True, GRAY if i == 0 else WHITE)
            text_rect = rendered_text.get_rect(
                center=(SCREEN_WIDTH // 2, 320 + i * 40))
            self.screen.blit(rendered_text, text_rect)

    def draw_game(self):
        self.screen.fill(BLACK)

        # Draw cener line
        for i in range(0, SCREEN_HEIGHT, 20):
            if i % 40 == 0:
                pygame.draw.rect(
                    self.screen,
                    WHITE,
                    (SCREEN_WIDTH // 2 - 2, i, 4, 10))

        # Draw paddles and ball
        self.left_paddle.draw(self.screen)
        self.right_paddle.draw(self.screen)
        self.ball.draw(self.screen)

        # Draw scores
        left_score_text = self.font.render(
            str(self.left_score), True, WHITE)
        right_score_text = self.font.render(
            str(self.right_score), True, WHITE)

        self.screen.blit(left_score_text, (SCREEN_WIDTH // 4, 50))
        self.screen.blit(
            right_score_text,
            (3 * SCREEN_WIDTH // 4 - right_score_text.get_width(),
                50))

        # Draw instructions
        instructions_text = self.small_font.render(
            "Press ESC for menu, R to restart", True, GRAY)

        instructions_rect = instructions_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30))

        self.screen.blit(instructions_text, instructions_rect)

    def reset_game(self):
        self.left_score = 0
        self.right_score = 0
        self.ball.reset_ball()
        self.left_paddle.rect.y = (SCREEN_HEIGHT // 2 - 
            PADDLE_HEIGHT // 2)
        self.right_paddle.rect.y = (SCREEN_HEIGHT // 2 - 
            PADDLE_HEIGHT // 2)

    def run(self):
        running = True

        while running:
            dt = self.clock.tick(60) / 1000   # ✅ FIRST LINE

            for event in pygame.event.get():
                
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and self.game_state == "menu":
                        self.game_state = "playing"
                        self.reset_game()
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state = "menu"
                    elif event.key == pygame.K_r and self.game_state == "playing":
                        self.reset_game()

            if self.game_state == "menu":
                self.draw_menu()

            elif self.game_state == "playing":
                self.handle_input(dt)
                self.update_ai(dt)           
                self.ball.move(dt)
                self.handle_collision()
                self.check_scoring()
                self.draw_game()
            
            pygame.display.flip()

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = PongGame()
    game.run()


# In[ ]:





# In[ ]:




