import pygame, random, time
pygame.init()
pygame.font.init()

# Загрузка звука смерти врага
die_knight_sound = pygame.mixer.Sound('music/die_knight.mp3')

# Глобальные константы и переменные
WIN_WIDTH, WIN_HEIGHT = 1200, 700
FPS = 60
health_player = 100
score_player = 0
current_level = 1  # 1: lvl_1, 2: lvl_2, 3: lvl_3, 4: boss_lvl
level_start_time = 0  # время начала уровня

# Параметры врагов (для Difficult)
enemy_health = 100
enemy_armor = 5
enemy_damage = 20
enemy_point = 10

# Переменные для предупреждения (не блокирующее отображение)
warning_active = False
warning_start_time = 0
warning_duration = 2
warning_text = None  # будет создан объект Paint в main_game

window = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
pygame.display.set_caption("Меню и игра в Pygame")
clock = pygame.time.Clock()

# Глобальная группа пуль
bullet_group = pygame.sprite.Group()
# Глобальная группа взрывов
explosion_group = pygame.sprite.Group()

# Загрузка изображений и музыки
try:
    background_image = pygame.transform.scale(pygame.image.load('main_pictures/fon_menu.webp'), (WIN_WIDTH, WIN_HEIGHT))
    fon_1 = pygame.transform.scale(pygame.image.load('main_pictures/fon_1.png'), (WIN_WIDTH, WIN_HEIGHT))
    fon_2 = pygame.transform.scale(pygame.image.load('main_pictures/fon_2.jpg'), (WIN_WIDTH, WIN_HEIGHT))
    win_fon = pygame.transform.scale(pygame.image.load('main_pictures/win.png'), (WIN_WIDTH, WIN_HEIGHT))
    lose_fon = pygame.transform.scale(pygame.image.load('main_pictures/lose.jpg'), (WIN_WIDTH, WIN_HEIGHT))
except pygame.error:
    print("Ошибка загрузки изображений")
    background_image = fon_1 = fon_2 = win_fon = lose_fon = None

pygame.mixer.music.load('music/sound_2.mp3')
pygame.mixer.music.set_volume(0.5)
pygame.mixer.music.play(-1)

def fade_out():
    max_radius = int((WIN_WIDTH**2 + WIN_HEIGHT**2) ** 0.5 / 2)
    cx, cy = WIN_WIDTH // 2, WIN_HEIGHT // 2
    for r in range(0, max_radius, 20):
        window.blit(background_image, (0, 0))
        pygame.draw.circle(window, (0, 0, 0), (cx, cy), r)
        pygame.display.update()
        clock.tick(120)

# Класс кнопки
class Button:
    def __init__(self, x, y, w, h, text, action=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = (75, 0, 130)
        self.action = action
        self.font = pygame.font.Font(None, 40)
    def draw(self):
        pygame.draw.rect(window, self.color, self.rect)
        txt = self.font.render(self.text, True, (255, 255, 255))
        window.blit(txt, txt.get_rect(center=self.rect.center))
    def check(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            if self.action:
                fade_out()
                self.action()

# Базовый класс для игровых объектов (стен, дверей, интерфейса)
class GameObject(pygame.sprite.Sprite):
    def __init__(self, image_path, x, y, w, h):
        super().__init__()
        try:
            self.image = pygame.transform.scale(pygame.image.load(image_path), (w, h))
        except pygame.error:
            print(f"Ошибка загрузки {image_path}")
            self.image = pygame.Surface((w, h))
            self.image.fill((255, 0, 0))
        self.rect = self.image.get_rect(topleft=(x, y))
    def draw(self):
        window.blit(self.image, self.rect)

# Класс для отрисовки текста
class Paint(pygame.sprite.Sprite):
    def __init__(self, text, x, y, font_size, color):
        super().__init__()
        self.font = pygame.font.Font(None, font_size)
        self.image = self.font.render(str(text), True, color)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.color = color
    def set_text(self, text):
        self.image = self.font.render(str(text), True, self.color)
    def draw(self):
        window.blit(self.image, (self.rect.x, self.rect.y))

# Класс игрока с обработкой движения и столкновений
class Player(GameObject):
    def __init__(self, image_path, x, y, w, h):
        super().__init__(image_path, x, y, w, h)
        self.speed_x = 0
        self.speed_y = 0
        self.last_damage = 0
        self.cooldown = 1.0
        self.has_key = False 

    def update(self, walls, enemies):
        old_x, old_y = self.rect.x, self.rect.y
        self.rect.x += self.speed_x
        for grp in [walls, enemies]:
            for obj in grp:
                if self.rect.colliderect(obj.rect):
                    self.rect.x = old_x
                    self.speed_x = 0
                    break
        self.rect.y += self.speed_y
        for grp in [walls, enemies]:
            for obj in grp:
                if self.rect.colliderect(obj.rect):
                    self.rect.y = old_y
                    self.speed_y = 0
                    break
        self.rect.x = max(0, min(self.rect.x, WIN_WIDTH - self.rect.width))
        self.rect.y = max(0, min(self.rect.y, WIN_HEIGHT - self.rect.height))
    def can_take_damage(self):
        return time.time() - self.last_damage >= self.cooldown
    def take_damage(self, dmg):
        global health_player
        if self.can_take_damage():
            health_player -= dmg
            self.last_damage = time.time()

# Класс пули для стрельбы
class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, direction, owner):
        super().__init__()
        self.owner = owner  # "player" или "enemy"
        if direction == "up":
            img_path = "main_func/bullet1.png"
            self.velocity = (0, -5)
        elif direction == "down":
            img_path = "main_func/bullet2.png"
            self.velocity = (0, 5)
        elif direction == "left":
            img_path = "main_func/bullet3.png"
            self.velocity = (-5, 0)
        elif direction == "right":
            img_path = "main_func/bullet4.png"
            self.velocity = (5, 0)
        try:
            self.image = pygame.transform.scale(pygame.image.load(img_path), (60, 60))
        except pygame.error:
            self.image = pygame.Surface((20, 20))
            self.image.fill((255, 255, 0))
        self.rect = self.image.get_rect(center=(x, y))
    def update(self, walls):
        self.rect.x += self.velocity[0]
        self.rect.y += self.velocity[1]
        if (self.rect.right < 0 or self.rect.left > WIN_WIDTH or 
            self.rect.bottom < 0 or self.rect.top > WIN_HEIGHT):
            self.kill()
        if pygame.sprite.spritecollideany(self, walls):
            self.kill()

class Coin(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.frames = []
        for i in range(1, 9):
            try:
                img = pygame.image.load(f'animation/coin_{i}.png')
                self.frames.append(pygame.transform.scale(img, (70, 80)))
            except pygame.error:
                temp = pygame.Surface((40, 40))
                temp.fill((255, 0, 0))
                self.frames.append(temp)
        self.index = 0
        self.image = self.frames[self.index]
        self.rect = self.image.get_rect(topleft=(x, y))
        self.last_update = pygame.time.get_ticks()
        self.animation_delay = 100

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.last_update > self.animation_delay:
            self.last_update = now
            self.index = (self.index + 1) % len(self.frames)
            self.image = self.frames[self.index]

# Новый класс для анимации взрыва
class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        # Загружаем изображение взрыва
        try:
            self.image = pygame.transform.scale(pygame.image.load("animation/die_knight.png"), (80, 80))
        except pygame.error:
            self.image = pygame.Surface((80, 80))
            self.image.fill((255, 0, 0))
        self.rect = self.image.get_rect(center=(x, y))
        self.start_time = pygame.time.get_ticks()
        self.duration = 200  # длительность взрыва в миллисекундах

    def update(self):
        if pygame.time.get_ticks() - self.start_time > self.duration:
            self.kill()

# Класс для врагов с упрощенной стрельбой
class Enemy(GameObject):
    def __init__(self, image_path, x, y, w, h, speed, health=100):
        super().__init__(image_path, x, y, w, h)
        self.speed = speed
        self.health = health
        self.scored = False
        self.dir_x = random.choice([-1, 1])
        self.dir_y = random.choice([-1, 1])
        self.change_dir_time = time.time() + random.uniform(1, 3)
        self.last_shot = time.time()
        self.shot_cooldown = random.uniform(2, 4)

    def update(self, walls, enemies):
        global score_player
        if self.health <= 0:
            # Если по какой-либо причине враг погиб, сразу прекращаем его обновление
            self.kill()
            return

        old_x, old_y = self.rect.x, self.rect.y
        self.rect.x += self.speed * self.dir_x
        collision = False
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                collision = True
                break
        if collision:
            self.rect.x = old_x
            self.change_direction()
        else:
            for enemy in enemies:
                if enemy != self and self.rect.colliderect(enemy.rect):
                    self.rect.x = old_x
                    self.change_direction()
                    enemy.change_direction()
                    break
        self.rect.y += self.speed * self.dir_y
        collision = False
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                collision = True
                break
        if collision:
            self.rect.y = old_y
            self.change_direction()
        else:
            for enemy in enemies:
                if enemy != self and self.rect.colliderect(enemy.rect):
                    self.rect.y = old_y
                    self.change_direction()
                    enemy.change_direction()
                    break
        if time.time() > self.change_dir_time:
            self.change_direction()
            self.change_dir_time = time.time() + random.uniform(1, 3)
        if time.time() - self.last_shot > self.shot_cooldown:
            self.last_shot = time.time()
            direction = random.choice(["up", "down", "left", "right"])
            bullet = Bullet(self.rect.centerx, self.rect.centery, direction, "enemy")
            bullet_group.add(bullet)

    def change_direction(self):
        self.dir_x = random.choice([-1, 1])
        self.dir_y = random.choice([-1, 1])

    def take_damage(self, damage):
        self.health -= damage
        if self.health <= 0:
            # Если враг погибает от пули, создаём взрыв на его месте, начисляем очки и убираем его
            explosion = Explosion(self.rect.centerx, self.rect.centery)
            explosion_group.add(explosion)
            if not self.scored:
                global score_player
                score_player += 25
                self.scored = True
            die_knight_sound.play()
            self.kill()

# Функция для создания группы стен по заданным координатам
def create_walls(positions, extra=None):
    grp = pygame.sprite.Group()
    for pos in positions:
        grp.add(GameObject('main_func/wall.png', pos[0], pos[1], 60, 60))
    if extra:
        for extra_wall in extra:
            grp.add(extra_wall)
    return grp

def create_walls1():
    base = ([(x, 0) for x in range(0, 1150, 60)] +
            [(x, 640) for x in range(0, 1150, 60)] +
            [(0, y) for y in range(0, 650, 60)] +
            [(1140, y) for y in range(0, 650, 60)] +
            [(300, 180), (360, 180), (420, 180), (480, 180), (540, 180),
             (300, 240), (300, 300), (300, 360), (300, 420),
             (240, 260), (180, 260),
             (520, 350), (520, 410), (520, 470),
             (580, 470), (640, 470), (700, 470),
             (800, 60), (800, 120), (800, 180), (800, 240),
             (970, 300), (970, 360), (970, 420), (970, 480), (970, 540), (970, 600)])
    return create_walls(base)

def create_walls2():
    base = ([(x, 0) for x in range(0, 1150, 60)] +
            [(x, 640) for x in range(0, 1150, 60)] +
            [(0, y) for y in range(0, 650, 60)] +
            [(1140, y) for y in range(0, 650, 60)] +
            [(60, 450), (120, 450), (180, 450), (240, 450), (300, 450),
             (180, 390), (180, 330), (180, 270), (180, 210),
             (1080, 340), (1020, 340), (960, 340), (900, 340), (840, 340),
             (780, 400), (720, 460), (660, 520), (840, 280), (900, 220), (960, 160),
             (600, 120), (600, 160), (600, 220),
             (540, 280), (480, 280), (420, 280), (860, 600), (860, 540), (980, 400), (980, 460), (1080, 580),
             (500, 340), (500, 400), (660, 200), (720, 200)])
    return create_walls(base)

def create_walls3():
    base = ([(x, 0) for x in range(0, 1150, 60)] +
            [(x, 640) for x in range(0, 1150, 60)] +
            [(0, y) for y in range(0, 650, 60)] +
            [(1140, y) for y in range(0, 650, 60)] +
            [(180, 60), (180, 120), (180, 180), (60, 460), (120, 460), (180, 460),
             (360, 580), (360, 520), (360, 460), (360, 400), (360, 340),
             (690, 580), (690, 520), (690, 480), (690, 420), (630, 420), (590, 420), (530, 420),
             (600, 60), (600, 120), (600, 180), (600, 240),
             (1080, 200), (1020, 200), (960, 200), (900, 200), (840, 200),
             (960, 260), (960, 320), (960, 380), (900, 380), (860, 380), (900, 440), (900, 470),
             (540, 170), (480, 170)])
    return create_walls(base)

# Элементы интерфейса (аватар, здоровье, счёт)
av_menu = pygame.sprite.Group()
av_menu.add(GameObject("main_func/avatar.png", 0, 0, 80, 80))
av_menu.add(GameObject("main_func/health.png", 80, 0, 60, 60))
av_menu.add(GameObject("main_func/score.png", 160, 0, 60, 60))

player = Player('main_func/archer.png', 110, 320, 110, 110)

def handle_input():
    keys = pygame.key.get_pressed()
    player.speed_x = player.speed_y = 0
    if keys[pygame.K_w]:
        player.speed_y = -5
    if keys[pygame.K_s]:
        player.speed_y = 5
    if keys[pygame.K_a]:
        player.speed_x = -5
    if keys[pygame.K_d]:
        player.speed_x = 5

def change_sound(sound_file):
    pygame.mixer.music.load(sound_file)
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)

def set_difficulty(health, armor, damage, point):
    global enemy_health, enemy_armor, enemy_damage, enemy_point
    enemy_health = health
    enemy_armor = armor
    enemy_damage = damage
    enemy_point = point

def replay_level(level):
    if level == 1:
        lvl_1()
    elif level == 2:
        lvl_2()
    elif level == 3:
        lvl_3()
    elif level == 4:
        boss_lvl()

def next_level(level):
    next_ = level + 1
    global current_level
    current_level = next_
    if next_ == 2:
        lvl_2()
    elif next_ == 3:
        lvl_3()
    elif next_ == 4:
        boss_lvl()
    else:
        main_game()

def win():
    global health_player, score_player, level_start_time
    level_duration = time.time() - level_start_time
    win_txt = Paint("You WIN!", 500, 200, 60, (255,102,102))
    score_txt = Paint("Your score: " + str(score_player), 290, 320, 60, (255,102,102))
    time_txt = Paint("Time: " + str(round(level_duration,2)) + " sec", 610, 320, 60, (255,102,102))
    back = Button(100, 500, 200, 50, "<<BACK", main_game)
    replay = Button(500, 100, 200, 50, "REPLAY", lambda: replay_level(current_level))
    next_btn = Button(900, 500, 200, 50, "NEXT>>", lambda: next_level(current_level))
    while True:
        window.blit(win_fon, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            back.check(event)
            replay.check(event)
            next_btn.check(event)
        back.draw()
        replay.draw()
        next_btn.draw()
        win_txt.draw()
        score_txt.draw()
        time_txt.draw()
        pygame.display.update()
        clock.tick(FPS)

def lose():
    global health_player, score_player, level_start_time
    level_duration = time.time() - level_start_time
    lose_txt = Paint("You Lose!", 500, 250, 60, (128, 0, 0))
    time_txt = Paint("Time: " + str(round(level_duration,2)) + " sec", 450, 350, 60, (128, 0, 0))
    health_player, score_player = 100, 0
    while True:
        window.blit(lose_fon, (0, 0))
        back = Button(500, 150, 200, 50, "BACK", main_game)
        replay = Button(500, 450, 200, 50, "REPLAY", lambda: replay_level(current_level))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
            back.check(event)
            replay.check(event)
        back.draw()
        replay.draw()
        lose_txt.draw()
        time_txt.draw()
        pygame.display.update()
        clock.tick(FPS)

def lvl_1():
    global score_player, current_level, health_player, level_start_time, bullet_group
    score_player = 0
    bullet_group.empty()
    current_level = 1
    level_start_time = time.time()
    player.rect.topleft = (100, 100)
    player.has_key = False  
    health_player = 100
    door = GameObject("main_func/door.png", 610, 380, 70, 90)
    walls = create_walls1()
    extra = GameObject('level_1/barrier.png', 830, 230, 330, 80)
    walls.add(extra)
    enemies = pygame.sprite.Group(
        Enemy("main_func/enemy1.png", 800, 350, 80, 80, 2),
        Enemy("main_func/enemy1.png", 400, 300, 80, 80, 2),
        Enemy("main_func/enemy1.png", 1000, 100, 80, 80, 2),
        Enemy("main_func/enemy1.png", 100, 300, 80, 80, 2)
    )
    keys_grp = pygame.sprite.Group(GameObject('level_1/key.png', 650, 100, 100, 80))
    coins = pygame.sprite.Group()
    coins.add(Coin(510, 260))
    coins.add(Coin(950, 150))
    coins.add(Coin(120, 550))
    coins.add(Coin(1050, 480))
    font = pygame.font.Font(None, 50)
    while True:
        window.blit(fon_1, (0, 0))
        window.blit(font.render(str(health_player), True, (255, 0, 0)), (85, 70))
        window.blit(font.render(str(score_player), True, (255, 0, 0)), (170, 70))
        handle_input()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
        if pygame.sprite.spritecollide(player, keys_grp, True):
            player.has_key = True
            walls.remove(extra)
        if pygame.sprite.spritecollide(player, coins, True):
            score_player += 10
        if score_player >= 100:
            door.draw()
            if player.rect.colliderect(door.rect):
                win()
        if health_player <= 0:
            lose()
        enemies.update(walls, enemies)
        player.update(walls, enemies)
        if pygame.sprite.spritecollide(player, enemies, False):
            player.take_damage(20)
        bullet_group.update(walls)
        for bullet in bullet_group:
            if bullet.owner == "enemy" and player.rect.colliderect(bullet.rect):
                bullet.kill()
                player.take_damage(20)
        for bullet in bullet_group:
            if bullet.owner == "player":
                enemy_hit = pygame.sprite.spritecollide(bullet, enemies, False)
                if enemy_hit:
                    bullet.kill()
                    for enemy in enemy_hit:
                        enemy.take_damage(50)
        walls.draw(window)
        enemies.draw(window)
        bullet_group.draw(window)
        coins.update()
        coins.draw(window)
        player.draw()
        av_menu.draw(window)
        keys_grp.draw(window)
        # Обновляем и отрисовываем взрывы
        explosion_group.update()
        explosion_group.draw(window)
        pygame.display.update()
        clock.tick(FPS)

def lvl_2():
    global score_player, current_level, health_player, level_start_time, bullet_group
    score_player = 0
    bullet_group.empty()
    current_level = 2
    level_start_time = time.time()
    player.rect.topleft = (70, 330)
    health_player = 100
    door = GameObject("main_func/door.png", 470, 190, 70, 90)
    small = pygame.sprite.Group(GameObject("level_2/small.png", 90, 550, 50, 70))
    walls = create_walls2()
    coins = pygame.sprite.Group()
    coins.add(Coin(380, 360))
    coins.add(Coin(1050, 250))
    coins.add(Coin(950, 550))
    coins.add(Coin(580, 50))
    enemies = pygame.sprite.Group(
        Enemy("main_func/enemy1.png", 300, 100, 90, 90, 2),
        Enemy("main_func/enemy1.png", 600, 300, 90, 90, 2),
        Enemy("main_func/enemy1.png", 100, 510, 90, 90, 2),
        Enemy("main_func/enemy1.png", 800, 100, 90, 90, 2)
    )
    font = pygame.font.Font(None, 50)
    while True:
        window.blit(fon_1, (0, 0))
        window.blit(font.render(str(health_player), True, (255, 0, 0)), (85, 70))
        window.blit(font.render(str(score_player), True, (255, 0, 0)), (170, 70))
        handle_input()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
        if pygame.sprite.spritecollide(player, coins, True):
            score_player += 10
        if pygame.sprite.spritecollide(player, small, True):
            player.image = pygame.transform.scale(pygame.image.load('main_func/archer.png'), (60, 60))
            player.rect.size = (60, 60)
        if health_player <= 0:
            lose()
        if score_player >= 100:
            av_menu.add(door)
            if player.rect.colliderect(door.rect):
                player.image = pygame.transform.scale(pygame.image.load('main_func/archer.png'), (110, 110))
                player.rect.size = (110, 110)
                av_menu.remove(door)
                win()
        enemies.update(walls, enemies)
        player.update(walls, enemies)
        if pygame.sprite.spritecollide(player, enemies, False):
            player.take_damage(20)
        bullet_group.update(walls)
        for bullet in bullet_group:
            if bullet.owner == "enemy" and player.rect.colliderect(bullet.rect):
                bullet.kill()
                player.take_damage(20)
        for bullet in bullet_group:
            if bullet.owner == "player":
                enemy_hit = pygame.sprite.spritecollide(bullet, enemies, False)
                if enemy_hit:
                    bullet.kill()
                    for enemy in enemy_hit:
                        enemy.take_damage(50)
        coins.update()
        coins.draw(window)
        walls.draw(window)
        enemies.draw(window)
        bullet_group.draw(window)
        player.draw()
        av_menu.draw(window)
        small.draw(window)
        explosion_group.update()
        explosion_group.draw(window)
        pygame.display.update()
        clock.tick(FPS)

def lvl_3():
    global score_player, current_level, health_player, level_start_time, bullet_group, door
    score_player = 0
    bullet_group.empty()
    current_level = 3
    level_start_time = time.time()
    player.rect.topleft = (500, 500)
    health_player = 100
    door = GameObject("main_func/door.png", 60, 550, 70, 90)
    walls = create_walls3()
    coins = pygame.sprite.Group()
    coins.add(Coin(90, 100))
    coins.add(Coin(680, 80))
    coins.add(Coin(510, 240))
    coins.add(Coin(1050, 280))
    coins.add(Coin(290, 550))
    enemies = pygame.sprite.Group(
        Enemy("main_func/enemy1.png", 130, 270, 90, 90, 2),
        Enemy("main_func/enemy1.png", 550, 300, 90, 90, 2),
        Enemy("main_func/enemy1.png", 960, 490, 80, 80, 2),
        Enemy("main_func/enemy1.png", 800, 100, 90, 90, 2),
        Enemy("main_func/enemy1.png", 380, 100, 90, 90, 2),
    )
    font = pygame.font.Font(None, 50)
    while True:
        window.blit(fon_1, (0, 0))
        window.blit(font.render(str(health_player), True, (255, 0, 0)), (85, 70))
        window.blit(font.render(str(score_player), True, (255, 0, 0)), (170, 70))
        handle_input()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
        if health_player <= 0:
            lose()
        if score_player >= 100:
            door.draw()
            if player.rect.colliderect(door.rect):
                win()
        enemies.update(walls, enemies)
        player.update(walls, enemies)
        if pygame.sprite.spritecollide(player, enemies, False):
            player.take_damage(20)
        bullet_group.update(walls)
        for bullet in bullet_group:
            if bullet.owner == "enemy" and player.rect.colliderect(bullet.rect):
                bullet.kill()
                player.take_damage(20)
        for bullet in bullet_group:
            if bullet.owner == "player":
                enemy_hit = pygame.sprite.spritecollide(bullet, enemies, False)
                if enemy_hit:
                    bullet.kill()
                    for enemy in enemy_hit:
                        enemy.take_damage(50)
        if pygame.sprite.spritecollide(player, coins, True):
            score_player += 10
        walls.draw(window)
        enemies.draw(window)
        bullet_group.draw(window)
        player.draw()
        coins.update()
        coins.draw(window)
        av_menu.draw(window)
        explosion_group.update()
        explosion_group.draw(window)
        pygame.display.update()
        clock.tick(FPS)

def boss_lvl():
    global current_level, health_player, score_player, level_start_time, bullet_group
    bullet_group.empty()
    current_level = 4
    level_start_time = time.time()
    health_player = 100
    score_player = 100
    font = pygame.font.Font(None, 50)
    while True:
        window.fill((0, 0, 0))
        window.blit(font.render("Boss Level (заглушка)", True, (255,255,255)), (400, 300))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                main_game()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
        explosion_group.update()
        explosion_group.draw(window)
        pygame.display.update()
        clock.tick(FPS)

def difficulty_def():
    easy = Button(500, 200, 200, 50, "EASY", lambda: set_difficulty(50, 2, 10, 5))
    normal = Button(500, 300, 200, 50, "NORMAL", lambda: set_difficulty(100, 5, 20, 10))
    hard = Button(500, 400, 200, 50, "HARD", lambda: set_difficulty(200, 15, 40, 10))
    back = Button(500, 500, 200, 50, "<BACK", settings_def)
    while True:
        window.blit(background_image, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if easy.rect.collidepoint(event.pos):
                    easy.action()
                elif normal.rect.collidepoint(event.pos):
                    normal.action()
                elif hard.rect.collidepoint(event.pos):
                    hard.action()
                elif back.rect.collidepoint(event.pos):
                    return
        easy.draw(); normal.draw(); hard.draw(); back.draw()
        pygame.display.update()
        clock.tick(FPS)

def audio_def():
    sound_1 = Button(500, 200, 200, 50, "SOUND_1", lambda: change_sound('music/sound_1.mp3'))
    sound_2 = Button(500, 300, 200, 50, "SOUND_2", lambda: change_sound('music/sound_2.mp3'))
    sound_3 = Button(500, 400, 200, 50, "SOUND_3", lambda: change_sound('music/sound_3.mp3'))
    back = Button(500, 500, 200, 50, "BACK", settings_def)
    while True:
        window.blit(background_image, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if sound_1.rect.collidepoint(event.pos):
                    sound_1.action()
                elif sound_2.rect.collidepoint(event.pos):
                    sound_2.action()
                elif sound_3.rect.collidepoint(event.pos):
                    sound_3.action()
                elif back.rect.collidepoint(event.pos):
                    return
        sound_1.draw(); sound_2.draw(); sound_3.draw(); back.draw()
        pygame.display.update()
        clock.tick(FPS)

def settings_def():
    diff = Button(500, 250, 200, 50, "DIFFICULT", difficulty_def)
    audio = Button(500, 350, 200, 50, "AUDIO", audio_def)
    back = Button(500, 450, 200, 50, "<<BACK", main_menu)
    while True:
        window.blit(background_image, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            diff.check(event); audio.check(event); back.check(event)
        diff.draw(); audio.draw(); back.draw()
        pygame.display.update()
        clock.tick(FPS)

level1 = GameObject('main_pictures/level.png', 145, 340, 90, 40)
level2 = GameObject('main_pictures/level.png', 510, 310, 90, 40)
level3 = GameObject('main_pictures/level.png', 690, 435, 90, 40)
boss_btn = GameObject('main_pictures/boss_lvl.png', 830, 270, 90, 50)
exit_click = GameObject('main_pictures/exit_click.png', 20, 25, 60, 60)

def main_game():
    global warning_active, warning_start_time, warning_text
    warning_text = Paint("Сначала пройдите предедущий уровень", 400, 100, 30, (255,102,102))
    while True:
        window.blit(fon_2, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if level1.rect.collidepoint(event.pos):
                    if current_level >= 1:
                        lvl_1()
                    else:
                        warning_active = True; warning_start_time = time.time()
                elif level2.rect.collidepoint(event.pos):
                    if current_level >= 2:
                        lvl_2()
                    else:
                        warning_active = True; warning_start_time = time.time()
                elif level3.rect.collidepoint(event.pos):
                    if current_level >= 3:
                        lvl_3()
                    else:
                        warning_active = True; warning_start_time = time.time()
                elif boss_btn.rect.collidepoint(event.pos):
                    if current_level >= 4:
                        boss_lvl()
                    else:
                        warning_active = True; warning_start_time = time.time()
                elif exit_click.rect.collidepoint(event.pos):
                    pygame.quit(); exit()
        level1.draw()
        level2.draw()
        level3.draw()
        boss_btn.draw()
        exit_click.draw()
        if warning_active:
            if time.time() - warning_start_time < warning_duration:
                warning_text.draw()
            else:
                warning_active = False
        pygame.display.update()
        clock.tick(FPS)

def trainig():
    back = Button(500, 540, 200, 50, "BACK", game_def)
    info = Paint('Use "W","A","S","D" to move',380,100,50,(255,102,102))
    info2 = Paint('Use "arrows" to fire',420,150,50,(255,102,102))
    bullet_group.empty()
    walls = pygame.sprite.Group()
    enemies = pygame.sprite.Group()
    while True:
        window.blit(fon_1, (0, 0))
        handle_input()
        player.update(walls, enemies)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    bullet = Bullet(player.rect.centerx, player.rect.top, "up", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_DOWN:
                    bullet = Bullet(player.rect.centerx, player.rect.bottom, "down", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_LEFT:
                    bullet = Bullet(player.rect.left, player.rect.centery, "left", "player")
                    bullet_group.add(bullet)
                elif event.key == pygame.K_RIGHT:
                    bullet = Bullet(player.rect.right, player.rect.centery, "right", "player")
                    bullet_group.add(bullet)
            back.check(event)    
        info.draw(); info2.draw()
        back.draw()
        bullet_group.update(walls)
        walls.draw(window)
        bullet_group.draw(window)
        player.draw()
        explosion_group.update()
        explosion_group.draw(window)
        pygame.display.update()
        clock.tick(FPS)

def game_def():
    training = Button(500, 300, 200, 50, "TRAINING", trainig)
    pro = Button(500, 200, 200, 50, "I PLAY BEFORE", main_game)
    back = Button(500, 400, 200, 50, "BACK", main_menu)
    while True:
        window.blit(background_image, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            training.check(event); pro.check(event); back.check(event)
        training.draw(); pro.draw(); back.draw()
        pygame.display.update()
        clock.tick(FPS)

def main_menu():
    play = Button(500, 250, 200, 50, "PLAY", game_def)
    sett = Button(500, 350, 200, 50, "SETTINGS", settings_def)
    exit_b = Button(500, 450, 200, 50, "EXIT", lambda: (pygame.quit(), exit()))
    while True:
        window.fill((0, 0, 0))
        if background_image:
            window.blit(background_image, (0, 0))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            play.check(event); sett.check(event); exit_b.check(event)
        play.draw(); sett.draw(); exit_b.draw()
        pygame.display.update()
        clock.tick(FPS)

main_menu()
