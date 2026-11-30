# Simulador de Colisões 3D

Projeto desenvolvido para a disciplina de **Física** do professor **Barreto**, pelo aluno **Bruno Ken Hashimoto**, estudante do **1º semestre de Engenharia da Computação da UTFPR**.

O projeto apresenta uma simulação tridimensional de esferas confinadas em uma caixa. O usuário define as dimensões do ambiente, a gravidade, o coeficiente de restituição e os parâmetros de cada esfera. A aplicação renderiza o movimento em tempo real e permite controlar a câmera e o andamento da simulação.

## Funcionalidades

- Movimento tridimensional com gravidade configurável
- Colisões entre esferas
- Colisões das esferas com as seis paredes da caixa
- Coeficiente de restituição ajustável
- Geração automática de esferas válidas
- Visualização em três dimensões com câmera giratória e zoom
- Rastros opcionais que mostram a trajetória das esferas
- Controle da velocidade do tempo e pausa da simulação
- Visualização de energia cinética, momento linear e FPS
- Versão adicional com rotação das esferas e atrito

## Versões disponíveis

### Versão principal

Arquivo: [`simulador_colisoes_3d (1).py`](simulador_colisoes_3d%20(1).py)

Esta versão simula colisões lineares sem considerar a rotação das esferas.

### Versão com rotação

Arquivo: [`simulador_colisoes_3d_rotacao.py`](simulador_colisoes_3d_rotacao.py)

Esta versão inclui:

- velocidade angular inicial das esferas;
- momento de inércia de esferas sólidas;
- atrito em colisões com outras esferas e paredes;
- efeito de giro provocado pelo deslizamento;
- painel com momento de inércia e momento angular;
- visualização da orientação das esferas.

## Conceitos físicos

Na versão principal, o impulso normal entre duas esferas é aplicado de modo que a quantidade de movimento seja conservada:

```text
J = (1 + e) × |vn| / (1/m1 + 1/m2)
```

O parâmetro `e` representa o coeficiente de restituição:

- `e = 1`: colisão elástica
- `0 < e < 1`: colisão parcialmente inelástica
- `e = 0`: colisão totalmente inelástica

Para `e = 1`, a energia cinética também é conservada nas colisões ideais entre esferas. A versão com rotação utiliza a fórmula do momento de inércia de uma esfera sólida:

```text
I = 2/5 × m × r²
```

O atrito superficial gera um impulso tangencial, alterando simultaneamente a velocidade linear e a velocidade angular das esferas.

## Requisitos

- Python 3
- Pygame
- PyOpenGL
- NumPy

## Instalação

No Windows, abra o terminal na pasta do projeto e execute:

```powershell
python -m pip install pygame PyOpenGL numpy
```

## Como executar

Versão principal:

```powershell
python "simulador_colisoes_3d (1).py"
```

Versão com rotação:

```powershell
python simulador_colisoes_3d_rotacao.py
```

Ao iniciar, o programa solicitará no terminal as dimensões da caixa, a gravidade, o coeficiente de restituição e o número de esferas. Pressionar Enter em cada parâmetro usa o valor padrão.

## Configuração das esferas

Após informar o número de esferas, entre com os seguintes valores separados por espaços:

```text
x y z vx vy vz raio massa
```

Exemplo:

```text
-100 200 0 50 0 20 20 100
```

Pressionar Enter sem informar valores gera uma esfera aleatória que não sobrepõe as esferas já criadas.

Na versão com rotação, a velocidade angular pode ser informada opcionalmente:

```text
x y z vx vy vz raio massa wx wy wz
```

Se `wx wy wz` forem omitidos, a esfera começa sem rotação.

## Controles

| Tecla ou ação | Função |
|---|---|
| Arrastar o botão esquerdo | Girar a câmera |
| Roda do mouse | Aproximar ou afastar |
| `C` | Alternar para a vista de cima |
| `F` | Retornar à vista de frente |
| `Espaço` | Pausar ou continuar |
| `T` | Mostrar ou ocultar os rastros |
| `H` | Mostrar ou ocultar o painel de inércia — versão com rotação |
| `Seta para cima` | Aumentar a velocidade do tempo |
| `Seta para baixo` | Diminuir a velocidade do tempo |
| `Esc` | Encerrar o programa |

## Estrutura do projeto

```text
README.md
simulador_colisoes_3d (1).py
simulador_colisoes_3d_rotacao.py
```

## Observações

Todas as dimensões, posições, velocidades e massas devem usar unidades coerentes entre si. As unidades físicas podem ser ajustadas pelo usuário, desde que sejam mantidas a mesma escala em toda a simulação. Para rodar no terminal, use a versão 3.13 do python.
