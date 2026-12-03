"""Pontos de eventos e alerta "atacado agora" (mudança 81).

Lê todos os registros do GDELT da rodada (imprensa do mundo todo, não só a dos países coletados) e separa as matérias
cujo título fala de ataque (míssil, bombardeio, drone, explosão...) e cita um lugar com coordenadas. Matérias sobre o
mesmo lugar (grade de meio grau) viram um evento. O site mostra:

- ponto vermelho: evento com 3+ veículos de 2+ países nas últimas 12 h; pulsa se a primeira notícia tem menos de 3 h;
- alerta "atacado agora" (anel vermelho e "AGORA · em apuração" no Em foco), nas últimas 6 h, quando:
  - AP, Reuters ou AFP noticiam e outro veículo de referência de outro país também; ou
  - 4+ veículos de referência de 3+ países noticiam (o GDELT nem sempre traz as agências).
  O alerta vale também para ataques dentro de guerras que já estão no mapa (decisão do mantenedor em 02/12/2026).
  Ele não muda a classificação do país: isso continua na revisão semanal e nos avisos do vigia.

O lugar escolhido é o que o título cita (cidade antes de estado ou província; país sozinho não vale, porque o ponto
cairia no meio do país), de preferência o que vem depois do termo de ataque ("ataque russo a Kharkiv").
"""
import datetime as dt
import hashlib
import json
import math
import os
import re

JANELA_H, PULSO_H, ALERTA_H, GUARDA_H = 12, 3, 6, 24
VERSAO_ESTADO = 2     # 2: lat/lon lidos certo da coluna V1Locations (a versão 1 lia o lugar errado)
MIN_VEICULOS, MIN_PAISES = 3, 2
MAX_REG = 40          # registros guardados por evento
MAX_PONTOS = 60       # pontos no site (os com mais veículos)
GRADE = 2             # 1/GRADE de grau: 0,5°

TEMAS_FILTRO = ("ARMEDCONFLICT", "TAX_WEAPONS", "KILL", "TERROR", "MILITARY", "WOUND", "SECURITY_SERVICES")
TERMOS = [
    # inglês
    "attack", "attacks", "attacked", "strike", "strikes", "struck", "airstrike", "airstrikes", "air strike", "air strikes",
    "missile", "missiles", "rocket", "rockets", "drone", "drones", "bombing", "bombings", "bombed", "bombard", "bombardment",
    "shelling", "shelled", "explosion", "explosions", "blast", "blasts", "intercepted", "interception", "invasion",
    "gunmen", "ambush", "offensive", "bomb", "bombs", "bomber", "car bomb", "suicide bomber",
    "bomba", "bombas", "carro-bomba", "coche bomba",
    # português
    "ataque", "ataques", "atacou", "atacam", "bombardeio", "bombardeios", "bombardeou", "míssil", "mísseis", "foguete", "foguetes",
    "explosão", "explosões", "interceptou", "interceptado", "invasão", "ofensiva", "emboscada",
    # espanhol
    "ataques", "atacó", "bombardeo", "bombardeos", "bombardeó", "misil", "misiles", "cohete", "cohetes", "explosión",
    "explosiones", "interceptó", "invasión", "emboscada",
    # francês
    "attaque", "frappe", "frappes", "bombardement", "missiles", "roquette", "roquettes", "drones", "explosion",
]
RE_ATAQUE = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in sorted(set(TERMOS), key=len, reverse=True)) + r")(?!\w)", re.I)
# títulos que falam de ataque em sentido figurado (esporte, mercado, política)
RE_FIGURADO = re.compile(r"(?<!\w)(heart attack|panic attack|cyberattack|cyber attack|cyber-attack|ataque cardíaco|ataque de pânico|"
                         r"ciberataque|hackers?|strike price|labor strike|labour strike|general strike|hunger strike|greve|huelga|"
                         r"goal|gol|striker|penalty|match|partido|partida|league|liga|stocks?|shares?|ações|acciones|market|mercado)(?!\w)", re.I)
RE_TITULO = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", re.S)
# Mudança 89: "explosão" sozinha não é ataque. Sem um termo forte (ataque, míssil, drone, bombardeio...), título com cara de
# acidente (fábrica, gás, contaminação, fogos...) sai; e explosão sem termo forte só entra com tema de conflito ou terrorismo.
# Caso real: explosão de azida de chumbo numa fábrica em Iowa (EUA) virou ponto vermelho em 03/12/2026.
SO_EXPLOSAO = {"explosion", "explosions", "blast", "blasts", "explosão", "explosões", "explosión", "explosiones"}
RE_FORTE = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in sorted(set(TERMOS) - SO_EXPLOSAO, key=len, reverse=True)) + r")(?!\w)", re.I)
RE_ACIDENTE = re.compile(r"(?<!\w)(accident\w*|industrial|factory|plant|chemical|gas leak|gas explosion|gas cylinder|fireworks?|mine|mining|boiler|"
                         r"contamination|pipeline leak|refinery fire|lead-azide|azide|acidente|fábrica|usina|vazamento|botijão|fogos|mina|"
                         r"accidente|planta|fuga de gas|pirotecnia|contaminación)(?!\w)", re.I)


def parece_acidente(titulo):
    return not RE_FORTE.search(titulo) and bool(RE_ACIDENTE.search(titulo))


# Mudança 91: lançamento espacial e teste de míssil não são ataque ("SpaceX rocket launch from Vandenberg",
# "unarmed ICBM test launch"). Vale mesmo com termo forte.
RE_NAO_ATAQUE = re.compile(r"(?<!\w)(spacex|falcon ?9|falcon heavy|starlink|starship|satellites?|nasa|blue origin|rocket lab|ula|"
                           r"vandenberg|cape canaveral|kennedy space|space force launch|orbit\w*|space station|astronauts?|"
                           r"rocket launch|launch window|test launch|test-fire\w*|test fires?|missile test|icbm test|minuteman|"
                           r"lançamento de foguete|satélites?|teste de míssil|lanzamiento de cohete|prueba de misil|astronautas?|"
                           # ataque antigo lembrado, julgamento, crime comum e operação policial (mudança 91, parte 2)
                           r"anniversary|aniversário|aniversario|memorial|remember\w*|recall\w*|years after|anos depois|años después|"
                           r"trial|julgamento|juicio|sentenced|condenado|hit-and-run|car crash|atropel\w*|police operation|crackdown|motorists)(?!\w)", re.I)


def descartar(titulo):
    """Título de ataque em sentido figurado, de acidente ou de lançamento espacial ou teste: não vira evento."""
    return bool(RE_FIGURADO.search(titulo) or RE_NAO_ATAQUE.search(titulo)) or parece_acidente(titulo)

AGENCIAS = {"apnews.com": "US", "reuters.com": "GB", "afp.com": "FR"}
REFERENCIA = {
    **AGENCIAS,
    "bbc.com": "GB", "bbc.co.uk": "GB", "theguardian.com": "GB", "ft.com": "GB", "independent.co.uk": "GB",
    "nytimes.com": "US", "washingtonpost.com": "US", "cnn.com": "US", "bloomberg.com": "US", "wsj.com": "US", "npr.org": "US",
    "aljazeera.com": "QA", "dw.com": "DE", "spiegel.de": "DE", "france24.com": "FR", "lemonde.fr": "FR", "rfi.fr": "FR",
    "euronews.com": "FR", "elpais.com": "ES", "corriere.it": "IT", "nhk.or.jp": "JP", "abc.net.au": "AU", "cbc.ca": "CA",
    "timesofisrael.com": "IL", "haaretz.com": "IL", "arabnews.com": "SA", "thenationalnews.com": "AE", "scmp.com": "HK",
    "thehindu.com": "IN", "kyivindependent.com": "UA", "aa.com.tr": "TR", "folha.uol.com.br": "BR", "g1.globo.com": "BR",
}


def _agora():
    return dt.datetime.now(dt.timezone.utc)


def _ler(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def _referencia(dominio):
    for d, p in REFERENCIA.items():
        if dominio == d or dominio.endswith("." + d):
            return d, p
    return None, None


def escolher_local(campo_locais, titulo):
    """Lugar citado no título (cidade > estado/província); o que vem depois do termo de ataque ganha."""
    tl = titulo.lower()
    m = RE_ATAQUE.search(titulo)
    pos_ataque = m.start() if m else 0
    melhor = None
    for loc in campo_locais.split(";"):
        p = loc.split("#")
        # V1Locations (coluna 9 do GKG): tipo#nome#país#ADM1#lat#lon#id; V2Enhanced (coluna 10) tem ADM2 antes de lat/lon
        if len(p) < 6 or p[0] not in ("2", "3", "4", "5"):
            continue  # 1 = país inteiro: o ponto cairia no meio do país
        nome = p[1].split(",")[0].strip()
        if len(nome) < 3:
            continue
        mm = re.search(r"(?<!\w)" + re.escape(nome.lower()) + r"(?!\w)", tl)
        if not mm:
            continue
        try:
            lat, lon = (float(p[5]), float(p[6])) if len(p) >= 9 else (float(p[4]), float(p[5]))
        except ValueError:
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        cidade = p[0] in ("3", "4")
        depois = mm.start() >= pos_ataque
        nota = (2 if depois else 0) + (1 if cidade else 0) - abs(mm.start() - pos_ataque) / 1000
        if melhor is None or nota > melhor[0]:
            melhor = (nota, p[1], p[2], lat, lon)
    return melhor[1:] if melhor else None


class Eventos:
    def __init__(self, caminho_estado, caminho_site, fips_para_iso, nomes_pais, centros=None):
        """caminho_estado: registros das últimas 24 h (fica em .estado-robo, no cache; não vai para o site).
        caminho_site: site/data/eventos.json, só com os pontos que aparecem."""
        self.caminho_estado, self.caminho_site = caminho_estado, caminho_site
        self.fips, self.nomes = fips_para_iso, nomes_pais
        self.centros = centros or {}  # país -> (lat, lon), para saber se o veículo é local ou vizinho (mudança 94)
        self.reg = {}  # chave -> {"lugar", "pais", "lat", "lon", "r": [registros]}
        self.descartados = []  # registros guardados que um filtro novo tirou (vão para o log)
        try:
            with open(caminho_estado, encoding="utf-8") as f:
                ant = json.load(f)
            limite = _agora() - dt.timedelta(hours=GUARDA_H)
            if ant.get("v") != VERSAO_ESTADO:
                ant = {}  # estado de uma versão antiga (ex.: coordenadas lidas da coluna errada): começa de novo
            for e in ant.get("eventos", []):
                rs = [r for r in e["r"] if _ler(r["t"]) >= limite and not descartar(r["ti"])]
                self.descartados += [(e["lugar"], r["ti"]) for r in e["r"] if _ler(r["t"]) >= limite and descartar(r["ti"])]
                if rs:
                    self.reg[e["k"]] = {**{k: e[k] for k in ("lugar", "pais", "lat", "lon")}, "r": rs}
        except (OSError, ValueError, KeyError):
            pass
        self.novos = 0
        self.funil = {"registros": 0, "temas": 0, "ataque": 0, "lugar": 0}  # para o log: onde as matérias ficam

    def ver(self, c, dominio, url, quando, pais_fonte, lc):
        """Um registro do GKG (c = colunas). Barato para o que não interessa: sai pelos temas primeiro."""
        self.funil["registros"] += 1
        temas = c[7]
        if not any(t in temas for t in TEMAS_FILTRO):
            return
        self.funil["temas"] += 1
        m = RE_TITULO.search(c[26])
        if not m:
            return
        titulo = re.sub(r"\s+", " ", m.group(1)).strip()
        if len(titulo) < 15 or not RE_ATAQUE.search(titulo) or descartar(titulo):
            return
        if not RE_FORTE.search(titulo) and not any(t in temas for t in ("ARMEDCONFLICT", "TERROR", "TAX_WEAPONS")):
            return  # só "explosão" no título: precisa de tema de conflito
        self.funil["ataque"] += 1
        loc = escolher_local(c[9], titulo)
        if not loc:
            return
        self.funil["lugar"] += 1
        nome, fips, lat, lon = loc
        iso = self.fips.get(fips)
        if not iso:
            return
        chave = f"{round(lat * GRADE) / GRADE:.1f},{round(lon * GRADE) / GRADE:.1f}"
        e = self.reg.setdefault(chave, {"lugar": nome, "pais": iso, "lat": round(lat, 3), "lon": round(lon, 3), "r": []})
        if any(r["u"] == url for r in e["r"]):
            return
        ref, _ = _referencia(dominio)
        e["r"].append({"v": dominio, "p": pais_fonte or "", "t": quando, "ti": titulo[:300], "u": url, "lc": lc or "", "ref": 1 if ref else 0})
        if len(e["r"]) > MAX_REG:  # guarda as de referência e as mais novas
            e["r"].sort(key=lambda r: (r["ref"], r["t"]), reverse=True)
            del e["r"][MAX_REG:]
        self.novos += 1

    def _alerta(self, rs, agora):
        recentes = [r for r in rs if _ler(r["t"]) >= agora - dt.timedelta(hours=ALERTA_H)]
        refs = {}
        for r in recentes:
            d, p = _referencia(r["v"])
            if d:
                refs[d] = p
        agencias = [d for d in refs if d in AGENCIAS]
        if any(refs[d] != refs[a] for a in agencias for d in refs if d != a):
            return True
        return len(refs) >= 4 and len(set(refs.values())) >= 3

    def _confirmado(self, rs, e, alerta=False):
        """Confirmado (mudanças 92 e 94), nas últimas 24 h:
        - as três agências (AP, Reuters e AFP) noticiaram o lugar; ou
        - uma das três noticiou e 2+ veículos locais ou vizinhos (do país atacado ou de país a até 1.500 km) também,
          mesmo que antes da agência: a imprensa da região costuma sair primeiro.
        - (mudança 95) sem agência: o alerta já está ativo e 3+ veículos locais ou vizinhos de 2+ países noticiaram
          (o GDELT quase não traz a AP, a Reuters e a AFP pelo endereço delas).
        Os veículos que vierem depois só somam. Devolve "agencias", "agencia_e_locais", "locais" ou None."""
        agencias = {_referencia(r["v"])[0] for r in rs} & set(AGENCIAS)
        if agencias == set(AGENCIAS):
            return "agencias"
        perto = [r for r in rs if r["p"] and _referencia(r["v"])[0] not in AGENCIAS and self._perto(r["p"], e)]
        locais = {r["v"] for r in perto}
        if agencias and len(locais) >= 2:
            return "agencia_e_locais"
        if alerta and len(locais) >= 3 and len({r["p"] for r in perto}) >= 2:
            return "locais"
        return None

    def _perto(self, pais, e):
        if pais == e["pais"]:
            return True
        c = self.centros.get(pais)
        if not c:
            return False
        la1, lo1, la2, lo2 = map(math.radians, (c[0], c[1], e["lat"], e["lon"]))
        d = 2 * 6371 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
        return d <= 1500

    def resultado(self, agora=None):
        agora = agora or _agora()
        out = []
        for k, e in self.reg.items():
            rs = [r for r in e["r"] if _ler(r["t"]) >= agora - dt.timedelta(hours=JANELA_H)]
            veiculos = {r["v"] for r in rs}
            paises_f = {r["p"] for r in rs if r["p"]}
            if len(veiculos) < MIN_VEICULOS or len(paises_f) < MIN_PAISES:
                continue
            primeiro = min(_ler(r["t"]) for r in e["r"])
            ultimo = max(_ler(r["t"]) for r in rs)
            # manchete: de referência e em inglês, se houver; senão a mais nova
            rs.sort(key=lambda r: (r["ref"], r["lc"] in ("en", ""), r["t"]), reverse=True)
            m = rs[0]
            id_ = hashlib.sha1(k.encode()).hexdigest()[:10]
            outras, vistos = [], {m["v"]}
            for r in rs[1:]:
                if r["v"] not in vistos and len(outras) < 3:
                    vistos.add(r["v"])
                    outras.append({"t": r["ti"], "u": r["u"], "v": r["v"]})
            out.append({
                "id": id_, "lat": e["lat"], "lon": e["lon"], "lugar": e["lugar"], "pais": e["pais"],
                "nome_pais": self.nomes.get(e["pais"], e["pais"]),
                "n": len(veiculos), "fontes": len(paises_f), "primeiro": _iso(primeiro), "ultimo": _iso(ultimo),
                "recente": primeiro >= agora - dt.timedelta(hours=PULSO_H),
                "alerta": self._alerta(rs, agora),
                "confirmado_por": self._confirmado(e["r"], e, self._alerta(rs, agora)),
                "manchete": {"titulo_original": m["ti"], "lc": m["lc"] or "en", "url": m["u"], "veiculo": m["v"]},
                "outras": outras,
            })
        for e in out:
            e["confirmado"] = bool(e["confirmado_por"])
        out.sort(key=lambda e: (e["alerta"], e["n"]), reverse=True)
        return out[:MAX_PONTOS]

    def salvar(self, eventos, agora=None):
        agora = agora or _agora()
        estado = [{"k": k, **{c: e[c] for c in ("lugar", "pais", "lat", "lon")}, "r": e["r"]} for k, e in self.reg.items() if e["r"]]
        os.makedirs(os.path.dirname(self.caminho_estado), exist_ok=True)
        with open(self.caminho_estado, "w", encoding="utf-8") as f:
            json.dump({"v": VERSAO_ESTADO, "gerado_em": _iso(agora), "eventos": estado}, f, ensure_ascii=False, separators=(",", ":"))
        saida = {"gerado_em": _iso(agora), "janela_h": JANELA_H, "pulso_h": PULSO_H, "alerta_h": ALERTA_H,
                 "regra": f"{MIN_VEICULOS}+ veículos de {MIN_PAISES}+ países", "eventos": eventos}
        with open(self.caminho_site, "w", encoding="utf-8") as f:
            json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
