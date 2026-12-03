#!/usr/bin/env python3
"""Gera site/data/monumentos.json: as maquetes 3D do globo (blocos próprios, sem modelos de terceiros).

Cada monumento é uma lista de peças erguidas (fill-extrusion). Medidas em "unidades de tela"
(≈ 2 px no zoom 3 do MapLibre); x para leste, y para norte, a partir do ponto lat/lon.
A câmera olha do sul para o norte, então a frente de cada maquete fica virada para y negativo.

Formas (lidas por ferramentas/motor_globo.js):
  r   = retângulo [x, y, largura, profundidade, base, topo, cor]
  c   = cilindro [x, y, raio, base, topo, cor, lados]
  o   = octógono [x, y, lado, chanfro, base, topo, cor]
  e   = estrela [x, y, raio externo, raio interno, pontas, base, topo, cor]
  p   = polígono [aneis, base, topo, cor] (primeiro anel = contorno; os outros são furos)
  a   = anel elíptico [x, y, rx, ry, rx interno, ry interno, base, topo, cor, lados(, ângulo inicial, ângulo final)]
  deg = pirâmide em degraus [x, y, lado, degraus, altura, cor, cor alternada, base]

Campos de cada monumento: id, pais, estado (Brasil), nivel ("estado" = só aparece com o estado
selecionado), prio (1 = mais conhecido; ganha quando duas maquetes vizinhas encavalariam),
escala (opcional), lat, lon, nome_pt/en, lugar_pt/en, pecas.

Critério da lista: uma referência conhecida por país (desde a mudança 79, todos os 197 países soberanos têm uma;
os territórios sem soberania ficam sem) e, no Brasil, uma por estado.
Rode: python3 ferramentas/gerar_monumentos.py
"""
import json
import math
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGUA, GRAMA, MATA, AREIA, PRACA = "#77aad4", "#7ea468", "#5f8a4e", "#e3cf9e", "#b9b4aa"


def n(v):
    return round(v, 2)


# ---------- formas básicas ----------
def R(x, y, w, d, b, t, c): return ["r", n(x), n(y), n(w), n(d), n(b), n(t), c]
def C(x, y, r, b, t, c, lados=10): return ["c", n(x), n(y), n(r), n(b), n(t), c, lados]
def O(x, y, l, ch, b, t, c): return ["o", n(x), n(y), n(l), n(ch), n(b), n(t), c]
def E(x, y, r1, r2, k, b, t, c): return ["e", n(x), n(y), n(r1), n(r2), k, n(b), n(t), c]
def DEG(x, y, l, k, h, c, c2=None, b=0): return ["deg", n(x), n(y), n(l), k, n(h), c, c2 or c, n(b)]
def P(aneis, b, t, c): return ["p", [[[n(px), n(py)] for px, py in a] for a in aneis], n(b), n(t), c]


def A(x, y, rx, ry, ix, iy, b, t, c, lados=24, a0=None, a1=None):
    p = ["a", n(x), n(y), n(rx), n(ry), n(ix), n(iy), n(b), n(t), c, lados]
    return p + [a0, a1] if a0 is not None else p


def ret_girado(x, y, w, d, ang, cx=None, cy=None):
    """Retângulo de largura w (no eixo girado) e profundidade d, girado ang graus em torno de (x, y)."""
    g = math.radians(ang)
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = sx * w / 2, sy * d / 2
        pts.append((x + px * math.cos(g) - py * math.sin(g), y + px * math.sin(g) + py * math.cos(g)))
    return pts


def braco(cx, cy, comp, larg, ang):
    """Retângulo que sai do centro (cx, cy) na direção ang, com comprimento comp."""
    g = math.radians(ang)
    mx, my = cx + math.cos(g) * comp / 2, cy + math.sin(g) * comp / 2
    return ret_girado(mx, my, comp, larg, ang)


def cor_de(cores, i, k):
    if isinstance(cores, str):
        return cores
    return cores[min(len(cores) - 1, int(i * len(cores) / k))]


# ---------- moldes ----------
def cone(x, y, r0, r1, b, t, cores, k=5, lados=10):
    """Pilha de cilindros afinando de r0 para r1 (torres, morros, agulhas)."""
    h = (t - b) / k
    return [C(x, y, r0 + (r1 - r0) * i / max(1, k - 1), b + i * h, b + (i + 1) * h, cor_de(cores, i, k), lados) for i in range(k)]


def torre(x, y, w0, w1, b, t, cores, k=4, d0=None, d1=None):
    """Pilha de blocos afinando (de w0 x d0 para w1 x d1)."""
    d0 = w0 if d0 is None else d0
    d1 = w1 if d1 is None else d1
    h = (t - b) / k
    return [R(x, y, w0 + (w1 - w0) * i / max(1, k - 1), d0 + (d1 - d0) * i / max(1, k - 1), b + i * h, b + (i + 1) * h, cor_de(cores, i, k)) for i in range(k)]


def cupula(x, y, r, b, h, cores, k=4, lados=12):
    """Cúpula: degraus que seguem a curva de uma meia esfera."""
    return [C(x, y, r * math.sqrt(max(0.0, 1 - (i / k) ** 2)), b + h * i / k, b + h * (i + 1) / k, cor_de(cores, i, k), lados) for i in range(k)]


def esfera(x, y, r, zc, cor, k=5, lados=10):
    out = []
    for i in range(k):
        u = -1 + (2 * i + 1) / k
        out.append(C(x, y, r * math.sqrt(max(0.05, 1 - u * u)), zc - r + 2 * r * i / k, zc - r + 2 * r * (i + 1) / k, cor, lados))
    return out


def cebola(x, y, r, b, h, cor, lados=8):
    """Cúpula em bulbo (cebola) com ponta."""
    perfil = [0.75, 1.0, 0.95, 0.7, 0.4, 0.15]
    passo = h / len(perfil)
    return [C(x, y, r * f, b + i * passo, b + (i + 1) * passo, cor, lados) for i, f in enumerate(perfil)]


def montanha(x, y, r0, h, cores, k=8, deriva=(0.0, 0.0), lados=11, achatar=0.12):
    """Montanha em camadas, com o cume deslocado por 'deriva' (por camada)."""
    out = []
    for i in range(k):
        f = 1 - i / k
        r = r0 * (achatar + (1 - achatar) * f)
        out.append(C(x + deriva[0] * i, y + deriva[1] * i, r, h * i / k, h * (i + 1) / k, cor_de(cores, i, k), lados))
    return out


def colunas(pontos, raio, b, t, cor):
    return [C(px, py, raio, b, t, cor, 6) for px, py in pontos]


# ---------- primeiro lote (25/11/2026, desenhado à mão) ----------
ORIGINAIS = [
    {"id": "cristo-redentor", "pais": "BR", "estado": "BR-RJ", "lat": -22.9519, "lon": -43.2105, "nome_pt": "Cristo Redentor", "nome_en": "Christ the Redeemer", "lugar_pt": "Rio de Janeiro, Brasil", "lugar_en": "Rio de Janeiro, Brazil", "pecas": [["c", 0, 0, 6, 0, 3, "#5f8a4e", 10], ["c", -0.3, 0.2, 4.2, 3, 6, "#6f9a58", 9], ["c", -0.2, 0.1, 2.4, 6, 8.5, "#8e8a7e", 8], ["r", 0, 0, 2.8, 2.8, 8.5, 11, "#d3cdc1"], ["r", 0, 0, 2.6, 2.1, 11, 18, "#efebe2"], ["r", 0, 0, 2.2, 1.8, 18, 22.6, "#efebe2"], ["r", 0, 0, 13, 1.8, 20.2, 22.2, "#efebe2"], ["r", 0, 0, 1.5, 1.5, 22.6, 24.8, "#efebe2"]], "prio": 1},
    {"id": "masp", "pais": "BR", "estado": "BR-SP", "nivel": "estado", "lat": -23.5614, "lon": -46.6559, "nome_pt": "MASP", "nome_en": "MASP (São Paulo Museum of Art)", "lugar_pt": "São Paulo, Brasil", "lugar_en": "São Paulo, Brazil", "pecas": [["r", 0, 0, 23.5, 11.5, 0, 0.5, "#bdb8ad"], ["r", -10, -4.2, 1.6, 1.6, 0.5, 10.6, "#c62a22"], ["r", 10, -4.2, 1.6, 1.6, 0.5, 10.6, "#c62a22"], ["r", -10, 4.2, 1.6, 1.6, 0.5, 10.6, "#c62a22"], ["r", 10, 4.2, 1.6, 1.6, 0.5, 10.6, "#c62a22"], ["r", 0, 0, 19, 7, 4.4, 9.2, "#4f545c"], ["r", 0, 0, 19, 7, 9.2, 9.6, "#a3a6aa"], ["r", 0, -4.2, 21.6, 1.6, 3.4, 4.4, "#c62a22"], ["r", 0, 4.2, 21.6, 1.6, 3.4, 4.4, "#c62a22"], ["r", 0, -4.2, 21.6, 1.6, 9, 10.6, "#c62a22"], ["r", 0, 4.2, 21.6, 1.6, 9, 10.6, "#c62a22"]], "prio": 1},
    {"id": "torre-eiffel", "pais": "FR", "lat": 48.8584, "lon": 2.2945, "nome_pt": "Torre Eiffel", "nome_en": "Eiffel Tower", "lugar_pt": "Paris, França", "lugar_en": "Paris, France", "pecas": [["r", 0, 0, 16, 13, 0, 0.4, "#86a866"], ["r", -3.6, -3.6, 2.4, 2.4, 0.4, 6, "#8b6b4f"], ["r", 3.6, -3.6, 2.4, 2.4, 0.4, 6, "#8b6b4f"], ["r", -3.6, 3.6, 2.4, 2.4, 0.4, 6, "#8b6b4f"], ["r", 3.6, 3.6, 2.4, 2.4, 0.4, 6, "#8b6b4f"], ["r", 0, 0, 9.6, 9.6, 6, 7.3, "#7a5c44"], ["r", -2.4, -2.4, 1.6, 1.6, 7.3, 13, "#8b6b4f"], ["r", 2.4, -2.4, 1.6, 1.6, 7.3, 13, "#8b6b4f"], ["r", -2.4, 2.4, 1.6, 1.6, 7.3, 13, "#8b6b4f"], ["r", 2.4, 2.4, 1.6, 1.6, 7.3, 13, "#8b6b4f"], ["r", 0, 0, 6.2, 6.2, 13, 14, "#7a5c44"], ["r", 0, 0, 3.6, 3.6, 14, 19, "#8b6b4f"], ["r", 0, 0, 2.6, 2.6, 19, 24, "#8b6b4f"], ["r", 0, 0, 1.8, 1.8, 24, 29, "#8b6b4f"], ["r", 0, 0, 1.2, 1.2, 29, 32, "#8b6b4f"], ["r", 0, 0, 1.7, 1.7, 32, 33, "#7a5c44"], ["r", 0, 0, 0.5, 0.5, 33, 36, "#6a4f3d"]], "prio": 1},
    {"id": "piramides-gize", "pais": "EG", "lat": 29.9792, "lon": 31.1342, "nome_pt": "Pirâmides de Gizé", "nome_en": "Pyramids of Giza", "lugar_pt": "Gizé, Egito", "lugar_en": "Giza, Egypt", "pecas": [["r", -3, -3, 31, 27, 0, 0.3, "#ecdcb2"], ["deg", 4, 4, 14, 7, 10, "#d9b878", "#c4a062", 0.3], ["deg", -4, -4, 13, 7, 9.6, "#d4b273", "#bf9b5c", 0.3], ["deg", -10.5, -10.5, 7, 5, 5, "#d9b878", "#c4a062", 0.3], ["r", 6, -9, 1.4, 4, 0.3, 2, "#c9a466"], ["r", 6, -7.4, 1.3, 1.3, 2, 2.9, "#c9a466"]], "prio": 1},
    {"id": "estatua-liberdade", "pais": "US", "lat": 40.6892, "lon": -74.0445, "nome_pt": "Estátua da Liberdade", "nome_en": "Statue of Liberty", "lugar_pt": "Nova York, Estados Unidos", "lugar_en": "New York, United States", "pecas": [["c", 0, 0, 9, 0, 0.6, "#79a05f", 10], ["e", 0, 0, 6.6, 4.6, 11, 0.6, 2.4, "#c8bfae"], ["r", 0, 0, 3.6, 3.6, 2.4, 6, "#b9ae99"], ["r", 0, 0, 3, 3, 6, 9.5, "#c4b9a4"], ["r", 0, 0, 2.4, 2, 9.5, 14, "#6fb59f"], ["r", 0, 0, 2, 1.7, 14, 17.5, "#6fb59f"], ["r", 0, 0, 2.5, 1.6, 17.5, 18.6, "#6fb59f"], ["r", 0, 0, 1.1, 1.1, 18.6, 20.2, "#6fb59f"], ["e", 0, 0, 1.3, 0.6, 7, 19.8, 20.7, "#6fb59f"], ["r", -1.1, 0, 0.7, 0.7, 17.5, 23.5, "#6fb59f"], ["r", -1.1, 0, 1.2, 1.2, 23.5, 24.3, "#6fb59f"], ["c", -1.1, 0, 0.55, 24.3, 25.8, "#f0b93a", 6], ["r", 1.35, 0.2, 0.6, 1.1, 13, 16, "#62a691"]], "prio": 1},
    {"id": "big-ben", "pais": "GB", "lat": 51.5007, "lon": -0.1246, "nome_pt": "Big Ben e Parlamento", "nome_en": "Big Ben and Parliament", "lugar_pt": "Londres, Reino Unido", "lugar_en": "London, United Kingdom", "pecas": [["r", -1, -4.6, 26, 3.2, 0, 0.25, "#7fa9c9"], ["r", -2.5, 0, 13, 4.4, 0, 5, "#c4a873"], ["r", -2.5, 0, 12, 3.4, 5, 6.2, "#8f918c"], ["r", -9.6, 0, 3.4, 3.4, 0, 13, "#c4a873"], ["r", -9.6, 0, 2.6, 2.6, 13, 14.6, "#c4a873"], ["r", 6, 0, 2.8, 2.8, 0, 17, "#cdb27e"], ["r", 6, 0, 3.4, 3.4, 17, 20.6, "#dcc493"], ["r", 6, 0, 2.8, 2.8, 20.6, 23, "#cdb27e"], ["r", 6, 0, 2, 2, 23, 25.5, "#3f4b55"], ["r", 6, 0, 1.2, 1.2, 25.5, 28, "#3f4b55"], ["r", 6, 0, 0.5, 0.5, 28, 30, "#c9a24a"]], "prio": 1},
    {"id": "kremlin", "pais": "RU", "lat": 55.7525, "lon": 37.6231, "nome_pt": "Kremlin e Catedral de São Basílio", "nome_en": "Kremlin and St Basil's Cathedral", "lugar_pt": "Moscou, Rússia", "lugar_en": "Moscow, Russia", "pecas": [["r", 0, -4, 24, 9, 0, 0.3, "#9a8f86"], ["r", 0, 1.6, 26, 1.4, 0, 4.2, "#b0392c"], ["r", -3, 1.6, 3.8, 3.8, 0, 9, "#b23a2e"], ["r", -3, 1.6, 3.2, 3.2, 9, 10.2, "#bd4536"], ["r", -3, 1.6, 3.2, 3.2, 10.2, 11.6, "#e8dfcc"], ["r", -3, 1.6, 2.6, 2.6, 11.6, 13.6, "#bd4536"], ["r", -3, 1.6, 1.8, 1.8, 13.6, 16.5, "#3f7a55"], ["r", -3, 1.6, 1, 1, 16.5, 19, "#3f7a55"], ["r", -3, 1.6, 0.5, 0.5, 19, 19.6, "#d9b44a"], ["e", -3, 1.6, 0.9, 0.4, 5, 19.6, 21, "#e0262b"], ["r", 7, -5, 6, 6, 0.3, 3.2, "#b5493b"], ["c", 7, -5, 1.4, 3.2, 8, "#c8553f", 8], ["c", 7, -5, 0.9, 8, 10.5, "#d9b44a", 8], ["c", 7, -5, 0.3, 10.5, 11.6, "#d9b44a", 6], ["c", 5, -7, 0.9, 3.2, 5.4, "#c8553f", 8], ["c", 5, -7, 1.2, 5.4, 6.6, "#3a8f5d", 8], ["c", 5, -7, 0.6, 6.6, 7.4, "#3a8f5d", 6], ["c", 9, -7, 0.9, 3.2, 5.4, "#c8553f", 8], ["c", 9, -7, 1.2, 5.4, 6.6, "#d8a531", 8], ["c", 9, -7, 0.6, 6.6, 7.4, "#d8a531", 6], ["c", 5, -3, 0.9, 3.2, 5.4, "#c8553f", 8], ["c", 5, -3, 1.2, 5.4, 6.6, "#2f6fb3", 8], ["c", 5, -3, 0.6, 6.6, 7.4, "#2f6fb3", 6], ["c", 9, -3, 0.9, 3.2, 5.4, "#c8553f", 8], ["c", 9, -3, 1.2, 5.4, 6.6, "#d0463a", 8], ["c", 9, -3, 0.6, 6.6, 7.4, "#e9e2d2", 6]], "prio": 1},
    {"id": "taj-mahal", "pais": "IN", "lat": 27.1751, "lon": 78.0421, "nome_pt": "Taj Mahal", "nome_en": "Taj Mahal", "lugar_pt": "Agra, Índia", "lugar_en": "Agra, India", "pecas": [["r", 0, -6, 20, 26, 0, 0.3, "#7ea468"], ["r", 0, -11, 1.6, 11, 0, 0.45, "#77aad4"], ["r", 0, 4, 17, 17, 0.3, 1.8, "#e9e3d6"], ["o", 0, 4, 9.4, 2.4, 1.8, 8.4, "#f5f2ec"], ["r", 0, -0.85, 3.2, 0.4, 2, 7.6, "#ddd6c8"], ["c", -2.9, 1.1, 1, 8.4, 10, "#f2efe8", 8], ["c", 2.9, 1.1, 1, 8.4, 10, "#f2efe8", 8], ["c", -2.9, 6.9, 1, 8.4, 10, "#f2efe8", 8], ["c", 2.9, 6.9, 1, 8.4, 10, "#f2efe8", 8], ["c", 0, 4, 2.9, 8.4, 9.8, "#f2efe8", 12], ["c", 0, 4, 3.3, 9.8, 11.4, "#f7f4ef", 12], ["c", 0, 4, 3, 11.4, 12.6, "#f7f4ef", 12], ["c", 0, 4, 2.3, 12.6, 13.6, "#f7f4ef", 12], ["c", 0, 4, 1.3, 13.6, 14.4, "#f7f4ef", 10], ["c", 0, 4, 0.3, 14.4, 16.2, "#d4ac4a", 6], ["c", -7.5, -3.5, 0.65, 1.8, 12.4, "#f1ede4", 8], ["c", 7.5, -3.5, 0.65, 1.8, 12.4, "#f1ede4", 8], ["c", -7.5, 11.5, 0.65, 1.8, 12.4, "#f1ede4", 8], ["c", 7.5, 11.5, 0.65, 1.8, 12.4, "#f1ede4", 8], ["c", -7.5, -3.5, 0.95, 12.4, 13.2, "#f1ede4", 8], ["c", 7.5, -3.5, 0.95, 12.4, 13.2, "#f1ede4", 8], ["c", -7.5, 11.5, 0.95, 12.4, 13.2, "#f1ede4", 8], ["c", 7.5, 11.5, 0.95, 12.4, 13.2, "#f1ede4", 8]], "prio": 1},
]

# ---------- referências dos países ----------
def paises():
    M = []

    def add(id_, pais, lat, lon, nome_pt, nome_en, lugar_pt, lugar_en, pecas, prio=3, escala=None):
        m = {"id": id_, "pais": pais, "prio": prio, "lat": lat, "lon": lon, "nome_pt": nome_pt, "nome_en": nome_en,
             "lugar_pt": lugar_pt, "lugar_en": lugar_en, "pecas": pecas}
        if escala:
            m["escala"] = escala
        M.append(m)

    # Américas
    add("cn-tower", "CA", 43.6426, -79.3871, "CN Tower", "CN Tower", "Toronto, Canadá", "Toronto, Canada", [
        R(0, 0, 10, 8, 0, 0.3, PRACA), C(0, 0, 2.2, 0.3, 3, "#b9b6ae", 6), C(0, 0, 1.4, 3, 22, "#cfccc4", 6), C(0, 0, 1.1, 22, 27, "#cfccc4", 6),
        C(0, 0, 3, 27, 28.6, "#8c8a85", 12), C(0, 0, 3.4, 28.6, 29.6, "#dedbd3", 12), C(0, 0, 2.6, 29.6, 31, "#5d6a75", 12),
        C(0, 0, 0.8, 31, 36, "#cfccc4", 6), C(0, 0, 1.4, 36, 37, "#dedbd3", 8), C(0, 0, 0.35, 37, 44, "#dedbd3", 6), C(0, 0, 0.3, 44, 46, "#d9534f", 6)], prio=2)
    escada = [R(0, -8.7 + i * 0.72, 3, 0.8, 0, (i + 1) * 1.1, "#d6cbb0") for i in range(9)]
    add("chichen-itza", "MX", 20.6843, -88.5678, "Chichén Itzá (El Castillo)", "Chichén Itzá (El Castillo)", "Iucatã, México", "Yucatán, Mexico", [
        R(0, 0, 24, 24, 0, 0.25, GRAMA), DEG(0, 0, 18, 9, 10, "#cbbd9c", "#bfb08d", 0.25), *escada,
        R(0, 0, 5, 5, 10.2, 13, "#c2b391"), R(0, 0, 5.6, 5.6, 13, 13.6, "#b5a684")], prio=2)
    add("obelisco-buenos-aires", "AR", -34.6037, -58.3816, "Obelisco", "Obelisk", "Buenos Aires, Argentina", "Buenos Aires, Argentina", [
        R(0, 0, 10, 10, 0, 0.3, "#9ea39e"), *torre(0, 0, 2.6, 1.7, 0.3, 26, "#efede6", k=4), R(0, 0, 1.1, 1.1, 26, 27, "#efede6"), R(0, 0, 0.5, 0.5, 27, 28, "#efede6")])
    moais = []
    for x in (-9, -6, -3, 0, 3, 6, 9):
        moais += [R(x, 0, 1.8, 1.4, 1.2, 7, "#6c6259"), R(x, 0.1, 1.6, 1.6, 7, 9.5, "#6c6259"), R(x, -0.6, 1.6, 0.6, 8.6, 9.2, "#5f564e"), R(x, -0.9, 0.5, 0.4, 7.6, 8.6, "#5f564e")]
    add("moais", "CL", -27.1258, -109.2769, "Moais (Ahu Tongariki)", "Moai (Ahu Tongariki)", "Ilha de Páscoa, Chile", "Easter Island, Chile", [
        R(0, -2, 26, 9, 0, 0.25, GRAMA), R(0, 0, 22, 3.5, 0.25, 1.2, "#7d776d"), *moais])
    add("machu-picchu", "PE", -13.1631, -72.5450, "Machu Picchu", "Machu Picchu", "Cusco, Peru", "Cusco, Peru", [
        R(-2, -2, 18, 12, 0, 1.5, "#6f9a58"), R(-2, -1, 15, 9, 1.5, 3, "#78a35f"), R(-2, 0, 11, 6, 3, 4.5, "#82ac66"),
        R(-4, 0, 2, 1.5, 4.5, 6, "#9c968a"), R(-1, 0.5, 2.5, 1.5, 4.5, 6, "#9c968a"), R(1.5, -0.5, 1.5, 1.5, 4.5, 6, "#9c968a"),
        *montanha(0, 9, 5, 17, ["#5f8a4e", "#5f8a4e", "#5f8a4e", "#56804a", "#56804a", "#7a7a6e"], k=6, lados=9)], prio=2)
    add("capitolio-havana", "CU", 23.1352, -82.3596, "Capitólio", "Capitolio", "Havana, Cuba", "Havana, Cuba", [
        R(0, 0, 22, 5, 0, 4.5, "#ddd6c4"), R(0, 0, 21, 4, 4.5, 5, "#cfc8b5"), R(0, -3.1, 6, 1.4, 0, 5.5, "#e6e0d0"),
        C(0, 0, 3.2, 5, 7.5, "#d8d2c2", 12), C(0, 0, 2.6, 7.5, 9, "#e6e0d0", 12), *cupula(0, 0, 2.6, 9, 4.5, "#e9e4d6"),
        C(0, 0, 0.7, 13.5, 15.5, "#e6e0d0", 8), C(0, 0, 0.3, 15.5, 16.5, "#d4b04a", 6)])
    add("mitad-del-mundo", "EC", -0.0022, -78.4558, "Monumento à Metade do Mundo", "Middle of the World Monument", "Quito, Equador", "Quito, Ecuador", [
        R(0, 0, 16, 16, 0, 0.3, PRACA), R(0, 0, 16, 0.4, 0.3, 0.4, "#e9c03a"),
        R(0, 0, 4.6, 4.6, 0.3, 4, "#c9b68f"), R(0, 0, 4, 4, 4, 8, "#c9b68f"), R(0, 0, 3.4, 3.4, 8, 12, "#c9b68f"), *esfera(0, 0, 2, 14, "#c8a24a")])
    add("tikal", "GT", 17.2221, -89.6237, "Tikal (Templo I)", "Tikal (Temple I)", "Petén, Guatemala", "Petén, Guatemala", [
        R(0, 0, 16, 14, 0, 0.3, "#4f7d45"), C(-6, 4, 1.5, 0.3, 2.5, "#3f6e3a", 7), C(6, 3.5, 1.7, 0.3, 2.8, "#3f6e3a", 7), C(-5.5, -4.5, 1.3, 0.3, 2.2, "#3f6e3a", 7),
        DEG(0, 0, 9, 9, 13, "#bfb6a2", "#b3aa96", 0.3), R(0, -3.6, 2.4, 1.8, 0.3, 10, "#c7bea9"),
        R(0, 0.8, 3.2, 2.6, 13.3, 16, "#b3aa96"), R(0, 1.2, 2.6, 1, 16, 19.5, "#a89f8b")])

    # Europa
    add("coliseu", "IT", 41.8902, 12.4922, "Coliseu", "Colosseum", "Roma, Itália", "Rome, Italy", [
        A(0, 0, 5, 3.8, 0, 0, 0, 0.6, "#bfa47a", 24), A(0, 0, 9, 7.5, 5, 3.8, 0, 2.2, "#cdb48a", 28), A(0, 0, 9, 7.5, 5.2, 4, 2.2, 4.3, "#d6bd93", 28),
        A(0, 0, 9, 7.5, 5.4, 4.2, 4.3, 6.4, "#cdb48a", 28), A(0, 0, 9, 7.5, 5.6, 4.4, 6.4, 8.6, "#c4aa7f", 28, 15, 200)], prio=1)
    torres_sf = []
    for x in (-3, -1, 1, 3):
        torres_sf += cone(x, -3.3, 0.8, 0.25, 6, 18, "#c9b691", k=4, lados=8) + cone(x, 3.3, 0.8, 0.25, 6, 17, "#c4b08b", k=4, lados=8)
    add("sagrada-familia", "ES", 41.4036, 2.1744, "Sagrada Família", "Sagrada Família", "Barcelona, Espanha", "Barcelona, Spain", [
        R(0, 0, 12, 8, 0, 0.3, PRACA), R(0, 0, 10, 6, 0.3, 6, "#c7b48f"), R(0, 0, 9, 4, 6, 8, "#bfa984"), *torres_sf,
        *cone(0, 1.8, 1.1, 0.3, 8, 22, "#cdbc98", k=5, lados=10), *cone(0, 0, 1.6, 0.3, 8, 26, "#d2c29f", k=6, lados=10), C(0, 0, 0.5, 26, 27, "#ece7da", 8)], prio=1)
    add("portao-brandemburgo", "DE", 52.5163, 13.3777, "Portão de Brandemburgo", "Brandenburg Gate", "Berlim, Alemanha", "Berlin, Germany", [
        R(0, 0, 22, 8, 0, 0.3, PRACA), R(0, 0, 16, 4.5, 0.3, 0.7, "#bcb3a0"),
        *[R(x, 0, 1.1, 3.4, 0.7, 6.4, "#d7ccb2") for x in (-6.25, -3.75, -1.25, 1.25, 3.75, 6.25)],
        R(0, 0, 16, 4, 6.4, 8, "#d0c5ab"), R(0, 0, 8, 3.4, 8, 9.5, "#cbbfa4"),
        R(-9.5, 0, 3, 4, 0.3, 5, "#d0c5ab"), R(9.5, 0, 3, 4, 0.3, 5, "#d0c5ab"),
        R(0, 0, 2.6, 1.6, 9.5, 10.8, "#5e8a73"), C(0, 0.3, 0.4, 10.8, 12.4, "#5e8a73", 6)], prio=1)
    add("torre-de-belem", "PT", 38.6916, -9.2160, "Torre de Belém", "Belém Tower", "Lisboa, Portugal", "Lisbon, Portugal", [
        R(0, -3, 16, 12, 0, 0.25, AGUA), O(0, -2.5, 8, 2, 0.25, 4, "#e3dccb"), R(0, 2, 4.2, 4.2, 0.25, 13, "#e8e1d0"),
        R(0, 2, 4.6, 4.6, 13, 14, "#ddd5c2"), R(0, 2, 3, 3, 14, 15.5, "#e8e1d0"),
        C(-3.3, -5.2, 0.6, 4, 6, "#e8e1d0", 8), C(3.3, -5.2, 0.6, 4, 6, "#e8e1d0", 8), C(-3.3, -5.2, 0.7, 6, 6.6, "#d3cab6", 8), C(3.3, -5.2, 0.7, 6, 6.6, "#d3cab6", 8)], prio=2)
    frente = [(-5.6 + i * 1.6, -2.8) for i in range(8)] + [(-5.6 + i * 1.6, 2.8) for i in range(8)]
    lados_p = [(-5.6, -2.8 + i * 0.93) for i in range(1, 6)] + [(5.6, -2.8 + i * 0.93) for i in range(1, 6)]
    add("partenon", "GR", 37.9715, 23.7267, "Partenon (Acrópole)", "Parthenon (Acropolis)", "Atenas, Grécia", "Athens, Greece", [
        R(0, 0, 22, 12, 0, 3, "#a59f8f"), R(0, 0, 19, 10, 3, 4, "#b1ab9a"), R(0, 0, 13, 6.5, 4, 4.8, "#e7e1d2"),
        *colunas(frente + lados_p, 0.34, 4.8, 9, "#ece6d8"), R(0, 0, 9, 3.6, 4.8, 8.6, "#d6cfbf"),
        R(0, 0, 12.4, 6, 9, 10, "#e2dccd"), R(0, 0, 12.4, 4, 10, 10.6, "#ddd6c6"), R(0, 0, 12.4, 2, 10.6, 11.2, "#d8d1c1")], prio=1)
    add("moinho-kinderdijk", "NL", 51.8838, 4.6394, "Moinhos de Kinderdijk", "Kinderdijk windmills", "Kinderdijk, Países Baixos", "Kinderdijk, Netherlands", [
        R(0, -3.5, 16, 4, 0, 0.25, AGUA), R(0, 2.5, 16, 8, 0, 0.3, GRAMA), *cone(0, 1.5, 2.4, 1.4, 0.3, 9, "#6b5a4a", k=4, lados=8),
        C(0, 1.5, 1.6, 9, 10.4, "#4b4a47", 8), R(0, -1, 0.7, 0.3, 3, 17, "#ede6d4"), R(0, -1, 14, 0.3, 9.6, 10.6, "#ede6d4"), C(0, -1.2, 0.5, 9.4, 10.8, "#3d3a36", 8)])
    s, z0 = 3.3, 10.5
    atomo = []
    pos = [(0, 0, -math.sqrt(3)), (0, 0, math.sqrt(3)), (0, 0, 0)]
    for k in range(3):
        g = math.radians(90 + 120 * k)
        pos.append((math.sqrt(8 / 3) * math.cos(g), math.sqrt(8 / 3) * math.sin(g), -1 / math.sqrt(3)))
        g2 = math.radians(150 + 120 * k)
        pos.append((math.sqrt(8 / 3) * math.cos(g2), math.sqrt(8 / 3) * math.sin(g2), 1 / math.sqrt(3)))
    for px, py, pz in pos:
        atomo += esfera(px * s, py * s, 1.6, z0 + pz * s, "#c8ccd2", k=4)
    atomo += [C(0, 0, 0.45, 0.3, z0 + math.sqrt(3) * s, "#b4b9bf", 6)]
    for px, py, pz in pos[3::2]:
        atomo.append(C(px * s, py * s, 0.3, 0.3, z0 + pz * s - 1.4, "#b4b9bf", 6))
    add("atomium", "BE", 50.8949, 4.3415, "Atomium", "Atomium", "Bruxelas, Bélgica", "Brussels, Belgium", [R(0, 0, 16, 16, 0, 0.3, PRACA), *atomo], prio=2)
    add("matterhorn", "CH", 45.9763, 7.6586, "Matterhorn (Monte Cervino)", "Matterhorn", "Zermatt, Suíça", "Zermatt, Switzerland", [
        R(0, 0, 22, 20, 0, 0.6, "#6f9a58"),
        *[R(0.35 * i, 0.15 * i, 16 * (1 - i / 9), 14 * (1 - i / 9), 0.6 + i * 2, 0.6 + (i + 1) * 2,
            ["#7d7a74", "#7d7a74", "#86827b", "#d9dde2", "#7d7a74", "#e9ecef", "#f2f4f6", "#8a8781"][i]) for i in range(8)]], prio=2)
    add("palacio-cultura-varsovia", "PL", 52.2318, 21.0060, "Palácio da Cultura e da Ciência", "Palace of Culture and Science", "Varsóvia, Polônia", "Warsaw, Poland", [
        R(0, 0, 16, 10, 0, 3, "#cfc3a6"), R(0, 0, 10, 8, 3, 7, "#d6cbae"), R(0, 0, 6, 6, 7, 14, "#d6cbae"), R(0, 0, 5, 5, 14, 18, "#d6cbae"),
        R(0, 0, 4, 4, 18, 21, "#d6cbae"), R(0, 0, 3, 3, 21, 23.5, "#d6cbae"), R(0, 0, 2.2, 2.2, 23.5, 25, "#d6cbae"), R(0, 0, 2.4, 2.4, 25, 26.2, "#e6dcc2"),
        *cone(0, 0, 0.9, 0.15, 26.2, 32, "#cfc3a6", k=4, lados=8)])
    add("parlamento-budapeste", "HU", 47.5071, 19.0457, "Parlamento", "Parliament", "Budapeste, Hungria", "Budapest, Hungary", [
        R(0, -5, 28, 4, 0, 0.25, AGUA), R(0, 0, 26, 5, 0, 5, "#e8e2d6"), R(0, 0, 25, 4, 5, 6.5, "#b0473a"),
        *[C(x, -2.6, 0.35, 5, 7.5, "#e8e2d6", 6) for x in range(-12, 13, 3)],
        C(0, 0, 2.6, 6.5, 9, "#e8e2d6", 12), *cupula(0, 0, 2.6, 9, 4, "#a8443a"), C(0, 0, 0.4, 13, 15.5, "#e8e2d6", 6)], prio=2)
    add("pequena-sereia", "DK", 55.6929, 12.5993, "Pequena Sereia", "The Little Mermaid", "Copenhague, Dinamarca", "Copenhagen, Denmark", [
        R(0, 0, 12, 10, 0, 0.25, AGUA), C(0, 0, 2.6, 0.25, 1.6, "#6f6b65", 7), C(0.6, 0.4, 1.6, 1.6, 2.6, "#7a756e", 7),
        C(-0.6, 0, 0.7, 2.6, 3.6, "#3d7a66", 8), R(0.2, 0.1, 0.8, 0.6, 3.6, 5.6, "#3d7a66"), C(0.2, 0.1, 0.4, 5.6, 6.4, "#3d7a66", 8)], escala=1.6)
    add("mae-patria-kiev", "UA", 50.4266, 30.5631, "Monumento à Mãe-Pátria", "Motherland Monument", "Kiev, Ucrânia", "Kyiv, Ukraine", [
        R(0, 0, 12, 12, 0, 1.5, "#7ea468"), C(0, 0, 3.2, 1.5, 7, "#c6c9cc", 12), R(0, 0, 1.8, 1.4, 7, 17, "#bfc4c9"), C(0, 0, 0.6, 17, 18.4, "#bfc4c9", 8),
        R(-1.3, 0, 0.6, 0.6, 14, 20, "#bfc4c9"), R(-1.3, 0, 0.3, 0.3, 20, 27, "#d4d8dc"), R(1.6, -0.5, 2, 0.4, 12, 15, "#bfc4c9")])
    minaretes_hs = []
    for x, y in ((-6.5, -5.5), (6.5, -5.5), (-6.5, 5.5), (6.5, 5.5)):
        minaretes_hs += [C(x, y, 0.55, 0, 15, "#e3cfbe", 8), C(x, y, 0.75, 11, 11.5, "#e3cfbe", 8), *cone(x, y, 0.6, 0.1, 15, 18, "#7f8b93", k=3, lados=8)]
    add("hagia-sophia", "TR", 41.0086, 28.9802, "Santa Sofia", "Hagia Sophia", "Istambul, Turquia", "Istanbul, Türkiye", [
        R(0, 0, 14, 12, 0, 4, "#d9a98a"), *cupula(0, -3.5, 3, 4, 2, "#8e9aa3", k=3), *cupula(0, 3.5, 3, 4, 2, "#8e9aa3", k=3),
        C(0, 0, 3.8, 4, 6, "#d9a98a", 14), *cupula(0, 0, 3.8, 6, 3.2, "#8e9aa3", k=4, lados=14), *minaretes_hs], prio=1)
    degraus_hk = []
    for i in range(1, 7):
        h = 20 - 3 * i
        degraus_hk += [R(-(1.55 + 0.7 * (i - 1)), -1, 0.7, 2, 0, h, "#d9d7d0"), R(1.55 + 0.7 * (i - 1), -1, 0.7, 2, 0, h, "#d9d7d0")]
    add("hallgrimskirkja", "IS", 64.1417, -21.9266, "Hallgrímskirkja", "Hallgrímskirkja", "Reykjavík, Islândia", "Reykjavík, Iceland", [
        R(0, 1, 14, 14, 0, 0.3, PRACA), R(0, 4, 4, 6, 0, 9, "#d7d5ce"), R(0, 4, 3, 6, 9, 10.5, "#5a6470"), *degraus_hk,
        R(0, -1, 2.4, 2, 0, 22, "#e3e1db"), R(0, -1, 1.4, 1.4, 22, 25, "#e3e1db"), R(0, -1, 0.6, 0.6, 25, 27.5, "#e3e1db")])
    add("ponte-carlos", "CZ", 50.0865, 14.4114, "Ponte Carlos", "Charles Bridge", "Praga, Tchéquia", "Prague, Czechia", [
        R(0, 0, 32, 8, 0, 0.25, AGUA), *[R(x, 0, 1, 2.4, 0, 2.2, "#958a78") for x in range(-10, 11, 4)], R(0, 0, 26, 1.8, 2.2, 3, "#a39784"),
        R(-14, 0, 3, 3, 0, 10, "#7a6f62"), R(-14, 0, 2.4, 2.4, 10, 11.5, "#3f4448"), R(-14, 0, 1.2, 1.2, 11.5, 13.5, "#3f4448"),
        *[C(x, s_, 0.25, 3, 4.2, "#3b3a36", 6) for x in (-10, -7.5, -5, -2.5, 0, 2.5, 5, 7.5, 10) for s_ in (-0.75, 0.75)]])
    add("castelo-de-bran", "RO", 45.5149, 25.3672, "Castelo de Bran", "Bran Castle", "Bran, Romênia", "Bran, Romania", [
        C(0, 0, 6, 0, 4, "#6f9a58", 9), C(0, 0.5, 4.6, 4, 6, "#8a8781", 9), R(-0.5, 0, 6, 4, 6, 11, "#efe9dd"), R(-0.5, 0, 6.4, 4.4, 11, 12, "#b5543c"),
        R(-0.5, 0, 4, 2.6, 12, 13, "#b5543c"), C(2.4, -1.6, 1.1, 6, 14, "#efe9dd", 10), *cone(2.4, -1.6, 1.3, 0.1, 14, 17, "#b5543c", k=3),
        C(-3.2, 1.2, 0.9, 6, 12.5, "#efe9dd", 10), *cone(-3.2, 1.2, 1.1, 0.1, 12.5, 15, "#b5543c", k=3)])

    # Oriente Médio e África
    add("kingdom-centre", "SA", 24.7114, 46.6744, "Kingdom Centre", "Kingdom Centre", "Riad, Arábia Saudita", "Riyadh, Saudi Arabia", [
        R(0, 0, 12, 8, 0, 0.3, PRACA), R(0, 0, 8, 6, 0.3, 3, "#6f7f8a"), R(0, 0, 5, 3, 3, 14, "#7d8f9b"), R(0, 0, 4.8, 2.8, 14, 22, "#7d8f9b"),
        R(-1.9, 0, 1.2, 2.6, 22, 26, "#7d8f9b"), R(1.9, 0, 1.2, 2.6, 22, 26, "#7d8f9b"), R(-1.6, 0, 1, 2.2, 26, 30, "#7d8f9b"), R(1.6, 0, 1, 2.2, 26, 30, "#7d8f9b"),
        R(-1.2, 0, 0.7, 1.6, 30, 33, "#7d8f9b"), R(1.2, 0, 0.7, 1.6, 30, 33, "#7d8f9b"), R(0, 0, 4.2, 1.2, 28.3, 29.2, "#a7b2ba")])
    burj = [C(0, 0, 1, 0.3, 44, "#b8c3cb", 8)]
    alas = [[5.5, 5.5, 5.5], [4.6, 5.5, 5.5], [4.6, 4.6, 5.5], [3.8, 4.6, 4.6], [3.8, 3.8, 4.6], [3, 3.8, 3.8], [3, 3, 3.8], [2.2, 3, 3], [2.2, 2.2, 3]]
    for i, ls in enumerate(alas):
        for j, l in enumerate(ls):
            burj.append(P([braco(0, 0, l, 2.2 - 0.1 * i, 90 + 120 * j)], 0.3 + i * 4.8, 0.3 + (i + 1) * 4.8, "#a9b6bf" if i % 2 else "#b5c1c9"))
    add("burj-khalifa", "AE", 25.1972, 55.2744, "Burj Khalifa", "Burj Khalifa", "Dubai, Emirados Árabes Unidos", "Dubai, United Arab Emirates", [
        R(0, 0, 14, 12, 0, 0.3, PRACA), *burj, *cone(0, 0, 0.8, 0.1, 44, 52, "#c9d2d8", k=4, lados=6)], prio=1)
    add("petra", "JO", 30.3222, 35.4515, "Petra (Al-Khazneh)", "Petra (Al-Khazneh)", "Petra, Jordânia", "Petra, Jordan", [
        R(0, -3, 16, 4, 0, 0.3, "#d9b391"), R(0, 1.2, 16, 4, 0, 16, "#c98d6f"), R(0, -1.1, 9, 0.6, 0, 7, "#d9a283"),
        *colunas([(-3.6, -1.6), (-1.2, -1.6), (1.2, -1.6), (3.6, -1.6)], 0.35, 0, 6.5, "#dca88a"), R(0, -1.3, 9.4, 0.8, 7, 8, "#d9a283"),
        C(0, -1.2, 1.3, 8.5, 13, "#dca88a", 10), R(-3.4, -1.2, 2.2, 0.8, 8.5, 13, "#d9a283"), R(3.4, -1.2, 2.2, 0.8, 8.5, 13, "#d9a283"), C(0, -1.2, 0.4, 13, 14.2, "#dca88a", 8)], prio=2)
    add("torre-azadi", "IR", 35.6997, 51.3381, "Torre Azadi", "Azadi Tower", "Teerã, Irã", "Tehran, Iran", [
        R(0, 0, 16, 16, 0, 0.3, "#a9b0a5"), R(-3.2, 0, 2, 5, 0.3, 8, "#e4ddcf"), R(3.2, 0, 2, 5, 0.3, 8, "#e4ddcf"), R(0, 0, 4.4, 5, 6.6, 8, "#e4ddcf"),
        R(0, 0, 8.4, 5, 8, 11, "#e4ddcf"), R(0, 0, 6, 3.6, 11, 14, "#e4ddcf"), R(0, 0, 3.6, 2.6, 14, 17, "#e4ddcf"), R(0, 0, 2.2, 2.2, 17, 18.5, "#d7d0c2")])
    add("zigurate-de-ur", "IQ", 30.9626, 46.1032, "Zigurate de Ur", "Ziggurat of Ur", "Nassíria, Iraque", "Nasiriyah, Iraq", [
        R(0, 0, 22, 18, 0, 0.3, AREIA), R(0, 0, 16, 11, 0.3, 4, "#c4a77a"), R(0, 0.8, 10, 7, 4, 7, "#bf9f70"), R(0, 1.4, 5, 4, 7, 9.5, "#b8986a"),
        R(0, -6.5, 1.6, 4, 0.3, 4, "#ccb084"), R(-3.5, -6.2, 1.2, 3, 0.3, 3, "#ccb084"), R(3.5, -6.2, 1.2, 3, 0.3, 3, "#ccb084")])
    add("mesquita-hassan-ii", "MA", 33.6083, -7.6328, "Mesquita Hassan II", "Hassan II Mosque", "Casablanca, Marrocos", "Casablanca, Morocco", [
        R(0, 8, 22, 6, 0, 0.25, AGUA), R(0, -3, 20, 6, 0, 0.3, "#cfc7b6"), R(-2, 2, 14, 8, 0.3, 4, "#e6e1d6"), R(-2, 2, 13, 7, 4, 4.8, "#3f7a63"),
        R(6, -1, 2.6, 2.6, 0.3, 30, "#d9cfbb"), R(6, -1, 2.8, 2.8, 24, 25.5, "#3f7a63"), R(6, -1, 1.4, 1.4, 30, 33, "#d9cfbb"),
        R(6, -1, 1.6, 1.6, 33, 33.6, "#3f7a63"), C(6, -1, 0.3, 33.6, 35, "#d4ac4a", 6)], prio=2)
    folhas = []
    for j in range(3):
        for k in range(6):
            d = 3.2 * (1 - k / 6.5)
            g = math.radians(90 + 120 * j)
            folhas.append(P([ret_girado(math.cos(g) * d, math.sin(g) * d, 1.5, 1.1, 90 + 120 * j)], 0.6 + k * 4.4, 0.6 + (k + 1) * 4.4, "#e6e2da"))
    add("maqam-echahid", "DZ", 36.7456, 3.0700, "Maqam Echahid (Monumento aos Mártires)", "Maqam Echahid (Martyrs' Memorial)", "Argel, Argélia", "Algiers, Algeria", [
        R(0, 0, 14, 14, 0, 0.6, PRACA), *folhas, C(0, 0, 0.6, 0.6, 2, "#f0b93a", 6)])
    cruz = [(-1.2, -4), (1.2, -4), (1.2, -1.2), (4, -1.2), (4, 1.2), (1.2, 1.2), (1.2, 4), (-1.2, 4), (-1.2, 1.2), (-4, 1.2), (-4, -1.2), (-1.2, -1.2)]
    cruz_peq = [(px * 0.45, py * 0.45) for px, py in cruz]
    add("lalibela", "ET", 12.0317, 39.0408, "Igrejas de Lalibela (Bete Giyorgis)", "Lalibela churches (Bete Giyorgis)", "Lalibela, Etiópia", "Lalibela, Ethiopia", [
        P([[(-7, -7), (7, -7), (7, 7), (-7, 7)], [(-5, -5), (-5, 5), (5, 5), (5, -5)]], 0, 3, "#a0714f"), R(0, 0, 10, 10, 0, 0.2, "#8a5f42"),
        P([cruz], 0.2, 3.3, "#b57f58"), P([cruz_peq], 3.3, 3.6, "#a06b47")], escala=1.2)
    acacias = []
    for x, y in ((-8, -7), (7, -8)):
        acacias += [C(x, y, 0.25, 0, 1.6, "#6b5440", 6), C(x, y, 1.4, 1.6, 2, "#5e7d3a", 9)]
    add("kilimanjaro", "TZ", -3.0674, 37.3556, "Kilimanjaro", "Kilimanjaro", "Tanzânia", "Tanzania", [
        C(0, 0, 11, 0, 2, "#7d8a5c", 12), C(0, 0, 8.5, 2, 4, "#83795f", 12), C(0, 0, 6.5, 4, 6, "#7a6f5a", 12), C(0, 0, 4.8, 6, 7.6, "#6f665a", 12),
        C(0, 0, 3.6, 7.6, 8.8, "#f2f3f5", 12), C(0, 0, 2.4, 8.8, 9.4, "#e9ebee", 12), *acacias], prio=2)
    add("montanha-da-mesa", "ZA", -33.9628, 18.4098, "Montanha da Mesa", "Table Mountain", "Cidade do Cabo, África do Sul", "Cape Town, South Africa", [
        R(0, -7, 26, 4, 0, 0.25, AGUA), R(0, 0, 22, 10, 0, 2.5, "#6f8a55"), R(0, 2, 20, 7, 2.5, 6, "#7c776c"), R(0, 2, 18, 6, 6, 7, "#857f73"),
        R(0, 2, 17, 5.4, 7, 7.5, "#f4f4f4"), *cone(-11.5, 0, 2.6, 0.6, 0, 7, "#7c776c", k=4), *cone(10, 2, 2.4, 0.8, 0, 7.5, "#7c776c", k=4)], prio=2)
    add("zuma-rock", "NG", 9.1280, 7.2300, "Zuma Rock", "Zuma Rock", "Níger (estado), Nigéria", "Niger State, Nigeria", [
        R(0, 0, 18, 16, 0, 0.3, "#6f9a58"), C(0, 0, 7, 0.3, 3, "#8f8475", 11), C(0.3, 0.2, 6.4, 3, 7, "#958a7a", 11), C(0.6, 0.3, 5.6, 7, 10, "#8a7f71", 11),
        C(0.6, 0.4, 4.4, 10, 12, "#968b7c", 10), C(0.5, 0.5, 2.8, 12, 13, "#8f8475", 9)])
    add("mesquita-djenne", "ML", 13.9055, -4.5553, "Grande Mesquita de Djenné", "Great Mosque of Djenné", "Djenné, Mali", "Djenné, Mali", [
        R(0, 0, 18, 14, 0, 0.3, AREIA), R(0, 0, 16, 12, 0.3, 1.5, "#b98a5c"), R(0, 0, 14, 10, 1.5, 6, "#c49466"),
        *[R(x, -5.2, 1.6, 1.6, 1.5, 10, "#c49466") for x in (-4, 0, 4)], *[C(x, -5.2, 0.6, 10, 11.2, "#b98a5c", 6) for x in (-4, 0, 4)],
        *[R(x, -5.1, 0.6, 0.6, 1.5, 7.5, "#bd8d60") for x in (-6, -2, 2, 6)],
        *[R(x, -5.25, 0.15, 0.9, z, z + 0.15, "#7a5a3a") for x in (-4, 0, 4) for z in (4, 6, 8)]])
    add("renascimento-africano", "SN", 14.7222, -17.4950, "Monumento ao Renascimento Africano", "African Renaissance Monument", "Dacar, Senegal", "Dakar, Senegal", [
        C(0, 0, 8, 0, 3, "#7a8a5a", 10), C(0, 0, 5, 3, 6, "#8a8f6a", 9), R(0, 0, 2, 1.6, 6, 18, "#6e5a3e"), C(0, 0, 0.7, 18, 19.6, "#6e5a3e", 8),
        R(-1.6, 0.4, 1.4, 1.2, 6, 14, "#6e5a3e"), C(-2.2, 0.4, 0.5, 14, 15, "#6e5a3e", 8), R(1.4, 0, 0.8, 0.8, 15, 18, "#6e5a3e"), R(1.6, 0, 0.9, 0.9, 18, 21, "#6e5a3e")])
    baobas = []
    for x, y, h in ((-3.2, -8, 9), (3.2, -6, 10), (-3.2, -2, 8.5), (3.2, 1, 9.5), (-3.2, 5, 10), (3.2, 8, 8.5)):
        baobas += [C(x, y, 0.9, 0.2, h, "#8d7766", 8), C(x, y, 1.7, h, h + 0.6, "#4f7a3a", 8)]
    add("avenida-dos-baobas", "MG", -20.2508, 44.4183, "Avenida dos Baobás", "Avenue of the Baobabs", "Morondava, Madagascar", "Morondava, Madagascar", [
        R(0, 0, 14, 20, 0, 0.1, "#9fb36a"), R(0, 0, 2.4, 20, 0.1, 0.2, "#c7a77c"), *baobas])

    # Ásia
    muralha = []
    pts = [(-12, -4), (-6, 0), (-1, -3), (4, 1), (10, -2), (13, 3)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        comp = math.hypot(x2 - x1, y2 - y1)
        muralha.append(P([ret_girado((x1 + x2) / 2, (y1 + y2) / 2, comp, 1.4, ang)], 0.4, 3.2, "#a89c86"))
    for px, py in pts:
        muralha += [R(px, py, 2.4, 2.4, 0.4, 5, "#9e927c"), R(px, py, 2.7, 2.7, 5, 5.6, "#7a6f5f")]
    add("grande-muralha", "CN", 40.4319, 116.5704, "Grande Muralha", "Great Wall", "Mutianyu, China", "Mutianyu, China", [R(0, 0, 30, 14, 0, 0.4, MATA), *muralha], prio=1)
    pagode = []
    for i in range(5):
        pagode += [R(-9, -8, 2 - 0.25 * i, 2 - 0.25 * i, i * 1.2, i * 1.2 + 0.8, "#b33b2e"), R(-9, -8, 2.7 - 0.25 * i, 2.7 - 0.25 * i, i * 1.2 + 0.8, i * 1.2 + 1.2, "#3c3a38")]
    add("monte-fuji", "JP", 35.3606, 138.7274, "Monte Fuji", "Mount Fuji", "Honshu, Japão", "Honshu, Japan", [
        *[C(0, 0, 12 * (1 - i / 11) + 1.2, i * 1.4, (i + 1) * 1.4, "#f4f6f8" if i >= 6 else ("#5f7c99" if i % 2 else "#58748f"), 14) for i in range(9)], *pagode], prio=1)
    add("n-seoul-tower", "KR", 37.5512, 126.9882, "N Seoul Tower", "N Seoul Tower", "Seul, Coreia do Sul", "Seoul, South Korea", [
        *montanha(0, 0, 7, 5, MATA, k=4, lados=10, achatar=0.4), C(0, 0, 0.9, 5, 18, "#e8e6e1", 8), C(0, 0, 1.8, 18, 20.5, "#9aa3ab", 10),
        C(0, 0, 1.5, 20.5, 21.5, "#e8e6e1", 10), C(0, 0, 0.5, 21.5, 25, "#e8e6e1", 6), C(0, 0, 0.25, 25, 28, "#d9534f", 6)])
    minaretes_f = []
    for x, y in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        minaretes_f += [C(x, y, 0.45, 0.3, 20, "#ece9e2", 8), *cone(x, y, 0.45, 0.05, 20, 23, "#d9d5cc", k=3, lados=8)]
    add("mesquita-faisal", "PK", 33.7295, 73.0372, "Mesquita Faisal", "Faisal Mosque", "Islamabad, Paquistão", "Islamabad, Pakistan", [
        R(0, 0, 18, 18, 0, 0.3, "#cfc9bc"), R(0, 0, 10, 10, 0.3, 2, "#e9e6df"), DEG(0, 0, 10, 5, 8, "#eeebe5", "#e3dfd7", 2), *minaretes_f])
    add("parlamento-bangladesh", "BD", 23.7626, 90.3786, "Parlamento (Jatiya Sangsad Bhaban)", "National Parliament House", "Daca, Bangladesh", "Dhaka, Bangladesh", [
        A(0, 0, 12, 12, 8.5, 8.5, 0, 0.25, AGUA, 24), O(0, 0, 8, 2.4, 0, 9, "#bdb5a6"),
        R(-6, 0, 3, 4, 0, 7.5, "#c4bcad"), R(6, 0, 3, 4, 0, 7.5, "#c4bcad"), R(0, -6, 4, 3, 0, 7.5, "#c4bcad"), R(0, 6, 4, 3, 0, 7.5, "#c4bcad"),
        *[C(x, y, 1.6, 0, 7, "#c9c1b2", 12) for x in (-4.6, 4.6) for y in (-4.6, 4.6)]])
    add("everest", "NP", 27.9881, 86.9250, "Monte Everest", "Mount Everest", "Himalaia, Nepal", "Himalayas, Nepal", [
        *[R(0.4 * i, 0.3 * i, 18 * (1 - i / 9), 16 * (1 - i / 9), i * 1.9, (i + 1) * 1.9,
            ["#6f6c66", "#6f6c66", "#7a7670", "#e9ecef", "#7a7670", "#f2f4f6", "#f2f4f6", "#e9ecef"][i]) for i in range(8)],
        *montanha(-7, 3, 4, 9, ["#6f6c66", "#7a7670", "#e9ecef", "#f2f4f6"], k=4, lados=8)], prio=2)
    add("sigiriya", "LK", 7.9570, 80.7603, "Sigiriya", "Sigiriya", "Matale, Sri Lanka", "Matale, Sri Lanka", [
        C(0, 0, 6.5, 0, 1, MATA, 10), R(0, -8, 10, 4, 0, 0.25, AGUA), C(0, 0, 4.5, 1, 12, "#9a6b4f", 10), C(0, 0, 4, 12, 12.6, "#6f9a58", 10),
        R(-0.8, -4.6, 1, 1.2, 1, 2.4, "#a07a5c"), R(0.8, -4.6, 1, 1.2, 1, 2.4, "#a07a5c")])
    add("shwedagon", "MM", 16.7983, 96.1496, "Pagode Shwedagon", "Shwedagon Pagoda", "Yangon, Mianmar", "Yangon, Myanmar", [
        R(0, 0, 14, 14, 0, 2, "#d9d0c0"), *cone(0, 0, 5, 1.6, 2, 9, "#d8a72e", k=5, lados=12), *cone(0, 0, 1.6, 0.15, 9, 17, "#e0b23a", k=6, lados=10),
        *[p for x in (-5.5, 5.5) for y in (-5.5, 5.5) for p in cone(x, y, 1, 0.15, 2, 5, "#d8a72e", k=3, lados=8)]])
    add("wat-arun", "TH", 13.7437, 100.4889, "Wat Arun", "Wat Arun", "Bangcoc, Tailândia", "Bangkok, Thailand", [
        R(0, -8.5, 18, 3, 0, 0.25, AGUA), DEG(0, 0, 12, 3, 4, "#e2dccf", "#d6cfc0", 0), *cone(0, 0, 2.6, 0.2, 4, 20, "#efe9dc", k=8, lados=8),
        *[p for x in (-4.6, 4.6) for y in (-4.6, 4.6) for p in cone(x, y, 1.1, 0.1, 1.3, 10, "#e8e1d2", k=5, lados=8)]])
    add("angkor-wat", "KH", 13.4125, 103.8670, "Angkor Wat", "Angkor Wat", "Siem Reap, Camboja", "Siem Reap, Cambodia", [
        P([[(-14, -12), (14, -12), (14, 12), (-14, 12)], [(-11, -9), (-11, 9), (11, 9), (11, -9)]], 0, 0.25, AGUA),
        R(0, 0, 18, 14, 0, 1.5, "#a59a84"), R(0, 0, 13, 10, 1.5, 3.5, "#9c917b"), R(0, 0, 8, 8, 3.5, 5.5, "#958a74"),
        *cone(0, 0, 1.8, 0.3, 5.5, 15, "#8f846e", k=6, lados=8), *[p for x in (-3.4, 3.4) for y in (-3.4, 3.4) for p in cone(x, y, 1.3, 0.2, 5.5, 12, "#8f846e", k=5, lados=8)],
        R(0, -10.5, 1.6, 5, 0, 0.4, "#a59a84")], prio=1)
    petronas = []
    for x in (-3, 3):
        petronas += [E(x, 0, 2.2, 1.75, 8, 0.3, 18, "#c9ced3"), E(x, 0, 2, 1.6, 8, 18, 24, "#c9ced3"), E(x, 0, 1.7, 1.35, 8, 24, 28, "#c9ced3"),
                     C(x, 0, 1.2, 28, 31, "#c9ced3", 10), C(x, 0, 0.8, 31, 33, "#c9ced3", 8), C(x, 0, 0.25, 33, 38, "#d9dde1", 6)]
    add("torres-petronas", "MY", 3.1579, 101.7116, "Torres Petronas", "Petronas Towers", "Kuala Lumpur, Malásia", "Kuala Lumpur, Malaysia", [
        R(0, 0, 14, 8, 0, 0.3, "#9ea39e"), *petronas, R(0, 0, 4, 0.8, 13, 14, "#9aa3ab")], prio=2)
    add("marina-bay-sands", "SG", 1.2834, 103.8607, "Marina Bay Sands", "Marina Bay Sands", "Singapura", "Singapore", [
        R(0, -5, 20, 4, 0, 0.25, AGUA), *[R(x, 0, 2.2, 5, 0, 18, "#c7ccd1") for x in (-5, 0, 5)], R(1.2, 0, 15.5, 2.4, 18, 19.2, "#8d969e")], escala=1.2)
    sinos = []
    for k in range(12):
        g = 2 * math.pi * k / 12
        sinos.append(C(3.9 * math.cos(g), 3.9 * math.sin(g), 0.35, 6, 6.9, "#7c7565", 6))
    add("borobudur", "ID", -7.6079, 110.2038, "Borobudur", "Borobudur", "Java Central, Indonésia", "Central Java, Indonesia", [
        R(0, 0, 22, 22, 0, 0.3, MATA), DEG(0, 0, 16, 5, 5, "#7c7565", "#857d6c", 0.3), C(0, 0, 4.4, 5.3, 6, "#857d6c", 16), *sinos,
        C(0, 0, 3.2, 6, 6.7, "#7c7565", 16), *cupula(0, 0, 1.8, 6.7, 1.8, "#7c7565", k=3), *cone(0, 0, 0.5, 0.1, 8.5, 10.5, "#7c7565", k=2, lados=6)], prio=2)
    add("bayterek", "KZ", 51.1283, 71.4305, "Bayterek", "Bayterek Tower", "Astana, Cazaquistão", "Astana, Kazakhstan", [
        R(0, 0, 14, 14, 0, 0.3, PRACA), C(0, 0, 2, 0.3, 2, "#e9e7e1", 8), C(0, 0, 1, 2, 14, "#e9e7e1", 8), C(0, 0, 1.8, 14, 15, "#e9e7e1", 10),
        C(0, 0, 2.4, 15, 16.3, "#e9e7e1", 10), *esfera(0, 0, 2, 18.2, "#e0b33a")])
    madrasas = [
        R(0, 0, 20, 14, 0, 0.3, "#d8c9a8"), R(-7, 1, 5, 9, 0.3, 6, "#c9ad84"), R(7, 1, 5, 9, 0.3, 6, "#c9ad84"), R(0, 6, 9, 4, 0.3, 6, "#c9ad84"),
        R(-4.8, 1, 0.8, 4.2, 0.3, 9, "#3a7fa8"), R(4.8, 1, 0.8, 4.2, 0.3, 9, "#3a7fa8"), R(0, 4, 4.2, 0.8, 0.3, 9, "#3a7fa8"),
        *[C(x, y, 0.5, 0.3, 11, "#c9ad84", 8) for x, y in ((-4.6, -3.4), (4.6, -3.4), (-4.6, 5.4), (4.6, 5.4))],
        *cupula(-7, 4, 1.6, 6, 1.8, "#2f8fb0", k=3), *cupula(7, 4, 1.6, 6, 1.8, "#2f8fb0", k=3), *cupula(0, 7, 2, 6, 2.4, "#2f8fb0", k=3)]
    add("registan", "UZ", 39.6547, 66.9757, "Registan", "Registan", "Samarcanda, Uzbequistão", "Samarkand, Uzbekistan", madrasas, prio=2)
    add("estatua-gengis-khan", "MN", 47.8079, 107.5298, "Estátua Equestre de Gêngis Khan", "Genghis Khan Equestrian Statue", "Tsonjin Boldog, Mongólia", "Tsonjin Boldog, Mongolia", [
        R(0, 0, 16, 16, 0, 0.3, "#8fae6e"), C(0, 0, 4, 0.3, 4, "#d8d5cf", 16),
        *[R(x, y, 0.5, 0.5, 4, 6, "#c4c9ce") for x in (-1.8, 1.8) for y in (-0.5, 0.5)], R(0, 0, 5, 1.6, 6, 8.2, "#c4c9ce"),
        R(2.6, 0, 1.2, 1, 8, 10.2, "#c4c9ce"), R(3.2, 0, 1.6, 0.9, 9.6, 10.6, "#c4c9ce"), R(-0.3, 0, 1.2, 1.2, 8.2, 11.6, "#c4c9ce"), C(-0.3, 0, 0.5, 11.6, 12.6, "#c4c9ce", 8)])
    t101 = [R(0, 0, 4.6, 4.6, 0.3, 8, "#5f8f88")]
    for i in range(8):
        zb = 8 + i * 3.4
        t101 += [R(0, 0, 3.6, 3.6, zb, zb + 1.2, "#5f8f88"), R(0, 0, 4.2, 4.2, zb + 1.2, zb + 3.4, "#6a9a93")]
    add("taipei-101", "TW", 25.0340, 121.5645, "Taipei 101", "Taipei 101", "Taipé, Taiwan", "Taipei, Taiwan", [
        R(0, 0, 10, 10, 0, 0.3, PRACA), *t101, R(0, 0, 2.6, 2.6, 35.2, 37, "#6a9a93"), C(0, 0, 0.35, 37, 43, "#c9ced3", 6)])
    chamas = [*montanha(0, 0, 8, 3, "#7a8a5a", k=3, lados=10, achatar=0.6)]
    for x, y, h in ((-3.6, 0, 18), (0, 1.8, 22), (3.6, 0, 18)):
        for k in range(7):
            chamas.append(R(x + 0.12 * k * (1 if x >= 0 else -1), y, 2.8 * (1 - k / 8), 2.4 * (1 - k / 9), 3 + h * k / 7, 3 + h * (k + 1) / 7, "#6c8aa3"))
    add("flame-towers", "AZ", 40.3594, 49.8266, "Flame Towers", "Flame Towers", "Baku, Azerbaijão", "Baku, Azerbaijan", chamas)
    add("pha-that-luang", "LA", 17.9763, 102.6334, "Pha That Luang", "Pha That Luang", "Vientiane, Laos", "Vientiane, Laos", [
        R(0, 0, 14, 14, 0, 1.6, "#d4b04a"), R(0, 0, 10, 10, 1.6, 3, "#d8b54e"),
        *[p for x in (-4, -2, 0, 2, 4) for y in (-4, 4) for p in cone(x, y, 0.4, 0.05, 3, 5.4, "#e0bd55", k=2, lados=6)],
        *[p for y in (-2, 0, 2) for x in (-4, 4) for p in cone(x, y, 0.4, 0.05, 3, 5.4, "#e0bd55", k=2, lados=6)],
        *cone(0, 0, 3.4, 0.2, 3, 14, "#e0bd55", k=6, lados=4)])
    ryugyong = [C(0, 0, 1.6, 32, 36, "#9aa5ae", 10)]
    for i in range(8):
        for j in range(3):
            ryugyong.append(P([braco(0, 0, 7 * (1 - i / 8.5), 2.6, 90 + 120 * j)], i * 4, (i + 1) * 4, "#a9b6c2" if i % 2 else "#b6c2cc"))
    add("hotel-ryugyong", "KP", 39.0367, 125.7308, "Hotel Ryugyong", "Ryugyong Hotel", "Pyongyang, Coreia do Norte", "Pyongyang, North Korea", ryugyong)

    # Oceania
    conchas = [R(0, 0, 22, 15, 0, 0.25, AGUA), R(0, 0, 16, 9, 0.25, 1.5, "#d9cdb8")]
    for y in (-1.8, 2):
        for xc, h in ((-4.5, 9), (-1.5, 7.5), (1.2, 5)):
            for k in range(6):
                conchas.append(R(xc - k * 0.3, y, 3.2 - k * 0.5, 2.6 - k * 0.25, 1.5 + k * h / 6, 1.5 + (k + 1) * h / 6, "#f4f1ea" if k % 2 else "#ece8df"))
    add("opera-de-sydney", "AU", -33.8568, 151.2153, "Ópera de Sydney", "Sydney Opera House", "Sydney, Austrália", "Sydney, Australia", conchas, prio=1)
    add("sky-tower", "NZ", -36.8485, 174.7622, "Sky Tower", "Sky Tower", "Auckland, Nova Zelândia", "Auckland, New Zealand", [
        R(0, 0, 12, 8, 0, 0.3, PRACA), C(0, 0, 1.8, 0.3, 3, "#cfcdc8", 8), C(0, 0, 1, 3, 18, "#d7d6d2", 8), C(0, 0, 2.2, 18, 20.5, "#9aa3ab", 12),
        C(0, 0, 1.8, 20.5, 22, "#d7d6d2", 12), C(0, 0, 0.6, 22, 26, "#d7d6d2", 6), C(0, 0, 0.25, 26, 31, "#d7d6d2", 6), R(4, 1, 4, 4, 0.3, 5, "#9aa3ab")])
    return M


# ---------- referências dos estados brasileiros (só aparecem com o estado selecionado) ----------
def estados():
    M = []

    def add(id_, uf, lat, lon, nome, cidade, pecas):
        M.append({"id": id_, "pais": "BR", "estado": "BR-" + uf, "nivel": "estado", "prio": 1, "lat": lat, "lon": lon,
                  "nome_pt": nome, "nome_en": nome, "lugar_pt": cidade + ", Brasil", "lugar_en": cidade + ", Brazil", "pecas": pecas})

    add("teatro-amazonas", "AM", -3.1303, -60.0234, "Teatro Amazonas", "Manaus", [
        R(0, -2, 16, 12, 0, 0.3, "#d8cfbf"), R(0, 1, 10, 8, 0.3, 6, "#e7b7b0"), R(0, -3.4, 6, 1.2, 0.3, 5.5, "#efe6dc"),
        *colunas([(-2.2, -4), (-0.75, -4), (0.75, -4), (2.2, -4)], 0.3, 0.3, 5.5, "#f4efe8"),
        C(0, 2, 2.4, 6, 7, "#e7b7b0", 12), *cupula(0, 2, 2.6, 7, 3, ["#2f8f4f", "#e6c229", "#2b5fa8", "#2f8f4f"], k=4), C(0, 2, 0.4, 10, 11, "#e6c229", 6)])
    add("ver-o-peso", "PA", -1.4525, -48.5033, "Mercado Ver-o-Peso", "Belém", [
        R(0, -5, 18, 3, 0, 0.25, AGUA), R(0, 0, 12, 6, 0, 4, "#7f9fb5"), R(0, 0, 11, 5, 4, 5, "#5d7f96"),
        *[p for x in (-5.6, 5.6) for y in (-2.6, 2.6) for p in [C(x, y, 0.8, 0, 6, "#7f9fb5", 8), *cone(x, y, 0.8, 0.1, 6, 8.5, "#4f6f86", k=3, lados=8)]],
        R(-4, -5.2, 2, 0.8, 0.25, 0.8, "#c0392b"), R(-1, -5.6, 2, 0.8, 0.25, 0.8, "#2b6cb0"), R(2.5, -5.1, 2, 0.8, 0.25, 0.8, "#e6c229")])
    add("elevador-lacerda", "BA", -12.9744, -38.5132, "Elevador Lacerda", "Salvador", [
        R(0, -6, 16, 4, 0, 0.25, AGUA), R(0, 4, 14, 6, 0, 9, "#7f8f5a"), R(0, -1, 2.2, 2.6, 0, 11, "#e9e1cf"), R(0, -1, 2.6, 3, 11, 12.4, "#e3d9c4"),
        R(0, 1.2, 1.6, 2.2, 9, 11, "#e3d9c4"), R(0, -3, 4, 2.4, 0, 3, "#e9e1cf"), R(-4, 3.5, 3, 2.5, 9, 11, "#d9c9a8"), R(4, 3.5, 3, 2.5, 9, 10.5, "#e8d3b5")])
    camara = [C(5, -0.5, 1.4 + 0.6 * k, 1.2 + 0.5 * k, 1.2 + 0.5 * (k + 1), "#f2f2ee", 16) for k in range(4)]
    add("congresso-nacional", "DF", -15.7997, -47.8641, "Congresso Nacional", "Brasília", [
        R(0, -7, 20, 6, 0, 0.25, GRAMA), R(0, 0, 20, 8, 0, 1.2, "#e6e3dc"), R(-0.7, 2.5, 1.2, 2.6, 1.2, 19, "#eeeeea"), R(0.7, 2.5, 1.2, 2.6, 1.2, 19, "#eeeeea"),
        R(0, 2.5, 0.4, 2.6, 9.5, 10.5, "#eeeeea"), *cupula(-5, -0.5, 2.6, 1.2, 1.8, "#f2f2ee", k=3, lados=16), *camara])
    add("jardim-botanico-curitiba", "PR", -25.4423, -49.2386, "Jardim Botânico", "Curitiba", [
        R(0, -3, 16, 12, 0, 0.3, GRAMA), *[R(x, -5.5, 3, 4, 0.3, 0.7, "#5f8a4e") for x in (-2.5, 2.5)], R(0, -7.8, 10, 0.8, 0.3, 0.5, "#c0392b"),
        R(0, 2, 5, 6, 0.3, 4, "#dbe8ec"), *cupula(0, 2.4, 2.2, 4, 2.2, "#e8f0f2", k=3), *cupula(0, -0.3, 1.6, 4, 1.4, "#e8f0f2", k=3), C(0, 2.4, 0.4, 6.2, 7.2, "#e8f0f2", 6)])
    corrente = []
    for sinal in (-1, 1):
        for k in range(1, 6):
            z = 14 - k * 2.1
            corrente.append(R(sinal * (6 - k * 1.2), 0, 1.3, 1.6, z - 0.8, z, "#c9ccd0"))
        for k in range(1, 5):
            z = 14 - k * 2.4
            corrente.append(R(sinal * (6 + k * 1.6), 0, 1.7, 1.6, z - 0.8, z, "#c9ccd0"))
    add("ponte-hercilio-luz", "SC", -27.5937, -48.5626, "Ponte Hercílio Luz", "Florianópolis", [
        R(0, 0, 30, 8, 0, 0.25, AGUA), R(0, 0, 28, 1.4, 3, 3.6, "#9fa3a6"), R(-6, 0, 1, 2, 0, 14, "#c9ccd0"), R(6, 0, 1, 2, 0, 14, "#c9ccd0"), *corrente,
        R(-13.5, 0, 2, 2.6, 0, 4, "#a7aaa8"), R(13.5, 0, 2, 2.6, 0, 4, "#a7aaa8")])
    add("forte-dos-reis-magos", "RN", -5.7563, -35.1950, "Forte dos Reis Magos", "Natal", [
        R(0, 0, 18, 16, 0, 0.25, AGUA), E(0, 0, 6, 3.6, 5, 0.25, 3, "#e8e2d2"), R(0, 0, 3, 3, 3, 4, "#d9d2c0"), R(0, 0, 3.2, 3.2, 4, 4.4, "#a8553f")])
    add("catedral-fortaleza", "CE", -3.7244, -38.5296, "Catedral Metropolitana", "Fortaleza", [
        R(0, 0, 12, 16, 0, 0.3, PRACA), R(0, 2, 6, 10, 0.3, 7, "#9aa1a6"), R(0, 2, 5, 10, 7, 8.4, "#7f878c"),
        R(-1.8, -3.6, 1.8, 1.8, 0.3, 13, "#9aa1a6"), R(1.8, -3.6, 1.8, 1.8, 0.3, 13, "#9aa1a6"), R(0, -3.6, 1.8, 1.4, 0.3, 9, "#9aa1a6"),
        *cone(-1.8, -3.6, 1, 0.1, 13, 19, "#8a9196", k=4, lados=8), *cone(1.8, -3.6, 1, 0.1, 13, 19, "#8a9196", k=4, lados=8)])
    add("palacio-dos-leoes", "MA", -2.5280, -44.3067, "Palácio dos Leões", "São Luís", [
        R(0, 6, 18, 3, 0, 0.25, AGUA), R(0, -1, 16, 12, 0, 0.3, PRACA), R(0, 0, 14, 6, 0.3, 5, "#f0ece2"), R(0, 0, 13.4, 5.4, 5, 6, "#a8553f"),
        R(0, -3.1, 12, 0.4, 1, 4.2, "#e3ddcf"), C(-2, -5, 0.5, 0.3, 1.5, "#d4c9b0", 8), C(2, -5, 0.5, 0.3, 1.5, "#d4c9b0", 8)])
    add("igreja-sao-francisco-ouro-preto", "MG", -20.3853, -43.5036, "Igreja de São Francisco de Assis", "Ouro Preto", [
        R(0, 0, 14, 14, 0, 0.3, "#6f9a58"), R(0, 1.5, 5, 8, 0.3, 6, "#f1ede4"), R(0, 1.5, 5.4, 8.4, 6, 7.2, "#9c5a43"), R(0, -2.6, 5, 0.4, 0.3, 8, "#f1ede4"),
        C(-2.2, -2.4, 1, 0.3, 8.6, "#f1ede4", 10), C(2.2, -2.4, 1, 0.3, 8.6, "#f1ede4", 10), C(-2.2, -2.4, 0.9, 8.6, 9.4, "#7d6a52", 10), C(2.2, -2.4, 0.9, 8.6, 9.4, "#7d6a52", 10),
        C(-2.2, -2.4, 0.4, 9.4, 10.2, "#7d6a52", 6), C(2.2, -2.4, 0.4, 9.4, 10.2, "#7d6a52", 6), R(0, -2.9, 1.2, 0.2, 0.3, 4, "#6f7a6e")])
    caixas = [R(0, 0, 14, 10, 0, 0.3, "#9ea39e")]
    for x, y in ((-3.5, -0.5), (0, 1.5), (3.5, -0.5)):
        caixas += [C(x, y, 0.5, 0.3, 7, "#9ea39e", 6), C(x, y, 2, 7, 11, "#b9bec1", 12), *cone(x, y, 2.1, 0.3, 11, 12.4, "#9ea39e", k=3, lados=12)]
    add("tres-caixas-dagua", "RO", -8.7620, -63.9030, "Três Caixas d'Água", "Porto Velho", caixas)
    add("monumento-aos-pioneiros", "RR", 2.8186, -60.6714, "Monumento aos Pioneiros", "Boa Vista", [
        R(0, -6, 14, 3, 0, 0.25, AGUA), R(0, 0, 14, 10, 0, 0.3, PRACA), R(0, 1, 10, 5, 0.3, 4, "#7b6f63"), R(0, 1, 9, 4.2, 4, 4.6, "#6f9a58"),
        *[R(x, -2.5, 0.8, 0.6, 0.3, 2, "#a3907b") for x in (-1.5, 0, 1.5)], R(0, -4, 5, 1, 0.3, 0.8, "#8a6a4a")])
    add("convento-da-penha", "ES", -20.3290, -40.2870, "Convento da Penha", "Vila Velha", [
        C(0, 0, 6, 0, 4, "#6f9a58", 10), C(0, 0.3, 3.6, 4, 9, "#8a8781", 9), C(0, 0.3, 3, 9, 10, "#7d7a74", 9),
        R(0, 0.3, 4.4, 3, 10, 13, "#f1ede4"), R(0, 0.3, 4.6, 3.2, 13, 13.8, "#a8553f"), R(-1.6, -0.9, 1.2, 1.2, 10, 15, "#f1ede4"), C(-1.6, -0.9, 0.6, 15, 16, "#a8553f", 8)])
    add("farol-cabo-branco", "PB", -7.1477, -34.7967, "Farol do Cabo Branco", "João Pessoa", [
        R(0, -4, 16, 6, 0, 0.25, AGUA), R(0, 2.5, 14, 6, 0, 2, "#c79b6b"), E(0, 1.5, 2.2, 0.8, 3, 2, 14, "#ece8df"),
        C(0, 1.5, 0.9, 14, 15.6, "#d34b3a", 8), C(0, 1.5, 1.1, 15.6, 16, "#ece8df", 8)])
    bastioes = [P([ret_girado(sx * 4.5, sy * 4.5, 3.6, 3.6, 45)], 0, 3.2, "#d8cdb4") for sx in (-1, 1) for sy in (-1, 1)]
    add("fortaleza-sao-jose-macapa", "AP", 0.0303, -51.0500, "Fortaleza de São José de Macapá", "Macapá", [
        R(0, -8, 16, 4, 0, 0.25, "#9fae9a"), R(0, 0, 14, 14, 0, 0.25, GRAMA), R(0, 0, 9, 9, 0.25, 3, "#d8cdb4"), *bastioes,
        R(0, 0, 5, 3, 3, 5, "#efe9dd"), R(0, 0, 5.2, 3.2, 5, 5.6, "#a8553f")])
    add("usina-do-gasometro", "RS", -30.0340, -51.2414, "Usina do Gasômetro", "Porto Alegre", [
        R(0, -5, 18, 4, 0, 0.25, AGUA), R(0, 1, 8, 5, 0, 6, "#b75b45"), R(0, 1, 7.6, 4.6, 6, 6.8, "#7f8a8f"),
        *cone(4.5, -1, 1.3, 0.75, 0, 26, "#b75b45", k=4, lados=10), C(4.5, -1, 0.9, 26, 26.8, "#8f4a38", 10)])
    return M


# Espanhol (mudança 59): nome e lugar de cada monumento.
ES = {
    "cristo-redentor": ("Cristo Redentor", "Río de Janeiro, Brasil"), "masp": ("MASP (Museo de Arte de São Paulo)", "São Paulo, Brasil"),
    "torre-eiffel": ("Torre Eiffel", "París, Francia"), "piramides-gize": ("Pirámides de Guiza", "Guiza, Egipto"),
    "estatua-liberdade": ("Estatua de la Libertad", "Nueva York, Estados Unidos"), "big-ben": ("Big Ben y el Parlamento", "Londres, Reino Unido"),
    "kremlin": ("Kremlin y Catedral de San Basilio", "Moscú, Rusia"), "taj-mahal": ("Taj Mahal", "Agra, India"),
    "cn-tower": ("Torre CN", "Toronto, Canadá"), "chichen-itza": ("Chichén Itzá (El Castillo)", "Yucatán, México"),
    "obelisco-buenos-aires": ("Obelisco", "Buenos Aires, Argentina"), "moais": ("Moáis (Ahu Tongariki)", "Isla de Pascua, Chile"),
    "machu-picchu": ("Machu Picchu", "Cusco, Perú"), "capitolio-havana": ("Capitolio", "La Habana, Cuba"),
    "mitad-del-mundo": ("Monumento a la Mitad del Mundo", "Quito, Ecuador"), "tikal": ("Tikal (Templo I)", "Petén, Guatemala"),
    "coliseu": ("Coliseo", "Roma, Italia"), "sagrada-familia": ("Sagrada Familia", "Barcelona, España"),
    "portao-brandemburgo": ("Puerta de Brandeburgo", "Berlín, Alemania"), "torre-de-belem": ("Torre de Belém", "Lisboa, Portugal"),
    "partenon": ("Partenón (Acrópolis)", "Atenas, Grecia"), "moinho-kinderdijk": ("Molinos de Kinderdijk", "Kinderdijk, Países Bajos"),
    "atomium": ("Atomium", "Bruselas, Bélgica"), "matterhorn": ("Cervino (Matterhorn)", "Zermatt, Suiza"),
    "palacio-cultura-varsovia": ("Palacio de la Cultura y la Ciencia", "Varsovia, Polonia"), "parlamento-budapeste": ("Parlamento", "Budapest, Hungría"),
    "pequena-sereia": ("La Sirenita", "Copenhague, Dinamarca"), "mae-patria-kiev": ("Monumento a la Madre Patria", "Kiev, Ucrania"),
    "hagia-sophia": ("Santa Sofía", "Estambul, Turquía"), "hallgrimskirkja": ("Hallgrímskirkja", "Reikiavik, Islandia"),
    "ponte-carlos": ("Puente de Carlos", "Praga, Chequia"), "castelo-de-bran": ("Castillo de Bran", "Bran, Rumania"),
    "kingdom-centre": ("Kingdom Centre", "Riad, Arabia Saudita"), "burj-khalifa": ("Burj Khalifa", "Dubái, Emiratos Árabes Unidos"),
    "petra": ("Petra (Al-Khazneh)", "Petra, Jordania"), "torre-azadi": ("Torre Azadi", "Teherán, Irán"),
    "zigurate-de-ur": ("Zigurat de Ur", "Nasiriya, Irak"), "mesquita-hassan-ii": ("Mezquita de Hasán II", "Casablanca, Marruecos"),
    "maqam-echahid": ("Maqam Echahid (Monumento a los Mártires)", "Argel, Argelia"), "lalibela": ("Iglesias de Lalibela (Bete Giyorgis)", "Lalibela, Etiopía"),
    "kilimanjaro": ("Kilimanjaro", "Tanzania"), "montanha-da-mesa": ("Montaña de la Mesa", "Ciudad del Cabo, Sudáfrica"),
    "zuma-rock": ("Roca Zuma", "Estado de Níger, Nigeria"), "mesquita-djenne": ("Gran Mezquita de Djenné", "Djenné, Malí"),
    "renascimento-africano": ("Monumento al Renacimiento Africano", "Dakar, Senegal"), "avenida-dos-baobas": ("Avenida de los Baobabs", "Morondava, Madagascar"),
    "grande-muralha": ("Gran Muralla", "Mutianyu, China"), "monte-fuji": ("Monte Fuji", "Honshu, Japón"),
    "n-seoul-tower": ("Torre N de Seúl", "Seúl, Corea del Sur"), "mesquita-faisal": ("Mezquita Faisal", "Islamabad, Pakistán"),
    "parlamento-bangladesh": ("Parlamento (Jatiya Sangsad Bhaban)", "Daca, Bangladés"), "everest": ("Monte Everest", "Himalaya, Nepal"),
    "sigiriya": ("Sigiriya", "Matale, Sri Lanka"), "shwedagon": ("Pagoda de Shwedagon", "Rangún, Myanmar"),
    "wat-arun": ("Wat Arun", "Bangkok, Tailandia"), "angkor-wat": ("Angkor Wat", "Siem Reap, Camboya"),
    "torres-petronas": ("Torres Petronas", "Kuala Lumpur, Malasia"), "marina-bay-sands": ("Marina Bay Sands", "Singapur"),
    "borobudur": ("Borobudur", "Java Central, Indonesia"), "bayterek": ("Torre Bayterek", "Astaná, Kazajistán"),
    "registan": ("Registán", "Samarcanda, Uzbekistán"), "estatua-gengis-khan": ("Estatua ecuestre de Gengis Kan", "Tsonjin Boldog, Mongolia"),
    "taipei-101": ("Taipei 101", "Taipéi, Taiwán"), "flame-towers": ("Flame Towers", "Bakú, Azerbaiyán"),
    "pha-that-luang": ("Pha That Luang", "Vientián, Laos"), "hotel-ryugyong": ("Hotel Ryugyong", "Pionyang, Corea del Norte"),
    "opera-de-sydney": ("Ópera de Sídney", "Sídney, Australia"), "sky-tower": ("Sky Tower", "Auckland, Nueva Zelanda"),
    "teatro-amazonas": ("Teatro Amazonas", "Manaos, Brasil"), "ver-o-peso": ("Mercado Ver-o-Peso", "Belém, Brasil"),
    "elevador-lacerda": ("Elevador Lacerda", "Salvador, Brasil"), "congresso-nacional": ("Congreso Nacional", "Brasilia, Brasil"),
    "jardim-botanico-curitiba": ("Jardín Botánico", "Curitiba, Brasil"), "ponte-hercilio-luz": ("Puente Hercílio Luz", "Florianópolis, Brasil"),
    "forte-dos-reis-magos": ("Fuerte de los Reyes Magos", "Natal, Brasil"), "catedral-fortaleza": ("Catedral Metropolitana", "Fortaleza, Brasil"),
    "palacio-dos-leoes": ("Palacio de los Leones", "São Luís, Brasil"), "igreja-sao-francisco-ouro-preto": ("Iglesia de San Francisco de Asís", "Ouro Preto, Brasil"),
    "tres-caixas-dagua": ("Tres Caixas d'Água", "Porto Velho, Brasil"), "monumento-aos-pioneiros": ("Monumento a los Pioneros", "Boa Vista, Brasil"),
    "convento-da-penha": ("Convento da Penha", "Vila Velha, Brasil"), "farol-cabo-branco": ("Faro del Cabo Branco", "João Pessoa, Brasil"),
    "fortaleza-sao-jose-macapa": ("Fortaleza de São José de Macapá", "Macapá, Brasil"), "usina-do-gasometro": ("Usina do Gasômetro", "Porto Alegre, Brasil"),
}



# ---------- segundo lote (02/12/2026, mudança 79): um monumento para cada país que faltava ----------
# Lista validada com o mantenedor (claude/monumentos-lista.md no projeto): 130 países. Trocas decididas:
# Israel = Massada (o Muro das Lamentações fica em Jerusalém Oriental, território ocupado), Ruanda = Palácio
# Real de Nyanza (no lugar do memorial do genocídio), Jamaica = Devon House (no lugar de uma casa-grande
# escravista). Itens com dois monumentos viraram um só. As peças saem de moldes simples (abaixo), com
# medidas e cores próprias de cada lugar. O lugar (cidade, país) usa o nome do país de site/data/paises.json.
PEDRA, CAL, TELHA, TIJOLO = "#b9ab8e", "#f1ede4", "#b5523b", "#a5533f"
COBRE, OURO, MADEIRA, PALHA = "#6fa58e", "#d4ac4a", "#6b4a33", "#a88d55"
BARRO, CINZA, ESCURO, ROCHA, MORRO = "#b98552", "#9a958c", "#4f545c", "#8a8172", "#6f9a58"


def telhado(x, y, w, d, b, h, cor, k=3, eixo="x"):
    """Telhado de duas águas em degraus; a cumeeira corre no eixo x (ou y)."""
    out = []
    for i in range(k):
        f = 1 - i / k
        ww, dd = (w, d * f) if eixo == "x" else (w * f, d)
        out.append(R(x, y, ww, dd, b + h * i / k, b + h * (i + 1) / k, cor))
    return out


def agulha(x, y, r, b, h, cor, lados=8):
    return cone(x, y, r, r * 0.15, b, b + h, cor, k=4, lados=lados)


def chao(w, d, cor=GRAMA, y=0.0):
    return [R(0, y, w, d, 0, 0.3, cor)] if cor else []


def morro(r, h, cor=MORRO, topo=0.7, lados=12, k=4):
    """Colina de topo plano (raio r embaixo, r*topo em cima); devolve as peças e a altura do topo."""
    return cone(0, 0, r, r * topo, 0.3, h, cor, k=k, lados=lados), h


def penhasco(w, d, h, cor=ROCHA, x=0.0, y=0.0, k=4):
    """Paredão de pedra em camadas que recuam."""
    return [R(x + (i % 2) * 0.3, y + i * 0.35, w * (1 - i * 0.08), d * (1 - i * 0.12), h * i / k, h * (i + 1) / k, cor) for i in range(k)]


def muros(w, d, b, h, cor, e=1.0, y=0.0):
    return [R(0, y - d / 2, w, e, b, b + h, cor), R(0, y + d / 2, w, e, b, b + h, cor),
            R(-w / 2, y, e, d, b, b + h, cor), R(w / 2, y, e, d, b, b + h, cor)]


def forte(w=14, d=11, h=2.6, cor=PEDRA, interno=CAL, teto=TELHA, base=GRAMA, alto=0.0, cor_morro=MORRO, bastioes=True, canhoes=True):
    out = chao(w + 8, d + 8, base)
    b = 0.3
    if alto:
        p, b = morro(max(w, d) * 0.8, alto, cor_morro)
        out += p
    out += muros(w, d, b, h, cor, 1.1)
    if bastioes:
        out += [R(sx * w / 2, sy * d / 2, 2.8, 2.8, b, b + h + 0.6, cor) for sx in (-1, 1) for sy in (-1, 1)]
    out += [R(0, d * 0.12, w * 0.45, d * 0.32, b, b + h + 1.6, interno), *telhado(0, d * 0.12, w * 0.47, d * 0.34, b + h + 1.6, 1.4, teto)]
    if canhoes:
        out += [R(x, -d / 2 - 0.9, 0.5, 1.4, b + h - 0.3, b + h + 0.2, ESCURO) for x in (-w / 4, 0, w / 4)]
    return out


def castelo(w=12, d=10, h=4, cor=PEDRA, teto="#8c4a3a", menagem=10, base=GRAMA, alto=0.0, cor_morro=MORRO, redondas=True, pontas=True):
    out = chao(w + 8, d + 8, base)
    b = 0.3
    if alto:
        p, b = morro(max(w, d) * 0.85, alto, cor_morro)
        out += p
    out += muros(w, d, b, h, cor)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * w / 2, sy * d / 2
            if redondas:
                out += [C(x, y, 1.7, b, b + h + 2, cor, 10)]
                out += agulha(x, y, 1.9, b + h + 2, 3.2, teto) if pontas else [C(x, y, 1.9, b + h + 2, b + h + 2.6, cor, 10)]
            else:
                out += [R(x, y, 3, 3, b, b + h + 2, cor)]
                out += telhado(x, y, 3.2, 3.2, b + h + 2, 2.2, teto) if pontas else [R(x, y, 3.3, 3.3, b + h + 2, b + h + 2.6, cor)]
    out += [R(0, d * 0.1, 4, 4, b, b + menagem, cor)]
    out += agulha(0, d * 0.1, 2.7, b + menagem, 3.5, teto) if pontas else [R(0, d * 0.1, 4.4, 4.4, b + menagem, b + menagem + 0.7, cor)]
    return out


def igreja(w=6, d=12, h=5, cor=CAL, teto=TELHA, torre=(0, -6.6, 2.8, 11), ponta="agulha", cor_ponta=None, base=GRAMA, b=0.3):
    out = chao(w + 8, d + 8, base) if base else []
    out += [R(0, 0, w, d, b, b + h, cor), *telhado(0, 0, w + 0.4, d, b + h, w * 0.45, teto, k=3, eixo="y")]
    if torre:
        tx, ty, tl, th = torre
        out += [R(tx, ty, tl, tl, b, b + th, cor)]
        cp = cor_ponta or teto
        if ponta == "agulha":
            out += agulha(tx, ty, tl * 0.62, b + th, th * 0.55, cp)
        elif ponta == "cupula":
            out += cupula(tx, ty, tl * 0.55, b + th, tl * 0.6, cp)
        elif ponta == "cebola":
            out += cebola(tx, ty, tl * 0.45, b + th, tl * 1.1, cp)
        elif ponta == "piramide":
            out += telhado(tx, ty, tl + 0.2, tl + 0.2, b + th, tl * 0.7, cp, k=3) + telhado(tx, ty, tl + 0.2, tl + 0.2, b + th, tl * 0.7, cp, k=3, eixo="y")
    return out


def catedral(w=10, d=16, h=7, cor=CAL, teto=TELHA, torre_h=15, ponta="agulha", cor_ponta=None, cupula_r=0.0, cor_cupula=None, base=PRACA):
    out = chao(w + 10, d + 8, base)
    out += [R(0, 1, w, d, 0.3, h, cor), *telhado(0, 1, w + 0.4, d, h, w * 0.4, teto, k=3, eixo="y")]
    fy = 1 - d / 2 - 1.2
    cp = cor_ponta or teto
    for x in (-w / 2 + 1.4, w / 2 - 1.4):
        out += [R(x, fy, 2.8, 2.8, 0.3, torre_h, cor)]
        if ponta == "agulha":
            out += agulha(x, fy, 1.8, torre_h, torre_h * 0.45, cp)
        elif ponta == "cupula":
            out += cupula(x, fy, 1.5, torre_h, 1.6, cp)
        elif ponta == "cebola":
            out += cebola(x, fy, 1.3, torre_h, 3, cp)
        else:
            out += [R(x, fy, 3.1, 3.1, torre_h, torre_h + 0.6, cor)]
    out += [R(0, fy + 0.2, w - 5.6, 1.2, 0.3, h + 1.8, cor)]
    if cupula_r:
        out += [C(0, 3, cupula_r * 0.85, h, h + 1.6, cor, 12), *cupula(0, 3, cupula_r, h + 1.6, cupula_r, cor_cupula or teto)]
    return out


def cupulada(w=14, d=14, h=6, cor=CAL, r=4.0, tambor=2.5, cor_cupula=COBRE, peq=0.0, base=PRACA, portico=True, lanterna=True, praca=None):
    out = chao(w + 10, d + 12, base, y=-2)
    if praca:
        rx, ry = praca
        out += [A(0, -d / 2 - ry, rx, ry, rx - 1, ry - 1, 0.3, 2.6, cor, 24)]
    out += [R(0, 0, w, d, 0.3, h, cor)]
    if portico:
        out += [R(0, -d / 2 - 0.9, w * 0.5, 1.8, 0.3, h, cor), *telhado(0, -d / 2 - 0.9, w * 0.55, 1.9, h, 1.6, cor, k=2, eixo="y")]
    out += [C(0, 0, r * 0.95, h, h + tambor, cor, 14), *cupula(0, 0, r, h + tambor, r * 1.1, cor_cupula, k=4, lados=14)]
    topo = h + tambor + r * 1.1
    if lanterna:
        out += [C(0, 0, r * 0.22, topo, topo + 1.4, cor, 8), *agulha(0, 0, r * 0.18, topo + 1.4, 1.3, OURO)]
    if peq:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (w / 2 - peq), sy * (d / 2 - peq)
                out += [C(x, y, peq * 0.8, h, h + 1, cor, 10), *cupula(x, y, peq * 0.85, h + 1, peq, cor_cupula, k=3, lados=10)]
    return out


def mesquita(w=12, d=10, h=4, cor=CAL, r=3.5, cor_cupula=CAL, minaretes=((-7.5, -5.5, 15), (7.5, -5.5, 15)), cor_min=None, base=PRACA, peq=0):
    out = chao(w + 10, d + 10, base)
    out += [R(0, 0, w, d, 0.3, h, cor), C(0, 0, r * 0.9, h, h + 1, cor, 14), *cupula(0, 0, r, h + 1, r, cor_cupula, k=4, lados=14),
            *agulha(0, 0, 0.3, h + 1 + r, 1.6, OURO, 6)]
    for x, y, t in minaretes:
        cm = cor_min or cor
        out += [C(x, y, 0.9, 0.3, t * 0.75, cm, 8), C(x, y, 1.25, t * 0.75, t * 0.79, cm, 8), C(x, y, 0.7, t * 0.79, t * 0.92, cm, 8),
                *agulha(x, y, 0.8, t * 0.92, t * 0.12, cor_cupula, 8)]
    for i in range(peq):
        x = -w / 2 + (i + 0.5) * w / peq
        out += cupula(x, -d / 2 + 1.2, 1.1, h, 1.2, cor_cupula, k=3, lados=8)
    return out


def mesquita_barro(h=16, w0=4.5, w1=1.6, cor=BARRO, sala=(12, 8, 3.5), pinaculos=7, estacas=True, base=AREIA, torres=((0, -2.5),)):
    out = chao(18, 16, base)
    sw, sd, sh = sala
    out += [R(0, 2, sw, sd, 0.3, sh, cor)]
    out += [R(-sw / 2 + (i + 0.5) * sw / pinaculos, 2 - sd / 2, 0.8, 0.8, sh, sh + 1.3, cor) for i in range(pinaculos)]
    for tx, ty in torres:
        out += torre(tx, ty, w0, w1, 0.3, h, cor, k=6)
        if estacas:
            for i in range(1, 6):
                z = h * i / 6.4
                wz = w0 + (w1 - w0) * i / 6.4
                out += [R(tx, ty, wz + 1.3, 0.25, z, z + 0.3, MADEIRA), R(tx, ty, 0.25, wz + 1.3, z, z + 0.3, MADEIRA)]
    return out


def palacio(w=24, d=7, h=5, cor="#e8c46a", teto="#7b8a8f", centro=(8, 2.0, 1.5), cupula_r=0.0, cor_cupula=None, base=PRACA, alas=0.0):
    out = chao(w + 6, d + 12, base, y=-2)
    out += [R(0, 0, w, d, 0.3, h, cor), *telhado(0, 0, w, d + 0.3, h, 1.6, teto, k=2)]
    if alas:
        out += [R(sx * (w / 2 - 1.5), -d / 2 - alas / 2, 3, alas, 0.3, h, cor) for sx in (-1, 1)]
    cw, extra, frente = centro
    if cw:
        out += [R(0, -frente / 2, cw, d + frente, 0.3, h + extra, cor), *telhado(0, -frente / 2, cw, d + frente, h + extra, 1.8, teto, k=2, eixo="y")]
    if cupula_r:
        out += [C(0, 0.5, cupula_r * 0.9, h + extra, h + extra + 1.4, cor, 12), *cupula(0, 0.5, cupula_r, h + extra + 1.4, cupula_r, cor_cupula or teto)]
    return out


def relogio(x, y, l, b, h, cor, teto, mostrador=CAL):
    """Torre do relógio com telhado em pirâmide."""
    return [R(x, y, l, l, b, b + h, cor), R(x, y - l / 2 - 0.05, l * 0.55, 0.15, b + h - l * 0.9, b + h - l * 0.3, mostrador),
            *telhado(x, y, l + 0.3, l + 0.3, b + h, l * 0.8, teto, k=3), *telhado(x, y, l + 0.3, l + 0.3, b + h, l * 0.8, teto, k=3, eixo="y")]


def templo(w=14, d=8, h=6, cor=PEDRA, ruina=False, base=AREIA, n=6, cella=True, x0=0.0):
    out = chao(w + 6, d + 6, base)
    out += [R(x0, 0, w, d, 0.3, 1.2, cor)]
    xs = [x0 - w / 2 + 1 + i * (w - 2) / (n - 1) for i in range(n)]
    altos = [h - (2.5 if ruina and i % 3 == 1 else 0) for i in range(n)]
    out += [C(x, -d / 2 + 1, 0.55, 1.2, 1.2 + a, cor, 8) for x, a in zip(xs, altos)]
    if not ruina:
        out += [C(x, d / 2 - 1, 0.55, 1.2, 1.2 + h, cor, 8) for x in xs]
        out += [R(x0, 0, w - 0.5, d - 0.5, 1.2 + h, 2.2 + h, cor), *telhado(x0, 0, w - 0.5, d - 0.5, 2.2 + h, 1.4, cor, k=2)]
    if cella:
        out += [R(x0, 0.8, w * 0.55, d * 0.45, 1.2, 1.2 + (h * 0.45 if ruina else h), cor)]
    return out


def arco(w=10, h=10, cor=CAL, d=3.0, base=PRACA, vao=0.45, topo=None):
    out = chao(w + 8, d + 10, base)
    p = w * (1 - vao) / 2
    out += [R(-w / 2 + p / 2, 0, p, d, 0.3, h, cor), R(w / 2 - p / 2, 0, p, d, 0.3, h, cor), R(0, 0, w, d, h, h + w * 0.18, cor)]
    if topo:
        out += topo(h + w * 0.18)
    return out


def figura(x, y, b, alt, cor, bracos="baixo", lado=1.0):
    """Estátua humana simples de altura alt a partir de b, de frente para o sul."""
    s = alt / 10
    out = [R(x, y, 2.2 * s, 1.3 * s, b, b + 4.2 * s, cor), R(x, y, 2.6 * s, 1.4 * s, b + 4.2 * s, b + 7.8 * s, cor),
           C(x, y, 0.75 * s, b + 7.8 * s, b + 8.2 * s, cor, 6), C(x, y, 0.95 * s, b + 8.2 * s, b + 9.8 * s, cor, 8)]
    if bracos == "abertos":
        out += [R(x, y, 9 * s, 0.9 * s, b + 6.7 * s, b + 7.6 * s, cor)]
    elif bracos == "cima":
        out += [R(x - 1.6 * s, y, 0.8 * s, 0.8 * s, b + 6.5 * s, b + 12 * s, cor), R(x + 1.6 * s, y, 0.8 * s, 0.8 * s, b + 6.5 * s, b + 12 * s, cor)]
    elif bracos == "um":
        out += [R(x + 1.7 * s * lado, y, 0.8 * s, 0.8 * s, b + 6.5 * s, b + 12 * s, cor), R(x - 1.6 * s * lado, y, 0.8 * s, 0.8 * s, b + 4.5 * s, b + 7.6 * s, cor)]
    else:
        out += [R(x - 1.6 * s, y, 0.7 * s, 0.8 * s, b + 4.4 * s, b + 7.6 * s, cor), R(x + 1.6 * s, y, 0.7 * s, 0.8 * s, b + 4.4 * s, b + 7.6 * s, cor)]
    return out


def casarao(w=14, d=8, h=6, cor=CAL, teto="#7e7a72", varanda=True, cor_varanda=CAL, andares=2, base=GRAMA):
    out = chao(w + 8, d + 10, base, y=-1)
    out += [R(0, 0, w, d, 0.3, h, cor), *telhado(0, 0, w + 0.4, d + 0.4, h, 2.2, teto, k=3)]
    if varanda:
        vy = -d / 2 - 1.2
        out += [C(-w / 2 + 0.8 + i * (w - 1.6) / 5, vy - 0.9, 0.25, 0.3, h - 0.3, cor_varanda, 6) for i in range(6)]
        for a in range(1, andares):
            z = 0.3 + (h - 0.3) * a / andares
            out += [R(0, vy, w, 2.2, z - 0.3, z, cor_varanda)]
        out += [R(0, vy, w, 2.4, h - 0.3, h + 0.2, teto)]
    return out


def cabana(x, y, r, h, b=0.3, parede="#8a6a45", palha=PALHA, ponta=0.0):
    """Casa redonda de palha (o teto cobre quase tudo)."""
    out = [C(x, y, r * 0.9, b, b + h * 0.25, parede, 12), *cupula(x, y, r, b + h * 0.2, h * 0.8, palha, k=4, lados=12)]
    if ponta:
        out += agulha(x, y, 0.5, b + h, ponta, palha, 6)
    return out


def agua(w, d, y=0.0, x=0.0):
    return [R(x, y, w, d, 0, 0.25, AGUA)]


def ilha(r, b=0.25, cor=GRAMA, x=0.0, y=0.0):
    return [C(x, y, r, 0.25, b + 0.8, ROCHA, 14), C(x, y, r * 0.92, b + 0.8, b + 1.3, cor, 14)]


def arvores(pts, h=2.6, cor=MATA):
    return [C(x, y, 0.9, 0.3, h, cor, 7) for x, y in pts]


def colunas_linha(x0, x1, y, n, r, b, t, cor):
    return [C(x0 + i * (x1 - x0) / (n - 1), y, r, b, t, cor, 8) for i in range(n)]


def lote2():
    PA = json.load(open(os.path.join(RAIZ, "site", "data", "paises.json"), encoding="utf-8"))
    PA = PA.get("paises", PA)
    M = []

    def add(id_, pais, lat, lon, nomes, cidade, pecas, prio=3, escala=None):
        """nomes = (pt, en, es); cidade = texto único ou (pt, en, es)."""
        cid = (cidade, cidade, cidade) if isinstance(cidade, str) else cidade
        p = PA[pais]
        m = {"id": id_, "pais": pais, "prio": prio, "lat": lat, "lon": lon, "nome_pt": nomes[0], "nome_en": nomes[1],
             "lugar_pt": f"{cid[0]}, {p['nome_pt']}", "lugar_en": f"{cid[1]}, {p['nome_en']}", "pecas": pecas}
        if escala:
            m["escala"] = escala
        ES[id_] = (nomes[2], f"{cid[2]}, {p['nome_es']}")
        M.append(m)

    # ---------------- Américas ----------------
    add("estaleiro-nelson", "AG", 17.0072, -61.7623, ("Estaleiro Naval de Nelson", "Nelson's Dockyard", "Astillero de Nelson"), "English Harbour", [
        *agua(26, 8, y=-6), R(0, 2, 26, 10, 0, 0.3, GRAMA), R(-5, 3, 10, 4.5, 0.3, 3.4, "#c9b48c"), *telhado(-5, 3, 10.4, 4.8, 3.4, 1.6, "#8a5a44"),
        R(6, 3.5, 8, 4, 0.3, 3, "#d8c7a4"), *telhado(6, 3.5, 8.4, 4.3, 3, 1.4, "#8a5a44"),
        *colunas_linha(-9.5, -0.5, -0.6, 6, 0.45, 0.3, 2.8, "#c9b48c"), R(-2, -4.5, 3, 1.2, 0.2, 0.9, CAL), C(-2, -4.5, 0.12, 0.9, 9, "#5b4a3a", 4),
        R(4, -5.2, 5, 1.4, 0.2, 1.1, "#3f5f7a"), C(4, -5.2, 0.12, 1.1, 8, "#5b4a3a", 4)])
    degraus = [R(0, -7 + i * 0.9, 3.2, 1.0, 0.3, 0.3 + i * 0.55, "#d9cfb6") for i in range(12)]
    add("escadaria-da-rainha", "BS", 25.0729, -77.3384, ("Escadaria da Rainha", "Queen's Staircase", "Escalera de la Reina"), "Nassau", [
        *chao(18, 18, MATA), *penhasco(5, 16, 7.5, "#cdbf98", x=-4.6), *penhasco(5, 16, 7.5, "#c7b891", x=4.6), *degraus,
        R(0, 6, 12, 5, 6.9, 7.2, GRAMA), *muros(6, 4, 7.2, 1.6, "#d9cfb6", 0.7, y=6.5), *arvores([(-7, -6), (7, -5), (-7, 2), (7.5, 1)], 4)])
    add("parlamento-barbados", "BB", 13.0970, -59.6146, ("Edifícios do Parlamento", "Parliament Buildings", "Edificios del Parlamento"), "Bridgetown", [
        *palacio(20, 6, 5, "#d9cdb4", "#7d8a6f", centro=(0, 0, 0), base=PRACA), *relogio(7.5, -3.5, 2.6, 0.3, 11, "#d9cdb4", "#7d8a6f"),
        *colunas_linha(-8, 4, -3.4, 7, 0.4, 0.3, 4.6, "#cfc2a6")])
    add("caana-caracol", "BZ", 16.7639, -89.1174, ("Pirâmide de Caana (Caracol)", "Caana Pyramid (Caracol)", "Pirámide de Caana (Caracol)"), "Caracol", [
        *chao(24, 24, "#4f7d45"), DEG(0, 0, 18, 6, 11, "#bdb3a0", "#b0a692", 0.3), R(0, -6.5, 3, 5, 0.3, 9, "#c4baa6"),
        R(-3, 1.5, 3, 3, 11.3, 14, "#b0a692"), R(3, 1.5, 3, 3, 11.3, 14, "#b0a692"), R(0, 2.5, 3, 3, 11.3, 15, "#a89e8a"),
        *arvores([(-10, -9), (10, -8), (-10, 9), (10, 9)], 3.2, "#3f6e3a")], prio=4)
    add("porta-do-sol", "BO", -16.5547, -68.6736, ("Porta do Sol (Tiwanaku)", "Gate of the Sun (Tiwanaku)", "Puerta del Sol (Tiwanaku)"), "Tiwanaku", [
        *chao(18, 12, "#b9a77d"), R(0, 0, 12, 4, 0.3, 0.8, "#9c9384"), R(-3.9, 0, 3.2, 1.4, 0.8, 6.4, "#8f877a"), R(3.9, 0, 3.2, 1.4, 0.8, 6.4, "#8f877a"),
        R(0, 0, 11, 1.4, 6.4, 9.6, "#8f877a"), R(0, -0.75, 3, 0.15, 7.2, 9.2, "#7d7568"), R(-7.5, 3.5, 1.2, 1.2, 0.3, 4.5, "#9c9384"), R(7.5, 3.5, 1.2, 1.2, 0.3, 4.5, "#9c9384")])
    nv = [R(0, 0, 18 - i * 3.6, 14 - i * 2.8, 0.3 + i * 2.2, 2.5 + i * 2.2, "#b7ab92" if i % 2 else "#c2b79e") for i in range(4)]
    add("castelo-san-felipe", "CO", 10.4227, -75.5393, ("Castelo de San Felipe de Barajas", "Castillo San Felipe de Barajas", "Castillo San Felipe de Barajas"), "Cartagena", [
        *chao(24, 20, MORRO), *nv, *[C(x, y, 0.6, 9.1, 10.6, "#c2b79e", 6) for x, y in ((-3, -2), (3, -2), (0, 2))],
        R(0, -7.2, 2.5, 1.2, 0.3, 4.4, "#a99d84")], prio=3)
    add("teatro-nacional-cr", "CR", 9.9334, -84.0770, ("Teatro Nacional", "National Theatre", "Teatro Nacional"), "San José", [
        *palacio(18, 9, 6, "#e7dcc6", "#6e7b82", centro=(7, 1.8, 2), base=PRACA), *colunas_linha(-2.8, 2.8, -6.3, 4, 0.4, 0.3, 6, CAL),
        *figura(-2.5, -1, 9.5, 2.2, "#4c5a5e"), *figura(2.5, -1, 9.5, 2.2, "#4c5a5e"), *figura(0, -1, 9.5, 2.4, "#4c5a5e")])
    add("forte-shirley", "DM", 15.5856, -61.4650, ("Forte Shirley", "Fort Shirley", "Fuerte Shirley"), "Portsmouth",
        forte(13, 9, 2.4, "#a89d8a", "#c4b9a5", "#7d6a5a", base=MATA, alto=2.0, cor_morro="#5f8a4e"))
    add("divino-salvador", "SV", 13.7016, -89.2243, ("Monumento ao Divino Salvador do Mundo", "Monument to the Divine Savior of the World", "Monumento al Divino Salvador del Mundo"), "San Salvador", [
        *chao(14, 14, PRACA), R(0, 0, 5, 5, 0.3, 1.5, "#d9d5cc"), R(0, 0, 2.4, 2.4, 1.5, 14, "#e6e2d8"), *esfera(0, 0, 2.2, 16, "#5d84b3", k=4),
        *figura(0, 0, 18.1, 4.5, "#e9e5dc")])
    add("forte-george-granada", "GD", 12.0503, -61.7533, ("Forte George", "Fort George", "Fuerte George"), ("St. George's", "St. George's", "Saint George"),
        forte(14, 11, 2.8, "#b2a58f", "#d8c9ad", TELHA, base=MATA, alto=3.0, cor_morro="#5f8a4e"))
    add("catedral-georgetown", "GY", 6.8134, -58.1599, ("Catedral Anglicana de São Jorge", "St. George's Anglican Cathedral", "Catedral anglicana de San Jorge"), "Georgetown", [
        *catedral(9, 18, 8, "#f2efe8", "#7d8287", 12, ponta="nenhuma", base=GRAMA), R(0, 1, 3.6, 3.6, 8, 15, "#f2efe8"), *agulha(0, 1, 2.2, 15, 7, "#7d8287")])
    citadela = [(-8, 5), (8, 5), (6, -3), (0, -9), (-6, -3)]
    add("cidadela-laferriere", "HT", 19.5733, -72.2436, ("Cidadela Laferrière", "Citadelle Laferrière", "Ciudadela Laferrière"), "Milot", [
        *chao(24, 24, "#4f7d45"), *cone(0, 0, 11, 7, 0.3, 5, ["#5f8a4e", "#5f8a4e", "#6b7f52", "#7d7a62"], k=4, lados=12),
        P([citadela], 5, 11, "#9a8f7c"), P([[(x * 0.85, y * 0.85 + 0.3) for x, y in citadela]], 11, 12.2, "#8a7f6c"),
        R(0, 3, 6, 3, 12.2, 13.4, "#a49985")], prio=3)
    add("copan", "HN", 14.8378, -89.1422, ("Ruínas Maias de Copán", "Copán Maya Ruins", "Ruinas mayas de Copán"), "Copán Ruinas", [
        *chao(24, 22, "#5f8a4e"), DEG(3, 4, 13, 5, 8, "#a99f8b", "#9c927e", 0.3), R(3, -2.5, 3.5, 3, 0.3, 6, "#b0a692"),
        R(-6, -4, 8, 2, 0.3, 1.6, "#a99f8b"), R(-6, 0, 8, 2, 0.3, 1.6, "#a99f8b"), *[R(x, -8, 0.9, 0.7, 0.3, 4, "#9a907c") for x in (-8, -4, 0, 6)],
        *arvores([(-10, 8), (10, 9), (-10, -9)], 3.4, "#3f6e3a")])
    add("devon-house", "JM", 18.0114, -76.7854, ("Devon House", "Devon House", "Devon House"), "Kingston", [
        *casarao(14, 8, 6, "#f3efe6", "#6d7268", varanda=True, cor_varanda="#f6f3ec", andares=2, base=GRAMA),
        R(0, 0, 4, 3, 8.2, 9.2, "#f3efe6"), *telhado(0, 0, 4.2, 3.2, 9.2, 1, "#6d7268", k=2),
        *arvores([(-9, -6), (9, -6), (-9, 3), (9, 3)], 4, MATA), C(0, -9, 1.4, 0.3, 0.8, "#d9d5cc", 10)])
    add("catedral-leon", "NI", 12.4347, -86.8781, ("Catedral de León", "León Cathedral", "Catedral de León"), "León", [
        *cupulada(16, 18, 7, "#f4f1ea", 3.2, 1.5, "#f4f1ea", peq=2.2, base=PRACA, portico=False, lanterna=True),
        *[p for x in (-6, 6) for p in [R(x, -9.5, 3.4, 3.4, 0.3, 12, "#f4f1ea"), *cupula(x, -9.5, 1.6, 12, 1.8, "#f4f1ea", k=3)]],
        R(0, -9.6, 8.6, 1.4, 0.3, 10, "#f4f1ea")], prio=3)
    add("eclusas-canal-panama", "PA", 8.9969, -79.5913, ("Eclusas do Canal do Panamá (Miraflores)", "Panama Canal Locks (Miraflores)", "Esclusas del Canal de Panamá (Miraflores)"), ("Cidade do Panamá", "Panama City", "Ciudad de Panamá"), [
        *chao(30, 22, GRAMA), R(-3.5, 0, 5, 24, 0, 0.6, AGUA), R(3.5, 0, 5, 24, 0, 0.6, AGUA),
        R(-6.6, 0, 1.2, 24, 0.3, 2, "#c9c5bb"), R(0, 0, 2, 24, 0.3, 2, "#c9c5bb"), R(6.6, 0, 1.2, 24, 0.3, 2, "#c9c5bb"),
        R(-3.5, 2, 5, 0.6, 0.3, 2.2, ESCURO), R(3.5, -3, 5, 0.6, 0.3, 2.2, ESCURO),
        R(-3.5, -5, 3.6, 11, 0.6, 2.4, "#b3402f"), R(-3.5, -7.5, 3.2, 3, 2.4, 6.5, "#f1efe9"), R(-3.5, -1, 3.6, 4, 2.4, 3.6, "#2f6fb3"),
        R(10.5, 4, 5, 3.5, 0.3, 4.5, "#e8e4da"), *telhado(10.5, 4, 5.3, 3.8, 4.5, 1.2, TELHA)], prio=2)
    add("palacio-de-los-lopez", "PY", -25.2786, -57.6377, ("Palácio de los López", "López Palace", "Palacio de los López"), ("Assunção", "Asunción", "Asunción"), [
        *palacio(20, 8, 5, "#f2efe8", "#c9c5bb", centro=(0, 0, 0), base=GRAMA), R(0, -1, 4, 4, 5, 9, "#f2efe8"), R(0, -1, 3, 3, 9, 11, "#f2efe8"),
        R(0, -1, 3.4, 3.4, 11, 11.5, "#e6e2d8"), *colunas_linha(-9, 9, -4.6, 10, 0.35, 0.3, 4.6, CAL)])
    add("alcazar-de-colon", "DO", 18.4776, -69.8832, ("Alcázar de Colón", "Alcázar de Colón", "Alcázar de Colón"), "Santo Domingo", [
        *chao(22, 16, PRACA), R(0, 0, 18, 6, 0.3, 7, "#c7b38a"), R(0, 0, 18.4, 6.4, 7, 7.5, "#bba67d"),
        *[R(x, -3.3, 1.1, 0.8, 0.3, 7, "#bba67d") for x in (-8.5, -5.1, -1.7, 1.7, 5.1, 8.5)], R(0, -3.6, 18, 0.5, 3.4, 3.9, "#bba67d")])
    add("forte-rodney", "LC", 14.0916, -60.9619, ("Forte Rodney", "Fort Rodney", "Fuerte Rodney"), "Pigeon Island", [
        *agua(24, 6, y=-9), *cone(0, 1, 10, 4, 0.3, 7, ["#5f8a4e", "#6b9056", "#7a9a60", "#8a8172"], k=4, lados=11),
        *muros(5, 4, 7, 1.4, "#9a8f7c", 0.7, y=1), *[R(x, -0.7, 0.4, 1.3, 7.8, 8.3, ESCURO) for x in (-1, 1)]])
    add("brimstone-hill", "KN", 17.3473, -62.8376, ("Fortaleza de Brimstone Hill", "Brimstone Hill Fortress", "Fortaleza de Brimstone Hill"), ("São Cristóvão", "Saint Kitts", "San Cristóbal"),
        forte(14, 10, 3.2, "#8e8576", "#a59b89", "#6e6458", base=MATA, alto=6.0, cor_morro="#5f8a4e"), prio=3)
    add("forte-charlotte", "VC", 13.1600, -61.2445, ("Forte Charlotte", "Fort Charlotte", "Fuerte Charlotte"), "Kingstown",
        forte(16, 7, 2.6, "#a49a88", "#d6c7a8", TELHA, base=MATA, alto=4.0, cor_morro="#5f8a4e"))
    add("catedral-paramaribo", "SR", 5.8272, -55.1530, ("Catedral Basílica de São Pedro e São Paulo", "Cathedral Basilica of Saints Peter and Paul", "Catedral Basílica de San Pedro y San Pablo"), "Paramaribo",
        catedral(10, 18, 8, "#efe7d6", "#8a8f94", 14, ponta="agulha", cor_ponta="#8a8f94", base=GRAMA))
    add("red-house", "TT", 10.6545, -61.5115, ("Red House (Parlamento)", "Red House (Parliament)", "Red House (Parlamento)"), ("Port of Spain", "Port of Spain", "Puerto España"),
        palacio(22, 9, 6, "#c0392b", "#8d8f8c", centro=(6, 2, 1.5), cupula_r=3.0, cor_cupula="#d8d2c4", base=PRACA, alas=3))
    dedos = [(-4.5, 0.5, 0.9, 6), (-2.1, 1.3, 1, 9), (0.4, 1.4, 1.05, 10), (2.9, 0.9, 1, 8.5), (5.4, -1.5, 1, 5)]
    add("la-mano", "UY", -34.9377, -54.9374, ("Monumento La Mano", "La Mano (The Hand)", "La Mano"), "Punta del Este", [
        *chao(18, 14, "#e8d9b0"), *[p for x, y, r, t in dedos for p in cone(x, y, r * 1.1, r * 0.8, 0.3, t, "#e7e3da", k=3, lados=8)]])
    add("panteao-venezuela", "VE", 10.5129, -66.9136, ("Panteão Nacional", "National Pantheon", "Panteón Nacional"), "Caracas", [
        *igreja(9, 14, 7, "#f2efe8", "#c9c5bb", torre=(0, -7.4, 3.4, 13), ponta="agulha", cor_ponta="#e6e2d8", base=PRACA),
        R(-3.6, -7.4, 1.8, 1.8, 0.3, 9, "#f2efe8"), R(3.6, -7.4, 1.8, 1.8, 0.3, 9, "#f2efe8"),
        *agulha(-3.6, -7.4, 1.1, 9, 3, "#e6e2d8"), *agulha(3.6, -7.4, 1.1, 9, 3, "#e6e2d8")])

    # ---------------- Europa ----------------
    add("castelo-kruje", "AL", 41.5127, 19.7922, ("Castelo de Krujë", "Krujë Castle", "Castillo de Krujë"), "Krujë", [
        *chao(22, 20, MORRO), *cone(0, 0, 10, 7, 0.3, 5, ["#6f9a58", "#77945a", "#8a8a6a", "#9a9078"], k=4, lados=11),
        *muros(11, 9, 5, 1.8, "#b8a98c", 0.8), C(-3, 1, 1.3, 5, 13, "#c2b496", 10), C(-3, 1, 1.6, 13, 13.6, "#b8a98c", 10),
        R(3, 1.5, 5, 3.5, 5, 7.5, "#e8e2d4"), *telhado(3, 1.5, 5.2, 3.7, 7.5, 1.2, TELHA)])
    add("santa-coloma", "AD", 42.4936, 1.5078, ("Igreja de Santa Coloma", "Church of Santa Coloma", "Iglesia de Santa Coloma"), ("Andorra-a-Velha", "Andorra la Vella", "Andorra la Vieja"), [
        *igreja(5, 9, 4, "#b5a68c", "#6b6560", torre=None, base=GRAMA), C(0, -6, 1.8, 0.3, 9, "#b5a68c", 12), *cupula(0, -6, 1.9, 9, 1.4, "#6b6560", k=2)])
    add("schonbrunn", "AT", 48.1845, 16.3122, ("Palácio de Schönbrunn", "Schönbrunn Palace", "Palacio de Schönbrunn"), ("Viena", "Vienna", "Viena"), [
        *palacio(28, 7, 6, "#e8c25c", "#7f8c8d", centro=(9, 1, 2), base=PRACA, alas=6), R(0, -12, 24, 8, 0.3, 0.4, GRAMA), C(0, -12, 2, 0.4, 0.8, AGUA, 12)], prio=2)
    add("castelo-mir", "BY", 53.4513, 26.4728, ("Castelo de Mir", "Mir Castle", "Castillo de Mir"), "Mir",
        castelo(12, 12, 6, "#b5523b", "#7c5a3f", menagem=11, base=GRAMA, redondas=False, pontas=True), prio=3)
    arco_ponte = [R(x, 0, 1.8, 3, 0.3 + 6.5 * math.cos(math.radians(x * 11)) ** 0.6 - 0.8, 0.3 + 6.5 * math.cos(math.radians(x * 11)) ** 0.6, "#d6cfbf") for x in (-6, -4.2, -2.4, -0.6, 0.6, 2.4, 4.2, 6)]
    add("stari-most", "BA", 43.3373, 17.8150, ("Ponte Velha (Stari Most)", "Old Bridge (Stari Most)", "Puente Viejo (Stari Most)"), "Mostar", [
        R(0, 0, 26, 20, 0, 0.25, "#5f8a4e"), R(0, 0, 12, 20, 0, 0.35, "#4f9a8e"), *arco_ponte,
        R(-10, 0, 8, 5, 0.3, 4.2, "#cfc7b6"), R(10, 0, 8, 5, 0.3, 4.2, "#cfc7b6"), R(-10, 0, 3.6, 3.6, 4.2, 9, "#d6cfbf"), *telhado(-10, 0, 4, 4, 9, 1.6, "#8c6a5a"),
        R(10, 0, 3.6, 3.6, 4.2, 8, "#d6cfbf"), *telhado(10, 0, 4, 4, 8, 1.6, "#8c6a5a")])
    add("alexandre-nevsky", "BG", 42.6959, 23.3328, ("Catedral de Alexandre Nevsky", "Alexander Nevsky Cathedral", "Catedral de Alejandro Nevski"), ("Sófia", "Sofia", "Sofía"), [
        *cupulada(16, 16, 6, "#e4dfd2", 4, 2.5, OURO, peq=2.4, base=PRACA, portico=True), R(0, -9.5, 3.4, 3.4, 0.3, 14, "#e4dfd2"), *cupula(0, -9.5, 1.8, 14, 2.2, OURO, k=3),
        *[p for x in (-5, 5) for p in cupula(x, 0, 1.8, 6, 1.6, "#5f9a82", k=3)]], prio=2)
    add("muralhas-dubrovnik", "HR", 42.6412, 18.1100, ("Muralhas de Dubrovnik", "Walls of Dubrovnik", "Murallas de Dubrovnik"), "Dubrovnik", [
        R(0, -6, 30, 12, 0, 0.25, AGUA), A(0, 1, 12, 8, 11, 7, 0.3, 4.5, "#d9cdb2", 24), R(0, 1, 21, 13, 0.3, 0.5, "#cfc4ab"),
        *[R(x, y, 3.6, 3, 0.5, 3.6, "#e9e1cf") for x, y in ((-6, 3), (-2, 4), (2, 2), (6, 4), (-4, -1.5), (4, -1.5), (0, 6))],
        *[p for x, y in ((-6, 3), (-2, 4), (2, 2), (6, 4), (-4, -1.5), (4, -1.5), (0, 6)) for p in telhado(x, y, 3.8, 3.2, 3.6, 1.2, "#c8553f", k=2)],
        C(4, 8.5, 2.2, 0.3, 8, "#d9cdb2", 12), C(4, 8.5, 2.5, 8, 8.8, "#cfc4ab", 12)], prio=2)
    add("castelo-bratislava", "SK", 48.1420, 17.1000, ("Castelo de Bratislava", "Bratislava Castle", "Castillo de Bratislava"), "Bratislava", [
        *chao(22, 18, MORRO), *cone(0, 0, 9, 7, 0.3, 3.5, MORRO, k=2, lados=12), R(0, 0, 11, 8, 3.5, 10, "#f2efe8"),
        *telhado(0, 0, 11.3, 8.3, 10, 2.2, "#c0503a"), *[p for sx in (-1, 1) for sy in (-1, 1) for p in [R(sx * 4.8, sy * 3.3, 2.2, 2.2, 10, 13, "#f2efe8"), *telhado(sx * 4.8, sy * 3.3, 2.5, 2.5, 13, 1.5, "#c0503a")]]])
    add("igreja-bled", "SI", 46.3625, 14.0903, ("Igreja da Assunção (Ilha de Bled)", "Church of the Assumption (Bled Island)", "Iglesia de la Asunción (isla de Bled)"), "Bled", [
        R(0, 0, 28, 24, 0, 0.25, "#5aa0b8"), *ilha(7.5, 0.25, GRAMA), *igreja(4, 7, 3.5, "#f4f1ea", "#b5523b", torre=(0, -4.4, 2, 9), ponta="agulha", cor_ponta="#c8a14a", base=None, b=1.55),
        *arvores([(-4.5, 2), (4.5, 1), (3.5, -4), (-4, -3)], 4.5)])
    add("prefeitura-tallinn", "EE", 59.4371, 24.7452, ("Prefeitura Medieval de Tallinn", "Tallinn Town Hall", "Ayuntamiento de Tallin"), ("Tallinn", "Tallinn", "Tallin"), [
        *chao(20, 14, PRACA), R(0, 1, 14, 6, 0.3, 7, "#cfc6b2"), *telhado(0, 1, 14.4, 6.4, 7, 3, "#6b6560"), *colunas_linha(-6, 6, -2.5, 7, 0.35, 0.3, 2.6, "#bfb6a2"),
        R(4.5, 0, 2.6, 2.6, 7, 13, "#cfc6b2"), C(4.5, 0, 1.3, 13, 15, "#cfc6b2", 8), *agulha(4.5, 0, 1.2, 15, 5, "#3f7a55")])
    add("catedral-helsinque", "FI", 60.1705, 24.9522, ("Catedral de Helsinque", "Helsinki Cathedral", "Catedral de Helsinki"), ("Helsinque", "Helsinki", "Helsinki"), [
        *[R(0, -9 - i * 0.6, 18, 0.7, 0.3, 0.3 + (i + 1) * 0.35, "#d9d5cc") for i in range(5)],
        *cupulada(14, 14, 7, "#f6f4ef", 3.8, 3, "#5f9a82", peq=2.0, base=PRACA, portico=True)], prio=2)
    add("rochedo-cashel", "IE", 52.5200, -7.8906, ("Rochedo de Cashel", "Rock of Cashel", "Roca de Cashel"), "Cashel", [
        *chao(22, 20, "#6f9a58"), *cone(0, 0, 9.5, 7.5, 0.3, 4, ["#7d7a6a", "#8a8474", "#6f9a58", "#7ea468"], k=4, lados=11),
        R(0, 1, 9, 4, 4, 9, "#a39e93"), R(0, 1, 4, 9, 4, 8.5, "#a39e93"), R(0, 1, 2.4, 2.4, 9, 11.5, "#a39e93"),
        C(-5, 3.5, 1, 4, 15, "#b3ada2", 10), *agulha(-5, 3.5, 1.1, 15, 2, "#8f8a80")])
    domos_k = [(x, y) for x in (-4.5, -1.5, 1.5, 4.5) for y in (-2.5, 0.5, 3.5)]
    add("biblioteca-kosovo", "XK", 42.6575, 21.1616, ("Biblioteca Nacional do Kosovo", "National Library of Kosovo", "Biblioteca Nacional de Kosovo"), ("Pristina", "Pristina", "Pristina"), [
        *chao(18, 16, PRACA), R(0, 0.5, 12, 9, 0.3, 4.5, "#c9c5bb"), *[R(x, -4.2, 0.2, 0.2, 0.3, 4.5, "#8f8b83") for x in (-5.5, -4, -2.5, -1, 0.5, 2, 3.5, 5)],
        R(0, 0.5, 12.3, 9.3, 4.2, 4.6, "#8f8b83"), *[p for x, y in domos_k for p in cupula(x, y, 1.3, 4.6, 1.3, "#f1efe9", k=2, lados=10)], *cupula(0, 0.5, 2, 4.6, 2.2, "#f1efe9", k=3)])
    add("cabecas-negras", "LV", 56.9474, 24.1064, ("Casa dos Cabeças Negras", "House of the Blackheads", "Casa de los Cabezas Negras"), ("Riga", "Riga", "Riga"), [
        *chao(16, 12, PRACA), R(0, 1, 9, 6, 0.3, 8, "#b04a3a"), *[R(0, -2.1, 9 - i * 1.8, 0.5, 8 + i * 1.6, 9.6 + i * 1.6, "#b04a3a") for i in range(4)],
        *telhado(0, 1, 9.2, 6.2, 8, 5, "#6b6560", k=4, eixo="y"), R(0, -2.4, 7, 0.2, 2.5, 7, "#e5dccb"), *agulha(0, -2.2, 0.4, 14.4, 2, OURO, 6)])
    add("castelo-vaduz", "LI", 47.1394, 9.5241, ("Castelo de Vaduz", "Vaduz Castle", "Castillo de Vaduz"), "Vaduz", [
        *chao(20, 18, "#5f8a4e"), *penhasco(16, 12, 6, "#7d8a5f"), R(0, 1, 9, 6, 6, 10, "#ece7db"), *telhado(0, 1, 9.3, 6.3, 10, 2, "#b5523b"),
        R(-3, -1, 4, 4, 6, 14, "#ece7db"), *telhado(-3, -1, 4.3, 4.3, 14, 2.4, "#b5523b"), C(3.5, -2, 1.6, 6, 11, "#ece7db", 10), *agulha(3.5, -2, 1.8, 11, 2.4, "#b5523b")])
    add("castelo-trakai", "LT", 54.6522, 24.9336, ("Castelo da Ilha de Trakai", "Trakai Island Castle", "Castillo de la isla de Trakai"), "Trakai", [
        R(0, 0, 28, 24, 0, 0.25, "#5a8fb0"), *ilha(9, 0.25, GRAMA),
        *castelo(10, 8, 4.5, "#b14b36", "#7c4a3a", menagem=11, base=None, redondas=True)])
    add("casamatas-bock", "LU", 49.6116, 6.1366, ("Casamatas do Bock", "Bock Casemates", "Casamatas del Bock"), ("Cidade de Luxemburgo", "Luxembourg City", "Ciudad de Luxemburgo"), [
        *chao(22, 18, "#5f8a4e"), R(0, 6, 22, 6, 0, 0.3, "#5a8fb0"), *penhasco(14, 10, 8, "#a39a86"), *[R(x, -5.1, 1, 0.3, 2, 3.4, ESCURO) for x in (-4, -1, 2, 5)],
        *muros(12, 7, 8, 1.4, "#b8ad97", 0.8), R(-9, 0, 6, 2.5, 6.5, 7.5, "#b8ad97"), R(-9, 0, 1.2, 2.5, 0.3, 6.5, "#b8ad97")])
    add("sao-joao-kaneo", "MK", 41.1108, 20.7887, ("Igreja de São João em Kaneo", "Church of St. John at Kaneo", "Iglesia de San Juan de Kaneo"), "Ohrid", [
        R(0, -6, 26, 12, 0, 0.25, "#4f8fb0"), *penhasco(18, 10, 6, "#9c8f78", y=3), *igreja(5, 5, 3, "#b27a55", "#9a5a3a", torre=None, base=None, b=6),
        C(0, 3, 1.6, 9, 11, "#b27a55", 10), *agulha(0, 3, 1.8, 11, 2, "#9a5a3a"), *arvores([(-6, 5), (6, 4)], 8)])
    add("concatedral-sao-joao", "MT", 35.8978, 14.5125, ("Concatedral de São João", "St. John's Co-Cathedral", "Concatedral de San Juan"), ("Valeta", "Valletta", "La Valeta"),
        catedral(12, 16, 7, "#e0c993", "#cdb57e", 11, ponta="cupula", cor_ponta="#d4bd86", base=PRACA))
    add("orheiul-vechi", "MD", 47.3036, 28.9750, ("Mosteiro Rupestre de Orheiul Vechi", "Orheiul Vechi Cave Monastery", "Monasterio rupestre de Orheiul Vechi"), "Trebujeni", [
        *chao(24, 18, "#7ea468"), R(0, -7, 24, 3, 0, 0.3, "#5a8fb0"), *penhasco(16, 10, 6, "#c9b98f"), *[R(x, -5.2, 0.9, 0.3, 2, 3.2, ESCURO) for x in (-3, 0, 3)],
        *igreja(3, 4, 2.4, CAL, "#7d8a6a", torre=(0, -2.6, 1.6, 5.5), ponta="cupula", cor_ponta="#c8a14a", base=None, b=6)])
    add("cassino-monte-carlo", "MC", 43.7393, 7.4283, ("Cassino de Monte Carlo", "Monte Carlo Casino", "Casino de Montecarlo"), ("Monte Carlo", "Monte Carlo", "Montecarlo"), [
        *palacio(16, 8, 5, "#e8dcc0", "#5d7a6a", centro=(6, 1, 1.2), base=PRACA), *[p for x in (-6.5, 6.5) for p in [R(x, -3, 2.4, 2.4, 0.3, 9, "#e8dcc0"), *cupula(x, -3, 1.3, 9, 1.6, "#5d7a6a", k=3)]],
        R(0, -10, 10, 5, 0.3, 0.4, GRAMA), C(0, -10, 1.6, 0.4, 0.8, AGUA, 10)])
    add("mosteiro-ostrog", "ME", 42.6749, 19.0296, ("Mosteiro de Ostrog", "Ostrog Monastery", "Monasterio de Ostrog"), "Danilovgrad", [
        *chao(22, 16, "#7d8a5f"), *penhasco(20, 8, 16, "#9b9384", y=3), R(0, -1.5, 8, 2.4, 6, 10, "#f6f4ef"), *telhado(0, -1.5, 8.2, 2.6, 10, 1, "#c8553f"),
        R(-2, -1.5, 1.4, 2.4, 10, 11.5, "#f6f4ef"), R(-2, -1.5, 0.3, 0.3, 11.5, 13, "#d4ac4a")])
    stave = []
    for i in range(5):
        z = 0.6 + i * 2.6
        stave += [R(0, 0, 8 - i * 1.5, 7 - i * 1.3, z, z + 1.4, "#4a3324"), *telhado(0, 0, 8.4 - i * 1.5, 7.4 - i * 1.3, z + 1.4, 1.2, "#3a281c", k=2)]
    add("igreja-borgund", "NO", 61.0472, 7.8122, ("Igreja de Madeira de Borgund", "Borgund Stave Church", "Iglesia de madera de Borgund"), "Lærdal", [
        *chao(16, 14, GRAMA), R(0, 0, 10, 9, 0.3, 0.6, "#5b4636"), *stave, *agulha(0, 0, 0.8, 13.6, 3.5, "#3a281c", 6)], prio=3)
    torres_sm = []
    for x, z in ((-7, 4), (0, 6.5), (7, 5)):
        torres_sm += [R(x, 0, 2.6, 2.6, z, z + 4.5, "#c9bfa9"), *agulha(x, 0, 1.6, z + 4.5, 2.4, "#9a8f7c", 6), *muros(4.6, 4, z, 1.2, "#c9bfa9", 0.6)]
    add("tres-torres-san-marino", "SM", 43.9349, 12.4472, ("Três Torres de San Marino", "Three Towers of San Marino", "Tres Torres de San Marino"), "Monte Titano", [
        *chao(26, 14, "#6f9a58"), R(-7, 0, 6, 8, 0.3, 4, "#8a8172"), R(0, 0, 8, 8, 0.3, 6.5, "#8a8172"), R(7, 0, 6, 8, 0.3, 5, "#8a8172"), *torres_sm])
    add("templo-sao-sava", "RS", 44.7981, 20.4688, ("Templo de São Sava", "Church of Saint Sava", "Templo de San Sava"), ("Belgrado", "Belgrade", "Belgrado"), [
        *cupulada(18, 18, 8, "#f4f2ec", 5, 2.5, "#4f9a7e", peq=2.6, base=PRACA, portico=True), *[p for x in (-6, 6) for p in cupula(x, -7, 1.8, 8, 1.8, "#4f9a7e", k=3)]], prio=2)
    add("prefeitura-estocolmo", "SE", 59.3275, 18.0545, ("Prefeitura de Estocolmo", "Stockholm City Hall", "Ayuntamiento de Estocolmo"), ("Estocolmo", "Stockholm", "Estocolmo"), [
        R(0, -8, 26, 6, 0, 0.25, AGUA), *chao(22, 12, PRACA, y=2), R(-1, 2, 14, 9, 0.3, 6, "#a0503c"), *telhado(-1, 2, 14.3, 9.3, 6, 1.5, "#6f8a7a"),
        R(6, -2, 3.4, 3.4, 0.3, 17, "#a0503c"), R(6, -2, 3.8, 3.8, 17, 17.6, "#8f4434"), R(6, -2, 2, 2, 17.6, 19.5, "#6f8a7a"), *agulha(6, -2, 1, 19.5, 2, OURO, 6)], prio=2)
    add("basilica-sao-pedro", "VA", 41.9022, 12.4539, ("Basílica de São Pedro", "St. Peter's Basilica", "Basílica de San Pedro"), ("Cidade do Vaticano", "Vatican City", "Ciudad del Vaticano"),
        cupulada(16, 14, 7, "#e9e1cf", 4.6, 3.2, "#9aa3a8", peq=0, base=PRACA, portico=True, praca=(8, 5)), prio=2)

    # ---------------- África ----------------
    add("fortaleza-sao-miguel", "AO", -8.8097, 13.2253, ("Fortaleza de São Miguel", "Fortress of São Miguel", "Fortaleza de San Miguel"), "Luanda",
        forte(15, 12, 3, "#c9b38f", "#efe7d6", TELHA, base="#9a9a78", alto=2.5, cor_morro="#9a8a68"))
    add("palacios-abomey", "BJ", 7.1847, 1.9906, ("Palácios Reais de Abomey", "Royal Palaces of Abomey", "Palacios reales de Abomey"), "Abomey", [
        *chao(24, 20, "#b07a4a"), *muros(20, 16, 0.3, 2.4, "#a4573a", 0.9), *[p for x, y in ((-5, 3), (4, 3), (-1, -3)) for p in [R(x, y, 6, 3.5, 0.3, 2.6, "#a4573a"), *telhado(x, y, 7, 4.6, 2.6, 2.4, PALHA, k=3)]]])
    add("tres-dikgosi", "BW", -24.6562, 25.9083, ("Monumento dos Três Dikgosi", "Three Dikgosi Monument", "Monumento de los Tres Dikgosi"), "Gaborone", [
        *chao(22, 12, PRACA), R(0, 0, 16, 4, 0.3, 2.4, "#8a7f70"), *figura(-5, 0, 2.4, 9, "#5b4a3a"), *figura(0, 0, 2.4, 9.4, "#5b4a3a"), *figura(5, 0, 2.4, 9, "#5b4a3a")])
    add("mausoleu-rwagasore", "BI", -3.3698, 29.3708, ("Mausoléu do Príncipe Louis Rwagasore", "Prince Louis Rwagasore Mausoleum", "Mausoleo del Príncipe Louis Rwagasore"), "Bujumbura", [
        *chao(18, 16, GRAMA), R(0, 0, 10, 10, 0.3, 1.2, "#d9d5cc"), *[R(sx * 3.5, sy * 3.5, 1.2, 1.2, 1.2, 8, CAL) for sx in (-1, 1) for sy in (-1, 1)],
        R(0, 0, 8.6, 8.6, 8, 9, CAL), C(0, 0, 1.6, 1.2, 2.6, "#7a6a5a", 8)])
    add("fortaleza-sao-filipe", "CV", 14.9180, -23.6017, ("Fortaleza Real de São Filipe", "Royal Fortress of São Filipe", "Fortaleza Real de San Felipe"), "Cidade Velha",
        forte(15, 10, 2.8, "#a39985", "#c9bfa9", "#7d6a5a", base="#a89a70", alto=4.0, cor_morro="#9a8a68"))
    espiral = [A(0, 0, 6 - i * 1.1, 6 - i * 1.1, 4.8 - i * 1.1, 4.8 - i * 1.1, 0.3 + i * 2.4, 1.2 + i * 2.4, "#d9d5cc", 16, i * 90, i * 90 + 270) for i in range(4)]
    add("monumento-reunificacao", "CM", 3.8828, 11.5185, ("Monumento da Reunificação", "Reunification Monument", "Monumento a la Reunificación"), ("Iaundé", "Yaoundé", "Yaundé"), [
        *chao(16, 16, PRACA), *espiral, C(0, 0, 1.2, 0.3, 9, "#cfcac0", 8), *figura(-0.8, 0, 9, 4, "#5b4a3a", "cima"), *figura(0.8, 0, 9, 4, "#5b4a3a", "cima")])
    add("mesquita-rei-faisal-ndjamena", "TD", 12.1066, 15.0442, ("Grande Mesquita Rei Faiçal", "King Faisal Grand Mosque", "Gran Mezquita Rey Faisal"), ("N'Djamena", "N'Djamena", "Yamena"),
        mesquita(14, 11, 5, "#f2eee6", 3.8, "#e9e5dc", minaretes=((-8.5, -6.5, 17), (8.5, -6.5, 17)), base="#d9c79c"))
    add("mesquita-sexta-feira-moroni", "KM", -11.7025, 43.2544, ("Antiga Mesquita de Sexta-Feira", "Old Friday Mosque", "Antigua Mezquita del Viernes"), "Moroni", [
        *agua(24, 8, y=-8), *chao(20, 12, PRACA, y=2), R(0, 2, 12, 8, 0.3, 4, "#f4f1ea"), *[R(x, -2.2, 1.6, 0.6, 0.3, 3, "#f4f1ea") for x in (-4.5, -1.5, 1.5, 4.5)],
        R(5, 4, 3, 3, 4, 9, "#f4f1ea"), R(5, 4, 2.2, 2.2, 9, 11, "#f4f1ea"), *cupula(5, 4, 1.2, 11, 1.2, "#3a8f5d", k=2)])
    add("basilica-yamoussoukro", "CI", 6.8107, -5.2966, ("Basílica de Nossa Senhora da Paz", "Basilica of Our Lady of Peace", "Basílica de Nuestra Señora de la Paz"), "Yamoussoukro",
        cupulada(14, 12, 6, "#ece7db", 4.4, 3, "#9fb3c4", base=PRACA, portico=True, praca=(9, 5.5)), prio=2)
    add("mesquita-hamoudi", "DJ", 11.5951, 43.1468, ("Mesquita Hamoudi", "Hamoudi Mosque", "Mezquita Hamoudi"), ("Cidade de Djibuti", "Djibouti City", "Ciudad de Yibuti"),
        mesquita(10, 8, 4, "#f4f1ea", 2.6, "#f4f1ea", minaretes=((5.5, -4, 15),), base="#d9c79c"))
    add("fiat-tagliero", "ER", 15.3322, 38.9298, ("Edifício Fiat Tagliero", "Fiat Tagliero Building", "Edificio Fiat Tagliero"), "Asmara", [
        *chao(26, 12, PRACA), R(0, 1, 5, 5, 0.3, 4.5, "#e9e0c8"), R(0, 1, 2.4, 2.4, 4.5, 11, "#e9e0c8"), R(0, 1, 2.8, 2.8, 11, 11.6, "#d5c9ab"),
        R(0, 1, 24, 3, 3.6, 4.4, "#ece5d0"), R(-11.6, 1, 0.8, 3, 0.3, 3.6, "#d5c9ab"), R(11.6, 1, 0.8, 3, 0.3, 3.6, "#d5c9ab"), R(0, -1.4, 4, 0.2, 1.2, 3.2, "#5d84b3")])
    add("memorial-sobhuza", "SZ", -26.4476, 31.2017, ("Parque Memorial do Rei Sobhuza II", "King Sobhuza II Memorial Park", "Parque Memorial del Rey Sobhuza II"), "Lobamba", [
        *chao(20, 16, GRAMA), R(0, 3, 12, 5, 0.3, 5, "#e9e2d2"), *telhado(0, 3, 12.4, 5.4, 5, 1.4, "#8a5a44"), R(0, -3, 3.4, 3.4, 0.3, 3, "#d9d5cc"),
        *figura(0, -3, 3, 7.5, "#5b4a3a", "um")])
    add("igreja-nkembo", "GA", 0.4046, 9.4575, ("Igreja de São Miguel de Nkembo", "St. Michael's Church of Nkembo", "Iglesia de San Miguel de Nkembo"), "Libreville", [
        *igreja(8, 14, 5, "#8a6a45", "#6b5a4a", torre=(0, -7.6, 3, 10), ponta="agulha", base=GRAMA)])
    add("arco-22", "GM", 13.4487, -16.5782, ("Arco 22", "Arch 22", "Arco 22"), "Banjul", [
        *arco(12, 9, "#f2efe8", 4, PRACA, 0.4), *colunas_linha(-6, 6, -2.4, 5, 0.5, 0.3, 9, "#e6e2d8"), R(0, 0, 6, 3, 11.2, 13.6, "#f2efe8"), *cupula(0, 0, 1.6, 13.6, 1.4, OURO, k=2)])
    add("castelo-cape-coast", "GH", 5.1032, -1.2412, ("Castelo da Costa do Cabo", "Cape Coast Castle", "Castillo de Cape Coast"), "Cape Coast", [
        *agua(26, 8, y=-9), R(0, 3, 26, 16, 0, 0.3, "#d9c79c"), *forte(16, 11, 4, "#f2efe8", "#f2efe8", "#9a958c", base=None, canhoes=True), C(6, 4, 1.6, 0.3, 9, "#f2efe8", 10)])
    add("grande-mesquita-conacri", "GN", 9.5385, -13.6775, ("Grande Mesquita de Conacri", "Grand Mosque of Conakry", "Gran Mezquita de Conakri"), ("Conacri", "Conakry", "Conakri"),
        mesquita(14, 12, 4.5, "#f2efe8", 4, "#5d9a6a", minaretes=((-8, -7, 18), (8, -7, 18)), base=PRACA))
    add("fortaleza-amura", "GW", 11.8604, -15.5852, ("Fortaleza de São José da Amura", "Fortress of São José da Amura", "Fortaleza de San José de Amura"), "Bissau",
        forte(15, 13, 2.8, "#e2d6b8", "#efe7d6", TELHA, base=GRAMA))
    add("catedral-malabo", "GQ", 3.7541, 8.7838, ("Catedral de Santa Isabel", "Cathedral of Santa Isabel", "Catedral de Santa Isabel"), "Malabo",
        catedral(10, 16, 7, "#e8e1d0", "#8a8f94", 14, ponta="agulha", cor_ponta="#8a8f94", base=PRACA))
    add("thaba-bosiu", "LS", -29.3497, 27.6603, ("Fortaleza Real de Thaba Bosiu", "Thaba Bosiu Royal Fortress", "Fortaleza real de Thaba Bosiu"), "Thaba Bosiu", [
        *chao(26, 22, "#8a9a5f"), *cone(0, 0, 11, 9.5, 0.3, 7, ["#8a8172", "#9a8f7c", "#7d8a5f", "#7ea468"], k=4, lados=12),
        *[p for x, y in ((-3, 1), (2, 3), (3, -2)) for p in cabana(x, y, 1.4, 2.6, b=7)], *muros(8, 6, 7, 0.9, "#9a8f7c", 0.5)])
    add("pavilhao-centenario", "LR", 6.3013, -10.7976, ("Pavilhão do Centenário", "Centennial Pavilion", "Pabellón del Centenario"), ("Monróvia", "Monrovia", "Monrovia"), [
        *palacio(16, 8, 5, "#ece7db", "#7d8287", centro=(6, 1.5, 2), base=PRACA), *colunas_linha(-2.5, 2.5, -5, 4, 0.4, 0.3, 6.2, CAL)])
    add("leptis-magna", "LY", 32.6384, 14.2904, ("Ruínas Romanas de Leptis Magna", "Leptis Magna Roman Ruins", "Ruinas romanas de Leptis Magna"), ("Al-Khums", "Al Khums", "Al Jums"), [
        *chao(26, 20, "#e0cfa3"), *[R(sx * 2.4, -2 + sy * 2.4, 2.2, 2.2, 0.3, 4.8, "#d6b98a") for sx in (-1, 1) for sy in (-1, 1)], R(0, -2, 7, 7, 4.8, 7, "#d6b98a"), R(0, -2, 7.4, 7.4, 7, 8, "#c9a979"),
        *colunas_linha(-10, 10, 6, 9, 0.5, 0.3, 5.5, "#d9c39a"), *colunas_linha(-10, -4, -7, 4, 0.5, 0.3, 3.5, "#d9c39a")], prio=3)
    add("arco-independencia-malaui", "MW", -15.7861, 35.0051, ("Arco da Independência", "Independence Arch", "Arco de la Independencia"), "Blantyre",
        arco(11, 8, "#e9e4d8", 2.6, GRAMA, 0.5, topo=lambda z: [R(0, 0, 4, 2, z, z + 2, "#e9e4d8"), C(0, 0, 0.9, z + 2, z + 2.6, "#c0392b", 8)]))
    add("aapravasi-ghat", "MU", -20.1585, 57.5034, ("Aapravasi Ghat", "Aapravasi Ghat", "Aapravasi Ghat"), "Port Louis", [
        *agua(24, 7, y=-8), *chao(22, 12, PRACA, y=2), *[R(0, -4.6 + i * 0.6, 10, 0.7, 0.3, 0.3 + (i + 1) * 0.3, "#b9ae99") for i in range(4)],
        R(-4, 3, 8, 5, 0.3, 3.4, "#b0a58e"), *telhado(-4, 3, 8.4, 5.4, 3.4, 1.6, "#8a7f70"), R(5, 2.5, 6, 4, 0.3, 3, "#b0a58e"), *telhado(5, 2.5, 6.4, 4.4, 3, 1.4, "#8a7f70")])
    add("mesquita-chinguetti", "MR", 20.4632, -12.3627, ("Antiga Mesquita de Chinguetti", "Old Mosque of Chinguetti", "Antigua Mezquita de Chinguetti"), "Chinguetti", [
        *chao(18, 16, AREIA), R(0, 2, 12, 8, 0.3, 3.6, "#b08b5f"), R(-4, -2.5, 3.2, 3.2, 0.3, 11, "#a8845a"),
        *[R(-4 + dx, -2.5 + dy, 0.6, 0.6, 11, 12.2, "#a8845a") for dx in (-1.2, 1.2) for dy in (-1.2, 1.2)], *[p for dx in (-1.2, 1.2) for dy in (-1.2, 1.2) for p in esfera(-4 + dx, -2.5 + dy, 0.4, 12.6, CAL, k=2)]])
    add("fortaleza-sao-sebastiao-mz", "MZ", -15.0347, 40.7357, ("Fortaleza de São Sebastião", "Fortress of São Sebastião", "Fortaleza de San Sebastián"), ("Ilha de Moçambique", "Island of Mozambique", "Isla de Mozambique"), [
        *agua(26, 26), *forte(15, 13, 3, "#c4b28d", "#efe7d6", "#8a7f70", base="#d9c79c")])
    add("christuskirche", "NA", -22.5682, 17.0866, ("Igreja de Cristo (Christuskirche)", "Christ Church (Christuskirche)", "Iglesia de Cristo (Christuskirche)"), "Windhoek",
        igreja(6, 11, 5, "#d7b98a", "#9a4a3a", torre=(0, -6.2, 2.8, 12), ponta="agulha", cor_ponta="#9a4a3a", base=GRAMA))
    add("mesquita-agadez", "NE", 16.9732, 7.9879, ("Grande Mesquita de Agadez", "Grand Mosque of Agadez", "Gran Mezquita de Agadez"), "Agadez",
        mesquita_barro(20, 5, 1.6, "#c08a55", sala=(10, 7, 3), pinaculos=5), prio=3)
    add("forte-jesus", "KE", -4.0628, 39.6793, ("Forte Jesus", "Fort Jesus", "Fuerte Jesús"), ("Mombaça", "Mombasa", "Mombasa"), [
        *agua(26, 8, y=-10), R(0, 3, 26, 16, 0, 0.3, "#c9b78f"), *forte(15, 12, 4, "#d9b98f", "#e9dcc0", TELHA, base=None)])
    add("catedral-bangui", "CF", 4.3654, 18.5822, ("Catedral de Nossa Senhora da Imaculada Conceição", "Notre-Dame of Bangui Cathedral", "Catedral de Nuestra Señora de Bangui"), "Bangui",
        catedral(10, 16, 7, "#a5533f", "#6b5a4a", 13, ponta="agulha", cor_ponta="#6b5a4a", base=PRACA))
    add("torre-limete", "CD", -4.3712, 15.3380, ("Torre do Intercâmbio de Limete", "Limete Tower (Tour de l'Échangeur)", "Torre del Intercambiador de Limete"), "Kinshasa", [
        *chao(14, 14, PRACA), E(0, 0, 2.6, 0.9, 4, 0.3, 34, "#c9c4b8"), C(0, 0, 1.4, 34, 36, "#bfb9ad", 8), C(0, 0, 0.3, 36, 40, "#9a958c", 6)], prio=3)
    add("palacio-nyanza", "RW", -2.3534, 29.7385, ("Palácio Real de Nyanza", "King's Palace, Nyanza", "Palacio Real de Nyanza"), "Nyanza", [
        *chao(20, 18, GRAMA), *cabana(0, 1, 5, 8, ponta=2.5), *[R(x, -6, 0.5, 0.5, 0.3, 2, MADEIRA) for x in (-6, -4, -2, 2, 4, 6)], R(0, -6, 12.5, 0.3, 1.2, 1.6, MADEIRA)])
    add("forte-sao-sebastiao-st", "ST", 0.3466, 6.7364, ("Forte de São Sebastião", "Fort São Sebastião", "Fuerte de San Sebastián"), ("São Tomé", "São Tomé", "Santo Tomé"), [
        *agua(24, 8, y=-9), R(0, 3, 24, 14, 0, 0.3, "#d9c79c"), *forte(12, 10, 3, "#e8d9a8", "#efe7d6", TELHA, base=None)])
    add("torre-relogio-victoria", "SC", -4.6191, 55.4513, ("Torre do Relógio de Victoria (Lorloz)", "Victoria Clock Tower (Lorloz)", "Torre del Reloj de Victoria (Lorloz)"), "Victoria", [
        *chao(12, 12, PRACA), R(0, 0, 4, 4, 0.3, 1, "#d9d5cc"), *[C(sx * 1.2, sy * 1.2, 0.3, 1, 6, "#c9cdd2", 6) for sx in (-1, 1) for sy in (-1, 1)],
        R(0, 0, 2.6, 2.6, 6, 8.5, "#c9cdd2"), C(0, -1.35, 0.9, 6.7, 7.9, CAL, 10), *agulha(0, 0, 1.4, 8.5, 2, "#aeb3b8")])
    add("ilha-bunce", "SL", 8.5694, -13.0406, ("Forte da Ilha Bunce", "Bunce Island Fort", "Fuerte de la isla Bunce"), ("Ilha Bunce", "Bunce Island", "Isla Bunce"), [
        R(0, 0, 28, 24, 0, 0.25, "#6a9fb0"), *ilha(10, 0.25, "#5f8a4e"), *muros(12, 9, 1.55, 2.2, "#9c8f7c", 0.8), R(-2, 1, 4, 3, 1.55, 3.4, "#9c8f7c"),
        *[R(x, -5.4, 0.4, 1.2, 2.8, 3.2, ESCURO) for x in (-3, 0, 3)]])
    add("mesquita-solidariedade", "SO", 2.0469, 45.3157, ("Mesquita da Solidariedade Islâmica", "Mosque of Islamic Solidarity", "Mezquita de la Solidaridad Islámica"), ("Mogadíscio", "Mogadishu", "Mogadiscio"),
        mesquita(13, 10, 4.5, "#f4f1ea", 3.6, "#f4f1ea", minaretes=((7.5, -6, 20),), base=PRACA))
    pir = []
    for i, (x, y) in enumerate(((-7, 2), (-2.5, 3), (2, 2.5), (6.5, 3.5), (-4.5, -3), (4, -2.5))):
        l = 3.2 - (i % 3) * 0.4
        pir += torre(x, y, l, 0.3, 0.3, l * 2.2, "#a8653f", k=5) + [R(x, y - l / 2 - 0.6, l * 0.7, 1.2, 0.3, l * 0.8, "#9a5a38")]
    add("piramides-meroe", "SD", 16.9383, 33.7490, ("Pirâmides Núbias de Meroé", "Nubian Pyramids of Meroë", "Pirámides nubias de Meroe"), ("Meroé", "Meroë", "Meroe"), [*chao(24, 18, "#d9b27c"), *pir], prio=3)
    add("mausoleu-john-garang", "SS", 4.8618, 31.5966, ("Mausoléu de John Garang", "John Garang Mausoleum", "Mausoleo de John Garang"), "Juba", [
        *chao(16, 14, PRACA), R(0, 0, 8, 8, 0.3, 1, "#d9d5cc"), *[C(sx * 3, sy * 3, 0.4, 1, 5, CAL, 6) for sx in (-1, 1) for sy in (-1, 1)],
        R(0, 0, 7.6, 7.6, 5, 5.6, CAL), *telhado(0, 0, 7.6, 7.6, 5.6, 2.4, "#3a6fb0", k=3), R(0, 0, 3, 1.6, 1, 2, "#5b4a3a")])
    add("monumento-independencia-lome", "TG", 6.1298, 1.2160, ("Monumento da Independência", "Independence Monument", "Monumento de la Independencia"), ("Lomé", "Lomé", "Lomé"), [
        *chao(18, 14, PRACA), R(0, 0, 10, 6, 0.3, 1, "#d9d5cc"), R(0, 0.5, 4, 2, 1, 15, "#f2efe8"), *figura(0, -1, 1, 6, "#d9d5cc", "cima")])
    add("anfiteatro-el-jem", "TN", 35.2964, 10.7069, ("Anfiteatro Romano de El Jem", "Amphitheatre of El Jem", "Anfiteatro de El Jem"), "El Jem", [
        *chao(24, 20, "#e0cfa3"), A(0, 0, 10, 8, 6, 4.2, 0.3, 3, "#d7b98a", 28), A(0, 0, 10, 8, 6.4, 4.6, 3, 6, "#cfb082", 28), A(0, 0, 10, 8, 6.8, 5, 6, 8.6, "#d7b98a", 28, 200, 340)], prio=2)
    add("tumulos-kasubi", "UG", 0.3292, 32.5536, ("Túmulos dos Reis do Buganda em Kasubi", "Kasubi Tombs", "Tumbas de Kasubi"), "Kampala", [
        *chao(20, 18, "#b08a5a"), *cabana(0, 1, 6.5, 8.5), R(0, -5.6, 2.4, 2, 0.3, 2.6, "#6b4a33"), *cabana(-7, -5, 1.6, 2.6), *cabana(7, -5, 1.6, 2.6)])
    add("estatua-liberdade-lusaka", "ZM", -15.4172, 28.2937, ("Estátua da Liberdade de Lusaka", "Freedom Statue", "Estatua de la Libertad de Lusaka"), "Lusaka", [
        *chao(14, 14, GRAMA), R(0, 0, 5, 5, 0.3, 1.2, "#d9d5cc"), R(0, 0, 3.2, 3.2, 1.2, 6, "#e6e2d8"), *figura(0, 0, 6, 9, "#3d3a36", "cima")])
    add("grande-zimbabue", "ZW", -20.2674, 30.9338, ("Ruínas do Grande Zimbábue", "Great Zimbabwe Ruins", "Ruinas del Gran Zimbabue"), "Masvingo", [
        *chao(26, 22, "#8a9a5f"), A(0, 0, 11, 8, 10, 7, 0.3, 5.5, "#9c917c", 28), A(-2, 1, 6, 4.5, 5.2, 3.7, 0.3, 3.5, "#958a76", 20, 0, 260),
        *cone(5, 2, 1.8, 1, 0.3, 8, "#a39883", k=4, lados=10)], prio=2)
    add("grande-mesquita-bobo", "BF", 11.1798, -4.2967, ("Grande Mesquita de Bobo-Dioulasso", "Grand Mosque of Bobo-Dioulasso", "Gran Mezquita de Bobo-Dioulasso"), "Bobo-Dioulasso",
        mesquita_barro(11, 3, 1.2, "#c9b28c", sala=(14, 8, 4), pinaculos=9, torres=((-4.5, -2.5), (4.5, -2.5))))
    add("basilica-santa-ana", "CG", -4.2710, 15.2580, ("Basílica de Santa Ana do Congo", "Basilica of Sainte-Anne du Congo", "Basílica de Santa Ana del Congo"), ("Brazzaville", "Brazzaville", "Brazzaville"),
        igreja(9, 16, 7, "#a5533f", "#3f8f6a", torre=(0, -9, 3.4, 13), ponta="agulha", cor_ponta="#3f8f6a", base=PRACA))

    # ---------------- Ásia ----------------
    add("minarete-jam", "AF", 34.3964, 64.5160, ("Minarete de Jam", "Minaret of Jam", "Minarete de Jam"), ("Ghor", "Ghor", "Ghor"), [
        *chao(18, 16, "#b9a27a"), R(-6, 0, 3, 16, 0, 0.35, AGUA), O(0, 0, 4.6, 1.3, 0.3, 4, "#b08a5f"), *cone(0, 0, 2.2, 1.4, 4, 26, ["#b8926a", "#a8835c", "#b8926a", "#a8835c", "#b8926a"], k=5, lados=12),
        C(0, 0, 1.7, 26, 27, "#9c7a55", 10), C(0, 0, 1.1, 27, 29, "#b8926a", 10)], prio=3)
    add("khor-virap", "AM", 39.8780, 44.5762, ("Mosteiro de Khor Virap", "Khor Virap Monastery", "Monasterio de Khor Virap"), "Ararat", [
        *chao(22, 20, "#a8a070"), *cone(0, 0, 9, 7, 0.3, 3, ["#8a8a5f", "#9a9470"], k=2, lados=12), *muros(11, 9, 3, 2, "#c8a588", 0.9),
        R(0, 1, 4, 5, 3, 7.5, "#c8a588"), *telhado(0, 1, 4.2, 5.2, 7.5, 1.4, "#a8846a", k=2, eixo="y"), C(0, 1, 1.4, 8.9, 11, "#c8a588", 10), *agulha(0, 1, 1.6, 11, 2.4, "#a8846a")])
    add("forte-bahrein", "BH", 26.2334, 50.5207, ("Forte do Bahrein (Qal'at al-Bahrain)", "Bahrain Fort (Qal'at al-Bahrain)", "Fuerte de Baréin (Qal'at al-Bahrain)"), ("Manama", "Manama", "Manama"), [
        *agua(26, 8, y=-11), R(0, 2, 26, 16, 0, 0.3, "#d9c79c"), *forte(14, 12, 4, "#cdb48a", "#d9c39a", "#b39a70", base=None, alto=1.2, cor_morro="#c9b07e", canhoes=False)])
    add("mesquita-omar-ali", "BN", 4.8903, 114.9393, ("Mesquita Omar Ali Saifuddien", "Omar Ali Saifuddien Mosque", "Mezquita Omar Ali Saifuddien"), "Bandar Seri Begawan", [
        R(0, -5, 28, 14, 0, 0.25, AGUA), *mesquita(12, 9, 4.5, "#f4f1ea", 3.4, OURO, minaretes=((7.5, 2, 16),), base=PRACA),
        R(-6, -9, 8, 2.2, 0.25, 1.4, "#f4f1ea"), R(-6, -9, 3, 1.6, 1.4, 3, "#f4f1ea"), *cupula(-6, -9, 0.8, 3, 0.8, OURO, k=2)], prio=3)
    add("taktsang", "BT", 27.4917, 89.3633, ("Mosteiro de Taktsang (Ninho do Tigre)", "Paro Taktsang (Tiger's Nest)", "Monasterio de Taktsang (Nido del Tigre)"), "Paro", [
        *chao(22, 16, "#4f7d45"), *penhasco(18, 8, 18, "#6d6a62", y=3), *arvores([(-8, -4), (-5, -6), (8, -5), (5, -6.5)], 4, "#3f6e3a"),
        R(-2, -1.6, 5, 2.4, 9, 12, CAL), *telhado(-2, -1.6, 5.4, 2.8, 12, 1, "#b8862f", k=2), R(2.5, -1.4, 3.5, 2.2, 11, 13.6, CAL), *telhado(2.5, -1.4, 3.9, 2.6, 13.6, 1, "#b8862f", k=2),
        R(-2, -2.9, 5, 0.2, 11, 12, "#8a2e24"), R(2.5, -2.6, 3.5, 0.2, 12.6, 13.6, "#8a2e24")], prio=2)
    add("museu-arte-islamica", "QA", 25.2954, 51.5393, ("Museu de Arte Islâmica", "Museum of Islamic Art", "Museo de Arte Islámico"), ("Doha", "Doha", "Doha"), [
        R(0, -4, 26, 16, 0, 0.25, AGUA), R(0, 2, 14, 12, 0.25, 0.6, "#d9cfb6"), R(0, 2, 10, 10, 0.6, 5, "#e6dcc4"), O(0, 2, 7, 1.6, 5, 8, "#e6dcc4"),
        R(0, 2, 5, 5, 8, 10.5, "#e6dcc4"), O(0, 2, 3, 0.7, 10.5, 12, "#e6dcc4"), R(0, -3.05, 3, 0.15, 1.5, 4.5, "#4f545c")])
    add("tumbas-dos-reis", "CY", 34.7741, 32.4056, ("Tumbas dos Reis", "Tombs of the Kings", "Tumbas de los Reyes"), ("Pafos", "Paphos", "Pafos"), [
        *chao(22, 18, "#d9c79c"), R(0, 0, 14, 10, 0, 0.2, "#b9a77d"), *muros(12, 8, 0.2, 1.4, "#c9b88c", 1),
        *colunas_linha(-5, 5, -3.2, 7, 0.4, 0.2, 3.4, "#e0d2ad"), *colunas_linha(-5, 5, 3.2, 7, 0.4, 0.2, 3.4, "#e0d2ad"), R(0, 3.6, 11, 1.2, 3.4, 4, "#d6c79f")])
    add("forte-santiago", "PH", 14.5949, 120.9703, ("Forte Santiago", "Fort Santiago", "Fuerte Santiago"), "Manila", [
        R(0, 8, 26, 6, 0, 0.25, AGUA), *chao(24, 14, GRAMA, y=-2), *muros(16, 10, 0.3, 4, "#9a8f7c", 1.3), R(0, -5, 6, 2.4, 0.3, 7, "#a99d88"),
        R(0, -5.3, 2.4, 0.3, 0.3, 4, ESCURO), R(0, -5, 6.4, 2.8, 7, 7.6, "#9a8f7c"), *figura(0, -5.6, 5.2, 1.4, "#d9d5cc"),
        *[R(x, -5, 0.8, 2.6, 7.6, 8.6, "#9a8f7c") for x in (-2.6, 2.6)]])
    add("trindade-gergeti", "GE", 42.6625, 44.6203, ("Igreja da Trindade de Gergeti", "Gergeti Trinity Church", "Iglesia de la Trinidad de Gergeti"), "Stepantsminda", [
        *chao(26, 22, "#7ea468"), *montanha(0, 9, 9, 22, ["#7a7a6e", "#8a8a7e", "#9a9a90", "#f4f4f2", "#f4f4f2"], k=6, lados=10),
        *cone(0, -2, 7, 5, 0.3, 5, ["#6f9a58", "#7ea468"], k=2, lados=11), *igreja(3, 6, 3.2, "#a39a86", "#8a8274", torre=None, base=None, b=5),
        C(0, -2, 1.3, 8.2, 10.5, "#a39a86", 10), *agulha(0, -2, 1.5, 10.5, 2.2, "#8a8274"), R(-2.6, -4.5, 2, 2, 5, 9, "#a39a86"), *agulha(-2.6, -4.5, 1.3, 9, 1.8, "#8a8274")])
    shibam = []
    for i, (x, y) in enumerate([(x, y) for x in (-6, -3, 0, 3, 6) for y in (-3, 0, 3)]):
        t = 9 + ((i * 7) % 5) * 1.6
        shibam += [R(x, y, 2.6, 2.6, 0.3, t, "#b8875a" if i % 2 else "#c4936a"), R(x, y, 2.7, 2.7, t - 1.2, t, CAL)]
    add("shibam", "YE", 15.9267, 48.6266, ("Cidade Murada de Barro de Shibam", "Old Walled City of Shibam", "Ciudad amurallada de Shibam"), ("Shibam (Hadramaute)", "Shibam (Hadhramaut)", "Shibam (Hadramaut)"), [
        *chao(22, 16, "#c9b07e"), *muros(17, 11, 0.3, 2.4, "#b8875a", 0.8), *shibam], prio=3)
    massada = [R(0, 0, 18 - i * 0.6, 8 - i * 0.4, 0.3 + i * 2.2, 2.5 + i * 2.2, "#b8915e" if i % 2 else "#c49c68") for i in range(4)]
    add("massada", "IL", 31.3156, 35.3536, ("Massada", "Masada", "Masada"), ("Mar Morto", "Dead Sea", "Mar Muerto"), [
        R(12, 0, 6, 26, 0, 0.25, "#6fb5c4"), *chao(26, 18, "#d9b27c"), *massada, *muros(15.6, 6, 9.1, 1.2, "#a8845a", 0.6),
        R(-3, 0.5, 4, 3, 9.1, 10.6, "#a8845a"), R(3, -1, 3, 2, 9.1, 10.2, "#a8845a"), R(-8.4, 0, 1.6, 4, 7, 9.5, "#a8845a"), R(-9.6, 0, 1, 3, 4.8, 7, "#a8845a")], prio=3)
    add("torres-kuwait", "KW", 29.3897, 48.0036, ("Torres do Kuwait", "Kuwait Towers", "Torres de Kuwait"), ("Cidade do Kuwait", "Kuwait City", "Ciudad de Kuwait"), [
        R(-4, -6, 24, 8, 0, 0.25, AGUA), *chao(16, 12, PRACA, y=3), *cone(0, 2, 0.9, 0.2, 0.3, 30, "#e6e2d8", k=4, lados=8), *esfera(0, 2, 3.2, 14, "#2f6d8a", k=5),
        *esfera(0, 2, 1.8, 21, "#2f6d8a", k=3), *cone(4.5, 3, 0.7, 0.2, 0.3, 19, "#e6e2d8", k=3, lados=8), *esfera(4.5, 3, 2, 12, "#2f6d8a", k=4),
        *cone(-3.5, 3.5, 0.4, 0.15, 0.3, 11, "#e6e2d8", k=3, lados=6)], prio=3)
    add("baalbek", "LB", 34.0069, 36.2039, ("Templos Romanos de Baalbek", "Roman Temples of Baalbek", "Templos romanos de Baalbek"), ("Baalbek", "Baalbek", "Baalbek"), [
        *chao(24, 18, "#c9b88c"), R(-4, 2, 11, 5, 0.3, 4, "#c9b48a"), *colunas_linha(-8.5, 0.5, 2, 6, 0.7, 4, 14, "#d6c094"), R(-4, 2, 10.4, 1.8, 14, 15.6, "#c9b48a"),
        *templo(8, 6, 6, "#cdb78c", ruina=False, base=None, n=5, cella=True, x0=6)], prio=3)
    add("hukuru-miskiy", "MV", 4.1784, 73.5096, ("Antiga Mesquita de Pedra de Coral (Hukuru Miskiy)", "Old Friday Mosque (Hukuru Miskiy)", "Antigua Mezquita del Viernes (Hukuru Miskiy)"), ("Malé", "Malé", "Malé"), [
        *chao(18, 14, "#e8e0c8"), R(0, 1, 10, 6, 0.3, 3, "#ece6d6"), *telhado(0, 1, 10.6, 6.6, 3, 1.6, "#9a958c"),
        C(-6, -3, 1.2, 0.3, 7, "#f4f1ea", 10), C(-6, -3, 1.4, 7, 7.6, "#3a6fb0", 10), *cupula(-6, -3, 1, 7.6, 1, "#f4f1ea", k=2), *arvores([(5, -4), (7, 4)], 4, "#4f8a4e")])
    add("mesquita-sultao-qaboos", "OM", 23.5837, 58.3889, ("Grande Mesquita do Sultão Qaboos", "Sultan Qaboos Grand Mosque", "Gran Mezquita del Sultán Qaboos"), ("Mascate", "Muscat", "Mascate"), [
        *mesquita(16, 12, 6, "#d9c7a4", 4.5, "#c8a54a", minaretes=((0, 9, 26), (-9, -7, 14), (9, -7, 14), (-9, 7, 14), (9, 7, 14)), cor_min="#e0d0ae", base=PRACA)], prio=2)
    add("igreja-natividade", "PS", 31.7044, 35.2077, ("Igreja da Natividade", "Church of the Nativity", "Basílica de la Natividad"), ("Belém", "Bethlehem", "Belén"), [
        *chao(22, 16, PRACA), R(0, 2, 8, 12, 0.3, 6, "#cdbf9f"), *telhado(0, 2, 8.4, 12.4, 6, 2.2, "#9a8f7c", k=2, eixo="y"), R(0, -4.6, 8, 1.4, 0.3, 4.5, "#c2b391"),
        R(0, -5.35, 0.8, 0.2, 0.3, 1.4, ESCURO), R(5.5, 3, 3, 3, 0.3, 10, "#cdbf9f"), *telhado(5.5, 3, 3.3, 3.3, 10, 1.6, "#9a8f7c", k=2),
        *muros(14, 12, 0.3, 3, "#c2b391", 0.8, y=2)])
    add("torre-burana", "KG", 42.7465, 75.2500, ("Torre de Burana", "Burana Tower", "Torre de Burana"), ("Vale do Chuy", "Chuy Valley", "Valle de Chuy"), [
        *chao(18, 16, "#a8a070"), *cone(0, 0, 5, 4, 0.3, 2, "#9a9470", k=2, lados=12), O(0, 0, 4, 1.1, 2, 4.5, "#b88a62"),
        *cone(0, 0, 1.9, 1.5, 4.5, 15, ["#b88a62", "#a87a55", "#b88a62", "#a87a55"], k=4, lados=12), *[R(x, -5, 0.6, 0.4, 0.3, 1.4, "#8a8172") for x in (-4, -2.5, 2.5, 4)]], prio=4)
    colunas_p = colunas_linha(-11, 11, -1.5, 12, 0.45, 0.3, 4.2, "#e0c99a") + colunas_linha(-11, 11, 1.5, 12, 0.45, 0.3, 4.2, "#e0c99a")
    add("palmira", "SY", 34.5507, 38.2696, ("Ruínas de Palmira", "Ruins of Palmyra", "Ruinas de Palmira"), ("Tadmor", "Tadmur", "Tadmor"), [
        *chao(26, 18, "#e0cfa3"), *colunas_p, R(0, -1.5, 22.5, 0.9, 4.2, 4.7, "#d6be8e"), R(0, 1.5, 22.5, 0.9, 4.2, 4.7, "#d6be8e"),
        R(-4, 6, 8, 5, 0.3, 5, "#d6be8e"), *colunas_linha(-7.5, -0.5, 3.3, 5, 0.45, 0.3, 5, "#e0c99a")], prio=3)
    add("fortaleza-hisor", "TJ", 38.5299, 68.5507, ("Fortaleza de Hisor", "Hisor Fortress", "Fortaleza de Hisor"), "Hisor", [
        *chao(20, 16, "#a8a070"), *[p for x in (-4, 4) for p in cone(x, 0, 2.6, 1.8, 0.3, 9, "#b8956a", k=3, lados=12)], R(0, 0, 5.4, 3, 0.3, 8.4, "#b8956a"),
        R(0, -1.6, 2.4, 0.2, 0.3, 5, ESCURO), *muros(16, 8, 0.3, 4, "#a8855c", 0.9, y=4)])
    add("cristo-rei-dili", "TL", -8.5155, 125.6079, ("Cristo Rei de Díli", "Cristo Rei of Dili", "Cristo Rey de Dili"), ("Díli", "Dili", "Dili"), [
        R(0, 4, 26, 8, 0, 0.25, AGUA), *cone(0, -2, 9, 4, 0.3, 7, ["#5f8a4e", "#6f9a58", "#7a9a60", "#8a8172"], k=4, lados=11), R(0, -2, 3, 3, 7, 8, "#d9d5cc"),
        *esfera(0, -2, 1.6, 9.4, "#d9d5cc", k=3), *figura(0, -2, 11, 9, "#c9c3b5", "abertos")], prio=3)
    add("monumento-neutralidade", "TM", 37.8895, 58.3690, ("Monumento da Neutralidade", "Neutrality Monument", "Monumento a la Neutralidad"), ("Asgabate", "Ashgabat", "Asjabad"), [
        *chao(16, 16, PRACA), R(0, 0, 9, 9, 0.3, 1.2, "#e9e5dc"), *[R(2.6 * math.cos(math.radians(a)), 2.6 * math.sin(math.radians(a)), 1.4, 1.4, 1.2, 9, "#e9e5dc") for a in (90, 210, 330)],
        C(0, 0, 1.5, 9, 26, "#f2efe8", 10), C(0, 0, 1.9, 26, 27, OURO, 10), *figura(0, 0, 27, 4, OURO, "cima")], prio=3)
    portao_hue = [R(0, 0, 18, 6, 0.3, 5, "#8a5a44"), R(0, -3.05, 2.2, 0.2, 0.3, 3.6, ESCURO), R(0, 0, 14, 5, 5, 7.5, "#c0392b"), *telhado(0, 0, 15, 6, 7.5, 1.4, "#d9a63a", k=2),
                  R(0, 0, 9, 4, 8.9, 10.6, "#c0392b"), *telhado(0, 0, 10, 5, 10.6, 1.4, "#d9a63a", k=2)]
    add("cidade-imperial-hue", "VN", 16.4677, 107.5779, ("Cidade Imperial de Huế (Portão Ngọ Môn)", "Imperial City of Huế (Ngọ Môn Gate)", "Ciudad Imperial de Huế (Puerta Ngọ Môn)"), "Huế", [
        R(0, -8, 24, 4, 0, 0.25, AGUA), *chao(24, 14, PRACA, y=2), *portao_hue, R(-11, 0, 4, 8, 0.3, 4.4, "#8a5a44"), R(11, 0, 4, 8, 0.3, 4.4, "#8a5a44")], prio=3)

    # ---------------- Oceania ----------------
    gopuram = [R(0, 2, 6 - i * 1, 3.6 - i * 0.5, 0.3 + i * 2.2, 2.5 + i * 2.2, c) for i, c in enumerate(["#e6a03a", "#d9534f", "#3a8fbf", "#e6a03a", "#5fa05a", "#d9534f"])]
    add("templo-sri-siva", "FJ", -17.8027, 177.4180, ("Templo Sri Siva Subramaniya", "Sri Siva Subramaniya Temple", "Templo Sri Siva Subramaniya"), "Nadi", [
        *chao(18, 14, PRACA), R(0, 3, 12, 6, 0.3, 3.4, "#f4f1ea"), *gopuram, *agulha(0, 2, 0.6, 13.5, 1.6, OURO, 6)])
    add("capitolio-nitijela", "MH", 7.0898, 171.3804, ("Capitólio Nitijela", "Nitijela Capitol Building", "Capitolio del Nitijela"), "Majuro", [
        R(0, -6, 24, 6, 0, 0.25, AGUA), *chao(22, 12, GRAMA, y=2), R(0, 2, 14, 7, 0.3, 4.5, "#f2efe8"), *telhado(0, 2, 15, 8, 4.5, 2.2, "#3a6fb0", k=3),
        R(0, -2, 4, 2, 0.3, 4, "#f2efe8"), *arvores([(-9, -1), (9, 0)], 4.5, "#4f8a4e")])
    add("parlamento-salomao", "SB", -9.4327, 159.9551, ("Parlamento Nacional das Ilhas Salomão", "National Parliament of Solomon Islands", "Parlamento Nacional de las Islas Salomón"), "Honiara", [
        *chao(20, 16, GRAMA), C(0, 1, 6, 0.3, 4, "#e9e2d2", 16), *cone(0, 1, 6.6, 0.5, 4, 11, ["#8a8f94", "#8a8f94", "#9aa0a5", "#9aa0a5"], k=4, lados=16)])
    add("maneaba-kiribati", "KI", 1.3561, 172.9497, ("Parlamento Maneaba ni Maungatabu", "Maneaba ni Maungatabu (Parliament)", "Maneaba ni Maungatabu (Parlamento)"), ("Tarawa do Sul", "South Tarawa", "Tarawa Sur"), [
        R(0, -6, 26, 6, 0, 0.25, AGUA), *chao(22, 12, "#e8e0c8", y=2), *[C(x, y, 0.3, 0.3, 2, "#8a6a45", 6) for x in (-6, -2, 2, 6) for y in (-1, 5)],
        *telhado(0, 2, 16, 10, 2, 6, PALHA, k=5), R(0, 2, 4, 2, 7.7, 8.2, OURO)])
    add("parlamento-nauru", "NR", -0.5470, 166.9215, ("Edifício do Parlamento de Nauru", "Parliament House of Nauru", "Edificio del Parlamento de Nauru"), "Yaren", [
        *chao(18, 14, GRAMA), R(0, 1, 13, 7, 0.3, 4, "#ece7db"), *telhado(0, 1, 13.6, 7.6, 4, 1.6, "#3a6fb0", k=2), R(0, -3, 4, 1.6, 0.3, 4.6, "#ece7db"),
        C(-5, -4.5, 0.12, 0.3, 7, "#8f8b83", 4), *arvores([(7, -4), (-7, 5)], 4.5, "#4f8a4e")])
    add("bai-airai", "PW", 7.3645, 134.5626, ("Bai Tradicional de Airai", "Airai Traditional Bai", "Bai tradicional de Airai"), "Airai", [
        *chao(18, 14, GRAMA), R(0, 0, 12, 5, 0.3, 1.6, "#8a8172"), R(0, 0, 10, 4, 1.6, 3.6, "#6b4a33"), *telhado(0, 0, 11, 5, 3.6, 9, PALHA, k=5),
        R(0, -2.3, 6, 0.2, 3.6, 7, "#c0392b"), R(0, -2.35, 4, 0.2, 4, 6, "#e6c34a")])
    add("haus-tambaran", "PG", -9.4290, 147.1910, ("Parlamento Nacional Haus Tambaran", "National Parliament House (Haus Tambaran)", "Parlamento Nacional (Haus Tambaran)"), ("Port Moresby", "Port Moresby", "Port Moresby"), [
        *chao(22, 18, GRAMA), R(0, 3, 16, 8, 0.3, 5, "#e9e2d2"), *telhado(0, 3, 16.4, 8.4, 5, 1.2, "#8a8f94", k=2),
        *[R(0, -2 - i * 0.3, 7 - i * 1.15, 1.2, 0.3 + i * 3, 3.3 + i * 3, c) for i, c in enumerate(["#9a6a3a", "#c0392b", "#e6c34a", "#9a6a3a", "#3d3a36", "#c0392b"])]], prio=3)
    add("catedral-mulivai", "WS", -13.8312, -171.7639, ("Catedral da Imaculada Conceição de Mulivai", "Mulivai Cathedral of the Immaculate Conception", "Catedral de la Inmaculada Concepción de Mulivai"), "Apia", [
        R(0, -9, 24, 5, 0, 0.25, AGUA), *catedral(10, 14, 7, "#f4f1ea", "#9aa0a5", 13, ponta="cupula", cor_ponta="#f4f1ea", base=GRAMA)])
    add("trilito-haamonga", "TO", -21.1338, -175.0501, ("Trilito Megalítico Haʻamonga ʻa Maui", "Haʻamonga ʻa Maui Trilithon", "Trilito Haʻamonga ʻa Maui"), "Tongatapu", [
        *chao(18, 12, GRAMA), R(-3.2, 0, 2, 1.8, 0.3, 6, "#9c9384"), R(3.2, 0, 2, 1.8, 0.3, 6, "#9c9384"), R(0, 0, 9.2, 1.2, 6, 7, "#8f877a"),
        *arvores([(-7, 3), (7, 3.5), (-6.5, -3)], 4, "#4f8a4e")])
    add("igreja-fetuao-lima", "TV", -8.5243, 179.1966, ("Igreja Fētuʻao Lima", "Fētuʻao Lima Church", "Iglesia Fētuʻao Lima"), "Funafuti", [
        R(0, -8, 24, 5, 0, 0.25, AGUA), *igreja(7, 12, 5, "#f4f1ea", "#c0392b", torre=(0, -6.8, 3, 11), ponta="piramide", cor_ponta="#c0392b", base="#e8e0c8")])
    add("parlamento-vanuatu", "VU", -17.7377, 168.3184, ("Parlamento Nacional de Vanuatu", "Parliament House of Vanuatu", "Parlamento de Vanuatu"), "Port Vila", [
        *chao(22, 16, GRAMA), R(0, 2, 16, 8, 0.3, 4, "#e9e2d2"), *telhado(0, 2, 16.4, 8.4, 4, 1.2, "#8a8f94", k=2),
        *telhado(0, -3, 6, 5, 0.3, 11, "#6b4a33", k=5, eixo="x"), R(0, -5.4, 4, 0.2, 0.3, 4, "#c0392b")])
    basalto = []
    for x, y, w, d in ((0, 0, 12, 9), (-9, 4, 5, 4), (8, -5, 5, 4)):
        basalto += [R(x, y, w, d, 0.25 + i * 0.7, 0.95 + i * 0.7, "#4f4a44" if i % 2 else "#3d3934") for i in range(4)]
        basalto += [R(x, y, w - 2.2, d - 2.2, 0.25, 2.2, GRAMA)]
    add("nan-madol", "FM", 6.8441, 158.3350, ("Cidade Megalítica de Nan Madol", "Nan Madol", "Nan Madol"), "Pohnpei", [
        R(0, 0, 28, 22, 0, 0.25, "#5aa0a8"), *basalto, *arvores([(0, 1), (-9, 4)], 4.5, "#3f6e3a")])
    return M


def com_espanhol(m):
    """Põe nome_es e lugar_es logo depois do inglês (a ordem dos campos não muda o resto do arquivo)."""
    assert m["id"] in ES, "falta o espanhol de " + m["id"]
    d = {}
    for k, v in m.items():
        d[k] = v
        if k in ("nome_en", "lugar_en"):
            d[k[:-3] + "_es"] = ES[m["id"]][0 if k == "nome_en" else 1]
    return d


MARAVILHAS = {"grande-muralha", "petra", "cristo-redentor", "machu-picchu", "chichen-itza", "coliseu", "taj-mahal"}


def main():
    caminho = os.path.join(RAIZ, "site", "data", "monumentos.json")
    lista = [com_espanhol(dict(m)) for m in [dict(m) for m in ORIGINAIS] + paises() + lote2() + estados()]
    # Mudança 88: as 7 maravilhas do mundo moderno (votação de 2007) aparecem sempre; as outras referências, só com o
    # país (ou um estado dele) selecionado, como já acontecia com as dos estados do Brasil.
    for m in lista:
        if m["id"] in MARAVILHAS:
            m["maravilha"] = True
            m["prio"] = 1
    assert sum(1 for m in lista if m.get("maravilha")) == len(MARAVILHAS), "falta maravilha"
    ids = [m["id"] for m in lista]
    assert len(ids) == len(set(ids)), "id repetido"
    saida = {
        "_comentario": "Gerado por ferramentas/gerar_monumentos.py (edite lá, não aqui). Maquetes 3D do globo em blocos próprios; formas e campos descritos no gerador.",
        "monumentos": lista,
    }
    with open(caminho, "w", encoding="utf-8") as f:
        f.write('{\n "_comentario": ' + json.dumps(saida["_comentario"], ensure_ascii=False) + ',\n "monumentos": [\n')
        f.write(",\n".join("  " + json.dumps(m, ensure_ascii=False, separators=(",", ":")) for m in lista))
        f.write("\n ]\n}\n")
    paises_com = sorted({m["pais"] for m in lista if m.get("nivel") != "estado"})
    estados_com = sorted({m["estado"] for m in lista if m.get("nivel") == "estado"})
    print(f"{len(lista)} monumentos · {len(paises_com)} países · {len(estados_com)} estados · {os.path.getsize(caminho) // 1024} KB")


if __name__ == "__main__":
    main()
