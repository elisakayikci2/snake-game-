import pygame, sys, random, os, math, struct, io

pygame.mixer.pre_init(44100, -16, 1, 512); pygame.init()

def ses_datasi_olustur(frekanslar, sureler, ses_seviyesi=0.5, ornekleme=44100):
    if isinstance(sureler, (int, float)): sureler = [sureler] * len(frekanslar)
    samples = []
    for f, d in zip(frekanslar, sureler):
        sayac = int(ornekleme * (d / 1000))
        if f == 0: samples.extend([0] * sayac)
        else:
            for i in range(sayac):
                t = i / ornekleme; env = 1.0 - (i/sayac) * 0.3
                val = math.sin(2 * math.pi * f * t) * env
                samples.append(int(val * 32767 * ses_seviyesi))
    pcm = b''.join(struct.pack('<h', s) for s in samples)
    buf = io.BytesIO(); buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + len(pcm))); buf.write(b"WAVEfmt ")
    buf.write(struct.pack("<I", 16)); buf.write(struct.pack("<H", 1))
    buf.write(struct.pack("<H", 1)); buf.write(struct.pack("<I", ornekleme))
    buf.write(struct.pack("<I", ornekleme * 2)); buf.write(struct.pack("<H", 2))
    buf.write(struct.pack("<H", 16)); buf.write(b"data")
    buf.write(struct.pack("<I", len(pcm))); buf.write(pcm); buf.seek(0)
    return buf.read()

def get_sound_effect(path, freqs, durs):
    if os.path.exists(path): return pygame.mixer.Sound(path)
    return pygame.mixer.Sound(file=io.BytesIO(ses_datasi_olustur(freqs, durs)))

def hex_to_rgb(x): return (int(x[1:3], 16), int(x[3:5], 16), int(x[5:7], 16))

ARKA_RENK, SAHA_RENGI = hex_to_rgb("#1E1E1E"), hex_to_rgb("#2C2C2C")
BAS_RENGI, GOVDE_RENGI = hex_to_rgb("#388E3C"), hex_to_rgb("#4CAF50")
YEM_RENGI, YAZI_RENGI = hex_to_rgb("#FF5252"), (255,255,255)
CERCEVE = hex_to_rgb("#555555")

START_BTN_COLOR, START_BTN_HOVER = hex_to_rgb("#4CAF50"), hex_to_rgb("#66BB6A")
EXIT_BTN_COLOR, EXIT_BTN_HOVER = hex_to_rgb("#9E9E9E"), hex_to_rgb("#BDBDBD")
STOP_BTN_COLOR, STOP_BTN_HOVER = (200, 130, 0), (230, 160, 30)

eat_sound = get_sound_effect("sounds/eat.wav", [880,1100], [80,60])
dead_sound = get_sound_effect("sounds/gameover.wav", [600,450,300], [140,140,160])

COLS, ROWS, CELL = 32, 24, 20
GRID_W, GRID_H = COLS * CELL, ROWS * CELL
WIN_W, WIN_H = 960, 560

screen = pygame.display.set_mode((WIN_W, WIN_H))
pygame.display.set_caption("SNAKE GAME")
clock = pygame.time.Clock()

font_big = pygame.font.Font(None, 40)
font_small = pygame.font.Font(None, 22)

def lighter(c, a=0.12):
    return (min(255, int(c[0] + (255 - c[0])*a)), min(255, int(c[1] + (255 - c[1])*a)), min(255, int(c[2] + (255 - c[2])*a)))

class Button:
    def __init__(self, rect, text, font, on_click, color, hover_color, icon=None):
        self.rect = pygame.Rect(rect); self.text = text; self.font = font
        self.on_click = on_click; self.color = color; self.hover_color = hover_color
        self.icon = icon; self.hover = False; self.down = False

    def draw(self, surf):
        clr = self.hover_color if self.hover else self.color
        rr = self.rect.copy()
        if self.down: rr.inflate_ip(-int(rr.w * .05), -int(rr.h * .05)); rr.y += 2
        pygame.draw.rect(surf, clr, rr, border_radius=12)
        yazi = f"{self.icon}  {self.text}" if self.icon else self.text
        surf.blit(self.font.render(yazi, True, YAZI_RENGI), self.font.render(yazi, True, YAZI_RENGI).get_rect(center=rr.center))

    def handle(self, e):
        if e.type == pygame.MOUSEMOTION: self.hover = self.rect.collidepoint(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.rect.collidepoint(e.pos): self.down = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            if self.down and self.rect.collidepoint(e.pos): self.on_click()
            self.down = False

def get_grid_offset(): return 20, (WIN_H - GRID_H) // 2

def render_playfield():
    grid_x, grid_y  = get_grid_offset()
    pygame.draw.rect(screen, SAHA_RENGI, (grid_x, grid_y , GRID_W, GRID_H))
    pygame.draw.rect(screen, CERCEVE, (grid_x, grid_y , GRID_W, GRID_H), 2)

def render_snake(snake_body):
    grid_x, grid_y  = get_grid_offset()
    for i, (x, y) in enumerate(snake_body):
        pixel_x, pixel_y = grid_x + x*CELL + 1, grid_y + y*CELL + 1
        renk = BAS_RENGI if i == 0 else GOVDE_RENGI
        pygame.draw.rect(screen, renk, (pixel_x, pixel_y, CELL-2, CELL-2), border_radius=4)

def render_food(food_pos):
    grid_x, grid_y  = get_grid_offset()
    x, y = food_pos
    cx, cy = grid_x + x*CELL + CELL//2, grid_y + y*CELL + CELL//2
    pygame.draw.circle(screen, YEM_RENGI, (cx, cy), CELL//2 - 3)

def spawn_food(snake_body):
    while True:
        f = (random.randint(0, COLS-1), random.randint(0,ROWS-1))
        if f not in snake_body: return f

def step_forward(head_pos, direction):
    x,y = head_pos
    if direction=="L": return (x-1,y)
    if direction=="R": return (x+1,y)
    if direction=="U": return (x,y-1)
    if direction=="D": return (x,y+1)
    return head_pos

def pause_screen():
    grid_x, grid_y  = get_grid_offset()
    o = pygame.Surface((GRID_W,GRID_H), pygame.SRCALPHA); o.fill((0,0,0,140))
    screen.blit(o,(grid_x, grid_y ))
    t1 = font_big.render("STOPPED", True, YAZI_RENGI)
    screen.blit(t1, t1.get_rect(center=(grid_x+GRID_W//2, grid_y+GRID_H//2)))
    t2 = font_small.render("SPACE = CONTINUE", True, YAZI_RENGI)
    screen.blit(t2, t2.get_rect(center=(grid_x+GRID_W//2, grid_y+GRID_H//2 + 35)))

def game_over_screen(score):
    grid_x, grid_y  = get_grid_offset()
    o = pygame.Surface((GRID_W,GRID_H), pygame.SRCALPHA); o.fill((0,0,0,160))
    screen.blit(o,(grid_x, grid_y))
    t1 = font_big.render("GAME OVER", True, (250,50,50))
    screen.blit(t1, t1.get_rect(center=(grid_x+GRID_W//2, grid_y+GRID_H//2 - 30)))
    t2 = font_small.render(f"SCORE: {score}", True, YAZI_RENGI)
    screen.blit(t2, t2.get_rect(center=(grid_x+GRID_W//2, grid_y+GRID_H//2 + 10)))

def render_sidebar(score, paused):
    sidebar_center_x = GRID_W + (WIN_W - GRID_W) // 2
    title = font_big.render("SNAKE", True, YAZI_RENGI)
    screen.blit(title, title.get_rect(center=(sidebar_center_x, 60)))
    sc_txt = font_small.render(f"SCORE: {score}", True, YAZI_RENGI)
    screen.blit(sc_txt, sc_txt.get_rect(center=(sidebar_center_x, 100)))
    inf_txt = font_small.render("Space = STOP", True, YAZI_RENGI)
    screen.blit(inf_txt, inf_txt.get_rect(center=(sidebar_center_x, 130)))
    if paused:
        p_txt = font_small.render("STOPPED", True, (255,220,0))
        screen.blit(p_txt, p_txt.get_rect(center=(sidebar_center_x, 160)))

def play_game():
    start_x, start_y = COLS//2, ROWS//2
    snake = [(start_x,start_y),(start_x-1,start_y),(start_x-2,start_y)]
    direction, next_d = "R", "R"
    score = 0
    food = spawn_food(snake)
    paused, over = False, False
    
    button_x = GRID_W + (WIN_W - GRID_W) // 2 - 75
    button_y = 200
    action = None

    def toggle(): nonlocal paused; paused = not paused
    def do_restart(): nonlocal action; action = "RESTART"
    def do_menu(): nonlocal action; action = "MENU"

    btn_stop = Button((button_x,button_y,150,50),"STOP",font_small,toggle,STOP_BTN_COLOR, STOP_BTN_HOVER,"||")
    btn_restart = Button((button_x, button_y, 150, 50), "RESTART", font_small, do_restart, START_BTN_COLOR, START_BTN_HOVER, "")
    btn_menu = Button((button_x, button_y + 60, 150, 50), "MENU", font_small, do_menu, EXIT_BTN_COLOR, EXIT_BTN_HOVER, "")

    while True:
        clock.tick(6 + int(math.pow(score, 0.65)))
        if action: return action

        for event in pygame.event.get():
            if event.type == pygame.QUIT: return "QUIT"
            
            if over:
                btn_restart.handle(event); btn_menu.handle(event)
            else:
                btn_stop.handle(event)

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    if over: return "MENU"
                    else: paused = not paused
                
                if not over:
                    if event.key == pygame.K_ESCAPE: return "MENU"
                    if event.key == pygame.K_LEFT and direction!="R": next_d="L"
                    if event.key == pygame.K_RIGHT and direction!="L": next_d="R"
                    if event.key == pygame.K_UP and direction!="D": next_d="U"
                    if event.key == pygame.K_DOWN and direction!="U": next_d="D"
                else:
                    if event.key == pygame.K_c: return "RESTART"
                    if event.key == pygame.K_q: return "QUIT"

        btn_stop.text = "CONTINUE" if paused else "STOP"
        btn_stop.icon = "▶" if paused else "||"

        if not paused and not over:
            direction = next_d
            next_head = step_forward(snake[0], direction)
            if next_head[0] < 0 or next_head[0] >= COLS or next_head[1] < 0 or next_head[1] >= ROWS or next_head in snake:
                over = True; dead_sound.play()
            else:
                snake.insert(0,next_head)
                if next_head == food:
                    score += 1; food = spawn_food(snake); eat_sound.play()
                else:
                    snake.pop()

        screen.fill(ARKA_RENK)
        render_playfield()
        render_food(food)
        render_snake(snake)
        
        grid_x, grid_y = get_grid_offset()
        screen.blit(font_small.render("SCORE: "+str(score),True,YAZI_RENGI),(grid_x+GRID_W//2-25, grid_y-25))
        render_sidebar(score, paused)
        
        if over:
            game_over_screen(score)
            btn_restart.draw(screen); btn_menu.draw(screen)
        else:
            btn_stop.draw(screen)
        if paused: pause_screen()
        pygame.display.update()

def menu():
    end = False
    def start(): nonlocal end; end = True
    def quit_game(): pygame.quit(); sys.exit()

    sidebar_center_x = GRID_W + (WIN_W - GRID_W) // 2
    button_x = sidebar_center_x - 100 
    button_y = WIN_H // 2 - 40 
    
    b1 = Button((button_x, button_y, 200, 60), "START", font_big, start, START_BTN_COLOR, START_BTN_HOVER, " >")
    b2 = Button((button_x, button_y + 80, 200, 60), "EXIT", font_big, quit_game, EXIT_BTN_COLOR, EXIT_BTN_HOVER, "X")

    while not end:
        clock.tick(30)
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN: end = True
            b1.handle(event); b2.handle(event)

        screen.fill(ARKA_RENK)
        render_playfield()
        baslik = font_big.render("SNAKE GAME", True, YAZI_RENGI)
        screen.blit(baslik, baslik.get_rect(center=(sidebar_center_x, 80)))
        b1.draw(screen); b2.draw(screen)
        info1 = font_small.render("Arrow keys to move", True, (200, 200, 200))
        info2 = font_small.render("Space to Select/Stop", True, (200, 200, 200))
        screen.blit(info1, info1.get_rect(center=(sidebar_center_x, button_y + 170)))
        screen.blit(info2, info2.get_rect(center=(sidebar_center_x, button_y + 200)))
        pygame.display.update()

def main():
    state = "MENU"
    while True:
        if state == "MENU": menu(); state = "GAME"
        elif state == "GAME":
            result = play_game()
            if result == "QUIT": pygame.quit(); sys.exit()
            elif result == "MENU": state = "MENU"
            elif result == "RESTART": state = "GAME"

main()