import pygame, random
from glob import glob
from pygame.locals import *

pygame.init()
Largura, Altura = 800, 450
tela = pygame.display.set_mode((Largura, Altura))
pygame.display.set_caption("Voo")
relogio = pygame.time.Clock()
fonte = pygame.font.SysFont(None, 36)
fonte_grande = pygame.font.SysFont(None, 64)

FUNDO_ARQUIVO = "fundo.png"
TIRO_ARQUIVO = "sprites/tiro.png"
TIRO_ESPECIAL_PASTA = "sprites/tiro_especial"
EXPLOSAO_PASTA = "sprites/explosao"
PERSONAGENS = [
    ("Chapéu Azul", "sprites/p1"),
    ("Pássaro 2", "sprites/p2"), ("Pássaro 3", "sprites/p3")
]
PASTAS_INIMIGOS = [
    "sprites/inimigo1", "sprites/inimigo2", "sprites/inimigo3"
]

fundo = pygame.transform.smoothscale(pygame.image.load(FUNDO_ARQUIVO).convert(), (Largura, Altura))
fundo_x = 0
img_tiro = pygame.transform.smoothscale(pygame.image.load(TIRO_ARQUIVO).convert_alpha(), (32, 14))

sprites_tiro_especial = [
    pygame.transform.smoothscale(pygame.image.load(a).convert_alpha(), (56, 26))
    for a in sorted(glob(f"{TIRO_ESPECIAL_PASTA}/*.png"), key=str.lower)
]

sprites_explosao = [
    pygame.transform.smoothscale(pygame.image.load(a).convert_alpha(), (90, 90))
    for a in sorted(glob(f"{EXPLOSAO_PASTA}/*.png"), key=str.lower)
]

cache_inimigos = {}
for pasta in PASTAS_INIMIGOS:
    arquivos = sorted(glob(f"{pasta}/*.png"), key=str.lower)
    cache_inimigos[pasta] = [
        pygame.transform.flip(
            pygame.transform.smoothscale(pygame.image.load(a).convert_alpha(), (80, 68)),
            True, False
        )
        for a in arquivos
    ]


def carregar_quadros(padrao, tamanho):
    quadros = [
        pygame.transform.smoothscale(pygame.image.load(a).convert_alpha(), tamanho)
        for a in sorted(glob(padrao), key=str.lower)
    ]
    if not quadros:
        surf = pygame.Surface(tamanho, SRCALPHA)
        pygame.draw.ellipse(surf, (50, 170, 240), surf.get_rect())
        return [surf]
    return quadros


class Passaro(pygame.sprite.Sprite):
    def __init__(self, pasta):
        super().__init__()
        self.sprites = carregar_quadros(f"{pasta}/*.png", (96, 82))

        arq_tonto = sorted(glob(f"{pasta}/tonto/*.png"), key=str.lower)
        self.sprites_tonto = [
            pygame.transform.smoothscale(pygame.image.load(a).convert_alpha(), (96, 82))
            for a in arq_tonto
        ]

        self.atual = 0
        self.tonto_ate = 0
        self.image = self.sprites[0]
        self.rect = self.image.get_rect(center=(120, Altura // 2))

    def ficar_tonto(self, duracao_ms=1000):
        self.tonto_ate = pygame.time.get_ticks() + duracao_ms
        self.atual = 0
        if self.sprites_tonto:
            self.image = self.sprites_tonto[0]

    def esta_tonto(self):
        return pygame.time.get_ticks() < self.tonto_ate

    def update(self):
        tonto = self.esta_tonto()
        quadros = self.sprites_tonto if (tonto and self.sprites_tonto) else self.sprites
        if not tonto and self.atual >= len(self.sprites):
            self.atual = 0
        self.atual = (self.atual + 0.25) % len(quadros)
        self.image = quadros[int(self.atual)]
        t = pygame.key.get_pressed()
        self.rect.x += (t[K_d] - t[K_a]) * 6
        self.rect.y += (t[K_s] - t[K_w]) * 6
        self.rect.clamp_ip(pygame.Rect(0, 0, Largura, Altura - 55))


class InimigoPassaro(pygame.sprite.Sprite):
    def __init__(self, sprites, y, vel):
        super().__init__()
        self.sprites = sprites
        self.atual = 0
        self.image = self.sprites[0]
        self.rect = self.image.get_rect(center=(Largura + 50, y))
        self.vel = vel

    def update(self):
        self.atual = (self.atual + 0.25) % len(self.sprites)
        self.image = self.sprites[int(self.atual)]
        self.rect.x -= self.vel
        if self.rect.right < 0:
            self.kill()


class Explosao(pygame.sprite.Sprite):
    def __init__(self, posicao):
        super().__init__()
        self.atual = 0
        self.image = sprites_explosao[0]
        self.rect = self.image.get_rect(center=posicao)

    def update(self):
        self.atual += 0.4
        if self.atual >= len(sprites_explosao):
            self.kill()
        else:
            self.image = sprites_explosao[int(self.atual)]


class Tiro(pygame.sprite.Sprite):
    def __init__(self, posicao, velocidade, sprites):
        super().__init__()
        self.sprites = sprites
        self.atual = 0
        self.image = self.sprites[0]
        self.rect = self.image.get_rect(center=posicao)
        self.velocidade = velocidade

    def update(self):
        if len(self.sprites) > 1:
            self.atual = (self.atual + 0.35) % len(self.sprites)
            self.image = self.sprites[int(self.atual)]
        self.rect.x += self.velocidade
        if self.rect.left > Largura + 100:
            self.kill()


def desenhar_botao(rect, texto):
    pygame.draw.rect(tela, (255, 250, 235), rect, border_radius=8)
    pygame.draw.rect(tela, (30, 30, 60), rect, 2, border_radius=8)
    txt = fonte.render(texto, True, (30, 30, 60))
    tela.blit(txt, txt.get_rect(center=rect.center))


def novo_jogo(pasta_personagem):
    return Passaro(pasta_personagem), 0, 3


estado = "menu"
pausado = False
idx_pers = 0
passaro, pontos, vidas = novo_jogo(PERSONAGENS[idx_pers][1])
jogador = pygame.sprite.GroupSingle(passaro)
tiros, inimigos, explosoes = pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group()
ultimo_tiro = 0
ultimo_especial = 0

botao_jogar = pygame.Rect(300, 170, 200, 50)
botao_pers = pygame.Rect(250, 240, 300, 50)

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
                pausado = not pausado
            elif e.key == K_r and vidas <= 0:
                passaro, pontos, vidas = novo_jogo(PERSONAGENS[idx_pers][1])
                jogador.add(passaro)
                inimigos.empty(); tiros.empty(); explosoes.empty()
                pausado = False

    ativo = (estado == "menu") or (vidas > 0 and not pausado)
    if ativo:
        fundo_x = (fundo_x - 2) % -Largura
    tela.blit(fundo, (fundo_x, 0))
    tela.blit(fundo, (fundo_x + Largura, 0))

    if estado == "menu":
        titulo = fonte.render("MENU - VOO", True, (30, 30, 60))
        tela.blit(titulo, titulo.get_rect(center=(Largura // 2, 100)))

        desenhar_botao(botao_jogar, "Jogar")
        desenhar_botao(botao_pers, f"Pássaro: {PERSONAGENS[idx_pers][0]}")

        if clique:
            if botao_jogar.collidepoint(e.pos):
                passaro, pontos, vidas = novo_jogo(PERSONAGENS[idx_pers][1])
                jogador.add(passaro)
                inimigos.empty(); tiros.empty(); explosoes.empty()
                pausado = False
                estado = "jogando"
            elif botao_pers.collidepoint(e.pos):
                idx_pers = (idx_pers + 1) % len(PERSONAGENS)

    else:
        if vidas > 0 and not pausado:
            agora = pygame.time.get_ticks()
            teclas = pygame.key.get_pressed()

            if teclas[K_SPACE] and agora - ultimo_tiro > 150:
                tiros.add(Tiro(passaro.rect.midright, 12, [img_tiro]))
                ultimo_tiro = agora

            if teclas[K_x] and sprites_tiro_especial and agora - ultimo_especial > 350:
                tiros.add(Tiro(passaro.rect.midright, 15, sprites_tiro_especial))
                ultimo_especial = agora

            if random.random() < 0.03:
                y_inim = random.randint(40, Altura - 80)
                vel_inim = random.randint(3, 6)
                pasta_inim = random.choice(PASTAS_INIMIGOS)
                if cache_inimigos.get(pasta_inim):
                    inimigos.add(InimigoPassaro(cache_inimigos[pasta_inim], y_inim, vel_inim))

            atingidos = pygame.sprite.groupcollide(inimigos, tiros, True, True)
            pontos += len(atingidos)
            if sprites_explosao:
                for inim in atingidos:
                    explosoes.add(Explosao(inim.rect.center))

            if not passaro.esta_tonto():
                batidas = pygame.sprite.spritecollide(passaro, inimigos, True, pygame.sprite.collide_rect_ratio(0.6))
                if batidas:
                    vidas -= 1
                    passaro.ficar_tonto(1000)

        for grupo in (inimigos, tiros, jogador, explosoes):
            if vidas > 0 and not pausado:
                grupo.update()
            grupo.draw(tela)

        texto = f"Fim! {pontos} pontos. Aperte R" if vidas <= 0 else f"Pontos: {pontos}   Vidas: {vidas}"
        tela.blit(fonte.render(texto, True, (30, 30, 60)), (10, 10))

        if vidas > 0 and pausado:
            aviso = fonte_grande.render("PAUSADO (P)", True, (30, 30, 60))
            tela.blit(aviso, aviso.get_rect(center=(Largura // 2, Altura // 2)))

    pygame.display.flip()
