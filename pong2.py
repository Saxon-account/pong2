import math
import random
import turtle
import sys, os
import tempfile
from PIL import Image

def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)

# Screen Setup
win = turtle.Screen()
win.title("Pong: the rogue-like")
win.bgcolor("black")
win.setup(width=800, height=600)
win.tracer(0)

CHILE_DIR = tempfile.mkdtemp(prefix="pong_chile_")
chile_shapes = {}

def chile_shape(height_px):
    height_px = max(1, int(round(height_px)))
    if height_px in chile_shapes:
        return chile_shapes[height_px]
    img = Image.open(resource_path("chile.png")).convert("RGBA")
    width_px = max(1, round(height_px * img.width / img.height))
    img = img.resize((width_px, height_px), Image.Resampling.LANCZOS)
    flat = Image.new("RGBA", img.size, (0, 0, 0, 255))   # black to match the background
    flat.alpha_composite(img)
    path = os.path.join(CHILE_DIR, f"chile_{height_px}.gif")
    flat.convert("RGB").save(path, "GIF")
    win.register_shape(path)
    chile_shapes[height_px] = path
    return path

def refresh_paddle_shape():
    if has_chile_power:
        paddle_player.shape(chile_shape(player_paddle_height * 20))
    else:
        paddle_player.shapesize(stretch_wid=player_paddle_height, stretch_len=0.5)

# Round & Score System
round_num = 1
target_score = 3
score_player = 0
score_ai = 0

# Game States
is_paused = False
is_powerup_selection = False
game_over = False

# Player Paddle (Left)
paddle_player = turtle.Turtle()
paddle_player.speed(0)
paddle_player.shape("square")
paddle_player.color("white")
paddle_player.shapesize(stretch_wid=3, stretch_len=0.5)
paddle_player.penup()
paddle_player.goto(-350, 0)

# AI Paddle (Right)
paddle_ai = turtle.Turtle()
paddle_ai.speed(0)
paddle_ai.shape("square")
paddle_ai.color("white")
paddle_ai.shapesize(stretch_wid=3, stretch_len=0.5)
paddle_ai.penup()
paddle_ai.goto(350, 0)

# Crown Setup & Toggle State
crown = turtle.Turtle()
crown.speed(0)
crown.color("gold")
crown.penup()
crown.hideturtle()
show_crown = False

def draw_crown(x, y, paddle_height):
    crown.clear()
    if not show_crown:
        return

    crown_y = y + (paddle_height * 10) + 5
    crown.goto(x - 12, crown_y)
    crown.pendown()
    crown.begin_fill()
    crown.goto(x - 12, crown_y + 12)
    crown.goto(x - 6, crown_y + 4)
    crown.goto(x, crown_y + 16)
    crown.goto(x + 6, crown_y + 4)
    crown.goto(x + 12, crown_y + 12)
    crown.goto(x + 12, crown_y)
    crown.goto(x - 12, crown_y)
    crown.end_fill()
    crown.penup()

def toggle_crown():
    global show_crown
    show_crown = not show_crown
    if not show_crown:
        crown.clear()

# Speed & Stat Configuration
PADDLE_SPEED = 0.8
AI_SPEED = 0.8
BASE_BALL_SPEED = 1.50
player_paddle_height = 3.0

# Directional Power-Up Modifiers
has_incoming_slow = False
has_outgoing_fast = False
has_curveball = False
has_chile_power = False

# Looping Mechanics Variables
loop_angle = 0.0          # Tracks angular progression in radians
LOOP_RADIUS = 2.5         # Radius of the loops
LOOP_SPEED = 0.12         # Angular velocity (how fast it loops)

incoming_slow_mult = 0.65
outgoing_fast_mult = 1.45

# Ball Setup & Dynamic Sizing State
BASE_BALL_SIZE = 0.5
current_ball_size = BASE_BALL_SIZE
incoming_ball_mult = 1.0

ball = turtle.Turtle()
ball.speed(0)
ball.shape("circle")
ball.color("white")
ball.penup()
ball.goto(0, 0)
ball.shapesize(stretch_wid=BASE_BALL_SIZE, stretch_len=BASE_BALL_SIZE)
ball.dx = BASE_BALL_SPEED
ball.dy = 0.0

# Scoreboard Pen
pen = turtle.Turtle()
pen.speed(0)
pen.color("white")
pen.penup()
pen.hideturtle()
pen.goto(0, 245)

# Overlay Pen
overlay_pen = turtle.Turtle()
overlay_pen.speed(0)
overlay_pen.color("yellow")
overlay_pen.penup()
overlay_pen.hideturtle()

# Game Over Pen
game_over_pen = turtle.Turtle()
game_over_pen.speed(0)
game_over_pen.color("red")
game_over_pen.penup()
game_over_pen.hideturtle()

def update_scoreboard():
    pen.clear()
    pen.write(f"Round {round_num} (First to {target_score})\nPlayer: {score_player}  AI: {score_ai}", 
              align="center", font=("Courier", 16, "normal"))

update_scoreboard()

def player_scores(points=1):
    global score_player, round_num, target_score, score_ai, AI_SPEED
    
    score_player += points
    if score_player >= target_score:
        prev_target = target_score
        round_num += 1
        target_score = 3 + ((round_num - 1) // 3) * 2
        
        if target_score > prev_target:
            AI_SPEED += 0.05
            
        score_player = 0
        score_ai = 0
        
        if is_paused:
            toggle_pause()
            
        update_scoreboard()
        show_powerup_menu()
    else:
        ball.goto(0, 0)
        ball.dx = -BASE_BALL_SPEED
        ball.dy = 0.0
        update_scoreboard()

# Movement Controls
player_dir = 0

def start_up():
    global player_dir
    player_dir = 1

def stop_up():
    global player_dir
    if player_dir == 1:
        player_dir = 0

def start_down():
    global player_dir
    player_dir = -1

def stop_down():
    global player_dir
    if player_dir == -1:
        player_dir = 0

def toggle_pause():
    global is_paused, cheats_enabled
    if not game_over and not is_powerup_selection:
        is_paused = not is_paused
        overlay_pen.clear()
        if is_paused:
            overlay_pen.color("yellow")
            overlay_pen.goto(0, 20)
            overlay_pen.write("PAUSED\n\nPress 'ESC' to Resume\nPress 'Q' to Quit", 
                              align="center", font=("Courier", 20, "bold"))
        else:
            cheats_enabled = False

cheats_enabled = False

def toggle_cheats():
    global cheats_enabled
    if is_paused:
        cheats_enabled = not cheats_enabled
        overlay_pen.clear()
        if cheats_enabled:
            overlay_pen.color("magenta")
            overlay_pen.goto(0, 20)
            overlay_pen.write("CHEAT MODE ACTIVE\n\nPress 'SPACE' to Add Point\nPress 'C' to Disable\nPress 'ESC' to Resume", 
                              align="center", font=("Courier", 20, "bold"))
        else:
            overlay_pen.color("yellow")
            overlay_pen.goto(0, 20)
            overlay_pen.write("PAUSED\n\nPress 'ESC' to Resume\nPress 'Q' to Quit", 
                              align="center", font=("Courier", 20, "bold"))

def trigger_cheat_point():
    if is_paused and cheats_enabled:
        player_scores(target_score)

def quit_game():
    if is_paused or game_over:
        win.bye()

def restart_game():
    global round_num, target_score, score_player, score_ai, game_over, player_dir
    global player_paddle_height, PADDLE_SPEED, AI_SPEED, BASE_BALL_SPEED
    global has_incoming_slow, has_outgoing_fast, has_curveball, incoming_slow_mult, outgoing_fast_mult
    global incoming_ball_mult, current_ball_size, show_crown, loop_angle, has_chile_power

    if game_over:
        round_num = 1
        target_score = 3
        score_player = 0
        score_ai = 0
        game_over = False
        player_dir = 0
        player_paddle_height = 3.0
        paddle_player.shape("square")
        paddle_player.color("white")
        PADDLE_SPEED = 0.8
        AI_SPEED = 0.8
        BASE_BALL_SPEED = 1.50
        has_incoming_slow = False
        has_outgoing_fast = False
        has_curveball = False
        incoming_ball_mult = 1.0
        show_crown = False
        incoming_slow_mult = 0.65
        outgoing_fast_mult = 1.45
        loop_angle = 0.0
        has_chile_power = False
        
        current_ball_size = BASE_BALL_SIZE
        ball.shapesize(stretch_wid=BASE_BALL_SIZE, stretch_len=BASE_BALL_SIZE)
        paddle_player.shapesize(stretch_wid=player_paddle_height, stretch_len=0.5)
        
        ball.goto(0, 0)
        ball.dx = BASE_BALL_SPEED
        ball.dy = 0.0
        paddle_player.goto(-350, 0)
        paddle_ai.goto(350, 0)
        game_over_pen.clear()
        overlay_pen.clear()
        update_scoreboard()

TIER_WEIGHTS = {1: 50, 2: 30, 3: 15, 4: 8, 5: 2, 6: 1}

POWERUP_POOL = [
    {"name": "Long Paddle", "desc": "Increases paddle height", "type": "paddle_size", "tier": 1},
    {"name": "Speed Boost", "desc": "Increases paddle movement speed", "type": "paddle_speed", "tier": 1},
    {"name": "Weak Paddle", "desc": "Slows down incoming balls", "type": "slow_incoming", "tier": 1},
    {"name": "Overcharge", "desc": "Permanently boosts base ball velocity", "type": "ball_base_speed", "tier": 2},
    {"name": "Macropsia", "desc": "Incoming balls are much bigger", "type": "big_ball_incoming", "tier": 3},
    {"name": "Looping Curveball", "desc": "Outgoing ball travels in full circular loops", "type": "curveball", "tier": 3},
    {"name": "Time Dilation", "desc": "Reduces AI speed", "type": "slow_ai", "tier": 3},
    {"name": "Fast Ball", "desc": "Increases ball velocity toward AI", "type": "fast_outgoing", "tier": 4},
    {"name": "Time Distortion", "desc": "Enhanced incoming ball slowing effect", "type": "incoming_slow_plus", "tier": 4},
    {"name": "Chile Power", "desc": "Transforms paddle into the country of Chile", "type": "chile_power", "tier": 5},
    {"name": "Shadow Ball", "desc": "Creates 3 shadow copies of the ball, only 1 is real", "type": "shadow_ball", "tier": 5},
    {"name": "God Paddle", "desc": "You are the pong god", "type": "paddle_plus", "tier": 6}
]

def show_powerup_menu():
    global is_powerup_selection, available_powerups
    is_powerup_selection = True
    
    unlocked_tier = 1 + ((round_num - 1) // 3)
    current_pool = [pu for pu in POWERUP_POOL if pu["tier"] <= unlocked_tier]
    weights = [TIER_WEIGHTS.get(pu["tier"], 1) for pu in current_pool]
    
    available_powerups = []
    temp_pool = list(current_pool)
    temp_weights = list(weights)
    
    num_choices = min(3, len(temp_pool))
    for _ in range(num_choices):
        selected = random.choices(temp_pool, weights=temp_weights, k=1)[0]
        available_powerups.append(selected)
        idx = temp_pool.index(selected)
        temp_pool.pop(idx)
        temp_weights.pop(idx)
    
    overlay_pen.clear()
    overlay_pen.color("cyan")
    overlay_pen.goto(0, 80)
    msg = f"ROUND {round_num - 1} CLEARED!\nChoose a Power-Up:\n\n"
    for idx, pu in enumerate(available_powerups, start=1):
        msg += f"[{idx}] {pu['name']} (T{pu['tier']}) - {pu['desc']}\n"
    msg += "\nPress 1, 2, or 3 to Select"
    overlay_pen.write(msg, align="center", font=("Courier", 15, "bold"))

def apply_powerup(choice):
    global is_powerup_selection, player_paddle_height, PADDLE_SPEED, AI_SPEED, BASE_BALL_SPEED
    global has_incoming_slow, has_outgoing_fast, has_curveball, has_chile_power, incoming_slow_mult, outgoing_fast_mult, show_crown
    global incoming_ball_mult

    if not is_powerup_selection or choice > len(available_powerups):
        return

    selected = available_powerups[choice - 1]
    p_type = selected["type"]

    if p_type == "paddle_size":
        player_paddle_height += 1.5 / (player_paddle_height * 0.5)
        refresh_paddle_shape()
    elif p_type == "paddle_speed":
        PADDLE_SPEED += 0.25
    elif p_type == "slow_incoming":
        has_incoming_slow = True
    elif p_type == "fast_outgoing":
        has_outgoing_fast = True
    elif p_type == "curveball":
        has_curveball = True
    elif p_type == "slow_ai":
        AI_SPEED = max(0.4, AI_SPEED - 0.15)
    elif p_type == "ball_base_speed":
        BASE_BALL_SPEED += 0.35
    elif p_type == "incoming_slow_plus":
        has_incoming_slow = True
        incoming_slow_mult = max(0.3, incoming_slow_mult - 0.15)
    elif p_type == "big_ball_incoming":
        incoming_ball_mult += 1.5 / (incoming_ball_mult * 0.5)
    elif p_type == "chile_power":
        has_chile_power = True
        refresh_paddle_shape()
    elif p_type == "paddle_plus":
        player_paddle_height += 2.5
        show_crown = True
        PADDLE_SPEED += 0.25
        refresh_paddle_shape()

    overlay_pen.clear()
    is_powerup_selection = False

    ball.goto(0, 0)
    ball.dx = BASE_BALL_SPEED
    ball.dy = 0.0

def select_pu_1(): apply_powerup(1)
def select_pu_2(): apply_powerup(2)
def select_pu_3(): apply_powerup(3)

# Key Bindings
win.listen()
win.onkeypress(start_up, "w")
win.onkeyrelease(stop_up, "w")
win.onkeypress(start_down, "s")
win.onkeyrelease(stop_down, "s")
win.onkeypress(toggle_pause, "Escape")
win.onkeypress(quit_game, "q")
win.onkeypress(restart_game, "r")
win.onkeypress(select_pu_1, "1")
win.onkeypress(select_pu_2, "2")
win.onkeypress(select_pu_3, "3")
win.onkeypress(toggle_cheats, "c")
win.onkeypress(trigger_cheat_point, "space")

# Boundaries
TOP_BOUNDARY = 220
BOTTOM_BOUNDARY = -280

# Main Loop
while True:
    win.update()

    draw_crown(paddle_player.xcor(), paddle_player.ycor(), player_paddle_height)

    if is_paused or is_powerup_selection or game_over:
        continue

    # Move Player Paddle
    paddle_max_y = TOP_BOUNDARY - (player_paddle_height * 10)
    paddle_min_y = BOTTOM_BOUNDARY + (player_paddle_height * 10)
    
    if player_dir == 1 and paddle_player.ycor() < paddle_max_y:
        paddle_player.sety(paddle_player.ycor() + PADDLE_SPEED)
    elif player_dir == -1 and paddle_player.ycor() > paddle_min_y:
        paddle_player.sety(paddle_player.ycor() - PADDLE_SPEED)

    # Move AI Paddle
    ai_max_y = TOP_BOUNDARY - 30
    ai_min_y = BOTTOM_BOUNDARY + 30
    if paddle_ai.ycor() < ball.ycor() and paddle_ai.ycor() < ai_max_y:
        paddle_ai.sety(paddle_ai.ycor() + AI_SPEED)
    elif paddle_ai.ycor() > ball.ycor() and paddle_ai.ycor() > ai_min_y:
        paddle_ai.sety(paddle_ai.ycor() - AI_SPEED)

    # Directional Ball Velocity Calculations
    current_speed_mult = 1.0
    if ball.dx < 0 and has_incoming_slow:
        current_speed_mult = incoming_slow_mult
    elif ball.dx > 0 and has_outgoing_fast:
        current_speed_mult = outgoing_fast_mult

    # Dynamic Ball Size Updates
    if ball.dx < 0:
        current_ball_size = BASE_BALL_SIZE * incoming_ball_mult
    else:
        current_ball_size = BASE_BALL_SIZE

    ball.shapesize(stretch_wid=current_ball_size, stretch_len=current_ball_size)

    # Calculate Move Delta
    move_x = ball.dx * current_speed_mult
    move_y = ball.dy * current_speed_mult

    # Apply Loop Overlays when traveling towards AI with Curveball active
    if ball.dx > 0 and has_curveball:
        loop_angle += LOOP_SPEED
        move_x += math.cos(loop_angle) * LOOP_RADIUS
        move_y += math.sin(loop_angle) * LOOP_RADIUS

    # Move Ball
    ball.setx(ball.xcor() + move_x)
    ball.sety(ball.ycor() + move_y)

    # Wall Collisions
    if ball.ycor() > TOP_BOUNDARY:
        ball.sety(TOP_BOUNDARY)
        ball.dy *= -1

    if ball.ycor() < BOTTOM_BOUNDARY:
        ball.sety(BOTTOM_BOUNDARY)
        ball.dy *= -1

    draw_crown(paddle_player.xcor(), paddle_player.ycor(), player_paddle_height)

    # Scoring & Round Progression
    if ball.xcor() > 390:
        player_scores(1)

    if ball.xcor() < -390:
        score_ai += 1
        if score_ai >= target_score:
            game_over = True
            game_over_pen.goto(0, 0)
            game_over_pen.write("GAME OVER\nPress 'R' to Restart\nPress 'Q' to Quit", 
                                align="center", font=("Courier", 28, "bold"))
        else:
            ball.goto(0, 0)
            ball.dx = BASE_BALL_SPEED
            ball.dy = 0.0
            update_scoreboard()

    # AI Paddle Collision
    if ball.dx > 0 and (340 < ball.xcor() < 350) and (paddle_ai.ycor() - 30 < ball.ycor() < paddle_ai.ycor() + 30):
        ball.setx(340)
        offset = (ball.ycor() - paddle_ai.ycor()) / 30.0
        ball.dy = offset * (BASE_BALL_SPEED * 0.75)
        ball.dx = -math.sqrt(max(0.1, BASE_BALL_SPEED**2 - ball.dy**2))

    # Player Paddle Collision (Resets loop angle for a fresh looping pattern)
    half_player_height = (player_paddle_height * 20) / 2
    ball_radius_offset = (current_ball_size * 20) / 2
    
    if ball.dx < 0 and (-350 - ball_radius_offset < ball.xcor() < -340) and (paddle_player.ycor() - half_player_height < ball.ycor() < paddle_player.ycor() + half_player_height):
        ball.setx(-340)
        offset = (ball.ycor() - paddle_player.ycor()) / half_player_height
        ball.dy = offset * (BASE_BALL_SPEED * 0.75)
        ball.dx = math.sqrt(max(0.1, BASE_BALL_SPEED**2 - ball.dy**2))
        loop_angle = 0.0  # Reset angle for a clean spiral/loop arc