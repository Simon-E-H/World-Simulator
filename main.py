import pygame
import random
import numpy as np

# ---------- Config ----------
WIDTH, HEIGHT = 800, 800
GRID_SIZE = 50
CELL_SIZE = WIDTH // GRID_SIZE
FPS = 30
NUM_AGENTS = 30

# Colors
OCEAN = (30, 60, 120)
LAND = (34, 139, 34)
AGENT_OK = (255, 220, 100)
AGENT_LOW = (200, 50, 50)
RESOURCE = (180, 120, 40)

def randomNumber():
    return random.uniform(0.1, 0.9)

# ---------- World ----------
class World:

    def __init__(self, size):
        self.size = size
        self.grid = np.zeros((size, size), dtype=int)
        
        # Low-frequency waves for large continents
        x = np.linspace(0, 4 * np.pi, size)
        y = np.linspace(0, 4 * np.pi, size)
        xx, yy = np.meshgrid(x, y)
        
        # Combine a few large-scale waves
        land_noise = (
            randomNumber() * np.sin(xx * randomNumber()) * np.cos(yy * randomNumber()) +
            randomNumber() * np.sin(xx * randomNumber()) * np.sin(yy * randomNumber()) +
            randomNumber() * np.cos(xx * randomNumber()) * np.cos(yy * randomNumber())
        )
        
        # Add a little medium-frequency detail so edges aren't perfectly smooth
        detail = 0.15 * np.sin(xx * 2.1) * np.cos(yy * 1.8)
        land_noise += detail
        
        # Threshold to create land (higher threshold = less land overall)
        self.grid = (land_noise > 0.05).astype(int)
        
        # Sprinkle resources only on land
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

    def regenerate_resources(self, rate=0.15, max_per_cell=25.0):
        """Slowly grow resources back on land cells."""
        land_mask = self.grid == 1
        
        growth = np.random.random(self.resources.shape) < 0.01  # chance a cell grows
        self.resources[land_mask & growth] += rate
        # Cap so cells don't become infinite
        self.resources = np.clip(self.resources, 0, max_per_cell)

# ---------- Agent ----------
class Creature:
    def __init__(self, world, x, y):
        self.world = world
        self.x = x
        self.y = y
        self.energy = random.uniform(8, 15)
        self.alive = True

    def step(self):
        if not self.alive:
            return
        self.energy -= 0.15

        # Try to eat if on a resource
        gained = self.world.take_resource(self.x, self.y, 1.5)
        self.energy += gained


        dx, dy = random.choice([(0,1), (0,-1), (1,0), (-1,0), (0,0)])
        nx, ny = self.x + dx, self.y + dy
        if self.world.is_land(nx, ny):
            self.x, self.y = nx, ny

        if self.energy <= 0:
            self.alive = False

# ---------- Main ----------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Planet Sim – Early Prototype")
    clock = pygame.time.Clock()

    world = World(GRID_SIZE)
    agents = []

    attempts = 0
    while len(agents) < NUM_AGENTS and attempts < 1000:
        x, y = random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1)
        if world.is_land(x, y):
            agents.append(Creature(world, x, y))
        attempts += 1

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Update
        for agent in agents:
            agent.step()
        agents = [a for a in agents if a.alive]  # remove dead

        world.regenerate_resources()

        # Draw
        screen.fill((0, 0, 0))
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                color = LAND if world.grid[y, x] == 1 else OCEAN
                pygame.draw.rect(screen, color,
                                 (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE))
                # Draw resources as small dots
                if world.resources[y, x] > 2:
                    pygame.draw.circle(screen, RESOURCE,
                                       (x * CELL_SIZE + CELL_SIZE//2,
                                        y * CELL_SIZE + CELL_SIZE//2), 3)

        for agent in agents:
            color = AGENT_LOW if agent.energy < 5 else AGENT_OK
            pygame.draw.circle(screen, color,
                               (agent.x * CELL_SIZE + CELL_SIZE//2,
                                agent.y * CELL_SIZE + CELL_SIZE//2), 5)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()