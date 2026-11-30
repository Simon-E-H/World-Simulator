import pygame
from pygame.locals import *
from  OpenGL.GL import *
from OpenGL.GLU import *
import random
import numpy as np
import tkinter as tk
from collections import Counter
import math
from PIL import Image, ImageTk


WIDTH, HEIGHT = 800, 800
GRID_SIZE = 50
CELL_SIZE = WIDTH // GRID_SIZE
FPS = 30
NUM_AGENTS = 30

OCEAN = (30, 60, 130)
LAND = (34, 139, 34)
AGENT_OK = (255, 220, 100)
AGENT_LOW = (200, 50, 50)
RESOURCE = (180, 120, 40)

def update_2d_view(world, agents, label, photo_ref):
    """Render the 2D map into a PhotoImage and show it on the label."""
    scale = 8
    surf = pygame.Surface((GRID_SIZE * scale, GRID_SIZE * scale))
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            colour = LAND if world.grid[y, x] == 1 else OCEAN
            pygame.draw.rect(surf, colour, (x * scale, y * scale, scale, scale))
            if world.resources[y, x] > 1:
                pygame.draw.circle(surf, RESOURCE,
                                   (x * scale + scale//2, y * scale + scale//2), 2)
    for agent in agents:
        if not agent.alive:
            continue
        colour = agent.colour
        if agent.energy < 6:
            colour = tuple(max(0, c - 80) for c in colour)
        pygame.draw.circle(surf, colour,
                           (agent.x * scale + scale//2, agent.y * scale + scale//2), 3)

    raw = pygame.image.tostring(surf, "RGB")
    image = Image.frombytes("RGB", surf.get_size(), raw)
    photo = ImageTk.PhotoImage(image)

    label.config(image=photo)
    photo_ref[0] = photo

def randomNumber():
    return random.uniform(0.1, 0.9)

def cell_occupied(x, y, agents, ignore=None):
    """Return True if any living agent (except `ignore`) is already at (x, y)."""
    for agent in agents:
        if agent is ignore or not agent.alive:
            continue
        if agent.x == x and agent.y == y:
            return True
    return False

def world_to_surface(world, agents, scale=8):
    """
    Build an equirectangular texture with reduced polar stretching
    and agents drawn on top.
    """
    size = world.size
    tex_h = size * scale
    tex_w = size * scale
    surf = pygame.Surface((tex_w, tex_h))

    # First draw land / ocean / food
    for ty in range(tex_h):
        v = ty / (tex_h - 1)
        lat = (v - 0.5) * math.pi
        compressed_v = 0.5 + 0.5 * math.sin(lat)
        gy = int(compressed_v * (size - 1))
        gy = max(0, min(size - 1, gy))

        for tx in range(tex_w):
            u = tx / (tex_w - 1)
            gx = int(u * (size - 1))
            gx = max(0, min(size - 1, gx))

            if world.grid[gy, gx] == 1:
                colour = (34, 139, 34)
                food = world.resources[gy, gx]
                if food > 1:
                    brightness = min(255, 80 + int(food * 8))
                    colour = (brightness, brightness // 2 + 40, 30)
            else:
                colour = (30, 70, 140)

            surf.set_at((tx, ty), colour)

    # Then draw agents on top of the texture
    for agent in agents:
        if not agent.alive:
            continue
        # Map agent grid position to texture pixel
        tx = int((agent.x + 0.5) / size * tex_w)
        ty = int((agent.y + 0.5) / size * tex_h)
        tx = max(0, min(tex_w - 1, tx))
        ty = max(0, min(tex_h - 1, ty))

        colour = agent.colour
        if agent.energy < 6:
            colour = tuple(max(0, c - 80) for c in colour)

        # Draw a small filled circle so the agent is visible
        radius = max(2, scale // 2)
        pygame.draw.circle(surf, colour, (tx, ty), radius)

    return surf

def surface_to_texture(surface):
    texture_Data = pygame.image.tostring(surface, "RGB", True)
    width, height = surface.get_size()

    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)

    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)

    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, width, height, 0, GL_RGB, GL_UNSIGNED_BYTE, texture_Data)

    return tex_id

def grid_to_sphere(x, y, grid_size, radius=1.0):
    lon = (x / grid_size) * 2 * math.pi - math.pi
    lat = (0.5 - y / grid_size) * math.pi
    sx = radius * math.cos(lat) * math.cos(lon)
    sy = radius * math.sin(lat)
    sz = radius * math.cos(lat) * math.sin(lon)
    return sx, sy, sz

class World:

    def __init__(self, size):
        self.size = size
        self.grid = np.zeros((size, size), dtype=int)
        
        x = np.linspace(0, 4 * np.pi, size)
        y = np.linspace(0, 4 * np.pi, size)
        xx, yy = np.meshgrid(x, y)
        
        land_noise = (
            randomNumber() * np.sin(xx * randomNumber()) * np.cos(yy * randomNumber()) +
            randomNumber() * np.sin(xx * randomNumber()) * np.sin(yy * randomNumber()) +
            randomNumber() * np.cos(xx * randomNumber()) * np.cos(yy * randomNumber())
        )
        
        detail = 0.15 * np.sin(xx * 2.1) * np.cos(yy * 1.8)
        land_noise += detail
        
        self.grid = (land_noise > 0.05).astype(int)
        
        self.resources = np.zeros((size, size), dtype=float)
        land_cells = np.argwhere(self.grid == 1)
        if len(land_cells) > 0:
            num_resources = min(size * 4, len(land_cells))
            chosen = land_cells[np.random.choice(len(land_cells), num_resources, replace=False)]
            for y, x in chosen:
                self.resources[y, x] = random.uniform(8, 20)
    

    def is_land(self, x, y):
        return 0 <= x < self.size and 0 <= y < self.size and self.grid[y, x] == 1

    def take_resource(self, x, y, amount=1.0):
        if self.resources[y, x] >= amount:
            self.resources[y, x] -= amount
            return amount
        taken = self.resources[y, x]
        self.resources[y, x] = 0
        return taken

    def regenerate_resources(self, rate, max_per_cell=25.0):
        """rate is expected to be 0.0–1.0 from the slider."""
        land_mask = self.grid == 1
        chance = rate
        amount = 0.05
        #print(rate)
        growth = np.random.random(self.resources.shape) < chance
        self.resources[land_mask & growth] += amount
        self.resources = np.clip(self.resources, 0, max_per_cell)

class Creature:

    BEHAVIORS = {
        "wanderer": {"colour": (255, 220, 100), "desc": "Random walk"},
        "forager": {"colour": (100, 200, 255), "desc": "Moves toward food"},
        "conservative": {"colour": (180, 255, 100), "desc": "Moves less, saves energy"},
        "aggressive": {"colour": (255, 80, 80), "desc": "Explores farther"}
    }
    def move_random(self, agents, steps=1):
        for _ in range(steps):
            candidates = [(0,1), (0,-1), (1,0), (-1,0), (0,0)]
            random.shuffle(candidates)
            moved = False
            for dx, dy in candidates:
                nx, ny = self.x + dx, self.y + dy
                if self.world.is_land(nx, ny) and not cell_occupied(nx, ny, agents, ignore=self):
                    self.x, self.y = nx, ny
                    moved = True
                    break
            if not moved:
                break
    def move_toward_food(self, agents):
        if random.random() < 0.15:
            self.move_random(agents)
            return

        best_food = -1
        best_pos = (self.x, self.y)
        candidates = []

        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                nx, ny = self.x + dx, self.y + dy
                if not self.world.is_land(nx, ny):
                    continue
                if cell_occupied(nx, ny, agents, ignore=self):
                    continue
                food = self.world.resources[ny, nx]
                candidates.append((nx, ny, food, dx, dy))
                if food > best_food:
                    best_food = food
                    best_pos = (nx, ny)

        self.x, self.y = best_pos

    def __init__(self, world, x, y, behavior=None):
        self.world = world
        self.x = x
        self.y = y
        self.energy = random.uniform(8, 15)
        self.alive = True
        self.age = 0

        self.behavior = behavior or random.choice(list(self.BEHAVIORS.keys()))
        self.colour = self.BEHAVIORS[self.behavior]["colour"]

    def step(self, agents):
        if not self.alive:
            return
        self.energy -= 0.15

        gained = self.world.take_resource(self.x, self.y, 1.5)
        self.energy += gained

        if self.behavior == "wanderer":
            self.move_random(agents)
        elif self.behavior == "forager":
            self.move_toward_food(agents)
        elif self.behavior == "conservative":
            if random.random() < 0.4:
                self.move_random(agents)
            self.energy += 0.04
        elif self.behavior == "aggressive":
            self.move_random(agents, steps=2)

        if self.energy <= 0:
            self.alive = False

def main():
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("World Simulator - 3D")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -4)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_TEXTURE_2D)

    clock = pygame.time.Clock()
    world = World(GRID_SIZE)
    agents = []

    attempts = 0
    while len(agents) < NUM_AGENTS and attempts < 1000:
        x, y = random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1)
        if world.is_land(x, y):
            agents.append(Creature(world, x, y))
        attempts += 1


    map_root = tk.Tk()
    map_root.title("2D Reference Map")
    map_label = tk.Label(map_root)
    map_label.pack()
    photo_ref = [None]

    stats_root = tk.Tk()
    stats_root.title("Creature Counts")
    stats_root.geometry("320x300")
    stats_frame = tk.Frame(stats_root)
    stats_frame.pack(padx=10, pady=10, fill="both", expand=True)
    count_labels = {}

    def build_stats_rows():
        for widget in stats_frame.winfo_children():
            widget.destroy()
        count_labels.clear()

    
        for behavior, info in Creature.BEHAVIORS.items():
            row = tk.Frame(stats_frame)
            row.pack(fill="x", pady=2)
            colour_hex = "#{:02x}{:02x}{:02x}".format(*info["colour"])
            swatch = tk.Label(row, bg=colour_hex, width=3, height=1, relief="solid")
            swatch.pack(side="left", padx=(0, 8))
            tk.Label(row, text=f"{behavior:15}", font=("Consolas", 11), anchor="w").pack(side="left")
            count_label = tk.Label(row, text="0", font=("Consolas", 11), width=4, anchor="e")
            count_label.pack(side="right")
            count_labels[behavior] = count_label

        total_row = tk.Frame(stats_frame)
        total_row.pack(fill="x", pady=(8, 0))
        tk.Label(total_row, text="Total", font=("Consolas", 11, "bold")).pack(side="left")
        total_label = tk.Label(total_row, text="0", font=("Consolas", 11, "bold"), width=4, anchor="e")
        total_label.pack(side="right")
        count_labels["__total__"] = total_label

    def update_stats():
        counts = Counter(a.behavior for a in agents if a.alive)
        total = 0
        for behavior in Creature.BEHAVIORS:
            n = counts.get(behavior, 0)
            count_labels[behavior].config(text=str(n))
            total += n
        count_labels["__total__"].config(text=str(total))
        stats_root.after(500, update_stats)

    build_stats_rows()
    update_stats()

    food_frame = tk.Frame(stats_root)
    food_frame.pack(fill="x", padx=10, pady=(0, 10))
    tk.Label(food_frame, text="Food spawn rate", font=("Consolas", 10)).pack(anchor="w")
    food_rate = tk.DoubleVar(value=0.15)

    def on_slider_move(val):
        food_rate.set(float(val))

    food_slider = tk.Scale(
        food_frame,
        from_=0.0,
        to=1.0,
        resolution=0.01,
        orient="horizontal",
        variable=food_rate,
        command=on_slider_move,
        length=280
    )
    food_slider.pack(fill="x")
    food_slider.set(0.15)

    texture_id = None
    rot_x, rot_y = 20, 0
    last_mouse = None
    frame = 0

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45, (WIDTH / HEIGHT), 0.1, 50.0)
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)

    running = True
    while running:
        stats_root.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    last_mouse = event.pos
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    last_mouse = None
            elif event.type == pygame.MOUSEMOTION and last_mouse:
                dx = event.pos[0] - last_mouse[0]
                dy = event.pos[1] - last_mouse[1]
                rot_y += dx * 0.5
                rot_x += dy * 0.5
                last_mouse = event.pos
            elif event.type == pygame.MOUSEWHEEL:
                glTranslatef(0, 0, event.y * 0.3)

        for agent in agents:
            agent.step(agents)
        agents = [a for a in agents if a.alive]
        # print("Slider value:", food_rate.get())
        world.regenerate_resources(rate=food_rate.get())

        frame += 1
        if texture_id is None or frame % 10 == 0:
            if texture_id is not None:
                glDeleteTextures([texture_id])
            surf = world_to_surface(world, agents, scale=4)
            texture_id = surface_to_texture(surf)

        glClearColor(0.05, 0.05, 0.15, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glTranslatef(0.0, 0.0, -6.0)
        glRotatef(rot_x, 1, 0, 0)
        glRotatef(rot_y, 0, 1, 0)

        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, texture_id)
        glColor3f(1.0, 1.0, 1.0)

        quad = gluNewQuadric()
        gluQuadricTexture(quad, GL_TRUE)
        gluSphere(quad, 1.8, 64, 64)
        gluDeleteQuadric(quad)

        glDisable(GL_TEXTURE_2D)

        pygame.display.flip()

        if frame % 5 == 0:
            update_2d_view(world, agents, map_label, photo_ref)
        map_root.update()
        clock.tick(FPS)

    stats_root.destroy()
    map_root.destroy()
    pygame.quit()

if __name__ == "__main__":
    main()