**🚀 1D Dodge Game: The Line Jumper (Tkinter/Pygame)**

The Line Jumper is a simple side-scrolling arcade game (1D simulation) developed in Python using Tkinter for the graphical interface and Pillow for handling image sprites. The objective is to jump and move horizontally to dodge waves of obstacles moving toward you.

✨ Features

Hybrid 1D/2D Movement: Lateral movement along the X-axis (1D) with jumping physics (gravity and velocity) in the Y-axis (2D).

Enemy Generation: Enemies are generated in staggered series with random heights (ground level and in the air).

Jumping Physics: Simple gravity implementation for classic character control.

Life Management: The player has a limited number of lives, and the game ends when they run out.

Custom Sprite Support: Easy integration of external PNG images for the player (Idle, Hit, and Dead sprites).

Optional Audio: Support for background music using the Pygame library (requires an external audio file).

🛠️ Requirements and Installation

This script requires Python 3.x and the following libraries:

Tkinter (Generally included with standard Python).

Pillow (PIL): For image and sprite handling.

Pygame: Optional, only necessary for music playback.

Installation Steps
Install the Python dependencies:

pip install Pillow pygame

Save the game code as game_logic.py.

Run the script:

python game_logic.py

🖼️ Custom Sprites and Audio

The script is configured to automatically load your own image files if you place them in the same folder as game_logic.py.

Player Sprites
To customize the character, create PNG files of an appropriate size (ideally square, as they are resized to SPRITE_SIZE = 30) and name them exactly as follows:

Description

player_idle.png - Idle (Normal)

The standard character sprite.

player_hit.png - Hit (Struck)

The sprite briefly shown after a collision.

player_dead.png - Dead (Game Over)

The sprite shown when the player runs out of lives.

Note: If the game cannot find any of these files (FileNotFoundError), it will automatically use a simple geometric shape placeholder to ensure playability.

Background Music (Optional)
To enable music, place an MP3 file in the same folder and name it:

bg_music.mp3

If this file does not exist or Pygame is not installed, the music will be disabled without causing errors.

🕹️ Controls

Space - Jump

Left Arrow - Move left

Right Arrow - Move right

ESC - Restart the game (on the Game Over screen)


🛠️ Development Note: This project was developed with assistance from the Gemini AI model.
