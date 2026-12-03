"""Tradução dos títulos com o NLLB-200 (Meta), em CTranslate2 int8, mais os ajustes que o modelo precisa.

Licença do modelo: CC-BY-NC 4.0 (uso sem fins lucrativos, com crédito à Meta). Escolhido em 01/12/2026 depois
do teste lado a lado (ferramentas/teste_traducao): no inglês, ganhou do Argos em cerca de metade dos títulos.

Ajustes (vistos nos testes de 01/12/2026):
  - só divide o título em ":" ou travessão quando as duas partes são longas (3+ palavras): parte curta sozinha
    vira lixo ("Israel:" -> "The European Union:", "Netanyahu:" -> "- What?");
  - português: direto do original só para línguas próximas (espanhol, francês, italiano, romeno, catalão, galego);
    das outras, a partir do inglês do NLLB — o direto inverteu o sentido no hebraico ("condena" -> "defendo")
    e trocou "Forças Armadas" por "Força Aérea" no ucraniano;
  - pontuação: tira o ponto final que o título não tem, junta "can 't" e " .", devolve aspas perdidas;
  - português: o NLLB escreve em português de Portugal ("Irão", "Médio Oriente", "está a praticar",
    "prepara-se"); a função portugues_do_brasil troca pelo do Brasil;
  - chinês: tira o nome do site no fim do título ("_新华网").
"""
import os
import re

# código do idioma no GDELT (ISO 639-1) -> código do NLLB (FLORES-200)
NLLB = {"en": "eng_Latn", "pt": "por_Latn", "es": "spa_Latn", "ru": "rus_Cyrl", "de": "deu_Latn", "zh": "zho_Hans",
        "uk": "ukr_Cyrl", "he": "heb_Hebr", "fa": "pes_Arab", "sw": "swh_Latn", "hi": "hin_Deva", "mr": "mar_Deva",
        "ar": "arb_Arab", "fr": "fra_Latn", "it": "ita_Latn", "ja": "jpn_Jpan", "ko": "kor_Hang", "tr": "tur_Latn",
        "pl": "pol_Latn", "nl": "nld_Latn", "id": "ind_Latn", "bn": "ben_Beng", "ur": "urd_Arab", "ha": "hau_Latn",
        "yo": "yor_Latn", "ig": "ibo_Latn", "ta": "tam_Taml", "te": "tel_Telu", "ml": "mal_Mlym", "gu": "guj_Gujr",
        "kn": "kan_Knda", "pa": "pan_Guru", "ro": "ron_Latn", "el": "ell_Grek", "cs": "ces_Latn", "hu": "hun_Latn",
        "sv": "swe_Latn", "fi": "fin_Latn", "da": "dan_Latn", "no": "nob_Latn", "vi": "vie_Latn", "th": "tha_Thai",
        "ms": "zsm_Latn", "tl": "tgl_Latn", "am": "amh_Ethi", "so": "som_Latn", "ka": "kat_Geor", "hy": "hye_Armn",
        "az": "azj_Latn", "kk": "kaz_Cyrl", "uz": "uzn_Latn", "sr": "srp_Cyrl", "hr": "hrv_Latn", "bg": "bul_Cyrl",
        "sk": "slk_Latn", "sl": "slv_Latn", "lt": "lit_Latn", "lv": "lvs_Latn", "et": "est_Latn", "ne": "npi_Deva",
        "si": "sin_Sinh", "my": "mya_Mymr", "km": "khm_Khmr", "ps": "pbt_Arab", "ku": "ckb_Arab", "be": "bel_Cyrl",
        # mudança 87: idiomas que o GDELT traz e estavam sem código (o título ficava no original, ex.: albanês da DW)
        "nb": "nob_Latn", "sq": "als_Latn", "ca": "cat_Latn", "mn": "khk_Cyrl", "mk": "mkd_Cyrl", "bs": "bos_Latn",
        "gl": "glg_Latn", "eu": "eus_Latn", "af": "afr_Latn", "lo": "lao_Laoo", "tk": "tuk_Latn", "ky": "kir_Cyrl",
        "tg": "tgk_Cyrl", "is": "isl_Latn", "mt": "mlt_Latn", "ga": "gle_Latn", "cy": "cym_Latn"}

RE_PARTES = re.compile(r"(\s+[|—–-]\s+|\s*:\s+)")
PT_DIRETO = {"es", "fr", "it", "ro", "ca", "gl", "pt", "en"}  # de onde o português sai direto (e não pelo inglês)
ES_DIRETO = {"pt", "fr", "it", "ro", "ca", "gl", "en"}  # de onde o espanhol sai direto (mudança 59); das outras, do inglês
MIN_PALAVRAS_PARTE = 3
ASPAS = "\"“”„«»"
RE_SITE_ZH = re.compile(r"\s*[_\-－|｜]\s*(新华网|人民网|央视网|中国新闻网)[^\s]*$")


def limpar_original(texto, lc):
    if lc == "zh":
        texto = RE_SITE_ZH.sub("", texto)
    return texto.strip()


def _sem_notas(t):
    t = re.sub(r'(["“„«])\s*♪\s*', r"\1", t)
    t = re.sub(r'\s*♪\s*(["”»])', r"\1", t)
    return re.sub(r"\s*♪\s*", " ", t).strip()


def arrumar_pontuacao(orig, trad):
    """Ajusta uma parte traduzida à pontuação da parte original."""
    t = (trad or "").strip()
    t = _sem_notas(t)                                  # o NLLB às vezes põe notas musicais em frases entre aspas
    t = re.sub(r"\s+'([a-z])\b", r"'\1", t)            # can 't -> can't, Israel 's -> Israel's
    t = re.sub(r"\s+([.,;:!?)])", r"\1", t)             # espaço antes da pontuação
    t = re.sub(r"([(])\s+", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(r"(?<=\w)- (?=[A-ZÀ-Ý])", "-", t)  # "segurança- Xinhua" -> "segurança-Xinhua"
    o = orig.strip()
    if t.endswith(".") and not o.endswith((".", "!", "?", "…")):
        t = t[:-1].rstrip()
    if o[:1] in ASPAS and t[:1] not in ASPAS:
        t = '"' + t
    if o[-1:] in ASPAS and t[-1:] not in ASPAS:
        t = t + '"'
    t = re.sub(r"[“”„«»]", '"', t)  # aspas sempre retas, para não misturar estilos
    return t


# ---------------------------------------------------------------- português do Brasil
_TROCAS = [  # (Portugal, Brasil); casa palavra inteira e respeita maiúscula inicial
    ("Médio Oriente", "Oriente Médio"), ("Irão", "Irã"), ("Teerão", "Teerã"), ("Islão", "Islã"),
    ("Moscovo", "Moscou"), ("Bagdade", "Bagdá"), ("Iémen", "Iêmen"), ("Quénia", "Quênia"), ("Vietname", "Vietnã"),
    ("Polónia", "Polônia"), ("Roménia", "Romênia"), ("Arménia", "Armênia"), ("Eslovénia", "Eslovênia"),
    ("Macedónia", "Macedônia"), ("Estónia", "Estônia"), ("Letónia", "Letônia"), ("Benim", "Benin"),
    ("Zimbabué", "Zimbábue"), ("Qatar", "Catar"), ("Mónaco", "Mônaco"),
    ("coligação", "coalizão"), ("coligações", "coalizões"), ("facto", "fato"), ("factos", "fatos"),
    ("equipa", "equipe"), ("equipas", "equipes"), ("registo", "registro"), ("registos", "registros"),
    ("registado", "registrado"), ("registada", "registrada"), ("registados", "registrados"),
    ("telemóvel", "celular"), ("ecrã", "tela"), ("utilizador", "usuário"), ("utilizadores", "usuários"),
    ("autocarro", "ônibus"), ("contacto", "contato"), ("contactos", "contatos"), ("planeia", "planeja"),
    ("planear", "planejar"), ("planeado", "planejado"), ("guarda-redes", "goleiro"), ("adepto", "torcedor"),
    ("adeptos", "torcedores"), ("comboio de passageiros", "trem de passageiros"),
    ("comboios de mercadorias", "trens de carga"), ("comboio de mercadorias", "trem de carga"),
    ("comboios de passageiros", "trens de passageiros"), ("caminhos de ferro", "ferrovias"),
    ("caminho de ferro", "ferrovia"), ("autarquias", "prefeituras"),
    ("vossas", "suas"), ("vossos", "seus"), ("vossa", "sua"), ("vosso", "seu"), ("connosco", "conosco"),

    # mudança 64: grafia de Portugal anterior ao acordo e espanhol que passa direto no espanhol -> português
    ("bebé", "bebê"), ("bebés", "bebês"), ("acta", "ata"), ("actas", "atas"), ("acto", "ato"), ("actos", "atos"),
    ("activo", "ativo"), ("activa", "ativa"), ("activos", "ativos"), ("activas", "ativas"), ("actividade", "atividade"),
    ("actividades", "atividades"), ("actual", "atual"), ("actuais", "atuais"), ("actualmente", "atualmente"),
    ("director", "diretor"), ("directora", "diretora"), ("directores", "diretores"), ("direcção", "direção"),
    ("acção", "ação"), ("acções", "ações"), ("colectivo", "coletivo"), ("colectiva", "coletiva"), ("objectivo", "objetivo"),
    ("objectivos", "objetivos"), ("selecção", "seleção"), ("protecção", "proteção"), ("Egipto", "Egito"),
    ("excepção", "exceção"), ("efectivo", "efetivo"), ("efectivos", "efetivos"), ("afectado", "afetado"),
    ("afectada", "afetada"), ("afectados", "afetados"), ("afectadas", "afetadas"), ("afecta", "afeta"), ("afectam", "afetam"),
    ("afectações", "afetações"), ("reforestar", "reflorestar"), ("canciller", "chanceler"), ("cancilleres", "chanceleres"),
    ("presunto", "suposto"), ("presunta", "suposta"), ("presuntos", "supostos"), ("presuntas", "supostas"),
    ("dicta", "decreta"), ("dictam", "decretam"), ("dictou", "decretou"), ("dictaram", "decretaram"), ("dictar", "decretar"),
]
_MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro",
          "Novembro", "Dezembro"]
_ACENTOS = [  # grafia de Portugal com acento agudo -> circunflexo no Brasil
    "económic", "académic", "atómic", "anatómic", "agronómic", "astronómic", "autónom", "fenómen", "polémic",
    "prémio", "génio", "género", "anónim", "sinónim", "António", "Antónia", "ténis", "bónus", "cómodo", "tónic",
    "harmónic", "electrónic", "eletrónic", "Amazónia", "Babilónia",
]


def _troca(texto, de, para):
    def sub(m):
        s = m.group(0)
        return para[0].upper() + para[1:] if s[0].isupper() and not para[0].isupper() else para
    return re.sub(r"(?<!\w)" + re.escape(de) + r"(?!\w)", sub, texto, flags=re.I)


def _gerundio(m):
    verbo, raiz, fim = m.group(1), m.group(2), m.group(3).lower()
    return f"{verbo} {raiz}{ {'ar': 'ando', 'er': 'endo', 'ir': 'indo'}[fim] }"


def portugues_do_brasil(t):
    if not t:
        return t
    for de, para in _TROCAS:
        t = _troca(t, de, para)
    t = re.sub(r"ónia\b", "ônia", t)  # Saxónia, Polónia, Catalónia, Colónia -> -ônia
    for raiz in _ACENTOS:  # económico -> econômico etc.
        br = raiz.replace("ó", "ô").replace("é", "ê")
        t = re.sub(re.escape(raiz), br, t)
        t = re.sub(re.escape(raiz[0].upper() + raiz[1:]), br[0].upper() + br[1:], t)
    # "está a praticar" -> "está praticando"
    t = re.sub(r"\b(está|estão|estava|estavam|estar|estamos|estou|esteve|estiveram|continua|continuam)\s+a\s+(\w+?)(ar|er|ir)\b",
               _gerundio, t, flags=re.I)
    # "X prepara-se" -> "X se prepara" (no Brasil o pronome vem antes, menos no começo da frase)
    t = re.sub(r"(?<=[\w,]) (\w+)-se\b", r" se \1", t)
    # "apresenta a sua renúncia" -> "apresenta sua renúncia"; "O seu nível" -> "Seu nível" (mudança 64).
    # Só artigo e possessivo do mesmo gênero: "a seus aliados" (preposição) fica como está.
    def _sem_artigo(m):
        pos = m.group(2)
        return pos[0].upper() + pos[1:] if m.group(1)[0].isupper() else pos
    t = re.sub(r"(?<![\w-])(as?|As?) (suas?|nossas?)\b", _sem_artigo, t)
    t = re.sub(r"(?<![\w-])(os?|Os?) (seus?|nossos?)\b", _sem_artigo, t)
    for m in _MESES:  # mês com maiúscula no meio da frase -> minúscula
        t = re.sub(r"(?<=[\w,] )" + m + r"\b", m.lower(), t)
    return t


# ---------------------------------------------------------------- tradutor
def _palavras(t):
    return len(re.findall(r"\w+", t))


def _blocos(texto):
    """Divide o título em ":" ou travessão só onde as duas partes têm 3+ palavras; o resto fica junto.
    Devolve [texto, separador, texto, separador, ...] (separadores nas posições ímpares)."""
    partes = RE_PARTES.split(texto)
    blocos = [partes[0]]
    for k in range(1, len(partes), 2):
        sep, prox = partes[k], partes[k + 1]
        if _palavras(blocos[-1]) >= MIN_PALAVRAS_PARTE and _palavras(prox) >= MIN_PALAVRAS_PARTE:
            blocos += [sep, prox]
        else:
            blocos[-1] = blocos[-1] + sep + prox
    return blocos


class TradutorNLLB:
    def __init__(self, pasta_modelo, nome_hf="facebook/nllb-200-distilled-600M", beam=4):
        import ctranslate2
        import transformers
        self.tr = ctranslate2.Translator(pasta_modelo, device="cpu", compute_type="int8",
                                         intra_threads=os.cpu_count() or 4)
        local = os.path.join(pasta_modelo, "tokenizer")  # guardado junto do modelo (o robô não depende do Hugging Face)
        self.tok = transformers.AutoTokenizer.from_pretrained(local if os.path.isdir(local) else nome_hf)
        self.beam = beam

    def sabe(self, lc):
        return lc in NLLB

    def _lote(self, textos, de, para):
        self.tok.src_lang = NLLB[de]
        fontes = [self.tok.convert_ids_to_tokens(self.tok.encode(t)) for t in textos]
        saidas = self.tr.translate_batch(fontes, target_prefix=[[NLLB[para]]] * len(fontes), beam_size=self.beam,
                                         max_decoding_length=200)
        return [self.tok.decode(self.tok.convert_tokens_to_ids(s.hypotheses[0][1:]), skip_special_tokens=True)
                for s in saidas]

    def traduzir(self, textos, de, para):
        """Traduz uma lista de títulos de um idioma para outro, parte por parte, com a pontuação ajustada."""
        if not textos:
            return []
        textos = [limpar_original(t, de) for t in textos]
        pecas, mapa = [], []
        for i, t in enumerate(textos):
            partes = _blocos(t)
            mapa.append(partes)
            for j, p in enumerate(partes):
                if j % 2 == 0 and re.search(r"\w", p):
                    pecas.append((i, j, p))
        trad = self._lote([p for _, _, p in pecas], de, para) if pecas else []
        saida = [list(p) for p in mapa]
        for (i, j, p), t in zip(pecas, trad):
            saida[i][j] = arrumar_pontuacao(p, t)
        res = []
        for partes in saida:
            r = "".join(partes).strip()
            if para == "pt":
                r = portugues_do_brasil(r)
            res.append(r or None)
        return res

    def titulos(self, textos, lc):
        """Inglês e português de títulos no idioma lc: (lista_en, lista_pt). None onde o NLLB não traduziu."""
        n = len(textos)
        if not self.sabe(lc):
            return [None] * n, [None] * n
        en = list(textos) if lc == "en" else self.traduzir(textos, lc, "en")
        if lc == "pt":
            pt = list(textos)
        elif lc in PT_DIRETO:
            pt = self.traduzir(textos, lc, "pt")
        else:  # línguas distantes: português a partir do inglês do NLLB
            ok = [i for i, e in enumerate(en) if e]
            pt = [None] * n
            for i, t in zip(ok, self.traduzir([en[i] for i in ok], "en", "pt")):
                pt[i] = t
        return en, pt


_DO_ESPANHOL = [  # (palavra no original em espanhol, o que o NLLB escreveu, o certo no Brasil) — mudança 64
    (r"alcald[ií]a", r"\bC[âa]mara [Mm]unicipal\b", "Prefeitura"),
    (r"alcald(e|esa)s?\b", r"\bpresidentes? da [Cc][âa]mara( [Mm]unicipal)?\b", "prefeito"),
    (r"damnificad", r"\bdanificad(?=[oa]s?\b)", "atingid"),
    (r"lavado de (activos|dinero)", r"\blavagem de (activos|ativos)\b", "lavagem de dinheiro"),
]


_DO_ESPANHOL_EN = [  # o mesmo, no inglês
    (r"damnificad", r"\b(?:families|people|residents|homes) damaged\b", lambda m: m.group(0).replace("damaged", "affected")),
    (r"\bcanciller", r"\b[Cc]anciller\b", "Foreign Minister"),
    (r"lavado de (activos|dinero)", r"\blaundering of assets\b|\basset laundering\b", "money laundering"),
]


def corrigir_do_espanhol(texto, original, para="pt"):
    """Falsos amigos que só dá para corrigir olhando o original em espanhol."""
    for no_original, errado, certo in (_DO_ESPANHOL if para == "pt" else _DO_ESPANHOL_EN):
        if re.search(no_original, original or "", flags=re.I):
            texto = re.sub(errado, certo, texto)
    return texto


def limpar_traducao(t, para, original=None, de=None):
    """Limpeza leve e idempotente, aplicada também às traduções já guardadas (não precisa retraduzir)."""
    if not t:
        return t
    t = re.sub(r"\s{2,}", " ", _sem_notas(t))
    if de == "es" and para in ("pt", "en"):
        t = corrigir_do_espanhol(t, original, para)
    if para == "pt":
        t = portugues_do_brasil(t)
    return t
