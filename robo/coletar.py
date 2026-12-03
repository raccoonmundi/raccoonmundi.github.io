#!/usr/bin/env python3
"""
Robô de coleta do Mapa Raccoon Mundi.

Lê os arquivos que o GDELT publica a cada 15 minutos (Global Knowledge Graph 2.1:
fluxo em inglês e fluxo traduzido de 65 idiomas) e monta, para cada país, a lista
das matérias recentes da imprensa sediada nele.

Por que arquivos e não a API de busca: a API limita os pedidos por endereço de rede,
e os servidores do GitHub são compartilhados com muita gente. No teste de 25/11/2026
quase todos os pedidos voltaram com "limite de requisições". Os arquivos não têm esse limite.

Passos:
  1. baixa os arquivos de 15 minutos desde a última execução (no máximo ~13 h);
  2. descobre o país de cada veículo: pelo domínio nacional (.ir, .br, .ua...) ou pela
     tabela do GDELT "news outlets by country 2015–2021";
  3. fica só com matérias com temas geopolíticos (conflito, sanções, eleições...);
  4. marca mídia estatal e os temas em foco (site/data/temas.json);
  5. traduz os títulos para inglês, português e espanhol com o NLLB-200 da Meta (offline, sem chave; o Argos,
     antiga reserva, saiu na mudança 77 e só volta se o pacote argostranslate for instalado);
  6. grava site/data/noticias.json com 48 h de histórico.

Uso:
  python robo/coletar.py                 # países do modo definido em robo/config.json
  python robo/coletar.py --paises US,BR  # só esses países (códigos ISO)
  python robo/coletar.py --todos         # todos os países
  python robo/coletar.py --sem-traducao  # pula a tradução (teste rápido)
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import urllib.parse
import sys
import time
import unicodedata
import zipfile

import eventos as mod_eventos

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "site", "data")
# Mudança 78: o GDELT por https. data.gdeltproject.org é um bucket do Google Cloud Storage e só responde
# por http; o mesmo bucket responde por https em storage.googleapis.com. Se o https falhar, a rodada
# segue por http (fica no log) para o mapa não parar.
BASE_HTTPS = "https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/"
BASE_HTTP = "http://data.gdeltproject.org/gdeltv2/"
BASE = BASE_HTTPS
LIMITE_ZIP = 200 * 1024 * 1024  # um arquivo GKG de 15 min tem dezenas de MB; acima disso é erro ou abuso
LIMITE_CSV = 1024 * 1024 * 1024  # descompactado
USER_AGENT = "mapa-raccoon-mundi/1.0 (+https://github.com/raccoonmundi/raccoonmundi.github.io)"
TABELA_URL = "https://blog.gdeltproject.org/wp-content/uploads/2021-news-outlets-by-countrycode-2015-2021.csv"
TABELA_ARQ = os.path.join(os.path.expanduser("~"), ".cache", "mapa-raccoon-mundi", "outlets-by-country.csv")

# código ISO 639-2 usado pelo GDELT -> (nome do idioma, código do Argos Translate)
IDIOMAS = {
    "eng": ("English", "en"), "spa": ("Spanish", "es"), "por": ("Portuguese", "pt"), "fra": ("French", "fr"),
    "deu": ("German", "de"), "ita": ("Italian", "it"), "rus": ("Russian", "ru"), "ukr": ("Ukrainian", "uk"),
    "zho": ("Chinese", "zh"), "jpn": ("Japanese", "ja"), "kor": ("Korean", "ko"), "ara": ("Arabic", "ar"),
    "fas": ("Persian", "fa"), "heb": ("Hebrew", "he"), "tur": ("Turkish", "tr"), "hin": ("Hindi", "hi"),
    "urd": ("Urdu", "ur"), "ben": ("Bengali", "bn"), "ind": ("Indonesian", "id"), "msa": ("Malay", "ms"),
    "vie": ("Vietnamese", "vi"), "tha": ("Thai", "th"), "pol": ("Polish", "pl"), "nld": ("Dutch", "nl"),
    "swe": ("Swedish", "sv"), "dan": ("Danish", "da"), "fin": ("Finnish", "fi"), "nor": ("Norwegian", "nb"),
    "ces": ("Czech", "cs"), "slk": ("Slovak", "sk"), "hun": ("Hungarian", "hu"), "ron": ("Romanian", "ro"),
    "bul": ("Bulgarian", "bg"), "ell": ("Greek", "el"), "srp": ("Serbian", "sr"), "hrv": ("Croatian", "hr"),
    "sqi": ("Albanian", "sq"), "aze": ("Azerbaijani", "az"), "est": ("Estonian", "et"), "lav": ("Latvian", "lv"),
    "lit": ("Lithuanian", "lt"), "slv": ("Slovenian", "sl"), "cat": ("Catalan", "ca"), "tgl": ("Tagalog", "tl"),
    "swa": ("Swahili", "sw"), "kat": ("Georgian", "ka"), "hye": ("Armenian", "hy"), "kaz": ("Kazakh", "kk"),
    "mon": ("Mongolian", "mn"), "mkd": ("Macedonian", "mk"), "bos": ("Bosnian", "bs"), "glg": ("Galician", "gl"),
    "eus": ("Basque", "eu"), "afr": ("Afrikaans", "af"), "amh": ("Amharic", "am"), "som": ("Somali", "so"),
    "hau": ("Hausa", "ha"), "pus": ("Pashto", "ps"), "tam": ("Tamil", "ta"), "tel": ("Telugu", "te"),
    "mar": ("Marathi", "mr"), "guj": ("Gujarati", "gu"), "pan": ("Punjabi", "pa"), "mal": ("Malayalam", "ml"),
    "kan": ("Kannada", "kn"), "sin": ("Sinhala", "si"), "nep": ("Nepali", "ne"), "khm": ("Khmer", "km"),
    "lao": ("Lao", "lo"), "mya": ("Burmese", "my"), "uzb": ("Uzbek", "uz"), "tuk": ("Turkmen", "tk"),
    "kir": ("Kyrgyz", "ky"), "tgk": ("Tajik", "tg"), "bel": ("Belarusian", "be"), "isl": ("Icelandic", "is"),
    "mlt": ("Maltese", "mt"), "gle": ("Irish", "ga"), "cym": ("Welsh", "cy"),
}
# domínios nacionais usados por sites do mundo todo: não indicam o país do veículo
CCTLD_GENERICOS = {"tv", "io", "co", "me", "ai", "fm", "cc", "ws", "to", "gg", "nu", "sh", "st", "vc", "pw",
                   "ac", "cx", "la", "im", "eu", "su", "tk", "ml", "ga", "cf", "gq"}
RE_TITULO = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", re.S)
RE_SEPARADOR = re.compile(r"(\s+[|—–-]\s+|\s*:\s+)")
TRAD_VERSAO = 4  # mude para refazer todas as traduções (4: NLLB como tradutor principal, mudança 48)
NLLB_MODELO = os.environ.get("NLLB_MODELO", os.path.join(RAIZ, "modelos", "nllb-1.3b"))
NLLB_FORA = {"zh"}  # chinês: o NLLB inventa nomes ("Intel", "Siemens"); fica com o Argos
CACHE_TRAD = os.path.join(RAIZ, ".estado-robo", "traducoes.json")  # traduções por título, guardadas entre rodadas
# Conferência das traduções (mudança 46): o Argos às vezes devolve lixo ("mainstremainstre...",
# "apre-ci-ta-se") ou deixa o texto sem traduzir. Tradução ruim é descartada: o site mostra o título
# original e a próxima rodada tenta de novo.
RE_REPETICAO = re.compile(r"(.{3,15}?)\1{3,}")
RE_SILABADO = re.compile(r"(?<!\w)\w{1,4}-\w{1,4}-\w{1,4}-")
RE_LETRA = re.compile(r"[^\W\d_]")
RE_LATINA = re.compile(r"[A-Za-z\u00C0-\u024F]")
IDIOMAS_COMPACTOS = {"zh", "ja", "ko"}  # escrita densa: a tradução sai bem mais longa que o original


def _sem_acento(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def limpar_titulo(titulo, dominio):
    """Tira do fim do título o nome do site ou da editoria ("... — DSnews.ua", "... | Reuters", "... - Mundo")
    e, desde a mudança 64, do começo ("El Telégrafo - ...", "Diario HOY | ...")."""
    rotulos = dominio.split(".")
    raiz = rotulos[-2] if len(rotulos) >= 2 else rotulos[0]
    if len(rotulos) >= 3 and len(raiz) <= 3:  # ex.: bbc.co.uk, folha.com.br
        raiz = rotulos[-3]
    partes = re.split(r"\s+[|—–-]\s+", titulo, maxsplit=1)
    if len(partes) == 2 and len(partes[0].split()) <= 4 and len(raiz) >= 3 \
            and raiz.lower() in _sem_acento(partes[0]).lower().replace(" ", "") and len(partes[1].split()) >= 3:
        titulo = partes[1].strip()
    for _ in range(2):
        partes = re.split(r"\s+[|—–-]\s+", titulo)
        if len(partes) < 2:
            break
        ultimo = partes[-1].strip()
        if (raiz.lower() in ultimo.lower().replace(" ", "") and len(ultimo.split()) <= 4) or len(ultimo.split()) == 1:
            titulo = re.sub(r"\s+[|—–-]\s+" + re.escape(ultimo) + r"\s*$", "", titulo).strip()
        else:
            break
    return titulo


def agora():
    return dt.datetime.now(dt.timezone.utc)


def iso_utc(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def ler_iso(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def ler_carimbo(c):  # aceita "20261202091500" e "20261202091500t" (contagem do fluxo traduzido, mudança 62)
    return dt.datetime.strptime(c[:14], "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)


def carregar(nome, padrao):
    caminho = os.path.join(DADOS, nome)
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def baixar(url, timeout=120, limite=None):
    if limite is None:
        return requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    # com limite: baixa em partes e para se passar do tamanho (mudança 78)
    with requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout, stream=True) as r:
        if r.status_code != 200:
            return r
        tam = int(r.headers.get("Content-Length") or 0)
        if tam > limite:
            raise ValueError(f"arquivo grande demais ({tam} bytes)")
        partes, total = [], 0
        for parte in r.iter_content(1024 * 1024):
            total += len(parte)
            if total > limite:
                raise ValueError("arquivo grande demais")
            partes.append(parte)
        r._content = b"".join(partes)
        return r


def usar_http(motivo):
    """O https do GDELT falhou nesta rodada: o resto vai por http."""
    global BASE
    if BASE != BASE_HTTP:
        BASE = BASE_HTTP
        print(f"[coleta] GDELT por https falhou ({motivo}); esta rodada segue por http", flush=True)


# ---------------------------------------------------------------- país do veículo
class PaisDoVeiculo:
    """Domínio do veículo -> país (código ISO do mapa)."""

    def __init__(self, paises, log, correcoes=None):
        self.iso_validos = set(paises)
        self.correcoes = {k: v for k, v in (correcoes or {}).items() if not k.startswith("_")}
        self.fips_para_iso = {}
        for iso, p in paises.items():
            for f in p.get("fips", []):
                self.fips_para_iso.setdefault(f, iso)
        self.tabela = self._carregar_tabela(log)
        self.memo = {}

    def _carregar_tabela(self, log):
        if not os.path.exists(TABELA_ARQ):
            os.makedirs(os.path.dirname(TABELA_ARQ), exist_ok=True)
            log("baixando a tabela de veículos por país do GDELT")
            r = baixar(TABELA_URL)
            r.raise_for_status()
            with open(TABELA_ARQ, "wb") as f:
                f.write(r.content)
        melhor = {}
        with open(TABELA_ARQ, encoding="utf-8", errors="replace") as f:
            for linha in csv.reader(f):
                if len(linha) < 3:
                    continue
                try:
                    cnt = int(linha[2])
                except ValueError:
                    continue  # cabeçalho
                dom, fips = linha[0].lower().strip(), linha[1].upper().strip()
                if dom not in melhor or cnt > melhor[dom][1]:
                    melhor[dom] = (fips, cnt)
        log(f"tabela de veículos: {len(melhor)} domínios")
        return {d: self.fips_para_iso.get(v[0]) for d, v in melhor.items()}

    def __call__(self, dominio):
        if dominio in self.memo:
            return self.memo[dominio]
        partes = dominio.split(".")
        for i in range(len(partes) - 1):  # correções manuais valem primeiro (null = ignorar o veículo)
            sufixo = ".".join(partes[i:])
            if sufixo in self.correcoes:
                self.memo[dominio] = self.correcoes[sufixo]
                return self.memo[dominio]
        iso = None
        tld = dominio.rsplit(".", 1)[-1]
        if len(tld) == 2 and tld not in CCTLD_GENERICOS:
            cand = "GB" if tld == "uk" else tld.upper()
            if cand in self.iso_validos:
                iso = cand
        if not iso:
            for i in range(len(partes) - 1):
                iso = self.tabela.get(".".join(partes[i:]))
                if iso:
                    break
        self.memo[dominio] = iso
        return iso


# ---------------------------------------------------------------- arquivos do GDELT
class FontesConhecidas:
    """Lista de veículos conhecidos por país (robo/fontes.json). Casa pelo endereço da matéria; o domínio
    mais específico vence (piaui.folha.uol.com.br antes de folha.uol.com.br antes de uol.com.br)."""
    def __init__(self, dados):
        self.lista = sorted(((dom, iso, v if isinstance(v, str) else v["nome"], None if isinstance(v, str) else v.get("uf"))
                             for iso, d in dados.items() if not iso.startswith("_") for dom, v in d.items()),
                            key=lambda x: -len(x[0]))
        self.paises = {x[1] for x in self.lista}
        self.memo = {}

    def __call__(self, host):
        """(país, nome do veículo, sigla do estado se for jornal regional) ou None."""
        if host not in self.memo:
            self.memo[host] = next(((iso, nome, uf) for dom, iso, nome, uf in self.lista if host == dom or host.endswith("." + dom)), None)
        return self.memo[host]


def host_da_url(url):
    try:
        h = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        h = ""
    return h.removeprefix("www.")


def casa(lista, *dominios):
    return any(d and (d == e or d.endswith("." + e)) for d in dominios for e in lista)


def ultimo_carimbo(traduzido):
    nome = "lastupdate-translation.txt" if traduzido else "lastupdate.txt"
    try:
        r = baixar(BASE + nome, timeout=60)
        r.raise_for_status()
    except Exception as e:  # noqa: BLE001
        if BASE == BASE_HTTP:
            raise
        usar_http(type(e).__name__)
        r = baixar(BASE + nome, timeout=60)
        r.raise_for_status()
    for linha in r.text.splitlines():
        m = re.search(r"/(\d{14})\.(?:translation\.)?gkg\.csv\.zip", linha)
        if m:
            return m.group(1)
    raise RuntimeError("não achei o último arquivo GKG em lastupdate")


def carimbos_desde(ultimo, desde):
    t = ler_carimbo(ultimo)
    out = []
    while t > desde:
        out.append(t.strftime("%Y%m%d%H%M%S"))
        t -= dt.timedelta(minutes=15)
    return out


MOTIVO_FALHA = {}  # (carimbo, traduzido) -> "404" ou o erro; vai para o log (mudança 62)


def baixar_gkg(pedido):
    carimbo, traduzido = pedido
    nome = f"{carimbo}.{'translation.' if traduzido else ''}gkg.csv.zip"
    for tentativa in range(3):
        try:
            r = baixar(BASE + nome, limite=LIMITE_ZIP)
            if r.status_code == 404:  # o GDELT anuncia o arquivo um pouco antes de ele existir: fica para a próxima rodada
                MOTIVO_FALHA[pedido] = "404"
                return carimbo, traduzido, None
            r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z, z.open(z.namelist()[0]) as f:
                csv = f.read(LIMITE_CSV + 1)  # lê no máximo o limite, mesmo que o zip minta o tamanho
                if len(csv) > LIMITE_CSV:
                    raise ValueError("csv grande demais")
                return carimbo, traduzido, csv.decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            MOTIVO_FALHA[pedido] = type(e).__name__
            time.sleep(5 * (tentativa + 1))
    return carimbo, traduzido, None


def nomes_do_registro(c):
    """Pessoas, organizações, lugares e nomes citados (o GDELT já os traduz para o inglês)."""
    partes = [c[11], c[13]]
    partes += [loc.split("#")[1] for loc in c[9].split(";") if loc.count("#") > 1]
    partes += [n.rsplit(",", 1)[0] for n in c[23].split(";") if n]
    return " | ".join(partes).lower()


# ---------------------------------------------------------------- níveis
# 1 = Mundo: a matéria envolve outro país e tem tema geopolítico.
# 2 = País: o que acontece no país e pode afetá-lo (política, economia, segurança nacionais).
# 3 = Estado: notícia local, com estado identificado. Só nos países do piloto (config "nivel3_paises"),
#     no idioma original e sem exigir tema geopolítico.
NIVEIS_VERSAO = 5
# temas que indicam política nacional (o "LEADER" do GDELT pega até prefeito, por isso não entra)
TEMAS_NACIONAIS = {"TAX_FNCACT_PRESIDENT", "TAX_FNCACT_MINISTER", "TAX_FNCACT_SENATOR", "TAX_FNCACT_LAWMAKER",
                   "TAX_FNCACT_CONGRESSMAN", "TAX_FNCACT_PRIME_MINISTER"}
RE_UF_URL = re.compile(r"^/([a-z]{2})/")


def locais_do_registro(c):
    """Lugares citados na matéria: (código do país FIPS, código ADM1 do estado)."""
    out = []
    for loc in c[9].split(";"):
        p = loc.split("#")
        if len(p) > 4 and p[2]:
            out.append((p[2], p[3]))
    return out


class Estados:
    """Estados dos países do piloto (site/data/estados.json): código ADM1 do GDELT e sigla -> id (BR-MA)."""
    def __init__(self, dados):
        self.por_fips, self.por_uf = {}, {}
        for iso, lst in dados.items():
            if iso.startswith("_"):
                continue
            for e in lst:
                self.por_fips[e["fips"]] = e["id"]
                self.por_uf[(iso, e["uf"].lower())] = e["id"]

    def da_url(self, iso, host, url):
        """g1.globo.com/ma/maranhao/... -> BR-MA (as seções regionais do G1 trazem a sigla do estado)."""
        if host != "g1.globo.com":
            return None
        try:
            m = RE_UF_URL.match(urllib.parse.urlsplit(url).path)
        except ValueError:
            return None
        return self.por_uf.get((iso, m.group(1))) if m else None


def classificar(iso, temas_reg, pontos, locs, proprios, estados, piloto, estado_url, uf_veiculo):
    """Devolve (nível, estado) ou (None, None) para descartar."""
    # o GDELT às vezes acha um lugar estrangeiro por engano: o outro país precisa pesar na matéria
    # (3 menções ou ao menos tantas quanto as do próprio país)
    fora = sum(1 for cc, _ in locs if cc not in proprios)
    dentro = len(locs) - fora
    if pontos >= 2 and (fora >= 3 or (fora >= 1 and fora >= dentro)):
        return 1, None
    if iso in piloto:
        ufs = {estados.por_fips.get(a) for cc, a in locs if cc in proprios and a and a != cc} - {None}
        # o estado precisa aparecer na matéria: sem lugar citado, notícia de portal regional (novela, celebridade) não é local
        if uf_veiculo:  # jornal regional cobre o próprio estado; lugar de outro estado costuma ser erro de localização do GDELT
            estado = uf_veiculo if uf_veiculo in ufs else None
        else:
            estado = estado_url or (next(iter(ufs)) if len(ufs) == 1 else None)
        if estado_url:  # a própria redação pôs a matéria na seção do estado (G1 regional)
            return 3, estado_url
        nacional = bool(temas_reg & TEMAS_NACIONAIS) or (estado and estado.endswith("-DF") and pontos >= 2)
        if estado and not nacional:  # menção estrangeira de passagem não tira a notícia do estado
            return 3, estado
    if pontos >= 1:
        return 2, None
    return None, None


NOME_ES_AMBIGUO = {"GD"}  # "Granada" é também cidade da Espanha e da Nicarágua


class SinaisEstrangeiros:
    """Sinais de outro país num título: nome do país (paises.json), sigla, gentílico, capital, líder ou
    instituição internacional (robo/sinais.json). Confirmam o nível 1 depois da tradução."""
    def __init__(self, paises, extras):
        self.lista = []  # (regex, país dono do sinal; None = internacional)
        def add(termo, iso):
            caso = termo.startswith("=")
            t = termo[1:] if caso else termo.lower()
            if len(t) < 3 and not caso:
                return
            self.lista.append((re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", 0 if caso else re.I), iso, caso))
        for iso, v in paises.items():
            for k in ("nome_en", "nome_pt", "nome_es"):  # espanhol desde a mudança 60 (títulos da América do Sul)
                if v.get(k) and not (k == "nome_es" and iso in NOME_ES_AMBIGUO):
                    add(v[k], iso)
        for iso, termos in extras.items():
            if iso.startswith("_") and iso != "_intl":
                continue
            for t in termos:
                add(t, None if iso == "_intl" else iso)

    def tem_estrangeiro(self, pais, *titulos):
        for rx, iso, caso in self.lista:
            if iso == pais:
                continue
            for t in titulos:
                if t and rx.search(t):
                    return True
        return False


def conferir_nivel_pelo_titulo(itens, sinais):
    """Nível 1 precisa de sinal de outro país no título, a menos que a matéria só cite lugares estrangeiros.
    Nível 2 com tema geopolítico e sinal estrangeiro no título sobe para o nível 1."""
    mudou = {"1->2": 0, "2->1": 0}
    for it in itens:
        n = it.get("nivel")
        if n not in (1, 2):
            continue
        sinal = sinais.tem_estrangeiro(it["pais"], it.get("titulo_en"), it.get("titulo_pt"), it["titulo_original"])
        if n == 1 and not sinal and not it.get("ex"):
            it["nivel"] = 2
            mudou["1->2"] += 1
        elif n == 2 and sinal and it.get("pontos", 0) >= 2:
            it["nivel"] = 1
            mudou["2->1"] += 1
    return mudou


# ---------------------------------------------------------------- temas em foco
def preparar_temas(temas):
    prontos = []
    for tm in temas:
        if tm.get("ativo") is False:
            continue
        # cada nome casa no começo de palavra: "iran" pega "iranian", mas não "piranha"
        grupos = [[re.compile(r"(?<!\w)" + re.escape(t.lower())) for t in g] for g in tm.get("nomes", []) if g]
        if grupos:
            prontos.append({"id": tm["id"], "paises": set(tm.get("paises", [])), "grupos": grupos,
                            "temas_gdelt": set(tm.get("temas_gdelt", []))})
    return prontos


def conferir_temas_pelo_titulo(itens, prontos):
    """O título (traduzido ou original) precisa citar ao menos um dos lados do tema.
    Temas novos ou alterados pela rodada valem para o histórico se o título citar todos os lados."""
    por_id = {tm["id"]: tm for tm in prontos}
    for it in itens:
        texto = ((it.get("titulo_en") or "") + " | " + it["titulo_original"]).lower()
        mantidos = []
        for tm in prontos:
            if (tm["paises"] and it["pais"] not in tm["paises"]) or it.get("pontos", 1) < 2:
                continue
            lados = [any(t.search(texto) for t in g) for g in tm["grupos"]]
            if (tm["id"] in it["temas"] and any(lados)) or all(lados):
                mantidos.append(tm["id"])
        it["temas"] = [t for t in mantidos if t in por_id]


def temas_do_registro(iso, texto, temas_reg, prontos, pontos):
    out = []
    if pontos < 2:  # tema em foco exige matéria claramente geopolítica
        return out
    for tm in prontos:
        if tm["paises"] and iso not in tm["paises"]:
            continue
        if temas_reg is not None and tm["temas_gdelt"] and not (tm["temas_gdelt"] & temas_reg):
            continue
        if all(any(t.search(texto) for t in g) for g in tm["grupos"]):
            out.append(tm["id"])
    return out


# ---------------------------------------------------------------- áreas em guerra ou disputadas
def preparar_areas(areas):
    """Cada área tem uma lista de lugares; a matéria entra na área se citar um deles."""
    return [{"id": a["id"], "nomes": [re.compile(r"(?<!\w)" + re.escape(n.lower())) for n in a.get("nomes", [])]}
            for a in areas if a.get("nomes")]


def areas_do_texto(texto, prontas):
    return [a["id"] for a in prontas if any(n.search(texto) for n in a["nomes"])]


def conferir_areas_pelo_titulo(itens, prontas):
    """Depois da tradução, a área só fica se o título (em inglês ou original) citar um dos lugares."""
    por_id = {a["id"]: a for a in prontas}
    for it in itens:
        texto = ((it.get("titulo_en") or "") + " | " + it["titulo_original"]).lower()
        it["areas"] = [a for a in it.get("areas", []) if a in por_id and any(n.search(texto) for n in por_id[a]["nomes"])]


# ---------------------------------------------------------------- tradução
def traducao_ruim(origem, trad, de):
    """Motivo para descartar a tradução (ou None se ela parece boa)."""
    if not trad or not trad.strip():
        return "vazia"
    if RE_REPETICAO.search(trad):
        return "repetição"
    if RE_SILABADO.search(trad):
        return "sílabas soltas"
    r = len(trad) / max(1, len(origem))
    if r > (8 if de in IDIOMAS_COMPACTOS else 2.6):
        return "longa demais"
    if r < 0.3 and len(origem) > 25:
        return "curta demais"
    letras = RE_LETRA.findall(trad)
    if letras and sum(1 for c in letras if RE_LATINA.match(c)) / len(letras) < 0.7:
        return "não traduziu"
    return None


def carregar_cache_trad():
    try:
        with open(CACHE_TRAD, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def gravar_cache_trad(cache):
    limite = (agora() - dt.timedelta(days=10)).strftime("%Y-%m-%d")
    vivos = {k: v for k, v in cache.items() if v.get("u", "") >= limite and v.get("tv") == TRAD_VERSAO}
    if len(vivos) > 30000:
        vivos = dict(sorted(vivos.items(), key=lambda kv: kv[1].get("u", ""), reverse=True)[:30000])
    os.makedirs(os.path.dirname(CACHE_TRAD), exist_ok=True)
    with open(CACHE_TRAD, "w", encoding="utf-8") as f:
        json.dump(vivos, f, ensure_ascii=False)


def chave_trad(it):
    return f"{it.get('lc') or '?'}|{chave_titulo(it['titulo_original'])}"


def abrir_nllb(log):
    """O tradutor principal (mudança 48): NLLB-200 1.3B em CTranslate2 (robo/traducao_nllb.py). None se não der."""
    if not os.path.exists(os.path.join(NLLB_MODELO, "model.bin")):
        log(f"  NLLB não encontrado em {NLLB_MODELO}: os títulos que faltarem ficam no idioma original")
        return None
    try:
        from traducao_nllb import TradutorNLLB
        return TradutorNLLB(NLLB_MODELO)
    except Exception as e:  # noqa: BLE001
        log(f"  não consegui abrir o NLLB ({e}): os títulos que faltarem ficam no idioma original")
        return None


def traduzir(itens, anteriores, log):
    """Título em inglês, português e espanhol. Ordem: tradução já feita (notícia anterior ou cache por título),
    NLLB (principal), Argos (reserva e chinês; só inglês e português). Toda tradução passa pela conferência traducao_ruim.
    O espanhol (mudança 59) vem numa etapa à parte, depois do inglês e do português, e nunca derruba a rodada."""
    for it in itens:
        if it.get("tv") != TRAD_VERSAO:  # tradução de uma versão antiga: refaz
            it["titulo_en"] = it["titulo_pt"] = it["titulo_es"] = None
    cache, hoje, do_cache = carregar_cache_trad(), agora().strftime("%Y-%m-%d"), 0
    for it in itens:  # reaproveita as traduções já feitas (da notícia ou do mesmo título visto antes)
        p = anteriores.get(it["id"])
        if p and p.get("titulo_original") != it.get("titulo_original"):
            p = None  # o título foi limpo de outro jeito (ex.: nome do veículo no começo): traduz de novo
        if p and p.get("tv") == TRAD_VERSAO:
            it["titulo_en"] = it.get("titulo_en") or p.get("titulo_en")
            it["titulo_pt"] = it.get("titulo_pt") or p.get("titulo_pt")
            it["titulo_es"] = it.get("titulo_es") or p.get("titulo_es")
            it["motor"] = it.get("motor") or p.get("motor")
        c = cache.get(chave_trad(it))
        if c and c.get("tv") == TRAD_VERSAO and not (it.get("titulo_en") and it.get("titulo_pt") and it.get("titulo_es")):
            it["titulo_en"] = it.get("titulo_en") or c.get("en")
            it["titulo_pt"] = it.get("titulo_pt") or c.get("pt")
            it["titulo_es"] = it.get("titulo_es") or c.get("es")
            it["motor"] = it.get("motor") or c.get("m")
            do_cache += 1
        if it.get("lc") == "en":
            it["titulo_en"] = it["titulo_original"]
        if it.get("lc") == "pt":
            it["titulo_pt"] = it["titulo_original"]
        if it.get("lc") == "es":
            it["titulo_es"] = it["titulo_original"]
    refeitas = 0
    for it in itens:  # tradução reaproveitada que saiu quebrada: refaz
        lc = it.get("lc")
        if lc != "en" and it.get("titulo_en") and traducao_ruim(it["titulo_original"], it["titulo_en"], lc):
            it["titulo_en"] = None
            if lc != "pt":
                it["titulo_pt"] = None
            refeitas += 1
        elif lc != "pt" and it.get("titulo_pt"):
            base = it.get("titulo_en") or it["titulo_original"]
            if traducao_ruim(base, it["titulo_pt"], "en"):
                it["titulo_pt"] = None
                refeitas += 1
    try:  # o mesmo para o espanhol: direto das línguas próximas, das outras a partir do inglês
        from traducao_nllb import ES_DIRETO
        for it in itens:
            lc = it.get("lc")
            if lc in (None, "es") or not it.get("titulo_es"):
                continue
            base, de = (it["titulo_original"], lc) if lc in ES_DIRETO else (it.get("titulo_en"), "en")
            if not base or traducao_ruim(base, it["titulo_es"], de):
                it["titulo_es"] = None
                refeitas += 1
    except Exception as e:  # noqa: BLE001
        log(f"  conferência do espanhol não rodou: {e}")
    if refeitas:
        log(f"  {refeitas} traduções quebradas de rodadas anteriores serão refeitas")
    cont = {"nllb_en": 0, "nllb_pt": 0, "nllb_es": 0, "argos_en": 0, "argos_pt": 0, "cache": do_cache, "sem_modelo": {},
            "descartadas": 0, "refeitas": refeitas}
    for it in itens:
        it["tv"] = TRAD_VERSAO
    falta = lambda: [it for it in itens if it.get("lc") and not (it.get("titulo_en") and it.get("titulo_pt"))]

    # 1. NLLB (principal): inglês do original; português direto das línguas próximas e, das outras, do inglês
    nllb_pend = [it for it in falta() if it["lc"] not in NLLB_FORA]
    nllb = abrir_nllb(log) if nllb_pend else None
    if nllb:
        from traducao_nllb import PT_DIRETO
        grupos = {}
        for it in nllb_pend:
            if nllb.sabe(it["lc"]):
                grupos.setdefault(it["lc"], []).append(it)
        for lc, its in grupos.items():
            try:
                en, pt = nllb.titulos([it["titulo_original"] for it in its], lc)
            except Exception as e:  # noqa: BLE001
                log(f"  NLLB falhou em {lc} ({e}): os títulos que faltarem ficam no idioma original")
                continue
            for it, e, p in zip(its, en, pt):
                en_ruim = bool(e) and lc != "en" and bool(traducao_ruim(it["titulo_original"], e, lc))
                if not it.get("titulo_en") and lc != "en":
                    if e and not en_ruim:
                        it["titulo_en"], it["motor"] = e, "nllb"
                        cont["nllb_en"] += 1
                    elif e:
                        cont["descartadas"] += 1
                        log(f"  NLLB descartado ({lc}->en): {it['titulo_original'][:60]!r} -> {e[:50]!r}")
                if not it.get("titulo_pt") and lc != "pt":
                    base, de = (it["titulo_original"], lc) if lc in PT_DIRETO else (e or it["titulo_original"], "en")
                    if lc not in PT_DIRETO and (en_ruim or not e):
                        p = None  # o português dessas línguas sai do inglês: inglês ruim, português ruim
                    if p and not traducao_ruim(base, p, de):
                        it["titulo_pt"], it["motor"] = p, "nllb"
                        cont["nllb_pt"] += 1
                    elif p:
                        cont["descartadas"] += 1
                        log(f"  NLLB descartado ({lc}->pt): {base[:60]!r} -> {p[:50]!r}")

    # 2. Argos (reserva, e o chinês): o que o NLLB não traduziu
    pendentes = falta()
    if pendentes:
        try:
            import argostranslate.package as pacote
            import argostranslate.translate as tradutor
        except ImportError:
            log("Argos Translate não instalado: o que faltou fica no idioma original.")
            pacote = None
        if pacote:
            pacote.update_package_index()
            disponiveis = pacote.get_available_packages()
            instalados = {(p.from_code, p.to_code) for p in pacote.get_installed_packages()}
            falhas = set()

            def garantir(de, para):
                if (de, para) in instalados:
                    return True
                if (de, para) in falhas:
                    return False
                pk = next((p for p in disponiveis if p.from_code == de and p.to_code == para), None)
                if not pk:
                    falhas.add((de, para))
                    return False
                try:
                    log(f"  instalando modelo {de}->{para}")
                    pacote.install_from_path(pk.download())
                    instalados.add((de, para))
                    return True
                except Exception as e:  # noqa: BLE001
                    log(f"  não consegui instalar {de}->{para}: {e}")
                    falhas.add((de, para))
                    return False

            destino_pt = "pb" if any(p.from_code == "en" and p.to_code == "pb" for p in disponiveis) else "pt"

            def tr(texto, de, para):
                # traduz cada trecho separado por ":" ou travessão: o Argos às vezes descarta o que vem depois deles
                try:
                    pedacos = RE_SEPARADOR.split(texto)
                    saida = []
                    for i, p in enumerate(pedacos):
                        if i % 2 or not re.search(r"\w", p):
                            saida.append(p)
                            continue
                        trad = tradutor.translate(p, de, para).strip()
                        if i < len(pedacos) - 1 or not p.rstrip().endswith((".", "!", "?")):
                            trad = trad.rstrip(".:;")  # o Argos acrescenta ponto final que o título não tem
                        saida.append(trad)
                    return "".join(saida).strip() or None
                except Exception as e:  # noqa: BLE001
                    log(f"  falha ao traduzir ({de}->{para}): {e}")
                    return None

            def tr_conferido(texto, de, para):
                """Traduz e confere; se sair lixo, tenta o título inteiro de uma vez; se ainda sair lixo, desiste."""
                t1 = tr(texto, de, para)
                motivo = traducao_ruim(texto, t1, de)
                if not motivo:
                    return t1
                try:
                    t2 = tradutor.translate(texto, de, para).strip().rstrip(".:;") or None
                except Exception:  # noqa: BLE001
                    t2 = None
                if not traducao_ruim(texto, t2, de):
                    return t2
                cont["descartadas"] += 1
                log(f"  tradução descartada ({de}->{para}, {motivo}): {texto[:70]!r} -> {(t1 or '')[:50]!r}")
                return None

            for it in pendentes:
                lc = it.get("lc")
                if not it.get("titulo_en") and lc != "en":
                    if garantir(lc, "en"):
                        it["titulo_en"] = tr_conferido(it["titulo_original"], lc, "en")
                        if it["titulo_en"]:
                            cont["argos_en"] += 1
                            it["motor"] = it.get("motor") or "argos"
                    else:
                        cont["sem_modelo"][it["idioma"]] = cont["sem_modelo"].get(it["idioma"], 0) + 1
                if not it.get("titulo_pt") and it.get("titulo_en") and garantir("en", destino_pt):
                    it["titulo_pt"] = tr_conferido(it["titulo_en"], "en", destino_pt)
                    if it["titulo_pt"]:
                        cont["argos_pt"] += 1
                        it["motor"] = it.get("motor") or "argos"

    # 3. Espanhol (mudança 59), só pelo NLLB: das línguas próximas direto do original; das outras, do inglês já pronto.
    #    O que não sair fica para a próxima rodada (o site mostra o inglês enquanto isso).
    try:
        pend_es = [it for it in itens if it.get("lc") and it["lc"] != "es" and not it.get("titulo_es")]
        if pend_es:
            nllb = nllb or abrir_nllb(log)
        if pend_es and nllb:
            from traducao_nllb import ES_DIRETO
            grupos = {}
            for it in pend_es:
                lc = it["lc"]
                if lc in ES_DIRETO and lc not in NLLB_FORA and nllb.sabe(lc):
                    grupos.setdefault(lc, []).append((it, it["titulo_original"]))
                elif it.get("titulo_en"):
                    grupos.setdefault("en", []).append((it, it["titulo_en"]))
            for de, pares in grupos.items():
                try:
                    saida = nllb.traduzir([t for _, t in pares], de, "es")
                except Exception as e:  # noqa: BLE001
                    log(f"  NLLB falhou em {de}->es ({e}): fica para a próxima rodada")
                    continue
                for (it, base), es in zip(pares, saida):
                    if es and not traducao_ruim(base, es, de):
                        it["titulo_es"] = es
                        it["motor"] = it.get("motor") or "nllb"
                        cont["nllb_es"] += 1
                    elif es:
                        cont["descartadas"] += 1
                        log(f"  NLLB descartado ({de}->es): {base[:60]!r} -> {es[:50]!r}")
    except Exception as e:  # noqa: BLE001
        log(f"  espanhol não rodou nesta rodada: {e}")

    try:  # limpeza leve em todas as traduções, inclusive as reaproveitadas (notas musicais, português de Portugal)
        from traducao_nllb import limpar_traducao
        for it in itens:
            if it.get("lc") != "en" and it.get("titulo_en"):
                it["titulo_en"] = limpar_traducao(it["titulo_en"], "en", it.get("titulo_original"), it.get("lc"))
            if it.get("lc") != "pt" and it.get("titulo_pt"):
                it["titulo_pt"] = limpar_traducao(it["titulo_pt"], "pt", it.get("titulo_original"), it.get("lc"))
            if it.get("lc") != "es" and it.get("titulo_es"):
                it["titulo_es"] = limpar_traducao(it["titulo_es"], "es")
    except Exception as e:  # noqa: BLE001
        log(f"  limpeza das traduções não rodou: {e}")
    for it in itens:  # guarda por título: a mesma manchete que sai e volta ao mapa não é traduzida de novo
        if it.get("lc") and (it.get("titulo_en") or it.get("titulo_pt") or it.get("titulo_es")):
            cache[chave_trad(it)] = {"en": it.get("titulo_en"), "pt": it.get("titulo_pt"), "es": it.get("titulo_es"), "m": it.get("motor"),
                                     "tv": TRAD_VERSAO, "u": hoje}
    try:
        gravar_cache_trad(cache)
    except Exception as e:  # noqa: BLE001
        log(f"  não consegui gravar o cache de traduções: {e}")
    return cont


# ---------------------------------------------------------------- principal
def chave_titulo(t):
    return re.sub(r"[^\w]+", " ", t.lower()).strip()[:90]


def resumo_markdown(saida, extra, segundos):
    linhas = [f"## Coleta de {saida['gerado_em']} ({'teste' if saida['teste'] else 'completa'})", "",
              f"{extra['arquivos']} arquivos de 15 min lidos ({extra['registros']} matérias no GDELT), "
              f"{len(saida['itens'])} matérias no mapa, {segundos:.0f} s.", "",
              "| País | Candidatas (48 h) | Volume 24 h | No mapa | Nível 1 / 2 / 3 (estados) | Idiomas | Veículos mais frequentes | Veículos da lista vistos | Mais frequentes fora da lista (nesta execução) |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for iso, r in sorted(saida["relatorio"].items()):
        nv = r.get("niveis", {})
        linhas.append(f"| {iso} | {r['candidatas']} | {saida['volume'].get(iso, 0)} | {r['no_mapa']} | "
                      f"{nv.get('1', 0)} / {nv.get('2', 0)} / {nv.get('3', 0)} ({r.get('estados', 0)}) | {', '.join(r['idiomas'])} | {', '.join(r['veiculos'])} | {r.get('fontes_vistas', '')} | {', '.join(r.get('fora_da_lista', []))} |")
    linhas += ["", "**Temas em foco:** " + (", ".join(f"{k}: {v}" for k, v in extra["temas"].items()) or "nenhuma matéria")]
    linhas += ["", f"**Nível conferido pelo título:** {extra.get('niveis_titulo', {})}"]
    linhas += ["", "**Áreas em guerra ou disputadas:** " + (", ".join(f"{k}: {v}" for k, v in extra.get("areas", {}).items()) or "nenhuma matéria")]
    if extra.get("traducao"):
        linhas += ["", f"**Tradução:** {json.dumps(extra['traducao'], ensure_ascii=False)}"]
    return "\n".join(linhas) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paises", help="códigos ISO separados por vírgula")
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--sem-traducao", action="store_true")
    args = ap.parse_args()

    def log(m):
        print(m, flush=True)

    inicio = time.time()
    cfg = json.load(open(os.path.join(RAIZ, "robo", "config.json"), encoding="utf-8"))
    # idiomas que não entram por país (ex.: China: notícias em chinês ficam de fora; entram as edições em inglês,
    # espanhol, russo... dos próprios veículos chineses — decisão do mantenedor em 01/12/2026, mudança 49)
    idiomas_fora = {k: set(v) for k, v in cfg.get("idiomas_fora_por_pais", {}).items()}
    paises = carregar("paises.json", {})
    temas = preparar_temas(carregar("temas.json", []))
    areas = preparar_areas(carregar("areas.json", []))
    anterior = carregar("noticias.json", {})
    anteriores = {i["id"]: i for i in anterior.get("itens", [])}

    if args.paises:
        alvo = {p.strip().upper() for p in args.paises.split(",") if p.strip()}
    elif args.todos or cfg.get("modo") == "completo":
        alvo = {k for k, v in paises.items() if v.get("r") and "ver" not in v}
    else:
        alvo = set(cfg["paises_teste"])
    teste = bool(args.paises) or not (args.todos or cfg.get("modo") == "completo")

    fortes, gerais = set(cfg["temas_fortes"]), set(cfg["temas_gerais"])
    bloqueio = cfg["bloqueio"] + cfg.get("agregadores", [])
    estatal, exilio = cfg["midia_estatal"], cfg.get("midia_exilio", [])
    pais_de = PaisDoVeiculo(paises, log, cfg.get("veiculo_pais"))
    # Mudança 81: pontos de eventos e alerta "atacado agora" (robo/eventos.py), com a imprensa do mundo todo
    ev = mod_eventos.Eventos(os.path.join(RAIZ, ".estado-robo", "eventos-estado.json"), os.path.join(DADOS, "eventos.json"),
                             pais_de.fips_para_iso, {k: v.get("nome_en") or k for k, v in paises.items() if isinstance(v, dict)},
                             {k: (v["ly"], v["lx"]) for k, v in paises.items() if isinstance(v, dict) and "lx" in v})
    fontes = FontesConhecidas(json.load(open(os.path.join(RAIZ, "robo", "fontes.json"), encoding="utf-8")))
    estrito = bool(cfg.get("somente_fontes_conhecidas"))
    if estrito and alvo - fontes.paises:
        log(f"Sem lista de veículos conhecidos (nada entra no mapa): {', '.join(sorted(alvo - fontes.paises))}")
    fora_da_lista, da_lista = {}, {}  # para o relatório: o que o GDELT viu de cada país
    estados = Estados(carregar("estados.json", {}))
    sinais = SinaisEstrangeiros(paises, json.load(open(os.path.join(RAIZ, "robo", "sinais.json"), encoding="utf-8")))
    piloto = set(cfg.get("nivel3_paises", []))
    proprios_de = {iso: set(v.get("fips") or [iso]) for iso, v in paises.items()}  # códigos FIPS, como nos lugares do GDELT

    # 1. quais arquivos de 15 minutos ler
    t_agora = agora()
    desde = t_agora - dt.timedelta(hours=cfg["horas_por_execucao_max"])
    mesma_regra = (bool(anterior.get("somente_fontes_conhecidas", False)) == estrito
                   and anterior.get("niveis_versao") == NIVEIS_VERSAO and "tons" in anterior)
    if not mesma_regra:
        anteriores = {}
    # Cada fluxo do GDELT tem o seu marcador: o das matérias traduzidas (Brasil, Irã, Costa Rica...) sai
    # alguns minutos depois do inglês. Com um marcador só, rodando a cada 15 min, o traduzido ficava sempre
    # "para trás" e nunca era lido (bug visto em 01/12/2026: Brasil e Irã zerados desde 27/11).
    continua = bool(set(anterior.get("paises_coletados", [])) >= alvo and mesma_regra)
    marcadores = {False: anterior.get("ultimo_arquivo"), True: anterior.get("ultimo_arquivo_traducao")}
    pedidos, ultimos, resumo_fluxos = [], {}, []
    for traduzido in (False, True):
        u = ultimo_carimbo(traduzido)
        ultimos[traduzido] = u
        desde_f = desde
        if continua and marcadores[traduzido]:
            desde_f = max(desde, ler_carimbo(marcadores[traduzido]))
        novos = carimbos_desde(u, desde_f)
        pedidos += [(c, traduzido) for c in novos]
        resumo_fluxos.append(f"{'traduzido' if traduzido else 'inglês'}: {len(novos)} (último {u}, desde {iso_utc(desde_f)})")
    ultimo, ultimo_trad = ultimos[False], ultimos[True]
    # Mudança 62: arquivo que não veio numa rodada (quase sempre 404: o GDELT anuncia antes de publicar) volta nas
    # rodadas seguintes, enquanto estiver dentro da janela. Antes, o marcador andava e o arquivo se perdia de vez.
    repescagem = []
    if continua:
        if "faltando" in anterior:
            perdidos = [(c, bool(t)) for c, t in anterior["faltando"]]
        else:  # primeira rodada com a repescagem: relê a janela inteira uma vez, para recuperar o que se perdeu antes
            perdidos = [(c, t) for t in (False, True) for c in carimbos_desde(ultimos[t], desde)]
            log("Primeira rodada com a repescagem: relendo as últimas "
                f"{cfg['horas_por_execucao_max']} h dos dois fluxos para recuperar arquivos perdidos.")
        for p in perdidos:
            if p not in pedidos and p not in repescagem and ler_carimbo(p[0]) >= desde:
                repescagem.append(p)
    pedidos += repescagem
    log(f"GDELT por {'https' if BASE == BASE_HTTPS else 'http'}")
    log(f"{len(pedidos)} arquivos de 15 min para ler — " + "; ".join(resumo_fluxos)
        + (f"; de novo, os que faltaram antes: {len(repescagem)}" if repescagem else ""))

    # 2. lê os arquivos e separa as matérias geopolíticas da imprensa de cada país
    candidatas, contagem, soma_tom, n_registros, n_arquivos = {}, {}, {}, 0, 0
    falharam = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for carimbo, traduzido, texto in ex.map(baixar_gkg, pedidos):
            if texto is None:
                falharam.append((carimbo, traduzido))
                continue
            n_arquivos += 1
            quando = iso_utc(ler_carimbo(carimbo))
            # contagem por arquivo e por fluxo: o inglês e o traduzido do mesmo horário chegam em rodadas diferentes
            # e, com a mesma chave, o segundo apagava o primeiro (mudança 62)
            chave_arq = carimbo + ("t" if traduzido else "")
            cont_arq = contagem.setdefault(chave_arq, {})
            tom_arq = soma_tom.setdefault(chave_arq, {})
            for linha in texto.splitlines():
                c = linha.split("\t")
                if len(c) < 27 or c[2] != "1":
                    continue
                n_registros += 1
                dominio = c[3].lower().strip().removeprefix("www.")
                url = c[4].strip()
                if not url.startswith(("http://", "https://")):
                    continue
                host = host_da_url(url) or dominio
                if casa(bloqueio, dominio, host):
                    continue
                try:
                    lc_ev = "en"
                    if traduzido:
                        mm_ev = re.search(r"srclc:(\w+)", c[25])
                        lc_ev = IDIOMAS.get(mm_ev.group(1) if mm_ev else "?", ("", None))[1] or ""
                    ev.ver(c, dominio, url, quando, pais_de(dominio), lc_ev)
                except Exception as e:  # noqa: BLE001  (o ponto de evento nunca derruba a coleta)
                    MOTIVO_FALHA.setdefault(("eventos", False), type(e).__name__)
                fonte = fontes(host)
                iso = fonte[0] if (estrito and fonte) else pais_de(dominio)
                if iso not in alvo:
                    continue
                temas_reg = {t.split(",")[0] for t in c[7].split(";") if t}
                pontos = 2 * len(temas_reg & fortes) + len(temas_reg & gerais)
                if pontos == 0 and iso not in piloto:  # nos países do piloto, notícia local entra sem tema geopolítico
                    continue
                if estrito and not fonte:  # veículo fora da lista: só entra no relatório
                    if pontos:
                        f = fora_da_lista.setdefault(iso, {})
                        f[dominio] = f.get(dominio, 0) + 1
                    continue
                locs = locais_do_registro(c)
                so_exterior = bool(locs) and all(cc not in proprios_de.get(iso, {iso}) for cc, _ in locs)
                nivel, estado = classificar(iso, temas_reg, pontos, locs, proprios_de.get(iso, {iso}),
                                            estados, piloto, estados.da_url(iso, host, url),
                                            estados.por_uf.get((iso, (fonte[2] or "").lower())) if fonte and fonte[2] else None)
                if nivel is None:
                    continue
                if fonte:
                    f = da_lista.setdefault(iso, {})
                    f[fonte[1]] = f.get(fonte[1], 0) + 1
                try:  # tom da matéria segundo o GDELT (de -100 a +100; na prática, entre -10 e +10)
                    tom = float(c[15].split(",")[0])
                except (ValueError, IndexError):
                    tom = 0.0
                if nivel <= 2:  # o volume e o tom (cor do mapa) contam só os níveis 1 e 2
                    cont_arq[iso] = cont_arq.get(iso, 0) + 1
                    tom_arq[iso] = round(tom_arq.get(iso, 0) + tom, 3)
                m = RE_TITULO.search(c[26])
                titulo = limpar_titulo(re.sub(r"\s+", " ", html.unescape(m.group(1))).strip(), dominio) if m else ""
                if len(titulo) < 12:
                    continue
                lang3 = "eng"
                if traduzido:
                    mm = re.search(r"srclc:(\w+)", c[25])
                    lang3 = mm.group(1) if mm else "?"
                nome_idioma, lc = IDIOMAS.get(lang3, (lang3, None))
                if lc and lc in idiomas_fora.get(iso, ()):
                    continue  # ex.: China só com as edições estrangeiras dos veículos chineses (mudança 49)
                id_ = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
                if id_ in candidatas:
                    continue
                texto_nomes = titulo.lower() + " | " + nomes_do_registro(c)
                candidatas[id_] = {
                    "id": id_, "pais": iso, "titulo_original": titulo, "titulo_en": None, "titulo_pt": None, "titulo_es": None,
                    "veiculo": dominio, "veiculo_nome": fonte[1] if fonte else None,
                    "idioma": nome_idioma, "lc": lc, "visto_em": quando, "url": url,
                    "midia_estatal": casa(estatal, dominio, host),
                    "midia_exilio": casa(exilio, dominio, host),
                    "temas": temas_do_registro(iso, texto_nomes, temas_reg, temas, pontos) if nivel <= 2 else [],
                    "areas": areas_do_texto(texto_nomes, areas) if pontos >= 2 and nivel <= 2 else [],
                    "pontos": pontos, "nivel": nivel, "estado": estado, "ex": 1 if so_exterior else 0, "tom": round(tom, 2),
                }

    # 3. junta com as matérias das execuções anteriores (até 48 h) e escolhe as de cada país
    limite = t_agora - dt.timedelta(hours=cfg["janela_horas"])
    for id_, it in anteriores.items():
        if it["pais"] not in alvo or id_ in candidatas or ler_iso(it["visto_em"]) < limite:
            continue
        if it.get("lc") in idiomas_fora.get(it["pais"], ()):
            continue  # a regra de idioma por país vale também para o histórico
        dom = it["veiculo"]
        host = host_da_url(it["url"]) or dom
        fonte = fontes(host)
        if estrito:
            if not fonte or fonte[0] != it["pais"]:
                continue  # a lista de veículos vale também para o histórico
        elif pais_de(dom) != it["pais"]:
            continue  # correções de país valem também para o histórico
        if casa(bloqueio, dom, host):
            continue
        titulo_limpo = limpar_titulo(it["titulo_original"], dom)
        candidatas[id_] = dict(it, titulo_original=titulo_limpo, midia_estatal=casa(estatal, dom, host),
                               midia_exilio=casa(exilio, dom, host), areas=it.get("areas", []),
                               veiculo_nome=fonte[1] if fonte else None)
        candidatas[id_].pop("extra_area", None)
        if titulo_limpo != it["titulo_original"]:  # limpeza nova do título (mudança 64): as traduções antigas saem
            for k in ("titulo_en", "titulo_pt", "titulo_es", "tv"):
                candidatas[id_].pop(k, None)
    por_pais = {}
    for it in candidatas.values():
        if ler_iso(it["visto_em"]) >= limite:
            por_pais.setdefault(it["pais"], []).append(it)
    itens, relatorio = [], {}
    for iso in sorted(alvo):
        lst = sorted(por_pais.get(iso, []), key=lambda x: x["visto_em"], reverse=True)
        vistos, escolhidos = set(), []
        for nivel, limite_n in ((1, cfg.get("max_nivel1_por_pais", 8)), (2, cfg.get("max_nivel2_por_pais", 10))):
            n = 0
            for minimo in (3, 2, 1):  # primeiro as mais geopolíticas; completa com as demais
                for it in lst:
                    k = chave_titulo(it["titulo_original"])
                    if it.get("nivel", 2) == nivel and it.get("pontos", 1) >= minimo and k not in vistos and n < limite_n:
                        vistos.add(k)
                        escolhidos.append(it)
                        n += 1
        if iso in piloto:  # nível 3: as mais recentes de cada estado
            por_estado = {}
            for it in lst:
                if it.get("nivel") == 3 and it.get("estado"):
                    por_estado.setdefault(it["estado"], []).append(it)
            for est, its in por_estado.items():
                n = 0
                for it in its:
                    k = chave_titulo(it["titulo_original"])
                    if k not in vistos and n < cfg.get("max_por_estado", 8):
                        vistos.add(k)
                        escolhidos.append(it)
                        n += 1
        ids = {i["id"] for i in escolhidos}
        extras_tema = [it for it in lst if it["temas"] and it.get("nivel", 2) <= 2 and it["id"] not in ids
                       and chave_titulo(it["titulo_original"]) not in vistos][: cfg["max_tema_por_pais"]]
        escolhidos += extras_tema
        itens += escolhidos
        veic = {}
        for it in lst:
            v = it.get("veiculo_nome") or it["veiculo"]
            veic[v] = veic.get(v, 0) + 1
        relatorio[iso] = {"candidatas": len(lst), "no_mapa": len(escolhidos),
                          "idiomas": sorted({i["idioma"] for i in escolhidos}),
                          "veiculos": [v for v, _ in sorted(veic.items(), key=lambda x: -x[1])[:4]],
                          "fontes_vistas": len(da_lista.get(iso, {})),
                          "niveis": {str(n): sum(1 for i in escolhidos if i.get("nivel", 2) == n) for n in (1, 2, 3)},
                          "estados": len({i.get("estado") for i in escolhidos if i.get("nivel") == 3}),
                          "fora_da_lista": [f"{d} ({n})" for d, n in sorted(fora_da_lista.get(iso, {}).items(), key=lambda x: -x[1])[:6]]}

    # 3b. notícias sobre as áreas em guerra ou disputadas, de qualquer país coletado (além do limite por país)
    no_mapa = {i["id"] for i in itens}
    for ar in areas:
        lst = sorted((it for it in candidatas.values() if ar["id"] in it.get("areas", []) and ler_iso(it["visto_em"]) >= limite),
                     key=lambda x: x["visto_em"], reverse=True)
        vistos = {chave_titulo(i["titulo_original"]) for i in itens if ar["id"] in i.get("areas", [])}
        for it in lst:
            if len(vistos) >= cfg.get("max_por_area", 10):
                break
            k = chave_titulo(it["titulo_original"])
            if k in vistos:
                continue
            vistos.add(k)
            if it["id"] not in no_mapa:
                it["extra_area"] = True
                itens.append(it)
                no_mapa.add(it["id"])

    # arquivos que não vieram: ficam guardados para as próximas rodadas (mudança 62)
    recuperados = [p for p in repescagem if p not in falharam]
    faltando = sorted([c, t] for c, t in falharam if ler_carimbo(c) >= desde)
    if falharam or recuperados:
        desc = ", ".join(f"{c[8:10]}:{c[10:12]}{' trad.' if t else ''} ({MOTIVO_FALHA.get((c, t), '?')})" for c, t in sorted(falharam))
        log(f"Arquivos que não vieram: {len(falharam)}{' — ' + desc if desc else ''}; recuperados de rodadas anteriores: {len(recuperados)}")

    # 4. volume das últimas 24 h: soma das contagens por arquivo de 15 min, guardadas entre execuções
    contagens = {k: v for k, v in (anterior.get("contagens", {}) if mesma_regra else {}).items()
                 if ler_carimbo(k) >= t_agora - dt.timedelta(hours=24)}  # regra de fontes nova: o volume recomeça
    contagens.update({k: v for k, v in contagem.items() if ler_carimbo(k) >= t_agora - dt.timedelta(hours=24)})
    volume = {iso: 0 for iso in alvo}
    for v in contagens.values():
        for iso, n in v.items():
            if iso in volume:
                volume[iso] += n
    # tom médio das últimas 24 h por país (soma dos tons por arquivo / quantidade de matérias)
    tons = {k: v for k, v in (anterior.get("tons", {}) if mesma_regra else {}).items()
            if ler_carimbo(k) >= t_agora - dt.timedelta(hours=24)}
    tons.update({k: v for k, v in soma_tom.items() if ler_carimbo(k) >= t_agora - dt.timedelta(hours=24)})
    soma_por_pais = {}
    for v in tons.values():
        for iso, x in v.items():
            soma_por_pais[iso] = soma_por_pais.get(iso, 0) + x
    tom_medio = {iso: round(soma_por_pais[iso] / volume[iso], 2) for iso in soma_por_pais if volume.get(iso)}

    temas_rel = {}
    for it in itens:
        for t in it["temas"]:
            temas_rel[t] = temas_rel.get(t, 0) + 1

    trad = {}
    if not args.sem_traducao:
        log("Traduzindo títulos")
        trad = traduzir([i for i in itens if i.get("nivel") != 3], anteriores, log)

    conferir_temas_pelo_titulo(itens, temas)
    conferir_areas_pelo_titulo(itens, areas)
    mudancas_nivel = conferir_nivel_pelo_titulo(itens, sinais)
    itens = [i for i in itens if not (i.get("extra_area") and not i["areas"])]  # entrou só pela área e o título não a cita
    areas_rel = {}
    for it in itens:
        it.pop("extra_area", None)
        for a in it["areas"]:
            areas_rel[a] = areas_rel.get(a, 0) + 1
    temas_rel = {}
    for it in itens:
        for t in it["temas"]:
            temas_rel[t] = temas_rel.get(t, 0) + 1

    itens.sort(key=lambda x: x["visto_em"], reverse=True)
    saida = {
        "gerado_em": iso_utc(agora()),
        "teste": teste,
        "somente_fontes_conhecidas": estrito,
        "niveis_versao": NIVEIS_VERSAO,
        "janela_h": cfg["janela_horas"],
        "ultimo_arquivo": ultimo,
        "ultimo_arquivo_traducao": ultimo_trad,
        "faltando": faltando,
        "paises_coletados": sorted(alvo),
        "volume": volume,
        "relatorio": relatorio,
        "contagens": contagens,
        "tons": tons,
        "tom_medio": tom_medio,
        "itens": itens,
    }
    extra = {"arquivos": n_arquivos, "registros": n_registros, "temas": temas_rel, "areas": areas_rel, "traducao": trad,
             "niveis_titulo": mudancas_nivel}
    md = resumo_markdown(saida, extra, time.time() - inicio)
    if n_arquivos or anteriores:  # sem arquivo novo, regrava o histórico com as correções atuais
        with open(os.path.join(DADOS, "noticias.json"), "w", encoding="utf-8") as f:
            json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    try:  # mudança 81: pontos de eventos (manchete traduzida como as notícias, com o mesmo cache)
        evs = ev.resultado()
        if not args.sem_traducao and evs:
            pseudo = [{"id": "ev-" + e["id"], "pais": e["pais"], "titulo_original": e["manchete"]["titulo_original"],
                       "lc": e["manchete"]["lc"], "idioma": "", "titulo_en": None, "titulo_pt": None, "titulo_es": None}
                      for e in evs[:30]]
            traduzir(pseudo, {}, log)
            por_id = {p["id"][3:]: p for p in pseudo}
            for e in evs:
                p = por_id.get(e["id"])
                if p:
                    e["manchete"].update({k: p.get(k) for k in ("titulo_en", "titulo_pt", "titulo_es")})
        ev.salvar(evs)
        log(f"Eventos: {ev.novos} matérias de ataque com lugar nesta rodada ({ev.funil}); {len(evs)} pontos no mapa, "
            f"{sum(1 for e in evs if e['alerta'])} com alerta; {len(ev.reg)} lugares nas últimas 24 h")
        for e in evs:  # mudança 91: para conferir os pontos pelo log (manchetes públicas)
            log(f"  ponto: {e['lugar'].split(',')[0]} ({e['pais']}) · {e['n']} veículos{(' · ALERTA' + (' CONFIRMADO (' + e['confirmado_por'] + ')' if e.get('confirmado') else '')) if e['alerta'] else ''} · {e['manchete']['titulo_original'][:90]}")
        for lugar, ti in ev.descartados[:10]:
            log(f"  tirado pelo filtro: {lugar.split(',')[0]} · {ti[:90]}")
    except Exception as e:  # noqa: BLE001
        log(f"Eventos: falhou ({type(e).__name__}: {e}); o mapa segue sem os pontos desta rodada")
    if not n_arquivos:
        md = "**Nenhum arquivo novo do GDELT nesta execução: só o histórico foi reprocessado.**\n\n" + md
        print("::warning::Nenhum arquivo do GDELT foi lido; dados anteriores mantidos.")
    print(md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
