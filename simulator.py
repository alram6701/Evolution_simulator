import matplotlib.pyplot as plt
from matplotlib.widgets import Button
import numpy as np
import time
from random import choice, uniform, random
from copy import deepcopy

INITIAL_POPULATION = 15
GENERATIONS = 500
MAX_POP = 100
RETAIN_POP = 80
MATE_RADIUS = 0.02
PRIVACY_RADIUS = 0.002
MATE_TIME = 0.02
ATTRACTION_STRENGTH = 0.1
MAX_SPEED = 0.03
COLLISION_RADIUS = 0.04
MAX_NEIGHBORS = 15
FOOD_COUNT = 20
FOOD_RADIUS = 0.03
FOOD_RESPAWN_TIME = 5
FOOD_SPREAD_CHANCE = 0.01

BASE_LIFESPAN = 20
MAX_EXTRA_LIFESPAN = 12
HUNGER_LIMIT = 8
POMODORO_DURATION = 1 * 60  # 25 minutes
TASTY_FOOD_LIFESPAN_MULT = 2.0

class Agent:
    def __init__(self, x=None, y=None, parent=None):
        self.x = x if x is not None else uniform(0, 1)
        self.y = y if y is not None else uniform(0, 1)
        self.vx = uniform(-0.01, 0.01)
        self.vy = uniform(-0.01, 0.01)
        self.birth_time = time.time()
        self.lifespan = BASE_LIFESPAN
        self.last_meal_time = time.time()
        self.mating_with = None
        self.mating_start = None
        self.state = "free"  # free, paired, triad
        self.partner = None
        self.triad_third = None
        self.pair_start = None
        self.triad_start = None

    def move(self):
        self.x += self.vx
        self.y += self.vy
        if not (0 <= self.x <= 1):
            self.vx *= -1
        if not (0 <= self.y <= 1):
            self.vy *= -1
        speed = np.sqrt(self.vx**2 + self.vy**2)
        if speed > MAX_SPEED:
            self.vx *= MAX_SPEED / speed
            self.vy *= MAX_SPEED / speed

    def eat_food(self, tasty=False):
        self.last_meal_time = time.time()
        bonus = MAX_EXTRA_LIFESPAN * (TASTY_FOOD_LIFESPAN_MULT if tasty else 1)
        self.lifespan = min(self.lifespan + random() * bonus, BASE_LIFESPAN + bonus)

    def is_dead(self):
        now = time.time()
        if now - self.birth_time > self.lifespan:
            return True
        if now - self.last_meal_time > HUNGER_LIMIT:
            return True
        return False

#Hungry
class Food:
    def __init__(self, x=None, y=None, tasty=False):
        self.x = x if x is not None else uniform(0, 1)
        self.y = y if y is not None else uniform(0, 1)
        self.alive = True
        self.respawn_time = None
        self.tasty = tasty

    def eaten(self):
        self.alive = False
        self.respawn_time = time.time() + FOOD_RESPAWN_TIME

    def update(self):
        if not self.alive and time.time() >= self.respawn_time:
            self.x = uniform(0, 1)
            self.y = uniform(0, 1)
            self.alive = True

# === Helpers ===
def distance(a, b):
    return np.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)

def find_private_pairs(agents):
    pairs = []
    for i, a in enumerate(agents):
        close_neighbors = [j for j, b in enumerate(agents) if i != j and distance(a, b) < PRIVACY_RADIUS]
        if len(close_neighbors) == 1:
            j = close_neighbors[0]
            if distance(a, agents[j]) < MATE_RADIUS:
                if i < j and (i, j) not in pairs:
                    pairs.append((i, j))
    return pairs
def find_pairs(agents):
    """Find isolated pairs that should stop moving."""
    pairs = []
    for i, a in enumerate(agents):
        if a.state != "free":
            continue
        close_neighbors = [j for j, b in enumerate(agents) if i != j and distance(a, b) < PRIVACY_RADIUS]
        if len(close_neighbors) == 1:
            j = close_neighbors[0]
            if distance(a, agents[j]) < MATE_RADIUS and agents[j].state == "free":
                if i < j:
                    pairs.append((i, j))
    return pairs

def find_triads(agents):
    """Find stationary pairs that have a third agent nearby to form triad."""
    triads = []
    for i, a in enumerate(agents):
        if a.state == "paired":
            # find the partner
            partner = a.partner
            # find third within range
            for k, c in enumerate(agents):
                if c not in (a, partner) and distance(a, c) < MATE_RADIUS and distance(partner, c) < MATE_RADIUS:
                    if c.state == "free":
                        triads.append((a, partner, c))
                        
    return triads

    def apply_mate_attraction(agents):
        for a in agents:
            close_neighbors = [b for b in agents if b != a and distance(a, b) < PRIVACY_RADIUS]
            if len(close_neighbors) == 1:
                partner = close_neighbors[0]
                partner_neighbors = [c for c in agents if c != partner and distance(partner, c) < PRIVACY_RADIUS]
                dx = partner.x - a.x
                dy = partner.y - a.y
                dist = np.sqrt(dx**2 + dy**2)
                if dist > 0:
                    strength = MAX_SPEED * (0.8 if len(partner_neighbors) == 1 else 0.5)
                    a.vx = (dx / dist) * strength
                    a.vy = (dy / dist) * strength

def simulate_community():
    agents = [Agent() for _ in range(INITIAL_POPULATION)]
    food_items = [Food() for _ in range(FOOD_COUNT)]
    plt.ion()

    fig, ax = plt.subplots()
    plt.subplots_adjust(bottom=0.3)

    scatter_agents = ax.scatter([a.x for a in agents], [a.y for a in agents], c='blue', s=30)
    scatter_food = ax.scatter([f.x for f in food_items if f.alive],
                               [f.y for f in food_items if f.alive],
                               c=['red' if f.tasty else 'green' for f in food_items if f.alive],
                               s=20)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    running = {"state": True}
    pomodoro = {"active": True, "start": time.time()}

    # God button
    ax_god = plt.axes([0.25, 0.05, 0.2, 0.075])
    god_button = Button(ax_god, "Spawn Agent")
    god_button.on_clicked(lambda e: agents.append(Agent()))

    # Quit button
    ax_quit = plt.axes([0.55, 0.05, 0.2, 0.075])
    quit_button = Button(ax_quit, "Quit")
    quit_button.on_clicked(lambda e: running.update(state=False))

    gen = 0
    gen_start_time = time.time()

    while gen < GENERATIONS and running["state"]:
        now = time.time()
        time_left = max(0, POMODORO_DURATION - (now - pomodoro["start"]))

        if pomodoro["active"]:
            for i, j in find_pairs(agents):
                a, b = agents[i], agents[j]
                a.state = "paired"
                b.state = "paired"
                a.partner = b
                b.partner = a
                a.vx = a.vy = b.vx = b.vy = 0  # stop moving
                a.pair_start = b.pair_start = time.time()

            for a in agents:
                if a.state == "free":
                    for p in agents:
                        if p.state == "paired" and distance(a, p) < PRIVACY_RADIUS * 2:
                            dx = p.x - a.x
                            dy = p.y - a.y
                            dist = np.sqrt(dx**2 + dy**2)
                            if dist > 0:
                                a.vx += (dx / dist) * 0.01
                                a.vy += (dy / dist) * 0.01

            for a, b, c in find_triads(agents):
                a.state = b.state = c.state = "triad"
                a.triad_start = b.triad_start = c.triad_start = time.time()

                # Link all members so no NoneType errors later
                a.partner = b
                a.triad_third = c

                b.partner = a
                b.triad_third = c

                c.partner = a  # could also be b
                c.triad_third = b

            for a in agents:
                if a.state == "triad" and time.time() - a.triad_start >= MATE_TIME:
                    agents.append(Agent())

                    for m in [a, a.partner, a.triad_third]:
                        m.state = "free"
                        m.partner = None
                        m.vx = uniform(-0.01, 0.01)
                        m.vy = uniform(-0.01, 0.01)

            # Movement for free agents
            for agent in agents:
                if agent.state == "free":
                    agent.move()

            # Food interactions
            for agent in agents:
                for f in food_items:
                    if f.alive and distance(agent, f) < FOOD_RADIUS:
                        f.eaten()
                        agent.eat_food(tasty=f.tasty)

            # Update food
            for f in food_items:
                f.update()

            # Remove dead agents
            agents = [a for a in agents if not a.is_dead()]

            # Cap population
            if len(agents) > MAX_POP:
                agents = agents[:RETAIN_POP]

            # Update plots
            scatter_agents.set_offsets(np.c_[[a.x for a in agents], [a.y for a in agents]])
            scatter_food.set_offsets(np.c_[[f.x for f in food_items if f.alive],
                                            [f.y for f in food_items if f.alive]])
            scatter_food.set_color(['red' if f.tasty else 'green' for f in food_items if f.alive])

            ax.set_title(f"Gen {gen} | Pop: {len(agents)} | Food: {sum(1 for f in food_items if f.alive)} | Pomodoro: {int(time_left//60)}:{int(time_left%60):02d}")
            plt.pause(0.05)

            if time_left <= 0 and pomodoro["active"]:
                pomodoro["active"] = False
                print("⏰ Pomodoro complete! Choose a reward.")

                # Create reward buttons
                ax_tasty = plt.axes([0.25, 0.15, 0.2, 0.075])
                btn_tasty = Button(ax_tasty, "Tasty Food")
                def reward_tasty(event):
                    for _ in range(5):
                        food_items.append(Food(tasty=True))
                    pomodoro["start"] = time.time()
                    pomodoro["active"] = True
                    ax_tasty.clear()
                    ax_spawn.clear()
                btn_tasty.on_clicked(reward_tasty)

                ax_spawn = plt.axes([0.55, 0.15, 0.2, 0.075])
                btn_spawn = Button(ax_spawn, "Spawn Agents")
                def reward_agents(event):
                    for _ in range(3):
                        agents.append(Agent())
                    pomodoro["start"] = time.time()
                    pomodoro["active"] = True
                    ax_tasty.clear()
                    ax_spawn.clear()
                btn_spawn.on_clicked(reward_agents)

        if time.time() - gen_start_time >= 12:
            gen += 1
            gen_start_time = time.time()

    plt.ioff()
    print("Simulation complete.")

if __name__ == "__main__":
    simulate_community()

    
