# -*- coding: utf-8 -*-
"""
SIMULADOR DE COLISÕES 3D
========================
- Lê no terminal (CMD / PowerShell) os parâmetros de N bolas:
  posição (x, y, z), velocidade (vx, vy, vz), raio e massa.
- Abre uma janela 3D em que as bolas se movem dentro de uma caixa
  (as paredes da caixa são as "paredes" da janela) e colidem entre si.
- Física: colisões entre esferas com conservação de momento linear
  (e de energia cinética quando o coeficiente de restituição é 1).

Instalação das dependências (no terminal do Windows):
    pip install pygame PyOpenGL numpy

Controles na janela:
    Botão esquerdo do mouse + arrastar : girar a câmera
    Roda do mouse                      : aproximar / afastar
    ESPAÇO                             : pausar / continuar
    C                                  : vista de cima (de cima para baixo)
    F                                  : vista de frente
    T                                  : liga / desliga o rastro das bolas
    Seta para CIMA / BAIXO             : acelerar / desacelerar o tempo
    ESC                                : sair
"""

import sys
import math
import random
import colorsys
from collections import deque

import numpy as np
import pygame
from pygame.locals import (DOUBLEBUF, OPENGL, QUIT, KEYDOWN, K_ESCAPE,
                           K_SPACE, K_UP, K_DOWN, K_f, K_c, K_t, MOUSEMOTION, MOUSEWHEEL)
from OpenGL.GL import *
from OpenGL.GLU import *


# =============================================================================
# PARTE 1 - LEITURA DOS DADOS NO TERMINAL
# =============================================================================

def ler_float(mensagem, padrao=None, positivo=False):
    """Lê um número real do terminal. Aceita vírgula ou ponto como decimal.
    Se o usuário apertar ENTER e existir um valor padrão, usa o padrão.
    Com positivo=True, só aceita valores maiores que zero."""
    while True:
        texto = input(mensagem).strip().replace(",", ".")
        if texto == "" and padrao is not None:
            valor = float(padrao)
        else:
            try:
                valor = float(texto)
            except ValueError:
                print("  Valor inválido, digite um número.")
                continue
        if positivo and valor <= 0:
            print("  O valor deve ser maior que zero.")
            continue
        return valor


def ler_int(mensagem, minimo=1):
    """Lê um número inteiro maior ou igual a 'minimo'."""
    while True:
        texto = input(mensagem).strip()
        try:
            valor = int(texto)
            if valor >= minimo:
                return valor
            print(f"  Digite um inteiro maior ou igual a {minimo}.")
        except ValueError:
            print("  Valor inválido, digite um número inteiro.")


def bola_cabe_na_caixa(pos, raio, meia_caixa):
    """Verifica se a esfera está inteiramente dentro da caixa."""
    return all(abs(pos[k]) + raio <= meia_caixa[k] for k in range(3))


def bola_sobrepoe(pos, raio, bolas_existentes):
    """Verifica se a esfera nova encosta/sobrepõe alguma bola já criada."""
    for (p2, _v2, r2, _m2) in bolas_existentes:
        if np.linalg.norm(pos - p2) < raio + r2:
            return True
    return False


def gerar_bola_aleatoria(meia_caixa, bolas_existentes):
    """Gera uma bola aleatória válida (usada quando o usuário aperta ENTER).
    A massa é proporcional ao volume (densidade constante = 1)."""
    menor_lado = 2 * min(meia_caixa)
    for _ in range(2000):
        raio = random.uniform(0.04, 0.09) * menor_lado
        pos = np.array([random.uniform(-meia_caixa[k] + raio, meia_caixa[k] - raio)
                        for k in range(3)])
        if bola_sobrepoe(pos, raio, bolas_existentes):
            continue
        # velocidade aleatória proporcional ao tamanho da caixa (unidades/s)
        vel = np.array([random.uniform(-0.3, 0.3) * menor_lado for _ in range(3)])
        massa = (4.0 / 3.0) * math.pi * raio ** 3
        return pos, vel, raio, massa
    raise RuntimeError("Não foi possível posicionar a bola aleatória "
                       "(caixa pequena demais para tantas bolas).")


def ler_bolas(n, meia_caixa):
    """Lê do terminal os parâmetros das n bolas.
    Cada linha: x y z vx vy vz raio massa  (separados por espaço).
    Linha vazia = bola aleatória."""
    bolas = []
    print("\nPara cada bola digite, na mesma linha e separados por espaço:")
    print("    x y z vx vy vz raio massa")
    print("Ou apenas ENTER para gerar uma bola aleatória.")
    print("A origem (0,0,0) é o centro da caixa. Limites de cada eixo:")
    print(f"  x: {-meia_caixa[0]:g} a {meia_caixa[0]:g} | "
          f"y: {-meia_caixa[1]:g} a {meia_caixa[1]:g} | "
          f"z: {-meia_caixa[2]:g} a {meia_caixa[2]:g}\n")

    i = 0
    while i < n:
        linha = input(f"Bola {i + 1}/{n}: ").strip().replace(",", ".")

        # ENTER vazio -> bola aleatória
        if linha == "":
            try:
                bola = gerar_bola_aleatoria(meia_caixa, bolas)
            except RuntimeError as erro:
                print("  " + str(erro))
                continue
            pos, vel, raio, massa = bola
            print(f"  -> aleatória: pos={np.round(pos, 2)} vel={np.round(vel, 2)} "
                  f"raio={raio:.2f} massa={massa:.2f}")
            bolas.append(bola)
            i += 1
            continue

        # Entrada manual: precisa ter exatamente 8 números
        partes = linha.split()
        try:
            valores = [float(p) for p in partes]
        except ValueError:
            print("  Use apenas números separados por espaço.")
            continue
        if len(valores) != 8:
            print("  Informe exatamente 8 valores: x y z vx vy vz raio massa")
            continue

        pos = np.array(valores[0:3])
        vel = np.array(valores[3:6])
        raio, massa = valores[6], valores[7]

        # Validações físicas/geométricas
        if raio <= 0 or massa <= 0:
            print("  Raio e massa devem ser positivos.")
            continue
        if not bola_cabe_na_caixa(pos, raio, meia_caixa):
            print("  A bola não cabe dentro da caixa nessa posição.")
            continue
        if bola_sobrepoe(pos, raio, bolas):
            print("  A bola está sobrepondo outra já criada.")
            continue

        bolas.append((pos, vel, raio, massa))
        i += 1

    return bolas


# =============================================================================
# PARTE 2 - FÍSICA
# =============================================================================

def colisoes_com_paredes(pos, vel, raio, meia_caixa, e):
    """Trata colisões das bolas com as 6 paredes da caixa.
    Ao tocar a parede, a componente da velocidade perpendicular a ela é
    invertida e multiplicada por 'e' (coeficiente de restituição)."""
    for eixo in range(3):
        # Limite inferior (parede negativa) e superior (parede positiva)
        limite_min = -meia_caixa[eixo] + raio
        limite_max = meia_caixa[eixo] - raio

        # Bolas que ultrapassaram a parede negativa
        mask = pos[:, eixo] < limite_min
        pos[mask, eixo] = limite_min[mask]            # recoloca dentro da caixa
        vel[mask, eixo] = np.abs(vel[mask, eixo]) * e  # passa a se afastar da parede

        # Bolas que ultrapassaram a parede positiva
        mask = pos[:, eixo] > limite_max
        pos[mask, eixo] = limite_max[mask]
        vel[mask, eixo] = -np.abs(vel[mask, eixo]) * e


def colisoes_entre_bolas(pos, vel, raio, massa, e):
    """Trata colisões entre todos os pares de esferas.

    Para um par (i, j):
      n  = vetor unitário que vai do centro de i ao centro de j (normal)
      vn = componente da velocidade relativa na direção de n
      Impulso J = (1 + e) * vn / (1/mi + 1/mj)
      vi' = vi - (J/mi) * n        vj' = vj + (J/mj) * n
    Isso conserva o momento linear e (para e = 1) a energia cinética.
    A parte tangencial da velocidade não muda (sem atrito)."""
    n_bolas = len(raio)
    inv_massa = 1.0 / massa

    for i in range(n_bolas):
        for j in range(i + 1, n_bolas):
            d = pos[j] - pos[i]
            dist = np.linalg.norm(d)
            soma_raios = raio[i] + raio[j]

            # Só há colisão se os centros estão mais perto que a soma dos raios
            if dist >= soma_raios or dist < 1e-12:
                continue

            n = d / dist                              # normal da colisão
            vn = np.dot(vel[i] - vel[j], n)           # > 0 => estão se aproximando
            soma_inv = inv_massa[i] + inv_massa[j]

            if vn > 0:  # só troca velocidades se estiverem se aproximando
                impulso = (1.0 + e) * vn / soma_inv
                vel[i] -= impulso * inv_massa[i] * n
                vel[j] += impulso * inv_massa[j] * n

            # Correção de posição: separa as bolas que ficaram sobrepostas,
            # empurrando mais a bola mais leve (proporcional a 1/massa)
            sobreposicao = soma_raios - dist
            pos[i] -= n * sobreposicao * inv_massa[i] / soma_inv
            pos[j] += n * sobreposicao * inv_massa[j] / soma_inv


def avancar_simulacao(pos, vel, raio, massa, meia_caixa, dt, g, e):
    """Avança a simulação em 'dt' segundos.
    Divide o passo em sub-passos menores quando as bolas são rápidas, para
    evitar que uma bola atravesse outra (ou a parede) entre dois quadros."""
    vmax = np.max(np.linalg.norm(vel, axis=1)) + abs(g) * dt
    raio_min = max(float(np.min(raio)), 1e-9)   # evita divisão por zero
    sub_passos = int(min(max(1, math.ceil(vmax * dt / (0.5 * raio_min))), 60))
    h = dt / sub_passos

    for _ in range(sub_passos):
        vel[:, 1] += -g * h          # gravidade atua no eixo Y (para baixo)
        pos += vel * h               # integração do movimento: x = x + v*dt
        colisoes_com_paredes(pos, vel, raio, meia_caixa, e)
        colisoes_entre_bolas(pos, vel, raio, massa, e)
        colisoes_com_paredes(pos, vel, raio, meia_caixa, e)  # garante ficar dentro


# =============================================================================
# PARTE 3 - DESENHO (OpenGL)
# =============================================================================

def gerar_cores(n):
    """Gera n cores bem diferentes entre si, espaçando os tons (HSV)
    pelo 'número áureo' para que cores vizinhas sejam distintas."""
    cores = []
    h = random.random()
    for _ in range(n):
        h = (h + 0.61803398875) % 1.0
        cores.append(colorsys.hsv_to_rgb(h, 0.85, 0.95))
    return cores


# Aparência das paredes (cores em RGB de 0 a 1)
COR_FUNDO = (0.030, 0.055, 0.060)    # fundo verde-azulado quase preto
COR_GRADE = (0.080, 0.170, 0.180)    # linhas finas da grade (tom turquesa escuro)
COR_ARESTA = (0.200, 0.600, 0.580)   # arestas da caixa, turquesa mais vivo
DIVISOES = 8                         # nº de divisões da grade em cada eixo


def desenhar_caixa(meia_caixa, camera):
    """Desenha as paredes da caixa como no vídeo de referência:
    uma grade fina em 5 faces (fundo, chão, teto, esquerda e direita) e
    arestas um pouco mais claras. A face da FRENTE fica aberta, pois é por
    ela que a câmera olha para dentro da caixa."""
    hx, hy, hz = meia_caixa
    cx, cy, cz = camera                  # posição da câmera no mundo

    # Posição das linhas da grade em cada eixo: de -h até +h, em
    # DIVISOES partes iguais (por isso DIVISOES + 1 linhas por eixo)
    xs = [-hx + 2 * hx * i / DIVISOES for i in range(DIVISOES + 1)]
    ys = [-hy + 2 * hy * i / DIVISOES for i in range(DIVISOES + 1)]
    zs = [-hz + 2 * hz * i / DIVISOES for i in range(DIVISOES + 1)]

    glDisable(GL_LIGHTING)               # linhas não recebem iluminação

    # ---------- Grade fina das paredes ----------
    glLineWidth(1.0)
    glColor3f(*COR_GRADE)
    glBegin(GL_LINES)

    # Parede do FUNDO (z = -hz): linhas verticais e horizontais
    if cz > -hz:                         # só se a câmera estiver do lado de dentro
        for x in xs:
            glVertex3f(x, -hy, -hz); glVertex3f(x, hy, -hz)
        for y in ys:
            glVertex3f(-hx, y, -hz); glVertex3f(hx, y, -hz)

    # CHÃO (y = -hy) e TETO (y = +hy): linhas ao longo de z e ao longo de x
    for y_parede in (-hy, hy):
        # Se a câmera está fora da caixa desse lado (ex.: olhando de cima, o
        # teto fica na frente das bolas), essa parede não é desenhada
        if (y_parede < 0 and cy < y_parede) or (y_parede > 0 and cy > y_parede):
            continue
        for x in xs:
            glVertex3f(x, y_parede, -hz); glVertex3f(x, y_parede, hz)
        for z in zs:
            glVertex3f(-hx, y_parede, z); glVertex3f(hx, y_parede, z)

    # Paredes ESQUERDA (x = -hx) e DIREITA (x = +hx)
    for x_parede in (-hx, hx):
        if (x_parede < 0 and cx < x_parede) or (x_parede > 0 and cx > x_parede):
            continue
        for y in ys:
            glVertex3f(x_parede, y, -hz); glVertex3f(x_parede, y, hz)
        for z in zs:
            glVertex3f(x_parede, -hy, z); glVertex3f(x_parede, hy, z)

    glEnd()

    # ---------- Arestas da caixa (12 arestas) ----------
    vertices = [(sx * hx, sy * hy, sz * hz)
                for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    glLineWidth(2.5)
    glColor3f(*COR_ARESTA)
    glBegin(GL_LINES)
    for a in range(8):
        for b in range(a + 1, 8):
            # Dois vértices formam uma aresta se diferem em apenas 1 coordenada
            diferencas = sum(1 for k in range(3) if vertices[a][k] != vertices[b][k])
            if diferencas == 1:
                glVertex3f(*vertices[a])
                glVertex3f(*vertices[b])
    glEnd()

    glEnable(GL_LIGHTING)                # religa a iluminação para as esferas


# Quantos pontos (posições passadas) cada rastro guarda. Quanto maior, mais
# comprido é o rastro.
TAMANHO_RASTRO = 120


def desenhar_rastros(rastros, cores):
    """Desenha o rastro de cada bola: uma linha que acompanha as últimas
    posições dela. A ponta mais antiga é transparente e vai ficando mais
    opaca até a posição atual (efeito de "cauda de cometa")."""
    glDisable(GL_LIGHTING)               # linhas não recebem iluminação
    glLineWidth(2.0)
    for historico, cor in zip(rastros, cores):
        total = len(historico)
        if total < 2:
            continue                     # precisa de pelo menos 2 pontos
        glBegin(GL_LINE_STRIP)
        for k, ponto in enumerate(historico):
            transparencia = k / (total - 1)      # 0 = mais antigo, 1 = mais novo
            glColor4f(cor[0], cor[1], cor[2], 0.8 * transparencia)
            glVertex3f(*ponto)
        glEnd()
    glEnable(GL_LIGHTING)


def desenhar_bolas(quadrica, pos, raio, cores):
    """Desenha cada bola como uma esfera colorida na sua posição."""
    for i in range(len(raio)):
        glPushMatrix()
        glTranslatef(float(pos[i, 0]), float(pos[i, 1]), float(pos[i, 2]))
        glColor3f(*cores[i])
        gluSphere(quadrica, float(raio[i]), 32, 32)
        glPopMatrix()


# =============================================================================
# PARTE 4 - PROGRAMA PRINCIPAL
# =============================================================================

def vista_da_camera(modo, meia_caixa, aspecto):
    """Devolve (yaw, pitch, distancia) da câmera para a vista pedida.
    modo = "cima"  -> olhando de cima para baixo (pitch = 90°)
    modo = "frente" -> olhando de frente para dentro da caixa
    A distância é calculada para a face mais próxima da câmera preencher a
    janela (fov vertical = 45°, então tan(22.5°) relaciona tamanho e distância)."""
    hx, hy, hz = meia_caixa
    tan_meio_fov = math.tan(math.radians(22.5))
    if modo == "cima":
        return 0.0, 90.0, hy + 1.02 * max(hz, hx / aspecto) / tan_meio_fov
    return 0.0, 0.0, hz + max(hy, hx / aspecto) / tan_meio_fov


def main():
    print("=" * 56)
    print("        SIMULADOR DE COLISÕES 3D")
    print("=" * 56)

    # ---- Leitura dos parâmetros gerais ----
    print("\nDimensões da parede (a janela terá exatamente o formato dela).")
    print("Todas as posições, raios e velocidades usam essas mesmas unidades.")
    print("ENTER usa o valor entre colchetes.")
    largura = ler_float("  Largura  (eixo X) [1000]: ", 1000, positivo=True)
    altura = ler_float("  Altura   (eixo Y) [700]: ", 700, positivo=True)
    padrao_z = min(largura, altura)
    profund = ler_float(f"  Profundidade (eixo Z) [{padrao_z:g}]: ", padrao_z,
                        positivo=True)
    meia_caixa = np.array([largura, altura, profund]) / 2.0

    g = ler_float("Gravidade em unidades/s² (0 = sem gravidade) [0]: ", 0)
    e = ler_float("Coeficiente de restituição entre 0 e 1 (1 = elástico) [1]: ", 1)
    e = min(max(e, 0.0), 1.0)

    n = ler_int("Número de bolas (N): ", minimo=1)
    lista = ler_bolas(n, meia_caixa)

    # ---- Converte a lista de bolas em arrays numpy (cálculo mais rápido) ----
    pos = np.array([b[0] for b in lista], dtype=float)
    vel = np.array([b[1] for b in lista], dtype=float)
    raio = np.array([b[2] for b in lista], dtype=float)
    massa = np.array([b[3] for b in lista], dtype=float)
    cores = gerar_cores(n)

    # Um histórico de posições (fila com tamanho máximo) para cada bola
    rastros = [deque(maxlen=TAMANHO_RASTRO) for _ in range(n)]
    mostrar_rastro = True

    # ---- Inicializa a janela e o OpenGL ----
    pygame.init()

    # A janela tem o formato da parede da frente (largura x altura). Se a parede
    # for pequena demais, a janela é ampliada; se não couber na tela, é reduzida
    # mantendo a proporção. A física continua nas unidades que você escolheu.
    info = pygame.display.Info()
    tela_l = info.current_w if info.current_w > 0 else 1920
    tela_a = info.current_h if info.current_h > 0 else 1080
    escala = 800.0 / max(largura, altura) if max(largura, altura) < 600 else 1.0
    escala = min(escala, 0.95 * tela_l / largura, 0.90 * tela_a / altura)
    largura_janela = max(1, int(round(largura * escala)))
    altura_janela = max(1, int(round(altura * escala)))
    pygame.display.set_mode((largura_janela, altura_janela), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Simulador de Colisões 3D")

    glViewport(0, 0, largura_janela, altura_janela)
    glMatrixMode(GL_PROJECTION)
    gluPerspective(45, largura_janela / altura_janela, 0.1, 1000.0)  # perspectiva
    glMatrixMode(GL_MODELVIEW)

    glEnable(GL_DEPTH_TEST)         # objetos da frente escondem os de trás
    glEnable(GL_LIGHTING)           # ativa iluminação
    glEnable(GL_LIGHT0)             # luz principal
    glEnable(GL_COLOR_MATERIAL)     # glColor passa a definir a cor do material
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glEnable(GL_NORMALIZE)
    glLightfv(GL_LIGHT0, GL_AMBIENT, (0.30, 0.30, 0.30, 1.0))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.90, 0.90, 0.90, 1.0))
    glClearColor(*COR_FUNDO, 1.0)        # cor de fundo (azul-marinho escuro)

    # Suaviza as linhas da grade (antialiasing) para ficarem finas e nítidas
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_LINE_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)

    quadrica = gluNewQuadric()      # objeto usado para desenhar esferas

    # ---- Estado da câmera (orbita em volta do centro da caixa) ----
    aspecto = largura_janela / altura_janela
    # Começa olhando de frente (tecla C muda para a vista de cima)
    yaw, pitch, distancia = vista_da_camera("frente", meia_caixa, aspecto)

    # ---- Estado da simulação ----
    relogio = pygame.time.Clock()
    pausado = False
    escala_tempo = 1.0                            # 1.0 = tempo real
    contador_quadros = 0
    rodando = True

    # ---- Laço principal ----
    while rodando:
        # Tempo decorrido desde o último quadro (limitado para evitar saltos)
        dt = min(relogio.tick(60) / 1000.0, 1 / 30) * escala_tempo

        # -- Eventos (teclado / mouse) --
        for evento in pygame.event.get():
            if evento.type == QUIT:
                rodando = False
            elif evento.type == KEYDOWN:
                if evento.key == K_ESCAPE:
                    rodando = False
                elif evento.key == K_SPACE:
                    pausado = not pausado
                elif evento.key == K_c:
                    yaw, pitch, distancia = vista_da_camera("cima", meia_caixa, aspecto)
                elif evento.key == K_f:
                    yaw, pitch, distancia = vista_da_camera("frente", meia_caixa, aspecto)
                elif evento.key == K_t:
                    mostrar_rastro = not mostrar_rastro
                    for historico in rastros:
                        historico.clear()        # recomeça o rastro do zero
                elif evento.key == K_UP:
                    escala_tempo = min(escala_tempo * 1.25, 10.0)
                elif evento.key == K_DOWN:
                    escala_tempo = max(escala_tempo / 1.25, 0.05)
            elif evento.type == MOUSEMOTION and evento.buttons[0]:
                yaw += evento.rel[0] * 0.4                        # gira horizontal
                pitch = max(-90.0, min(90.0, pitch + evento.rel[1] * 0.4))
            elif evento.type == MOUSEWHEEL:
                distancia = max(1.0, distancia * (0.9 ** evento.y))  # zoom

        # -- Atualiza a física --
        if not pausado:
            avancar_simulacao(pos, vel, raio, massa, meia_caixa, dt, g, e)
            if mostrar_rastro:
                for i in range(n):
                    rastros[i].append((float(pos[i, 0]), float(pos[i, 1]),
                                       float(pos[i, 2])))

        # -- Desenha o quadro --
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0, 0, -distancia)    # afasta a câmera
        glRotatef(pitch, 1, 0, 0)         # inclina a câmera
        glRotatef(yaw, 0, 1, 0)           # gira a câmera
        glLightfv(GL_LIGHT0, GL_POSITION, (0.5, 1.0, 0.8, 0.0))  # luz fixa no mundo

        # Posição da câmera no mundo (a partir de yaw, pitch e distância); serve
        # para esconder as paredes que ficariam na frente das bolas
        ryaw, rpitch = math.radians(yaw), math.radians(pitch)
        camera = (-distancia * math.cos(rpitch) * math.sin(ryaw),
                  distancia * math.sin(rpitch),
                  distancia * math.cos(rpitch) * math.cos(ryaw))
        desenhar_caixa(meia_caixa, camera)
        if mostrar_rastro:
            desenhar_rastros(rastros, cores)
        desenhar_bolas(quadrica, pos, raio, cores)
        pygame.display.flip()             # mostra o quadro na tela

        # -- Mostra energia cinética e momento no título da janela --
        contador_quadros += 1
        if contador_quadros % 10 == 0:
            energia = 0.5 * np.sum(massa * np.sum(vel ** 2, axis=1))
            p_total = np.linalg.norm(np.sum(massa[:, None] * vel, axis=0))
            estado = "PAUSADO | " if pausado else ""
            pygame.display.set_caption(
                f"{estado}Ec = {energia:.2f} J | |p| = {p_total:.2f} kg·m/s | "
                f"tempo x{escala_tempo:.2f} | FPS {relogio.get_fps():.0f}")

    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado pelo usuário.")
        pygame.quit()
        sys.exit(0)
