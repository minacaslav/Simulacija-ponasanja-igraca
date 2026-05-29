import pygame
import random
from collections import deque

pygame.init()

GRID_SIZE = 15
CELL_SIZE = 38
TOP_MARGIN = 25
LEFT_MARGIN = 45
RIGHT_PANEL = 230
BOTTOM_PANEL = 135

GRID_WIDTH = GRID_SIZE * CELL_SIZE
GRID_HEIGHT = GRID_SIZE * CELL_SIZE

WIDTH = LEFT_MARGIN + GRID_WIDTH + RIGHT_PANEL + 15
HEIGHT = TOP_MARGIN + GRID_HEIGHT + BOTTOM_PANEL + 15

FPS = 8
MAX_STEPS = 500

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
pygame.display.set_caption("Simulacija ponašanja igrača")
font = pygame.font.SysFont("arial", 15)
font_small = pygame.font.SysFont("arial", 13)
font_title = pygame.font.SysFont("arial", 18, bold=True)

BG = (13, 25, 35)
PANEL = (20, 34, 45)
PANEL_BORDER = (90, 105, 115)
GRID_BG = (235, 235, 235)
GRID_LINE = (185, 185, 185)
WHITE = (245, 245, 245)
BLACK = (0, 0, 0)
WALL = (60, 60, 60)
RESOURCE_COLOR = (65, 210, 240)

COLORS = {
    "Aggressive": (235, 55, 55),
    "Collector": (55, 200, 65),
    "Explorer": (65, 145, 245),
    "Defensive": (170, 80, 220),
}

AGENT_ORDER = ["Aggressive", "Collector", "Explorer", "Defensive"]

MAPS = {
    1: {
        "name": "Mapa 1 - bez prepreka",
        "walls": set()
    },
    2: {
        "name": "Mapa 2 - standardna mapa",
        "walls": {
            (3, 3), (3, 4), (3, 5),
            (6, 2), (6, 3), (6, 4),
            (9, 7), (10, 7), (11, 7),
            (4, 10), (5, 10), (6, 10),
            (8, 11), (9, 11), (10, 11),
            (12, 3), (12, 4),
        }
    },
    3: {
        "name": "Mapa 3 - vise prepreka",
        "walls": {
            (2, 1), (2, 2), (2, 3), (2, 4),
            (5, 0), (5, 1), (5, 2), (5, 3),
            (8, 2), (8, 3), (8, 4), (8, 5),
            (11, 1), (11, 2), (11, 3), (11, 4),
            (1, 7), (2, 7), (3, 7), (4, 7),
            (6, 7), (7, 7), (8, 7),
            (10, 7), (11, 7), (12, 7), (13, 7),
            (3, 11), (4, 11), (5, 11),
            (8, 11), (9, 11), (10, 11),
            (12, 10), (12, 11), (12, 12), (12, 13),
        }
    }
}

START_RESOURCES = {
    (1, 2),
    (4, 4),
    (7, 2),
    (10, 5),
    (13, 3),
    (2, 9),
    (6, 8),
    (9, 10),
    (4, 13),
    (13, 13),
}

current_map_id = 2
WALLS = set(MAPS[current_map_id]["walls"])
resources = set()


def valid_position(pos):
    x, y = pos
    return 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE and pos not in WALLS


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def neighbors(pos):
    x, y = pos
    possible = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return [p for p in possible if valid_position(p)]


def random_move(pos):
    possible = neighbors(pos)
    return random.choice(possible) if possible else pos


def bfs_next_step(start, target):
    if target is None or start == target:
        return start

    queue = deque([start])
    came_from = {start: None}

    while queue:
        current = queue.popleft()

        if current == target:
            break

        for nxt in neighbors(current):
            if nxt not in came_from:
                came_from[nxt] = current
                queue.append(nxt)

    if target not in came_from:
        return random_move(start)

    current = target
    while came_from[current] != start:
        current = came_from[current]

    return current


def nearest_resource(pos):
    if not resources:
        return None
    return min(resources, key=lambda r: distance(pos, r))


def create_resources():
    return set(START_RESOURCES)


class Agent:
    def __init__(self, name, pos, behavior):
        self.name = name
        self.start_pos = pos
        self.pos = pos
        self.behavior = behavior
        self.color = COLORS[name]
        self.score = 0
        self.visited = set()
        self.steps = 0
        self.stolen = 0

    def update(self, all_agents):
        self.visited.add(self.pos)
        self.steps += 1

        if self.behavior == "aggressive":
            agents_with_score = [
                other for other in all_agents
                if other != self and other.score > 0
            ]

            possible_targets = (
                agents_with_score
                if agents_with_score
                else [other for other in all_agents if other != self]
            )

            if possible_targets:
                target_agent = min(
                    possible_targets,
                    key=lambda other: distance(self.pos, other.pos)
                )

                self.pos = bfs_next_step(self.pos, target_agent.pos)
            else:
                self.pos = random_move(self.pos)

        elif self.behavior == "collector":
            target = nearest_resource(self.pos)
            self.pos = bfs_next_step(self.pos, target) if target is not None else random_move(self.pos)

        elif self.behavior == "explorer":
            possible = neighbors(self.pos)
            unvisited = [p for p in possible if p not in self.visited]
            self.pos = random.choice(unvisited) if unvisited else random_move(self.pos)

        elif self.behavior == "defensive":
            nearby_agents = [
                other for other in all_agents
                if other != self and distance(self.pos, other.pos) <= 1
            ]

            if nearby_agents:
                possible = neighbors(self.pos)
                if possible:
                    self.pos = max(
                        possible,
                        key=lambda p: min(distance(p, a.pos) for a in nearby_agents)
                    )
            else:
                target = nearest_resource(self.pos)
                if target and distance(self.pos, target) > 2:
                    self.pos = bfs_next_step(self.pos, target)
                else:
                    self.pos = random_move(self.pos)


def resolve_interactions():
    aggressive = next(a for a in agents if a.behavior == "aggressive")

    targets = [
        other for other in agents
        if other != aggressive and other.pos == aggressive.pos and other.score > 0
    ]

    if targets:
        target = max(targets, key=lambda a: a.score)
        target.score -= 1
        aggressive.score += 1
        aggressive.stolen += 1

    for agent in agents:
        if agent.pos in resources:
            resources.remove(agent.pos)
            agent.score += 1


def create_agents():
    return [
        Agent("Aggressive", (0, 14), "aggressive"),
        Agent("Collector", (0, 0), "collector"),
        Agent("Explorer", (14, 0), "explorer"),
        Agent("Defensive", (14, 14), "defensive"),
    ]


agents = create_agents()
resources = create_resources()
step_count = 0
paused = False


def draw_text(text, x, y, color=WHITE, fnt=font):
    screen.blit(fnt.render(text, True, color), (x, y))


def grid_to_screen(pos):
    x, y = pos
    return LEFT_MARGIN + x * CELL_SIZE, TOP_MARGIN + y * CELL_SIZE


def draw_panel_rect(rect):
    pygame.draw.rect(screen, PANEL, rect, border_radius=7)
    pygame.draw.rect(screen, PANEL_BORDER, rect, 1, border_radius=7)


def draw_grid():
    for i in range(GRID_SIZE):
        draw_text(str(i), LEFT_MARGIN + i * CELL_SIZE + 15, 5, WHITE, font_title)
        draw_text(str(i), 16, TOP_MARGIN + i * CELL_SIZE + 10, WHITE, font_title)

    pygame.draw.rect(screen, GRID_BG, (LEFT_MARGIN, TOP_MARGIN, GRID_WIDTH, GRID_HEIGHT))

    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(
                LEFT_MARGIN + x * CELL_SIZE,
                TOP_MARGIN + y * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE,
            )

            pygame.draw.rect(screen, GRID_LINE, rect, 1)

            if (x, y) in WALLS:
                pygame.draw.rect(screen, WALL, rect)

            if (x, y) in resources:
                center = rect.center
                pygame.draw.polygon(
                    screen,
                    RESOURCE_COLOR,
                    [
                        (center[0], center[1] - 8),
                        (center[0] + 8, center[1]),
                        (center[0], center[1] + 8),
                        (center[0] - 8, center[1]),
                    ],
                )
                pygame.draw.polygon(
                    screen,
                    BLACK,
                    [
                        (center[0], center[1] - 8),
                        (center[0] + 8, center[1]),
                        (center[0], center[1] + 8),
                        (center[0] - 8, center[1]),
                    ],
                    1,
                )

    for agent in agents:
        ax, ay = grid_to_screen(agent.pos)
        pygame.draw.circle(screen, agent.color, (ax + CELL_SIZE // 2, ay + CELL_SIZE // 2), 12)
        pygame.draw.circle(screen, BLACK, (ax + CELL_SIZE // 2, ay + CELL_SIZE // 2), 12, 2)


def draw_legend():
    x = LEFT_MARGIN + GRID_WIDTH + 10
    y = TOP_MARGIN

    rect = pygame.Rect(x, y, RIGHT_PANEL - 25, 195)
    draw_panel_rect(rect)

    draw_text("LEGENDA", x + 20, y + 12, WHITE, font_title)

    items = [
        ("ZID", WALL, "circle"),
        ("RESURS", RESOURCE_COLOR, "diamond"),
        ("AGGRESSIVE", COLORS["Aggressive"], "circle"),
        ("COLLECTOR", COLORS["Collector"], "circle"),
        ("EXPLORER", COLORS["Explorer"], "circle"),
        ("DEFENSIVE", COLORS["Defensive"], "circle"),
    ]

    yy = y + 43

    for label, color, shape in items:
        if shape == "diamond":
            cx, cy = x + 25, yy + 8
            pygame.draw.polygon(screen, color, [(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)])
        else:
            pygame.draw.circle(screen, color, (x + 25, yy + 8), 8)

        draw_text(label, x + 45, yy, WHITE, font_small)
        yy += 22


def draw_stats():
    x = LEFT_MARGIN + GRID_WIDTH + 10
    y = TOP_MARGIN + 210

    rect = pygame.Rect(x, y, RIGHT_PANEL - 25, 350)
    draw_panel_rect(rect)

    draw_text("STATISTIKA", x + 20, y + 12, WHITE, font_title)

    yy = y + 45

    for name in AGENT_ORDER:
        agent = next(a for a in agents if a.name == name)

        box = pygame.Rect(x + 10, yy, RIGHT_PANEL - 45, 65)
        pygame.draw.rect(screen, (25, 38, 50), box, border_radius=6)
        pygame.draw.rect(screen, agent.color, box, 2, border_radius=6)

        draw_text(agent.name, x + 22, yy + 6, agent.color, font_small)
        draw_text(f"Score: {agent.score}", x + 22, yy + 24, WHITE, font_small)
        draw_text(f"Visited: {len(agent.visited)}", x + 90, yy + 24, WHITE, font_small)

        if agent.behavior == "aggressive":
            draw_text(f"Stolen: {agent.stolen}", x + 22, yy + 42, WHITE, font_small)

        yy += 75


def draw_bottom_panel():
    x = 12
    y = TOP_MARGIN + GRID_HEIGHT + 12

    rect = pygame.Rect(x, y, WIDTH - 24, 114)
    draw_panel_rect(rect)

    col1 = x + 25
    col2 = x + 280
    col3 = x + 500

    draw_text("INFORMACIJE", col1, y + 12, COLORS["Collector"], font_title)
    draw_text(f"Mapa: {current_map_id} - {MAPS[current_map_id]['name']}", col1, y + 42, WHITE, font_small)
    draw_text(f"Korak: {step_count}/{MAX_STEPS}", col1, y + 65, WHITE, font_small)
    draw_text(f"Resursi: {len(resources)}", col1, y + 88, WHITE, font_small)

    draw_text("KONTROLE", col2, y + 12, COLORS["Explorer"], font_title)
    draw_text("1/2/3 - promena mape", col2, y + 42, WHITE, font_small)
    draw_text("SPACE - pauza", col2, y + 65, WHITE, font_small)
    draw_text("R - restart", col2, y + 88, WHITE, font_small)

    draw_text("TIPOVI AGENATA", col3, y + 12, COLORS["Aggressive"], font_title)
    draw_text("Aggressive - juri i krade", col3, y + 35, COLORS["Aggressive"], font_small)
    draw_text("Collector - skuplja resurse", col3, y + 55, COLORS["Collector"], font_small)
    draw_text("Explorer - istrazuje mapu", col3, y + 75, COLORS["Explorer"], font_small)
    draw_text("Defensive - izbegava sukobe", col3, y + 95, COLORS["Defensive"], font_small)


def reset_simulation(map_id=None):
    global resources, agents, step_count, WALLS, current_map_id

    if map_id is not None:
        current_map_id = map_id

    WALLS = set(MAPS[current_map_id]["walls"])
    resources = create_resources()
    agents = create_agents()
    step_count = 0


clock = pygame.time.Clock()
running = True

while running:
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused

            elif event.key == pygame.K_r:
                reset_simulation()

            elif event.key == pygame.K_1:
                reset_simulation(1)

            elif event.key == pygame.K_2:
                reset_simulation(2)

            elif event.key == pygame.K_3:
                reset_simulation(3)

            elif event.key == pygame.K_ESCAPE:
                running = False

    if not paused and step_count < MAX_STEPS and resources:
        for agent in agents:
            agent.update(agents)

        resolve_interactions()
        step_count += 1

    screen.fill(BG)

    draw_grid()
    draw_legend()
    draw_stats()
    draw_bottom_panel()

    pygame.display.flip()

pygame.quit()