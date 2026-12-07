import os, pygame, random
from glob import glob
from pygame.locals import *

pygame.init()
Largura, Altura = 800, 450
tela = pygame.display.set_mode((Largura, Altura))
pygame.display.set_caption("Voo")
relogio = pygame.time.Clock()
fonte = pygame.font.SysFont(None, 36)
fonte_grande = pygame.font.SysFont(None, 56)

PERSONAGENS = [("Chapéu Azul", "sprites/p1"), ("Pássaro 2", "sprites/p2"), ("Pássaro 3", "sprites/p3")]
PASTAS_INIMIGOS = ["sprites/inimigo1", "sprites/inimigo2", "sprites/inimigo3"]


def ajustar_proporcao(img, max_w, max_h):
    w, h = img.get_width(), img.get_height()
    if w <= 0 or h <= 0:
        return pygame.transform.smoothscale(img, (max_w, max_h))
    escala = min(max_w / w, max_h / h)
    return pygame.transform.smoothscale(img, (max(1, int(w * escala)), max(1, int(h * escala))))


def carregar_quadros(padrao, tamanho, virar=False):
    quadros = []
    for arq in sorted(glob(padrao), key=str.lower):
        img = ajustar_proporcao(pygame.image.load(arq).convert_alpha(), tamanho[0], tamanho[1])
        if virar:
            img = pygame.transform.flip(img, True, False)
        quadros.append(img)
    if not quadros:
        s = pygame.Surface(tamanho, SRCALPHA)
        pygame.draw.ellipse(s, (50, 170, 240), s.get_rect())
        return [s]
    return quadros


def carregar_icone(caminho, cor):
    if os.path.exists(caminho):
        return ajustar_proporcao(pygame.image.load(caminho).convert_alpha(), 30, 30)
    s = pygame.Surface((30, 30), SRCALPHA)
    pygame.draw.circle(s, cor, (15, 15), 15)
    return s


fundo = pygame.transform.smoothscale(pygame.image.load("fundo.png").convert(), (Largura, Altura))
fundo_x = 0
img_tiro = ajustar_proporcao(pygame.image.load("sprites/tiro.png").convert_alpha(), 32, 14)
img_tiro_inimigo = pygame.transform.flip(img_tiro, True, False)
sprites_especial = carregar_quadros("sprites/tiro_especial/*.png", (56, 26))
sprites_explosao = carregar_quadros("sprites/explosao/*.png", (90, 90))
sprites_boss = carregar_quadros("sprites/boss/*.png", (180, 250), virar=True)
cache_inimigos = {p: carregar_quadros(f"{p}/*.png", (80, 68), virar=True) for p in PASTAS_INIMIGOS}

icone_vida = carregar_icone("sprites/vida.png", (220, 50, 50))
icone_pontos = carregar_icone("sprites/pontos.png", (255, 210, 40))

vol_passaros, vol_musica = 0.1, 0.5
som_passaro = pygame.mixer.Sound("sons/passaro.wav") if os.path.exists("sons/passaro.wav") else None
if som_passaro:
    som_passaro.set_volume(vol_passaros)
if os.path.exists("sons/musica.ogg"):
    pygame.mixer.music.load("sons/musica.ogg")
    pygame.mixer.music.set_volume(vol_musica)
    pygame.mixer.music.play(-1)


class Passaro(pygame.sprite.Sprite):
    def __init__(self, pasta):
        super().__init__()
        self.sprites = carregar_quadros(f"{pasta}/*.png", (96, 82))
        self.sprites_tonto = carregar_quadros(f"{pasta}/tonto/*.png", (96, 82))
        self.atual = self.tonto_ate = 0
        self.image = self.sprites[0]
        self.rect = self.image.get_rect(center=(120, Altura // 2))

    def ficar_tonto(self):
        self.tonto_ate = pygame.time.get_ticks() + 1000
        self.atual = 0

    def esta_tonto(self):
        return pygame.time.get_ticks() < self.tonto_ate

    def update(self):
        quadros = self.sprites_tonto if self.esta_tonto() else self.sprites
        self.atual = (self.atual + 0.25) % len(quadros)
        self.image = quadros[int(self.atual)]
        t = pygame.key.get_pressed()
        self.rect.x += (t[K_d] - t[K_a]) * 6
        self.rect.y += (t[K_s] - t[K_w]) * 6
        self.rect.clamp_ip(pygame.Rect(0, 0, Largura, Altura - 55))


class InimigoPassaro(pygame.sprite.Sprite):
    def __init__(self, sprites, y, vel):
        super().__init__()
        self.sprites, self.vel, self.atual = sprites, vel, 0
        self.image = sprites[0]
        self.rect = self.image.get_rect(center=(Largura + 50, y))

    def update(self):
        self.atual = (self.atual + 0.25) % len(self.sprites)
        self.image = self.sprites[int(self.atual)]
        self.rect.x -= self.vel
        if self.rect.right < 0:
            self.kill()


class Chefe(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.sprites, self.atual, self.dir_y, self.vida, self.ultimo_tiro = sprites_boss, 0, 2, 25, 0
        self.image = self.sprites[0]
        self.rect = self.image.get_rect(center=(Largura + 80, Altura // 2))

    def update(self):
        self.atual = (self.atual + 0.25) % len(self.sprites)
        self.image = self.sprites[int(self.atual)]
        if self.rect.right > Largura - 20:
            self.rect.x -= 3
        else:
            self.rect.y += self.dir_y
            if self.rect.top < 30 or self.rect.bottom > Altura - 65:
                self.dir_y *= -1
        agora = pygame.time.get_ticks()
        if agora - self.ultimo_tiro > 900:
            tiros_chefe.add(Tiro(self.rect.midleft, -9, [img_tiro_inimigo]))
            self.ultimo_tiro = agora


class Explosao(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        self.atual = 0
        self.image = sprites_explosao[0]
        self.rect = self.image.get_rect(center=pos)

    def update(self):
        self.atual += 0.4
        if self.atual >= len(sprites_explosao):
            self.kill()
        else:
            self.image = sprites_explosao[int(self.atual)]


class Tiro(pygame.sprite.Sprite):
    def __init__(self, pos, vel, sprites):
        super().__init__()
        self.sprites, self.vel, self.atual = sprites, vel, 0
        self.image = sprites[0]
        self.rect = self.image.get_rect(center=pos)

    def update(self):
        if len(self.sprites) > 1:
            self.atual = (self.atual + 0.35) % len(self.sprites)
            self.image = self.sprites[int(self.atual)]
        self.rect.x += self.vel
        if self.rect.right < -100 or self.rect.left > Largura + 100:
            self.kill()


def botao(rect, texto):
    pygame.draw.rect(tela, (255, 250, 235), rect, border_radius=8)
    pygame.draw.rect(tela, (30, 30, 60), rect, 2, border_radius=8)
    txt = fonte.render(texto, True, (30, 30, 60))
    tela.blit(txt, txt.get_rect(center=rect.center))


estado, pausado, tela_config, idx_pers = "menu", False, False, 0
passaro = Passaro(PERSONAGENS[idx_pers][1])
jogador = pygame.sprite.GroupSingle(passaro)
tiros, inimigos, explosoes, tiros_chefe = pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group()
chefe_grupo = pygame.sprite.GroupSingle()
pontos = vidas = chefe_chamado = ultimo_tiro = ultimo_especial = 0

btn_jogar, btn_pers = pygame.Rect(300, 170, 200, 50), pygame.Rect(250, 240, 300, 50)
btn_cont, btn_cfg, btn_menu = pygame.Rect(260, 140, 280, 48), pygame.Rect(260, 200, 280, 48), pygame.Rect(260, 260, 280, 48)
btn_som, btn_mus, btn_volt = pygame.Rect(200, 150, 400, 48), pygame.Rect(200, 215, 400, 48), pygame.Rect(280, 285, 240, 48)


def iniciar_partida():
    global passaro, pontos, vidas, chefe_chamado, pausado, tela_config
    passaro = Passaro(PERSONAGENS[idx_pers][1])
    jogador.add(passaro)
    for g in (inimigos, tiros, explosoes, tiros_chefe, chefe_grupo):
        g.empty()
    pontos, vidas, chefe_chamado, pausado, tela_config = 0, 3, 0, False, False


while True:
    relogio.tick(60)
    clique = False

    for e in pygame.event.get():
        if e.type == QUIT:
            raise SystemExit
        if e.type == MOUSEBUTTONDOWN and e.button == 1:
            clique = True
        if e.type == KEYDOWN and estado == "jogando":
            if e.key == K_p and vidas > 0:
                pausado, tela_config = not pausado, False
            elif e.key == K_r and vidas <= 0:
                iniciar_partida()

    if estado == "menu" or (vidas > 0 and not pausado):
        fundo_x = (fundo_x - 2) % -Largura
    tela.blit(fundo, (fundo_x, 0))
    tela.blit(fundo, (fundo_x + Largura, 0))

    if estado == "menu":
        tit = fonte_grande.render("VOO", True, (30, 30, 60))
        tela.blit(tit, tit.get_rect(center=(Largura // 2, 100)))
        botao(btn_jogar, "Jogar")
        botao(btn_pers, f"Pássaro: {PERSONAGENS[idx_pers][0]}")
        if clique:
            if btn_jogar.collidepoint(e.pos):
                iniciar_partida()
                estado = "jogando"
            elif btn_pers.collidepoint(e.pos):
                idx_pers = (idx_pers + 1) % len(PERSONAGENS)
    else:
        if vidas > 0 and not pausado:
            agora, teclas = pygame.time.get_ticks(), pygame.key.get_pressed()
            if teclas[K_SPACE] and agora - ultimo_tiro > 150:
                tiros.add(Tiro(passaro.rect.midright, 12, [img_tiro]))
                if som_passaro:
                    som_passaro.play()
                ultimo_tiro = agora
            if teclas[K_x] and agora - ultimo_especial > 350:
                tiros.add(Tiro(passaro.rect.midright, 15, sprites_especial))
                if som_passaro:
                    som_passaro.play()
                ultimo_especial = agora

            if pontos >= 10 and not chefe_chamado and not chefe_grupo.sprite:
                chefe_grupo.add(Chefe())
                chefe_chamado = 1
            elif not chefe_grupo.sprite and random.random() < 0.03:
                inimigos.add(InimigoPassaro(cache_inimigos[random.choice(PASTAS_INIMIGOS)], random.randint(40, Altura - 80), random.randint(3, 6)))

            atingidos = pygame.sprite.groupcollide(inimigos, tiros, True, True)
            pontos += len(atingidos)
            for inim in atingidos:
                explosoes.add(Explosao(inim.rect.center))

            if chefe_grupo.sprite:
                acertos = pygame.sprite.spritecollide(chefe_grupo.sprite, tiros, True, pygame.sprite.collide_rect_ratio(0.65))
                if acertos:
                    chefe_grupo.sprite.vida -= len(acertos)
                    for t in acertos:
                        explosoes.add(Explosao(t.rect.center))
                    if chefe_grupo.sprite.vida <= 0:
                        explosoes.add(Explosao(chefe_grupo.sprite.rect.center))
                        chefe_grupo.sprite.kill()
                        pontos += 10

            if not passaro.esta_tonto():
                if pygame.sprite.spritecollide(passaro, inimigos, True, pygame.sprite.collide_rect_ratio(0.6)) or pygame.sprite.spritecollide(passaro, tiros_chefe, True, pygame.sprite.collide_rect_ratio(0.6)):
                    vidas -= 1
                    passaro.ficar_tonto()

        for g in (inimigos, tiros, tiros_chefe, chefe_grupo, jogador, explosoes):
            if vidas > 0 and not pausado:
                g.update()
            g.draw(tela)

        for i in range(vidas):
            tela.blit(icone_vida, (12 + i * 36, 10))
        tela.blit(icone_pontos, (12, 48))
        tela.blit(fonte.render(str(pontos), True, (30, 30, 60)), (50, 52))
        if chefe_grupo.sprite:
            tela.blit(fonte.render(f"Chefe: {chefe_grupo.sprite.vida}", True, (150, 25, 25)), (Largura - 160, 12))

        if vidas <= 0:
            fim = fonte_grande.render(f"Fim! {pontos} pts (R)", True, (30, 30, 60))
            tela.blit(fim, fim.get_rect(center=(Largura // 2, Altura // 2)))

        if vidas > 0 and pausado:
            if not tela_config:
                tela.blit(fonte_grande.render("PAUSADO", True, (30, 30, 60)), (310, 75))
                botao(btn_cont, "Continuar")
                botao(btn_cfg, "Configurações")
                botao(btn_menu, "Menu Principal")
                if clique:
                    if btn_cont.collidepoint(e.pos):
                        pausado = False
                    elif btn_cfg.collidepoint(e.pos):
                        tela_config = True
                    elif btn_menu.collidepoint(e.pos):
                        pausado, estado = False, "menu"
            else:
                tela.blit(fonte_grande.render("CONFIGURAÇÕES", True, (30, 30, 60)), (235, 80))
                botao(btn_som, f"Som Pássaros: {int(vol_passaros * 100)}% (-)")
                botao(btn_mus, f"Música Fundo: {int(vol_musica * 100)}% (-)")
                botao(btn_volt, "Voltar")
                if clique:
                    if btn_som.collidepoint(e.pos):
                        vol_passaros = round(vol_passaros - 0.1, 1) if vol_passaros > 0 else 1.0
                        if som_passaro:
                            som_passaro.set_volume(vol_passaros)
                    elif btn_mus.collidepoint(e.pos):
                        vol_musica = round(vol_musica - 0.1, 1) if vol_musica > 0 else 1.0
                        pygame.mixer.music.set_volume(vol_musica)
                    elif btn_volt.collidepoint(e.pos):
                        tela_config = False

    pygame.display.flip()
