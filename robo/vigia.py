"""Vigia do robô: abre um aviso (issue no GitHub) quando algo acontece, sem precisar do Claude rodando.

O GitHub manda e-mail e notificação no app para o mantenedor (a issue é atribuída a ele e o menciona).
Quando ele chamar o Claude, o Claude lê as issues abertas (etiqueta "aviso-robo") e propõe a mudança.
Nada aqui muda o mapa: a classificação de conflitos continua curada.

Três avisos (pedido de 01/12/2026):
  noticias  1. possível ataque ou escalada: um país hoje "sem conflito" ou "em tensão" aparece em notícias
               de ataque (míssil, bombardeio, invasão...) de 3+ veículos de 2+ países nas últimas 6 h;
            2. país sem notícias: um país com muita notícia ficou 8 h sem nenhuma matéria, ou qualquer país
               da fase de testes ficou ~24 h sem nada — pegaria o bug de 27/11 a 01/12 (Brasil e Irã zerados);
  robo      3. robô falhando: 3 rodadas seguidas com a coleta falhando.
Os avisos 2 e 3 se fecham sozinhos quando tudo volta ao normal. O 1 fica aberto até alguém fechar.
Cada assunto tem um aviso só (marcador <!-- aviso:CHAVE --> no texto); novidades entram como comentário.

Uso (no workflow, com GITHUB_TOKEN com issues: write):
  python robo/vigia.py noticias
  python robo/vigia.py robo --resultado success|failure
  python robo/vigia.py teste            (abre e fecha um aviso de teste, para conferir a notificação)
  --ensaio: só mostra o que faria, sem chamar o GitHub.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONO = os.environ.get("AVISO_PARA", "KaueMB23")  # quem recebe os avisos (login do GitHub)
# Mudança 74 (segurança, item 4): o repositório é público e qualquer conta pode comentar em issue aberta.
# As issues de aviso são travadas ao abrir (só quem tem escrita comenta) e o vigia só considera o que o
# próprio robô escreveu.
BOT = "github-actions[bot]"
ETIQUETA = "aviso-robo"
ENSAIO = False

# --- regras (ajuste aqui) ---
JANELA_ATAQUE_H = 6
MIN_VEICULOS, MIN_PAISES_FONTE = 3, 2
SITUACOES_VIGIADAS = {"nenhum", "tensao"}      # só esses podem disparar o aviso de ataque
SITUACOES_DE_GUERRA = {"guerra", "conflito"}   # título que cita um desses é tratado como notícia da guerra em curso
SILENCIO_H, SILENCIO_ANTES_MIN = 8, 40  # 8 h zerado só vale para país com muita notícia (a Ucrânia em inglês some de madrugada)
INTERVALO_COMENTARIO_H = 3
FALHAS_SEGUIDAS = 3
AGENCIAS = {"apnews.com": "AP", "reuters.com": "Reuters", "afp.com": "AFP"}

TERMOS_ATAQUE = [
    # inglês
    "missile", "missiles", "airstrike", "airstrikes", "air strike", "air strikes", "drone strike", "drone strikes",
    "drone attack", "drone attacks", "shelling", "shelled", "bombardment", "bombing", "bombed", "invasion", "invade",
    "invades", "invaded", "military strike", "strikes on", "strike on", "attacked", "attack on", "attacks on",
    "ballistic", "rocket fire", "rockets", "troops cross", "incursion",
    # português
    "míssil", "mísseis", "ataque aéreo", "ataques aéreos", "bombardeio", "bombardeios", "bombardeia", "bombardeiam",
    "bombardeado", "bombardeada", "invasão", "invade", "invadem", "invadiu", "ataque com drone", "ataque de drone",
    "ataques com drones", "ataque com drones", "atacou", "atacam", "ataca", "ataque contra", "foguetes", "incursão",
]
RE_ATAQUE = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in TERMOS_ATAQUE) + r")(?!\w)", re.I)


def agora():
    return dt.datetime.now(dt.timezone.utc)


def ler_iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def ler_carimbo(c):  # aceita a chave do fluxo traduzido ("...t"), desde a mudança 62
    return dt.datetime.strptime(c[:14], "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)


def carregar(nome):
    with open(os.path.join(RAIZ, "site", "data", nome), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ GitHub
def api(caminho, metodo="GET", corpo=None):
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{caminho}"
    if ENSAIO and metodo != "GET":
        print(f"[ensaio] {metodo} {caminho} {json.dumps(corpo, ensure_ascii=False)[:600]}")
        return {"number": 0, "html_url": "(ensaio)"}
    req = urllib.request.Request(url, method=metodo, data=json.dumps(corpo).encode() if corpo is not None else None, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read()
        return json.loads(txt) if txt else None


def avisos(estado="open"):
    if ENSAIO and not os.environ.get("GITHUB_TOKEN"):
        return []
    return api(f"issues?state={estado}&labels={ETIQUETA}&per_page=100&sort=updated")


def chave_de(issue):
    m = re.search(r"<!-- aviso:([\w-]+) -->", issue.get("body") or "")
    return m.group(1) if m else None


def do_robo(x):
    return (x.get("user") or {}).get("login") == BOT


def achar(chave, estado="open"):
    for i in avisos(estado):
        if chave_de(i) == chave and "pull_request" not in i and do_robo(i):
            return i
    return None


def travar(issue):
    """Só quem tem escrita no repositório comenta numa issue travada (o robô continua comentando)."""
    if issue.get("locked"):
        return
    try:
        api(f"issues/{issue['number']}/lock", "PUT", {"lock_reason": "resolved"})
        print(f"Aviso #{issue['number']} travado para comentários de fora")
    except Exception as e:  # não impede o aviso
        print(f"Não deu para travar o aviso #{issue['number']} ({type(e).__name__})")


def travar_abertos():
    for i in avisos():
        if do_robo(i) and "pull_request" not in i:
            travar(i)


def comentarios_do_robo(issue):
    return [c for c in api(f"issues/{issue['number']}/comments?per_page=100") or [] if do_robo(c)]


def seguro_md(texto):
    """Texto de terceiros (títulos) dentro do Markdown da issue: sem links, imagens ou HTML embutidos,
    sem mencionar ninguém (@) e sem virar referência a issue (#123)."""
    texto = re.sub(r"\s+", " ", str(texto or "")).strip()[:300]
    texto = re.sub(r"[\\`*_{}\[\]()<>|!~]", lambda m: "\\" + m.group(0), texto)
    return re.sub(r"([@#])(?=\w)", "\\1\u200b", texto)


def url_md(url):
    partes = urllib.parse.urlsplit(str(url or ""))
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return ""
    return "<" + urllib.parse.quote(url, safe=":/?#[]@!$&'*+,;=%-._~") + ">"


def horas_desde(iso):
    return (agora() - ler_iso(iso)).total_seconds() / 3600


def abrir(chave, titulo, texto, tipo):
    corpo = f"{texto}\n\n@{DONO}\n\n<!-- aviso:{chave} -->"
    i = api("issues", "POST", {"title": titulo, "body": corpo, "labels": [ETIQUETA, tipo], "assignees": [DONO]})
    print(f"Aviso aberto: {titulo} {i.get('html_url', '')}")
    if i.get("number"):
        travar(i)
    return i


def comentar(issue, texto):
    api(f"issues/{issue['number']}/comments", "POST", {"body": texto})
    print(f"Comentário no aviso #{issue['number']}")


def fechar(issue, texto):
    comentar(issue, texto)
    api(f"issues/{issue['number']}", "PATCH", {"state": "closed", "state_reason": "completed"})
    print(f"Aviso #{issue['number']} fechado")


# ------------------------------------------------------------------ 1. possível ataque
class Paises:
    """Acha países citados num título pelo nome (paises.json, em inglês e português)."""
    def __init__(self, paises):
        self.nomes = {iso: v.get("nome_pt") or iso for iso, v in paises.items()}
        self.rx = []
        for iso, v in paises.items():
            for k in ("nome_en", "nome_pt"):
                nome = v.get(k)
                if nome and len(nome) >= 4:
                    self.rx.append((re.compile(r"(?<!\w)" + re.escape(nome) + r"(?!\w)", re.I), iso))

    def citados(self, *titulos):
        achados = set()
        for rx, iso in self.rx:
            if any(t and rx.search(t) for t in titulos):
                achados.add(iso)
        return achados


def possiveis_ataques(noticias, conflitos, paises):
    situacao = {k: v["situacao"] for k, v in conflitos.get("paises", {}).items()}
    sit = lambda k: situacao.get(k, "nenhum")
    det = Paises(paises)
    limite = agora() - dt.timedelta(hours=JANELA_ATAQUE_H)
    por_pais = {}
    for it in noticias.get("itens", []):
        if ler_iso(it["visto_em"]) < limite:
            continue
        titulos = (it.get("titulo_en"), it.get("titulo_pt"), it.get("titulo_original"))
        if not any(t and RE_ATAQUE.search(t) for t in titulos):
            continue
        citados = det.citados(*titulos)
        if any(sit(k) in SITUACOES_DE_GUERRA for k in citados):
            continue  # notícia da guerra que já está no mapa (ex.: "Polônia condena ataque à Ucrânia")
        for k in citados:
            if sit(k) in SITUACOES_VIGIADAS:
                por_pais.setdefault(k, []).append(it)
    achados = {}
    for k, its in por_pais.items():
        veiculos = {i["veiculo"] for i in its}
        fontes = {i["pais"] for i in its}
        if len(veiculos) >= MIN_VEICULOS and len(fontes) >= MIN_PAISES_FONTE:
            achados[k] = {"itens": its, "veiculos": veiculos, "fontes": fontes, "situacao": sit(k), "nome": det.nomes.get(k, k)}
    return achados


def linha_noticia(it, paises):
    titulo = it.get("titulo_pt") or it.get("titulo_en") or it["titulo_original"]
    fonte = paises.get(it["pais"], {}).get("nome_pt", it["pais"])
    veiculo = seguro_md(it.get("veiculo_nome") or it["veiculo"])
    url = url_md(it.get("url"))
    texto = f"[{seguro_md(titulo)}]({url})" if url else seguro_md(titulo)
    return f"- {texto} — {veiculo} ({seguro_md(fonte)}), {it['visto_em'][11:16]} UTC"


def avisar_ataques(achados, paises):
    nomes_sit = {"nenhum": "sem conflito", "tensao": "tensão"}
    for k, a in sorted(achados.items()):
        chave = f"ataque-{k}"
        agencias = sorted({AGENCIAS[d] for d in AGENCIAS for i in a["itens"] if i["veiculo"].endswith(d)})
        lista = "\n".join(linha_noticia(i, paises) for i in sorted(a["itens"], key=lambda x: x["visto_em"], reverse=True)[:12])
        resumo = (f"O robô viu **{len(a['itens'])} notícias de {len(a['veiculos'])} veículos ({len(a['fontes'])} países)** "
                  f"nas últimas {JANELA_ATAQUE_H} h falando de ataque com **{a['nome']}** no título. "
                  f"Situação no mapa hoje: **{nomes_sit.get(a['situacao'], a['situacao'])}**.")
        ag = (f"Agência de referência entre as fontes: {', '.join(agencias)}." if agencias
              else "Nenhuma das agências de referência (AP, Reuters, AFP) apareceu entre as fontes ainda.")
        aberto = achar(chave)
        if aberto:
            ja = (aberto.get("body") or "") + "".join(c.get("body") or "" for c in comentarios_do_robo(aberto))
            novas = [i for i in a["itens"] if i["url"] not in ja and url_md(i["url"]) not in ja]
            if novas and horas_desde(aberto["updated_at"]) >= INTERVALO_COMENTARIO_H:
                comentar(aberto, f"Mais {len(novas)} notícias:\n\n" + "\n".join(linha_noticia(i, paises) for i in novas[:12]) + f"\n\n{ag}")
            continue
        fechado = achar(chave, "closed")
        if fechado and fechado.get("closed_at") and horas_desde(fechado["closed_at"]) < 24:
            print(f"{chave}: aviso fechado há menos de 24 h; não reabro.")
            continue
        texto = (f"{resumo}\n\n{ag}\n\n{lista}\n\n"
                 "**Próximo passo:** chame o Claude no projeto Mapa Geopolítico para conferir com AP, Reuters e AFP "
                 "e propor (ou não) a mudança na classificação. Este aviso não muda o mapa sozinho; "
                 "feche a issue quando estiver resolvido.")
        abrir(chave, f"⚠️ Possível ataque ou escalada: {a['nome']}", texto, "ataque")


# ------------------------------------------------------------------ 2. país sem notícias
def config_vigia():
    try:
        with open(os.path.join(RAIZ, "robo", "config.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def paises_em_silencio(noticias, cfg=None):
    """Mudança 60 (Fase 1): país que acabou de entrar na coleta (config "paises_estreia", até 7 dias) não dispara o
    "24 h zerado"; territórios em "silencio_ignorar" (ex.: Malvinas) não disparam nada."""
    cfg = config_vigia() if cfg is None else cfg
    estreia, ignorar = cfg.get("paises_estreia", {}), set(cfg.get("silencio_ignorar", []))
    cont = noticias.get("contagens", {})
    if not cont:
        return []
    fim = max(ler_carimbo(c) for c in cont)
    corte = fim - dt.timedelta(hours=SILENCIO_H)
    mudos = []
    for k in noticias.get("paises_coletados", []):
        if k in ignorar:
            continue
        recente = sum(v.get(k, 0) for c, v in cont.items() if ler_carimbo(c) > corte)
        antes = sum(v.get(k, 0) for c, v in cont.items() if ler_carimbo(c) <= corte)
        novo = k in estreia and (fim - dt.datetime.fromisoformat(estreia[k]).replace(tzinfo=fim.tzinfo)) < dt.timedelta(days=7)
        if recente == 0 and (antes >= SILENCIO_ANTES_MIN or (antes == 0 and not novo)):
            mudos.append((k, antes))
    return mudos


def avisar_silencio(mudos, paises):
    chave = "silencio"
    aberto = achar(chave)
    nome = lambda k: paises.get(k, {}).get("nome_pt", k)
    if not mudos:
        if aberto:
            fechar(aberto, "Todos os países da fase de testes voltaram a ter notícias. Fechando o aviso.")
        return
    nomes = ", ".join(nome(k) for k, _ in mudos)
    detalhe = "\n".join(f"- **{nome(k)}**: nenhuma matéria nas últimas {SILENCIO_H} h"
                        + (f" (antes disso: {n})" if n else " nem antes disso (24 h zerado)") for k, n in mudos)
    if aberto:
        if horas_desde(aberto["updated_at"]) >= INTERVALO_COMENTARIO_H:
            comentar(aberto, f"Continua sem notícias: {nomes}.\n\n{detalhe}")
        return
    texto = (f"{detalhe}\n\nPode ser só um dia fraco de notícias, mas costuma ser defeito na coleta "
             "(foi assim com Brasil e Irã de 27/11 a 01/12: o robô pulava o arquivo de matérias traduzidas). "
             "Chame o Claude para olhar. Este aviso se fecha sozinho quando as notícias voltarem.")
    abrir(chave, f"📭 País sem notícias: {nomes}", texto, "silencio")


# ------------------------------------------------------------------ 3. robô falhando
def avisar_robo(resultado):
    chave = "robo-falhando"
    aberto = achar(chave)
    if resultado == "success":
        if aberto:
            fechar(aberto, "O robô voltou a coletar normalmente. Fechando o aviso.")
        return
    if resultado != "failure":
        return
    runs = api(f"actions/workflows/atualizar.yml/runs?status=completed&per_page=10")["workflow_runs"]
    meu = int(os.environ.get("GITHUB_RUN_ID", "0"))
    seguidas = 1
    for r in sorted(runs, key=lambda r: r["created_at"], reverse=True):
        if r["id"] == meu:
            continue
        if r["conclusion"] == "failure":
            seguidas += 1
        else:
            break
    print(f"Coleta falhou; {seguidas} rodada(s) seguida(s) com falha.")
    if seguidas < FALHAS_SEGUIDAS:
        return
    link = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{meu}"
    if aberto:
        if horas_desde(aberto["updated_at"]) >= 2:
            comentar(aberto, f"Continua falhando ({seguidas} rodadas seguidas). Última: {link}")
        return
    abrir(chave, f"🛑 Robô falhando ({seguidas} rodadas seguidas)",
          f"A coleta falhou {seguidas} vezes seguidas; o site está parado na última coleta boa.\n\nÚltima rodada: {link}\n\n"
          "Chame o Claude para olhar. Este aviso se fecha sozinho quando o robô voltar a coletar.", "robo")


# ------------------------------------------------------------------ 4. entrada ou saída de aliança (mudança 86)
# Títulos das últimas 12 h com o nome de um bloco (aliancas.json, "nomes") logo depois de um verbo de entrada ou saída
# ("joins NATO", "withdraws from the CSTO", "sai da OTAN"), ou com "membership/new member/adesão" e o nome do bloco.
# Com 3+ veículos de 2+ países, abre um aviso para conferir e atualizar site/data/aliancas.json.
VERBO_BLOCO = (r"(join(s|ed|ing)?|accession to|admit(s|ted)?( to)?|leav(e|es|ing)|withdraw\w*( from)?|exit\w*( from)?|quit\w*|"
               r"suspend\w*( from)?|expel\w*( from)?|aderir( a| ao| à)?|adere( a| ao| à)?|entra(r|rá)? n[oa]|sai(r|rá|u)? d[oa]|deixa(r|rá)?|"
               r"retira\w* d[oa]|ingresa\w* (en|a)|adhesión a|abandona\w*)")
PALAVRA_MEMBRO = r"(membership|new members?|full members?|adesão|novos? membros?|adhesión|nuevos? miembros?)"
EXERCICIO = re.compile(r"(?<!\w)(exercises?|drills?|call|calls|talks|summit|meeting|mission|forces|coalition|exercício|ejercicio)(?!\w)", re.I)


def mudancas_de_alianca(noticias, aliancas):
    limite = agora() - dt.timedelta(hours=12)
    res = {}
    for b in aliancas.get("blocos", []):
        nomes = "(" + "|".join(re.escape(n) for n in b.get("nomes", [])) + ")"
        rx = [re.compile(VERBO_BLOCO + r"\W+(\w+\W+){0,3}?" + nomes + r"(?!\w)(?P<resto>.{0,20})", re.I),
              re.compile(nomes + r"(?!\w).{0,60}" + PALAVRA_MEMBRO, re.I),
              re.compile(PALAVRA_MEMBRO + r".{0,60}(?<!\w)" + nomes, re.I)]

        def casa(t):
            m = rx[0].search(t)
            if m and not EXERCICIO.search(m.group(0)) and not EXERCICIO.match((m.group("resto") or "").strip()):
                return True  # "joins NATO exercise", "allies join call" não contam
            return bool(rx[1].search(t) or rx[2].search(t))
        its = [it for it in noticias.get("itens", []) if ler_iso(it["visto_em"]) >= limite
               and any(casa(t) for t in (it.get("titulo_en"), it.get("titulo_original")) if t)]
        veiculos, fontes = {i["veiculo"] for i in its}, {i["pais"] for i in its}
        if len(veiculos) >= MIN_VEICULOS and len(fontes) >= MIN_PAISES_FONTE:
            res[b["id"]] = {"itens": its, "veiculos": veiculos, "fontes": fontes, "nome": b.get("nome_pt", b["id"])}
    return res


def avisar_aliancas(achados, paises):
    for k, a in sorted(achados.items()):
        chave = f"alianca-{k}"
        if achar(chave):
            continue
        fechado = achar(chave, "closed")
        if fechado and fechado.get("closed_at") and horas_desde(fechado["closed_at"]) < 72:
            continue
        lista = "\n".join(linha_noticia(i, paises) for i in sorted(a["itens"], key=lambda x: x["visto_em"], reverse=True)[:12])
        texto = (f"O robô viu **{len(a['itens'])} notícias de {len(a['veiculos'])} veículos ({len(a['fontes'])} países)** nas últimas 12 h "
                 f"falando de entrada ou saída de país em **{seguro_md(a['nome'])}**.\n\n{lista}\n\n"
                 "**Próximo passo:** chame o Claude no projeto Mapa Geopolítico para conferir e, se for o caso, atualizar "
                 "site/data/aliancas.json. Este aviso não muda o mapa sozinho; feche a issue quando estiver resolvido.")
        abrir(chave, f"🤝 Possível entrada ou saída de aliança: {a['nome']}", texto, "alianca")


def main():
    global ENSAIO
    ap = argparse.ArgumentParser()
    ap.add_argument("modo", choices=["noticias", "robo", "teste"])
    ap.add_argument("--resultado", default="")
    ap.add_argument("--ensaio", action="store_true")
    a = ap.parse_args()
    ENSAIO = a.ensaio
    if a.modo == "teste":
        i = abrir("teste", "🔔 Teste do aviso do robô",
                  "Este é só um teste: se você recebeu e-mail ou notificação, os avisos do robô estão chegando. "
                  "Ele já vai fechar sozinho.", "teste")
        if i.get("number"):
            fechar(i, "Teste concluído.")
        return
    if a.modo == "robo":
        avisar_robo(a.resultado)
        return
    travar_abertos()
    noticias, conflitos, paises = carregar("noticias.json"), carregar("conflitos.json"), carregar("paises.json")
    achados = possiveis_ataques(noticias, conflitos, paises)
    print(f"Possível ataque: {', '.join(sorted(achados)) or 'nada'}")
    avisar_ataques(achados, paises)
    mudos = paises_em_silencio(noticias)
    print(f"Sem notícias: {', '.join(k for k, _ in mudos) or 'nenhum'}")
    avisar_silencio(mudos, paises)
    try:  # mudança 86
        mud = mudancas_de_alianca(noticias, carregar("aliancas.json"))
        print(f"Entrada ou saída de aliança: {', '.join(sorted(mud)) or 'nada'}")
        avisar_aliancas(mud, paises)
    except (OSError, ValueError) as e:
        print(f"Alianças: não conferi ({e})")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # o vigia nunca derruba a coleta
        print(f"Vigia falhou: {e}", file=sys.stderr)
