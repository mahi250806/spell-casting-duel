import pygame
import random
import math
import sys

# ─── Constants ───────────────────────────────────────────────────────────────

SCREEN_W, SCREEN_H = 800, 600
FPS = 60

# Colors
BLACK      = (10, 10, 30)
WHITE      = (255, 255, 255)
GREEN      = (50, 200, 80)
RED        = (220, 50, 50)
FIRE_COL   = (255, 80, 20)
ICE_COL    = (80, 160, 255)
LIGHTNING_COL = (255, 230, 0)
BAR_BG     = (60, 60, 60)
BAR_GREEN  = (50, 210, 80)
BAR_RED    = (210, 50, 50)
GOLD       = (255, 215, 0)
DARK_PANEL = (20, 20, 50)

ENTITY_RADIUS = 22

# Spell element → color
ELEMENT_COLORS = {
    "Fire":      FIRE_COL,
    "Ice":       ICE_COL,
    "Lightning": LIGHTNING_COL,
}

# Spell size → pixel radius
SIZE_RADIUS = {"Small": 5, "Large": 15}

# Spell speed → pixels per second
SPEED_VALUE = {"Fast": 300, "Slow": 150}

ELEMENTS = ["Fire", "Ice", "Lightning"]
SPEEDS   = ["Fast", "Slow"]
SIZES    = ["Small", "Large"]


# ─── Spell class ─────────────────────────────────────────────────────────────

class Spell:
    def __init__(self, x, y, target_x, target_y, element, speed, size, owner):
        self.x = float(x)
        self.y = float(y)
        self.element = element
        self.speed = speed       # "Fast" or "Slow"
        self.size  = size        # "Small" or "Large"
        self.owner = owner       # "player" or "ai"
        self.active = True

        self.radius    = SIZE_RADIUS[size]
        self.px_speed  = SPEED_VALUE[speed]
        self.color     = ELEMENT_COLORS[element]

        # Direction vector toward target
        dx = target_x - x
        dy = target_y - y
        dist = math.hypot(dx, dy) or 1
        self.vx = dx / dist
        self.vy = dy / dist

        # Track hit count so GA can score it
        self.hit_count = 0

    def update(self, dt):
        self.x += self.vx * self.px_speed * dt
        self.y += self.vy * self.px_speed * dt

        # Deactivate if out of bounds
        if (self.x < -50 or self.x > SCREEN_W + 50 or
                self.y < -50 or self.y > SCREEN_H + 50):
            self.active = False

    def draw(self, surface):
        if self.active:
            pygame.draw.circle(surface, self.color,
                               (int(self.x), int(self.y)), self.radius)
            # Glow ring
            pygame.draw.circle(surface, WHITE,
                               (int(self.x), int(self.y)), self.radius, 1)

    def hits(self, entity):
        """Circle-to-circle collision check."""
        dist = math.hypot(self.x - entity.x, self.y - entity.y)
        return dist < self.radius + entity.radius


# ─── Player class ────────────────────────────────────────────────────────────

class Player:
    def __init__(self):
        self.x = 100.0
        self.y = SCREEN_H - 100.0
        self.radius   = ENTITY_RADIUS
        self.health   = 100
        self.max_hp   = 100
        self.speed    = 180          # pixels/second movement
        self.color    = GREEN

        # Current spell selection
        self.sel_element = "Fire"
        self.sel_speed   = "Fast"
        self.sel_size    = "Small"

        self.cooldown     = 0.0      # seconds until next cast
        self.cast_delay   = 1.0      # 1 second between casts

        # Stats
        self.spells_cast = 0
        self.hits_landed = 0

    def handle_keys(self, keys):
        """Update movement direction based on held keys."""
        dx = dy = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:   dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:  dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:     dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:   dy += 1
        return dx, dy

    def move(self, dx, dy, dt):
        if dx == 0 and dy == 0:
            return
        dist = math.hypot(dx, dy)
        self.x += (dx / dist) * self.speed * dt
        self.y += (dy / dist) * self.speed * dt
        # Clamp inside arena
        self.x = max(self.radius, min(SCREEN_W - self.radius, self.x))
        self.y = max(self.radius, min(SCREEN_H - self.radius, self.y))

    def update(self, dt):
        if self.cooldown > 0:
            self.cooldown -= dt

    def try_cast(self, target_x, target_y):
        """Return a new Spell if cooldown is ready, else None."""
        if self.cooldown <= 0:
            self.cooldown = self.cast_delay
            self.spells_cast += 1
            return Spell(self.x, self.y, target_x, target_y,
                         self.sel_element, self.sel_speed, self.sel_size,
                         "player")
        return None

    def take_damage(self, amount=10):
        self.health -= amount
        self.health = max(0, self.health)

    def draw(self, surface, font_small):
        # Shadow
        pygame.draw.circle(surface, (0, 0, 0),
                           (int(self.x) + 2, int(self.y) + 2), self.radius)
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, WHITE,
                           (int(self.x), int(self.y)), self.radius, 2)

        # Health bar
        bar_w = 60
        bar_h = 8
        bar_x = int(self.x) - bar_w // 2
        bar_y = int(self.y) - self.radius - 18
        pygame.draw.rect(surface, BAR_BG, (bar_x, bar_y, bar_w, bar_h))
        fill = int(bar_w * self.health / self.max_hp)
        pygame.draw.rect(surface, BAR_GREEN, (bar_x, bar_y, fill, bar_h))
        pygame.draw.rect(surface, WHITE, (bar_x, bar_y, bar_w, bar_h), 1)

        # Label
        label = font_small.render("YOU", True, WHITE)
        surface.blit(label, (bar_x + bar_w // 2 - label.get_width() // 2,
                              bar_y - 14))


# ─── AI class ────────────────────────────────────────────────────────────────

class AI:
    def __init__(self):
        self.x = float(SCREEN_W - 100)
        self.y = 100.0
        self.radius   = ENTITY_RADIUS
        self.health   = 100
        self.max_hp   = 100
        self.speed    = 140
        self.color    = RED

        # Learned spell pool (list of dicts)
        self.spell_pool = [self._random_spell() for _ in range(10)]

        # Movement
        self.move_timer = 0.0
        self.move_dir   = (0, 0)

        # Cast timing
        self.cast_timer = 2.0    # seconds until next AI cast

        # Stats
        self.spells_cast  = 0
        self.hits_landed  = 0

    def _random_spell(self):
        return {
            "element":   random.choice(ELEMENTS),
            "speed":     random.choice(SPEEDS),
            "size":      random.choice(SIZES),
            "hit_count": 0,
        }

    def update(self, dt, player, incoming_spells):
        # Move randomly, occasionally changing direction
        self.move_timer -= dt
        if self.move_timer <= 0:
            self.move_timer = random.uniform(0.5, 1.5)
            self.move_dir = (random.uniform(-1, 1), random.uniform(-1, 1))

        # Dodge: if a spell is heading toward AI, move away from it
        for sp in incoming_spells:
            if sp.owner == "player" and sp.active:
                ddx = self.x - sp.x
                ddy = self.y - sp.y
                if math.hypot(ddx, ddy) < 150:
                    # bias movement away from incoming spell
                    self.move_dir = (ddx, ddy)

        dx, dy = self.move_dir
        if math.hypot(dx, dy) > 0:
            dist = math.hypot(dx, dy)
            self.x += (dx / dist) * self.speed * dt
            self.y += (dy / dist) * self.speed * dt

        self.x = max(self.radius, min(SCREEN_W - self.radius, self.x))
        self.y = max(self.radius, min(SCREEN_H - self.radius, self.y))

        # Casting
        self.cast_timer -= dt
        if self.cast_timer <= 0:
            self.cast_timer = random.uniform(1.5, 3.0)
            return self._cast_spell(player)
        return None

    def _cast_spell(self, player):
        # Pick highest-hit-count spell from pool (with some randomness)
        sorted_pool = sorted(self.spell_pool,
                             key=lambda s: s["hit_count"], reverse=True)
        # 60% chance to use best spell, 40% pick random
        if random.random() < 0.6:
            chosen = sorted_pool[0]
        else:
            chosen = random.choice(self.spell_pool)

        self.spells_cast += 1
        return Spell(self.x, self.y, player.x, player.y,
                     chosen["element"], chosen["speed"], chosen["size"],
                     "ai")

    def take_damage(self, amount=10):
        self.health -= amount
        self.health = max(0, self.health)

    def draw(self, surface, font_small):
        pygame.draw.circle(surface, (0, 0, 0),
                           (int(self.x) + 2, int(self.y) + 2), self.radius)
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, WHITE,
                           (int(self.x), int(self.y)), self.radius, 2)

        # Health bar
        bar_w = 60
        bar_h = 8
        bar_x = int(self.x) - bar_w // 2
        bar_y = int(self.y) - self.radius - 18
        pygame.draw.rect(surface, BAR_BG, (bar_x, bar_y, bar_w, bar_h))
        fill = int(bar_w * self.health / self.max_hp)
        pygame.draw.rect(surface, BAR_RED, (bar_x, bar_y, fill, bar_h))
        pygame.draw.rect(surface, WHITE, (bar_x, bar_y, bar_w, bar_h), 1)

        label = font_small.render("AI", True, WHITE)
        surface.blit(label, (bar_x + bar_w // 2 - label.get_width() // 2,
                              bar_y - 14))


# ─── Particle effect ─────────────────────────────────────────────────────────

class Particle:
    def __init__(self, x, y, color):
        self.x = float(x)
        self.y = float(y)
        angle = random.uniform(0, math.tau)
        spd   = random.uniform(40, 160)
        self.vx  = math.cos(angle) * spd
        self.vy  = math.sin(angle) * spd
        self.life = random.uniform(0.3, 0.7)
        self.max_life = self.life
        self.color = color
        self.r = random.randint(2, 5)

    def update(self, dt):
        self.x    += self.vx * dt
        self.y    += self.vy * dt
        self.life -= dt

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = self.life / self.max_life
        r = max(1, int(self.r * alpha))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r)


# ─── Genetic Algorithm (simple) ──────────────────────────────────────────────

def run_genetic_algorithm(ai, spells_cast_by_ai):
    """
    Evolve AI's spell pool based on how many times each spell type hit the player.
    1. Score each gene in the pool by hit count accumulated this round.
    2. Keep top 3 performers.
    3. Breed them by mixing their genes to fill slots 4-6.
    4. Fill remaining slots with new random spells.
    """
    # Tally hit counts per (element, speed, size) combo from actual spell objects
    hit_map = {}
    for sp in spells_cast_by_ai:
        key = (sp.element, sp.speed, sp.size)
        hit_map[key] = hit_map.get(key, 0) + sp.hit_count

    # Update pool entries with observed hits
    for gene in ai.spell_pool:
        key = (gene["element"], gene["speed"], gene["size"])
        gene["hit_count"] = hit_map.get(key, gene["hit_count"])

    # Sort pool by fitness
    ai.spell_pool.sort(key=lambda g: g["hit_count"], reverse=True)

    survivors = ai.spell_pool[:3]   # keep top 3

    # Breed: mix genes from two survivors
    children = []
    for _ in range(3):
        p1 = random.choice(survivors)
        p2 = random.choice(survivors)
        child = {
            "element":   random.choice([p1["element"],   p2["element"]]),
            "speed":     random.choice([p1["speed"],     p2["speed"]]),
            "size":      random.choice([p1["size"],      p2["size"]]),
            "hit_count": 0,
        }
        # Small mutation chance
        if random.random() < 0.2:
            child["element"] = random.choice(ELEMENTS)
        if random.random() < 0.2:
            child["speed"]   = random.choice(SPEEDS)
        if random.random() < 0.2:
            child["size"]    = random.choice(SIZES)
        children.append(child)

    # Reset hit counts on survivors before next duel
    for g in survivors:
        g["hit_count"] = 0

    # Fill rest with fresh random spells
    randoms = [ai._random_spell() for _ in range(4)]

    ai.spell_pool = survivors + children + randoms   # total = 10


# ─── HUD drawing helpers ─────────────────────────────────────────────────────

def draw_hud(surface, player, ai, font, font_small, duel_number):
    # Top panel background
    pygame.draw.rect(surface, DARK_PANEL, (0, 0, SCREEN_W, 50))

    # Title
    title = font.render("Spell Casting Duel", True, GOLD)
    surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 8))

    # Duel number
    duel_txt = font_small.render(f"Duel #{duel_number}", True, WHITE)
    surface.blit(duel_txt, (SCREEN_W - duel_txt.get_width() - 10, 15))

    # Bottom panel
    pygame.draw.rect(surface, DARK_PANEL, (0, SCREEN_H - 80, SCREEN_W, 80))

    # Current spell
    elem_col = ELEMENT_COLORS[player.sel_element]
    spell_txt = (f"Spell: {player.sel_element}  "
                 f"{player.sel_speed}  {player.sel_size}")
    label = font_small.render(spell_txt, True, elem_col)
    surface.blit(label, (10, SCREEN_H - 72))

    # Cooldown
    if player.cooldown > 0:
        cd_txt = f"Cooldown: {player.cooldown:.1f}s"
        cd_col = (255, 100, 100)
    else:
        cd_txt = "Ready to cast!"
        cd_col = (100, 255, 100)
    cd_label = font_small.render(cd_txt, True, cd_col)
    surface.blit(cd_label, (10, SCREEN_H - 50))

    # Controls hint
    hints = "[1]Fire [2]Ice [3]Lightning   [A]Fast [B]Slow   [C]Large [D]Small   [SPACE]Cast"
    hint_label = font_small.render(hints, True, (160, 160, 200))
    surface.blit(hint_label, (10, SCREEN_H - 24))

    # Player HP text
    hp_txt = font_small.render(f"HP: {player.health}", True, BAR_GREEN)
    surface.blit(hp_txt, (SCREEN_W // 2 - 60, SCREEN_H - 60))

    # AI HP text
    ai_hp_txt = font_small.render(f"AI HP: {ai.health}", True, BAR_RED)
    surface.blit(ai_hp_txt, (SCREEN_W // 2 + 10, SCREEN_H - 60))


def draw_ai_spells_panel(surface, ai, font_small):
    """Show AI's current learned spell pool (top-3 by hit count)."""
    panel_x = SCREEN_W - 200
    panel_y = 55
    pygame.draw.rect(surface, DARK_PANEL, (panel_x, panel_y, 195, 110), border_radius=6)
    title = font_small.render("AI Spell Pool (top 3):", True, GOLD)
    surface.blit(title, (panel_x + 5, panel_y + 4))

    top3 = sorted(ai.spell_pool, key=lambda g: g["hit_count"], reverse=True)[:3]
    for i, gene in enumerate(top3):
        col = ELEMENT_COLORS[gene["element"]]
        txt = (f"{gene['element']:10s} {gene['speed']:5s} "
               f"{gene['size']:6s}  hits:{gene['hit_count']}")
        lbl = font_small.render(txt, True, col)
        surface.blit(lbl, (panel_x + 5, panel_y + 24 + i * 26))


def draw_game_over(surface, winner, font_big, font, font_small):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    # Winner text
    if winner == "Player":
        msg = "You Win!"
        col = BAR_GREEN
    else:
        msg = "AI Wins!"
        col = BAR_RED

    win_surf = font_big.render(msg, True, col)
    surface.blit(win_surf,
                 (SCREEN_W // 2 - win_surf.get_width() // 2,
                  SCREEN_H // 2 - 80))

    # Subtitle
    sub = font.render("The AI will evolve its spells...", True, WHITE)
    surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2,
                       SCREEN_H // 2))

    # Instructions
    inst = font_small.render("[ENTER] Play Again        [ESC] Quit", True, GOLD)
    surface.blit(inst, (SCREEN_W // 2 - inst.get_width() // 2,
                        SCREEN_H // 2 + 60))


# ─── Main game loop ──────────────────────────────────────────────────────────

def main():
    pygame.init()
    screen  = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Spell Casting Duel")
    clock   = pygame.time.Clock()

    font_big   = pygame.font.SysFont("Arial", 64, bold=True)
    font       = pygame.font.SysFont("Arial", 28, bold=True)
    font_small = pygame.font.SysFont("Arial", 18)

    player = Player()
    ai     = AI()
    spells      = []          # active Spell objects
    particles   = []          # active Particle objects
    ai_spell_history = []     # all spells AI cast this duel (for GA)

    duel_number = 1
    game_over   = False
    winner      = None

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0   # delta time in seconds

        # ── Event handling ────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if game_over:
                    if event.key == pygame.K_RETURN:
                        # Run GA to evolve AI spells before new duel
                        run_genetic_algorithm(ai, ai_spell_history)

                        # Reset everything for next duel
                        player = Player()
                        ai.health = 100
                        ai.x = float(SCREEN_W - 100)
                        ai.y = 100.0
                        spells = []
                        particles = []
                        ai_spell_history = []
                        duel_number += 1
                        game_over = False
                        winner    = None

                    elif event.key == pygame.K_ESCAPE:
                        running = False

                else:
                    # Spell element selection
                    if event.key == pygame.K_1:
                        player.sel_element = "Fire"
                    elif event.key == pygame.K_2:
                        player.sel_element = "Ice"
                    elif event.key == pygame.K_3:
                        player.sel_element = "Lightning"

                    # Speed selection
                    elif event.key == pygame.K_a:
                        player.sel_speed = "Fast"
                    elif event.key == pygame.K_b:
                        player.sel_speed = "Slow"

                    # Size selection
                    elif event.key == pygame.K_c:
                        player.sel_size = "Large"
                    elif event.key == pygame.K_d:
                        player.sel_size = "Small"

                    # Cast spell toward mouse cursor
                    elif event.key == pygame.K_SPACE:
                        mx, my = pygame.mouse.get_pos()
                        sp = player.try_cast(mx, my)
                        if sp:
                            spells.append(sp)

        if not game_over:
            # ── Player update ─────────────────────────────────────────────
            keys = pygame.key.get_pressed()
            dx, dy = player.handle_keys(keys)
            player.move(dx, dy, dt)
            player.update(dt)

            # ── AI update + possible cast ─────────────────────────────────
            player_spells = [s for s in spells if s.owner == "player"]
            new_ai_spell  = ai.update(dt, player, player_spells)
            if new_ai_spell:
                spells.append(new_ai_spell)
                ai_spell_history.append(new_ai_spell)

            # ── Spell update + collision ──────────────────────────────────
            for sp in spells:
                sp.update(dt)
                if not sp.active:
                    continue

                # Player-owned spells check hit on AI
                if sp.owner == "player" and sp.hits(ai):
                    ai.take_damage(10)
                    player.hits_landed += 1
                    sp.active = False
                    # Spawn particles
                    for _ in range(12):
                        particles.append(Particle(ai.x, ai.y, sp.color))

                # AI-owned spells check hit on player
                elif sp.owner == "ai" and sp.hits(player):
                    player.take_damage(10)
                    ai.hits_landed += 1
                    sp.hit_count += 1   # GA fitness signal
                    sp.active = False
                    for _ in range(12):
                        particles.append(Particle(player.x, player.y, sp.color))

            # Remove inactive spells
            spells = [s for s in spells if s.active]

            # ── Particle update ───────────────────────────────────────────
            for p in particles:
                p.update(dt)
            particles = [p for p in particles if p.life > 0]

            # ── Check win condition ───────────────────────────────────────
            if player.health <= 0:
                game_over = True
                winner    = "AI"
            elif ai.health <= 0:
                game_over = True
                winner    = "Player"

        # ── Draw ──────────────────────────────────────────────────────────
        screen.fill(BLACK)

        # Draw spells
        for sp in spells:
            sp.draw(screen)

        # Draw particles
        for p in particles:
            p.draw(screen)

        # Draw entities
        player.draw(screen, font_small)
        ai.draw(screen, font_small)

        # HUD
        draw_hud(screen, player, ai, font, font_small, duel_number)
        draw_ai_spells_panel(screen, ai, font_small)

        if game_over:
            draw_game_over(screen, winner, font_big, font, font_small)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
