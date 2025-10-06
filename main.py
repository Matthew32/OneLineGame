import sys
import tkinter as tk
import random
import threading
import os
import time
import pygame
from PIL import Image, ImageTk, ImageDraw  # NEW: Required for handling images

# --- Music/Sound Configuration (Requires external libraries and files) ---
# You MUST install pygame (pip install pygame) and place an audio file
BG_MUSIC_FILE = 'bg_music.mp3'

# Check for Pygame availability and initialize mixer
try:
    from pygame import mixer

    mixer.init()
    MUSIC_AVAILABLE = True
except Exception:
    MUSIC_AVAILABLE = False
    print("WARNING: Pygame mixer not available. Background music is disabled.")

# --- Sprite Configuration (Now handled by PIL Images) ---
# NOTE: Emojis are removed and replaced by generated image placeholders.
SPRITE_SIZE = 30
# Used for drawing text in the DEAD sprite
SPRITE_FONT_FOR_TEXT = ('Arial', 24, 'bold')

# --- Configuration ---
INITIAL_X = 0
INITIAL_Y = 0
WORLD_SIZE = 10  # X-axis limits: -10 to 10

# --- Game Constants ---
GAME_TICK_MS = 50  # Game loop speed (20 FPS)
INITIAL_LIVES = 10  # Player starts with 10 lives
# Physics
JUMP_VELOCITY = 1.5  # Initial upward velocity (World Units/Tick)
GRAVITY = 0.25  # Downward pull (World Units/Tick^2)
# Enemy
ENEMY_SPEED = 1.0  # Speed (World Units/Tick) - INCREASED
ENEMY_SPAWN_INTERVAL = 30  # Ticks between new enemy spawns - DECREASED for more frequency
ENEMY_SPAWN_GAP = 4  # Separation distance in world units for sequential enemies
ENEMY_Y_LEVELS = [0, 3]  # Possible vertical levels for enemies (Ground and Air)

# --- GUI Constants ---
CANVAS_WIDTH = 400
CANVAS_HEIGHT = 400
SCALE = CANVAS_WIDTH / (2 * WORLD_SIZE)
CENTER_X = CANVAS_WIDTH / 2
CENTER_Y = CANVAS_HEIGHT / 2
PLAYER_RADIUS = 8  # Used mainly for collision detection proximity
ENEMY_RADIUS = 10  # Enemies are slightly larger


class Player:
    """
    Represents the player's state and movement logic.
    """

    def __init__(self, x=INITIAL_X, y=INITIAL_Y):
        self.x = x
        self.y = y
        self.world_limit = WORLD_SIZE
        self.lives = INITIAL_LIVES

        # Jump state
        self.y_velocity = 0
        self.is_jumping = False

    def jump(self):
        """Initiates a jump if the player is on the ground."""
        if not self.is_jumping and self.lives > 0:
            self.is_jumping = True
            self.y_velocity = JUMP_VELOCITY
            return True
        return False

    def move_left(self):
        """Moves the player one unit left (decreasing X coordinate)."""
        if self.x > -self.world_limit and self.lives > 0:
            self.x -= 1
            return True
        return False

    def move_right(self):
        """Moves the player one unit right (increasing X coordinate)."""
        if self.x < self.world_limit and self.lives > 0:
            self.x += 1
            return True
        return False

    def get_position(self):
        """Returns the current world position as a tuple (x, y)."""
        return (self.x, self.y)


class Enemy:
    """
    Represents an enemy obstacle moving across the screen.
    """

    def __init__(self, start_x, y_level):
        self.x = start_x
        self.y = y_level
        self.canvas_id = None
        self.color = "orange"

    def move(self):
        """Moves the enemy left by the defined speed."""
        self.x -= ENEMY_SPEED

    def is_off_screen(self, world_limit):
        """Checks if the enemy has moved far enough past the left boundary."""
        return self.x < -world_limit - ENEMY_SPEED


class GameApp:
    """
    Manages the Tkinter GUI, game loop, and interactions.
    """

    def __init__(self, master):
        self.master = master
        master.title("1D Dodge Game: The Line Jumper")
        self.player = Player()
        self.enemies = []
        self.tick_counter = 0
        self.is_game_over = False
        self.player_is_hit = False

        # Sprites will be loaded here
        self.sprite_map = {}

        # 1. Create the drawing canvas.
        self.canvas = tk.Canvas(master, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg="white", highlightthickness=0)
        self.canvas.pack(padx=10, pady=10)

        # 2. Draw the coordinate system (axes and grid)
        self._draw_axes()

        # 3. Load/Create image sprites
        self._load_sprites()

        # 4. Draw the player (now an image icon)
        self.player_icon = self._draw_player()

        # 5. Initialize Game Over screen components (hidden)
        self._init_game_over_components()

        # 6. Create HUD (Heads-Up Display) label for coordinates and lives
        self.hud_label = tk.Label(master, text="", font=('Arial', 12, 'bold'))
        self.hud_label.pack(pady=5)

        # 7. Bind keyboard controls
        self.master.bind('<Left>', lambda event: self._handle_move(self.player.move_left))
        self.master.bind('<Right>', lambda event: self._handle_move(self.player.move_right))
        self.master.bind('<space>', lambda event: self.player.jump())  # Jump with Spacebar
        self.master.bind('<Escape>', lambda event: self._reset_game())  # Reset on Escape

        self.master.focus_set()

        # 8. Start Background Music
        self._start_music()

        # 9. Ensure Pygame mixer is cleanly shut down when the window closes
        self.master.protocol("WM_DELETE_WINDOW", self._on_close)

        # Start the game loop
        self._game_loop()

    # --- Sprite Loading/Generation ---

    def _load_sprites(self):
        """
        Loads the sprites. Currently generates simple colored shapes
        using PIL/Pillow as placeholders.

        NOTE: To use your own files (e.g., player.png), uncomment the Image.open line
        and replace the generated images below:

        # img_idle = Image.open("player_idle.png").resize((SPRITE_SIZE, SPRITE_SIZE))
        """
        size = SPRITE_SIZE

        # IDLE SPRITE (Green Circle Placeholder)
        img_idle = Image.new('RGBA', (size, size), color=(0, 0, 0, 0))  # Transparent background
        draw_idle = ImageDraw.Draw(img_idle)
        draw_idle.ellipse([5, 5, size - 5, size - 5], fill='green', outline='darkgreen')
        self.sprite_map["idle"] = ImageTk.PhotoImage(img_idle)

        # HIT SPRITE (Red/Yellow Square Placeholder)
        img_hit = Image.new('RGBA', (size, size), color=(0, 0, 0, 0))
        draw_hit = ImageDraw.Draw(img_hit)
        draw_hit.rectangle([0, 0, size, size], fill='red', outline='yellow', width=3)
        self.sprite_map["hit"] = ImageTk.PhotoImage(img_hit)

        # DEAD SPRITE (Black Circle with White X Placeholder)
        img_dead = Image.new('RGBA', (size, size), color=(0, 0, 0, 0))
        draw_dead = ImageDraw.Draw(img_dead)
        draw_dead.ellipse([5, 5, size - 5, size - 5], fill='black', outline='red')
        draw_dead.line([10, 10, size - 10, size - 10], fill='white', width=2)
        draw_dead.line([size - 10, 10, 10, size - 10], fill='white', width=2)
        self.sprite_map["dead"] = ImageTk.PhotoImage(img_dead)

    # --- Pygame Music Functions (Unchanged) ---

    def _start_music(self):
        """Initializes and starts the background music using Pygame mixer."""
        if not MUSIC_AVAILABLE:
            return

        if not os.path.exists(BG_MUSIC_FILE):
            print(f"ERROR: Music file '{BG_MUSIC_FILE}' not found. Cannot start music.")
            return

        try:
            print(f"Attempting to load and play music: {BG_MUSIC_FILE}")
            # Load the music file
            mixer.music.load(BG_MUSIC_FILE)
            # Play the music indefinitely (-1 means loop)
            mixer.music.play(-1)
        except Exception as e:
            print(f"Critical Pygame Music Error during load/play: {e}")

    def _on_close(self):
        """Handle window closing to clean up Pygame resources."""
        if MUSIC_AVAILABLE:
            # Stop the music and quit the mixer module
            mixer.music.stop()
            mixer.quit()
        # Destroy the Tkinter root window
        self.master.destroy()

    # --- Game Over Screen Setup (Unchanged) ---

    def _init_game_over_components(self):
        """Initializes the invisible components for the game over screen."""
        self.canvas.create_rectangle(
            0, 0, CANVAS_WIDTH, CANVAS_HEIGHT, fill="black", stipple="gray25", tags="game_over_screen", state=tk.HIDDEN
        )
        self.canvas.create_text(
            CENTER_X, CENTER_Y - 50,
            text="GAME OVER",
            fill="red",
            font=('Arial', 40, 'bold'),
            tags="game_over_screen",
            state=tk.HIDDEN
        )
        self.canvas.create_text(
            CENTER_X, CENTER_Y + 20,
            text="Press ESC to Restart",
            fill="white",
            font=('Arial', 20, 'bold'),
            tags="game_over_screen",
            state=tk.HIDDEN
        )

    # --- Drawing Helpers ---

    def _draw_axes(self):
        """Draws the coordinate grid and main axes."""
        limit = self.player.world_limit

        self.canvas.create_rectangle(1, 1, CANVAS_WIDTH - 1, CANVAS_HEIGHT - 1, outline="darkgreen", width=3)

        # Draw grid lines
        for i in range(-limit, limit + 1):
            x_canvas, y_canvas = self._world_to_canvas(i, i)
            self.canvas.create_line(x_canvas, 0, x_canvas, CANVAS_HEIGHT, fill="#e0e0e0", width=1.5)
            self.canvas.create_line(0, y_canvas, CANVAS_WIDTH, y_canvas, fill="#e0e0e0", width=1.5)

        # Draw the main X-Axis (the line)
        self.canvas.create_line(0, CENTER_Y, CANVAS_WIDTH, CENTER_Y, fill="black", width=3)
        # Draw the Y-Axis (center)
        self.canvas.create_line(CENTER_X, 0, CENTER_X, CANVAS_HEIGHT, fill="black", width=2)
        # Draw the origin marker
        self.canvas.create_oval(CENTER_X - 3, CENTER_Y - 3, CENTER_X + 3, CENTER_Y + 3, fill="red")

        self.canvas.create_text(
            CENTER_X, CENTER_Y - 30,
            text="1D DODGE GAME",
            fill="darkred",
            font=('Arial', 10, 'bold')
        )

    def _world_to_canvas(self, x_world, y_world):
        """Converts game world coordinates to canvas pixel coordinates."""
        x_canvas = CENTER_X + x_world * SCALE
        y_canvas = CENTER_Y - y_world * SCALE
        return x_canvas, y_canvas

    def _draw_player(self):
        """Draws the player as an image sprite."""
        x, y = self.player.get_position()
        x_canvas, y_canvas = self._world_to_canvas(x, y)

        # Player is now an image object
        return self.canvas.create_image(
            x_canvas, y_canvas,
            image=self.sprite_map["idle"],  # Start with the idle sprite
            tags="player"
        )

    def _draw_enemies(self):
        """Draws all enemies and removes those that are off-screen."""
        enemies_to_keep = []

        for enemy in self.enemies:
            # Check if enemy is off-screen (past left boundary)
            if enemy.is_off_screen(self.player.world_limit):
                if enemy.canvas_id is not None:
                    self.canvas.delete(enemy.canvas_id)
                continue

                # Update position for drawing
            x_canvas, y_canvas = self._world_to_canvas(enemy.x, enemy.y)
            x1 = x_canvas - ENEMY_RADIUS
            y1 = y_canvas - ENEMY_RADIUS
            x2 = x_canvas + ENEMY_RADIUS
            y2 = y_canvas + ENEMY_RADIUS

            if enemy.canvas_id is None:
                # Create the enemy object for the first time
                enemy.canvas_id = self.canvas.create_rectangle(x1, y1, x2, y2,
                                                               fill=enemy.color, outline="darkorange",
                                                               tags="enemy")
            else:
                # Move existing enemy object
                self.canvas.coords(enemy.canvas_id, x1, y1, x2, y2)

            enemies_to_keep.append(enemy)

        self.enemies = enemies_to_keep

    def _return_to_idle_sprite(self):
        """Resets the player's sprite state from Hit back to Idle."""
        self.player_is_hit = False

    def _update_display(self):
        """Updates the player position, enemy positions, and the HUD."""
        # 1. Update Player position
        x, y = self.player.get_position()
        x_canvas, y_canvas = self._world_to_canvas(x, y)

        # Update player coordinates
        self.canvas.coords(self.player_icon, x_canvas, y_canvas)

        # 2. Update Player Sprite based on state
        current_sprite_key = "idle"

        if self.player.lives <= 0:
            current_sprite_key = "dead"
        elif self.player_is_hit:
            current_sprite_key = "hit"

        # Apply the selected image reference to the canvas item
        # Since images are objects stored in self.sprite_map, we pass the reference
        self.canvas.itemconfig(self.player_icon, image=self.sprite_map[current_sprite_key])

        # 3. Update Enemy positions
        self._draw_enemies()

        # 4. Update HUD
        status_text = f"LIVES: {self.player.lives} | X: {x} | {'JUMPING' if self.player.is_jumping else 'GROUND'}"
        if self.player.lives <= 0:
            status_text = "LIVES: 0 | GAME OVER!"

        self.hud_label.config(text=status_text)

    # --- Game Loop and Physics (Unchanged) ---

    def _handle_jump_physics(self):
        """Applies velocity and gravity to the player's Y coordinate."""
        player = self.player
        if player.is_jumping:

            # Update Y position based on velocity
            player.y += player.y_velocity

            # Apply gravity
            player.y_velocity -= GRAVITY

            # Check for landing (Y=0)
            if player.y <= INITIAL_Y:
                player.y = INITIAL_Y
                player.y_velocity = 0
                player.is_jumping = False

    def _spawn_enemy(self):
        """Adds 10 new enemies separated in space that start off-screen to the right, with random Y levels for EACH enemy."""

        base_x = self.player.world_limit + 1
        separation_gap = ENEMY_SPAWN_GAP

        # Spawn 10 enemies.
        for i in range(10):
            # Determine the random Y level for THIS INDIVIDUAL ENEMY
            random_y = random.choice(ENEMY_Y_LEVELS)

            stagger_offset = i * separation_gap
            # Pass the individual random Y level to the Enemy constructor
            self.enemies.append(Enemy(base_x + stagger_offset, random_y))

    def _check_collision(self):
        """Detects if the player hits an enemy."""
        player = self.player
        if player.lives <= 0:
            return

        for enemy in self.enemies:
            # 1. Check X-overlap
            if abs(player.x - enemy.x) < ENEMY_SPEED:

                # 2. Check Y-overlap (Collision occurs if player's Y is close to enemy's Y)
                y_tolerance = 1.0
                if abs(player.y - enemy.y) < y_tolerance:

                    # Collision detected!
                    player.lives -= 1

                    self.master.bell()

                    # Destroy the colliding enemy instantly
                    if enemy.canvas_id is not None:
                        self.canvas.delete(enemy.canvas_id)
                        self.enemies.remove(enemy)

                    # --- SPRITE CHANGE: Activate Hit State ---
                    self.player_is_hit = True
                    # Schedule the return to Idle state after 150ms
                    self.master.after(150, self._return_to_idle_sprite)

                    print(f"HIT! Player lives remaining: {player.lives}")
                    return

    def _reset_game(self):
        """Resets the game state and restarts the game loop."""
        if not self.is_game_over:
            return

        # 1. Reset player state and sprite state
        self.player = Player()
        self.is_game_over = False
        self.player_is_hit = False

        # 2. Clear enemies from canvas and list
        for enemy in self.enemies:
            if enemy.canvas_id:
                self.canvas.delete(enemy.canvas_id)
        self.enemies = []

        # 3. Hide game over screen
        self.canvas.itemconfig("game_over_screen", state=tk.HIDDEN)

        # 4. Restart music
        self._start_music()

        # 5. Resume game loop
        self._game_loop()

    def _game_loop(self):
        """The main animation loop, executed every GAME_TICK_MS."""
        if self.player.lives > 0:

            # 1. Handle Physics and Player Movement
            self._handle_jump_physics()

            # 2. Update Enemies and Check Collision
            for enemy in self.enemies:
                enemy.move()

            self._check_collision()

            # 3. Spawn Logic
            self.tick_counter += 1
            if self.tick_counter % ENEMY_SPAWN_INTERVAL == 0:
                self._spawn_enemy()

            # 4. Draw/Update Screen
            self._update_display()

            # Schedule the next loop iteration
            self.master.after(GAME_TICK_MS, self._game_loop)
        else:
            # Game Over state
            if not self.is_game_over:
                self.is_game_over = True

                # Stop music when game is over
                if MUSIC_AVAILABLE:
                    mixer.music.stop()

                # Show the game over screen elements
                self.canvas.itemconfig("game_over_screen", state=tk.NORMAL)

                # Clear all enemies from the canvas and list immediately
                for enemy in self.enemies:
                    if enemy.canvas_id:
                        self.canvas.delete(enemy.canvas_id)
                self.enemies = []

            self._update_display()

    def _handle_move(self, move_function):
        """Wrapper to call movement function and update display if movement occurred."""
        # Prevent movement if game is over
        if self.player.lives > 0 and not self.is_game_over:
            if move_function():
                pass
            else:
                if move_function.__name__ in ('move_left', 'move_right'):
                    print("Boundary reached. Cannot move further in that direction.")


if __name__ == '__main__':
    # Start the Tkinter GUI application
    root = tk.Tk()
    app = GameApp(root)
    root.mainloop()
