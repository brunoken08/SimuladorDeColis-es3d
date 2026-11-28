# -*- coding: utf-8 -*-
"""
SIMULADOR DE COLISÕES 3D COM ROTAÇÃO DAS BOLAS
==============================================
Versão do simulador em que as bolas também GIRAM:
- Cada bola é uma esfera maciça, com momento de inércia I = (2/5)·m·r².
- Nas colisões (entre bolas e com as paredes) existe ATRITO na superfície:
  o deslizamento no ponto de contato gera um impulso tangencial que muda
  a velocidade da bola e também faz ela girar (como uma bola de sinuca
  que "pega efeito"). Uma bola que cai/escorrega no chão passa a rolar.
- Cada bola tem uma marca (ponto branco e círculos claros) para a rotação
  ficar visível na tela.

Instalação das dependências (no terminal do Windows):
    pip install pygame PyOpenGL numpy

Controles na janela:
    Botão esquerdo do mouse + arrastar : girar a câmera
    Roda do mouse                      : aproximar / afastar
    ESPAÇO                             : pausar / continuar
    C                                  : vista de cima (de cima para baixo)
    F                                  : vista de frente
    T                                  : liga / desliga o rastro das bolas
    H                                  : mostra / esconde o painel de momento de inércia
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
                           K_SPACE, K_UP, K_DOWN, K_f, K_c, K_t, K_h, MOUSEMOTION, MOUSEWHEEL)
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
    for (p2, _v2, r2, _m2, _w2) in bolas_existentes:
        if np.linalg.norm(pos - p2) < raio + r2:
            return True
    return False


def gerar_bola_aleatoria(meia_caixa, bolas_existentes):
    """Gera uma bola aleatória válida (usada quando o usuário aperta ENTER).
    A massa é proporcional ao volume (densidade constante = 1) e a bola
    já nasce com uma rotação aleatória."""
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
        # rotação aleatória (rad/s): a superfície gira a até ~15% do tamanho
        # da caixa por segundo
        omega = np.array([random.uniform(-1, 1) * 0.15 * menor_lado / raio
                          for _ in range(3)])
        return pos, vel, raio, massa, omega
    raise RuntimeError("Não foi possível posicionar a bola aleatória "
                       "(caixa pequena demais para tantas bolas).")


def mostrar_momentos_de_inercia(massa, raio, omega):
    """Imprime no terminal uma tabela com o momento de inércia de cada bola.
    Para uma esfera maciça girando em torno de um eixo que passa pelo
    centro:  I = (2/5) · m · r².  O momento angular de spin é L = I · |omega|."""
    print("\nMomento de inércia de cada bola (esfera maciça):  I = 2/5 · m · r²")
    print(f"{'Bola':>5} {'massa':>10} {'raio':>10} {'I':>14} "
          f"{'|w| (rad/s)':>12} {'L = I·|w|':>12}")
    for i in range(len(raio)):
        inercia_i = 0.4 * massa[i] * raio[i] ** 2
        w = np.linalg.norm(omega[i])
        print(f"{i + 1:>5} {massa[i]:>10.4g} {raio[i]:>10.4g} {inercia_i:>14.5g} "
              f"{w:>12.4g} {inercia_i * w:>12.5g}")
    print("(unidade de I: massa · comprimento², nas unidades que você escolheu)\n")


def ler_bolas(n, meia_caixa):
    """Lê do terminal os parâmetros das n bolas.
    Cada linha: x y z vx vy vz raio massa [wx wy wz]  (separados por espaço).
    Os 3 últimos valores (rotação, em rad/s) são opcionais: se omitidos,
    a bola começa sem girar. Linha vazia = bola aleatória."""
    bolas = []
    print("\nPara cada bola digite, na mesma linha e separados por espaço:")
    print("    x y z vx vy vz raio massa [wx wy wz]")
    print("(wx wy wz = rotação inicial em rad/s; opcional, padrão 0 0 0)")
    print("Ou apenas ENTER para gerar uma bola aleatória (já girando).")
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
            pos, vel, raio, massa, omega = bola
            print(f"  -> aleatória: pos={np.round(pos, 2)} vel={np.round(vel, 2)} "
                  f"raio={raio:.2f} massa={massa:.2f} giro={np.round(omega, 2)}")
            bolas.append(bola)
            i += 1
            continue

        # Entrada manual: 8 números (sem giro) ou 11 números (com giro)
        partes = linha.split()
        try:
            valores = [float(p) for p in partes]
        except ValueError:
            print("  Use apenas números separados por espaço.")
            continue
        if len(valores) not in (8, 11):
            print("  Informe 8 valores (x y z vx vy vz raio massa) "
                  "ou 11 (com wx wy wz no final).")
            continue

        pos = np.array(valores[0:3])
        vel = np.array(valores[3:6])
        raio, massa = valores[6], valores[7]
        omega = np.array(valores[8:11]) if len(valores) == 11 else np.zeros(3)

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

        bolas.append((pos, vel, raio, massa, omega))
        i += 1

    return bolas


# =============================================================================
# PARTE 2 - FÍSICA
# =============================================================================

def colisoes_com_paredes(pos, vel, omega, raio, massa, meia_caixa, e, mu):
    """Trata colisões das bolas com as 6 paredes, agora com ATRITO.

    Ao bater numa parede:
      1) a componente da velocidade perpendicular à parede é invertida e
         multiplicada por 'e' (restituição);
      2) o ponto da bola que encosta na parede pode estar deslizando
         (por causa da velocidade da bola e/ou da rotação dela). O atrito
         cria um impulso tangencial P, limitado por  mu · (impulso normal),
         que freia o deslizamento e muda a velocidade E a rotação:
             v     += P / m
             omega += (r_contato × P) / I
    """
    for i in range(len(raio)):
        r = raio[i]
        inercia = 0.4 * massa[i] * r ** 2          # esfera maciça: I = 2/5 m r²
        for eixo in range(3):
            for sinal in (-1, 1):                  # -1 = parede negativa, +1 = positiva
                # A bola passou da parede?
                if sinal * pos[i, eixo] <= meia_caixa[eixo] - r:
                    continue
                pos[i, eixo] = sinal * (meia_caixa[eixo] - r)   # recoloca dentro

                n = np.zeros(3)
                n[eixo] = -sinal                   # normal apontando para dentro da caixa
                vel_aproximacao = -np.dot(vel[i], n)
                if vel_aproximacao <= 0:
                    continue                       # já está se afastando da parede

                jn = massa[i] * (1.0 + e) * vel_aproximacao    # impulso normal
                rc = -r * n                        # do centro da bola ao ponto de contato
                vc = vel[i] + np.cross(omega[i], rc)           # velocidade do ponto de contato
                vt = vc - np.dot(vc, n) * n        # parte tangencial (deslizamento)
                vt_mod = np.linalg.norm(vt)

                vel[i] += (jn / massa[i]) * n      # quique na direção normal

                if mu > 0 and vt_mod > 1e-9:
                    t = vt / vt_mod                # direção do deslizamento
                    k = 1.0 / massa[i] + r ** 2 / inercia      # "massa efetiva" tangencial
                    jt = min(mu * jn, vt_mod / k)  # atrito de Coulomb (no máximo cessa o deslizamento)
                    P = -jt * t                    # impulso de atrito sobre a bola
                    vel[i] += P / massa[i]
                    omega[i] += np.cross(rc, P) / inercia


def colisoes_entre_bolas(pos, vel, omega, raio, massa, e, mu):
    """Trata colisões entre todos os pares de esferas, com atrito.

    Para um par (i, j), com n = vetor unitário de i para j:
      - Impulso NORMAL: igual ao da versão sem rotação
            J = (1 + e) * vn / (1/mi + 1/mj)
      - Impulso de ATRITO (tangencial): a velocidade do ponto de contato de
        cada bola é  v + omega × r_contato.  A diferença entre elas, tirando a
        parte normal, é o deslizamento. O atrito age contra ele, limitado por
        mu · J, e o mesmo impulso (com sinais opostos) é aplicado nas duas
        bolas: isso muda as velocidades e as rotações, conservando o momento
        linear e o momento angular total."""
    n_bolas = len(raio)
    inv_massa = 1.0 / massa
    inercia = 0.4 * massa * raio ** 2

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

            if vn > 0:
                # ---- impulso normal ----
                jn = (1.0 + e) * vn / soma_inv
                vel[i] -= jn * inv_massa[i] * n
                vel[j] += jn * inv_massa[j] * n

                # ---- impulso de atrito ----
                if mu > 0:
                    ri = raio[i] * n                  # centro de i -> ponto de contato
                    rj = -raio[j] * n                 # centro de j -> ponto de contato
                    vci = vel[i] + np.cross(omega[i], ri)
                    vcj = vel[j] + np.cross(omega[j], rj)
                    vrel = vcj - vci
                    vt = vrel - np.dot(vrel, n) * n   # deslizamento (tangencial)
                    vt_mod = np.linalg.norm(vt)
                    if vt_mod > 1e-9:
                        t = vt / vt_mod
                        k = soma_inv + raio[i] ** 2 / inercia[i] + raio[j] ** 2 / inercia[j]
                        jt = min(mu * jn, vt_mod / k)
                        P = -jt * t                   # impulso de atrito sobre a bola j
                        vel[j] += P * inv_massa[j]
                        vel[i] -= P * inv_massa[i]
                        omega[j] += np.cross(rj, P) / inercia[j]
                        omega[i] += np.cross(ri, -P) / inercia[i]

            # Correção de posição: separa as bolas que ficaram sobrepostas,
            # empurrando mais a bola mais leve (proporcional a 1/massa)
            sobreposicao = soma_raios - dist
            pos[i] -= n * sobreposicao * inv_massa[i] / soma_inv
            pos[j] += n * sobreposicao * inv_massa[j] / soma_inv


def girar_orientacoes(R, omega, h):
    """Atualiza a orientação de cada bola (matriz de rotação 3x3) girando-a
    em torno do eixo de omega por um ângulo |omega|·h (fórmula de Rodrigues).
    A orientação só serve para DESENHAR a rotação; a física usa omega."""
    for i in range(len(R)):
        modulo = np.linalg.norm(omega[i])
        if modulo < 1e-12:
            continue
        eixo = omega[i] / modulo
        angulo = modulo * h
        K = np.array([[0, -eixo[2], eixo[1]],
                      [eixo[2], 0, -eixo[0]],
                      [-eixo[1], eixo[0], 0]])
        dR = np.identity(3) + np.sin(angulo) * K + (1 - np.cos(angulo)) * (K @ K)
        R[i] = dR @ R[i]


def avancar_simulacao(pos, vel, omega, R, raio, massa, meia_caixa, dt, g, e, mu):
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
        girar_orientacoes(R, omega, h)   # a bola gira com velocidade angular omega
        colisoes_com_paredes(pos, vel, omega, raio, massa, meia_caixa, e, mu)
        colisoes_entre_bolas(pos, vel, omega, raio, massa, e, mu)
        colisoes_com_paredes(pos, vel, omega, raio, massa, meia_caixa, e, mu)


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


def desenhar_circulo_maximo(raio, plano):
    """Desenha um círculo na superfície da esfera (no sistema da própria
    bola). 'plano' diz quais eixos locais formam o círculo: 0 = XY, 1 = XZ,
    2 = YZ. Como o círculo gira junto com a bola, ele mostra a rotação."""
    glBegin(GL_LINE_LOOP)
    for k in range(48):
        a = 2 * math.pi * k / 48
        c, s = raio * math.cos(a), raio * math.sin(a)
        if plano == 0:
            glVertex3f(c, s, 0)
        elif plano == 1:
            glVertex3f(c, 0, s)
        else:
            glVertex3f(0, c, s)
    glEnd()


def desenhar_bolas(quadrica, pos, raio, cores, R):
    """Desenha cada bola na sua posição e com a sua orientação (R).
    Além da esfera colorida, desenha 3 círculos claros e um ponto branco
    fixos na bola: assim dá para ver para onde e com que rapidez ela gira."""
    for i in range(len(raio)):
        glPushMatrix()
        glTranslatef(float(pos[i, 0]), float(pos[i, 1]), float(pos[i, 2]))

        # Aplica a orientação da bola (OpenGL espera a matriz por colunas)
        m = np.identity(4)
        m[:3, :3] = R[i]
        glMultMatrixf(m.T.flatten().astype(np.float32))

        # Esfera colorida
        glColor3f(*cores[i])
        gluSphere(quadrica, float(raio[i]), 32, 32)

        # Marcas (sem iluminação, em cor clara derivada da cor da bola)
        glDisable(GL_LIGHTING)
        clara = [0.55 + 0.45 * c for c in cores[i]]
        glColor3f(*clara)
        glLineWidth(2.0)
        for plano in range(3):
            desenhar_circulo_maximo(float(raio[i]) * 1.004, plano)

        # Ponto branco no "polo" do eixo X local da bola
        glColor3f(1.0, 1.0, 1.0)
        glPushMatrix()
        glTranslatef(float(raio[i]) * 0.99, 0.0, 0.0)
        gluSphere(quadrica, float(raio[i]) * 0.16, 12, 12)
        glPopMatrix()
        glEnable(GL_LIGHTING)

        glPopMatrix()


# =============================================================================
# PARTE 4 - PROGRAMA PRINCIPAL
# =============================================================================

def desenhar_painel_inercia(fonte, cores, inercia, omega, largura_janela,
                            altura_janela, max_linhas=12):
    """Desenha no canto superior esquerdo da janela um painel de texto com o
    momento de inércia (I) de cada bola, a rapidez de giro (|w|) e o momento
    angular de spin (L = I·|w|). Cada linha usa a cor da própria bola.
    Mostra no máximo 'max_linhas' bolas para o painel não cobrir a tela."""
    # --- prepara um desenho 2D: projeção ortográfica em pixels ---
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, largura_janela, 0, altura_janela, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)             # o painel fica sempre por cima
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)

    # --- monta as linhas de texto: (texto, cor RGB de 0 a 255) ---
    linhas = [("Momento de inércia  I = 2/5·m·r²", (225, 225, 225))]
    for i in range(min(len(inercia), max_linhas)):
        w = float(np.linalg.norm(omega[i]))
        texto = f"Bola {i + 1:>2}  I={inercia[i]:<9.4g} |w|={w:<7.3g} L={inercia[i] * w:.4g}"
        cor = tuple(int(255 * c) for c in cores[i])
        linhas.append((texto, cor))
    if len(inercia) > max_linhas:
        linhas.append((f"... (+{len(inercia) - max_linhas} bolas)", (170, 170, 170)))

    # --- desenha cada linha: texto -> imagem -> glDrawPixels ---
    altura_linha = fonte.get_linesize()
    y = altura_janela - 8 - altura_linha
    for texto, cor in linhas:
        superficie = fonte.render(texto, True, cor)
        dados = pygame.image.tostring(superficie, "RGBA", True)  # True = inverte (origem embaixo)
        glRasterPos2i(10, y)
        glDrawPixels(superficie.get_width(), superficie.get_height(),
                     GL_RGBA, GL_UNSIGNED_BYTE, dados)
        y -= altura_linha

    # --- restaura o estado 3D ---
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()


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
    mu = ler_float("Coeficiente de atrito (0 = sem atrito, as bolas não ganham giro "
                   "ao colidir) [0.3]: ", 0.3)
    mu = max(mu, 0.0)

    n = ler_int("Número de bolas (N): ", minimo=1)
    lista = ler_bolas(n, meia_caixa)

    # ---- Converte a lista de bolas em arrays numpy (cálculo mais rápido) ----
    pos = np.array([b[0] for b in lista], dtype=float)
    vel = np.array([b[1] for b in lista], dtype=float)
    raio = np.array([b[2] for b in lista], dtype=float)
    massa = np.array([b[3] for b in lista], dtype=float)
    omega = np.array([b[4] for b in lista], dtype=float)   # velocidade angular (rad/s)
    R = np.array([np.identity(3) for _ in range(n)])       # orientação de cada bola
    inercia = 0.4 * massa * raio ** 2     # momento de inércia de cada bola: I = 2/5 m r²
    mostrar_momentos_de_inercia(massa, raio, omega)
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
    pygame.display.set_caption("Simulador de Colisões 3D com Rotação")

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
    fonte = pygame.font.SysFont("consolas", 16)   # fonte do painel de texto
    mostrar_painel = True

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
                elif evento.key == K_h:
                    mostrar_painel = not mostrar_painel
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
            avancar_simulacao(pos, vel, omega, R, raio, massa, meia_caixa, dt, g, e, mu)
            # Corrige o pequeno erro numérico acumulado nas matrizes de rotação
            # (força cada R a continuar sendo uma rotação perfeita)
            for i in range(n):
                u, _, vt = np.linalg.svd(R[i])
                R[i] = u @ vt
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
        desenhar_bolas(quadrica, pos, raio, cores, R)
        if mostrar_painel:
            desenhar_painel_inercia(fonte, cores, inercia, omega,
                                    largura_janela, altura_janela)
        pygame.display.flip()             # mostra o quadro na tela

        # -- Mostra energia cinética e momento no título da janela --
        contador_quadros += 1
        if contador_quadros % 10 == 0:
            # Energia cinética de translação + energia cinética de rotação
            e_trans = 0.5 * np.sum(massa * np.sum(vel ** 2, axis=1))
            e_rot = 0.5 * np.sum(inercia * np.sum(omega ** 2, axis=1))
            energia = e_trans + e_rot
            p_total = np.linalg.norm(np.sum(massa[:, None] * vel, axis=0))
            estado = "PAUSADO | " if pausado else ""
            pygame.display.set_caption(
                f"{estado}Ec = {energia:.1f} (rot {e_rot:.1f}) | |p| = {p_total:.1f} | "
                f"tempo x{escala_tempo:.2f} | FPS {relogio.get_fps():.0f}")

    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado pelo usuário.")
        pygame.quit()
        sys.exit(0)
