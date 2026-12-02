#!/usr/bin/env python3
"""Histórico das notícias e banco de dados (mudança 68, pedido do Kauê em 02/12/2026).

O mapa mostra só as últimas 48 h (site/data/noticias.json). Este script guarda cada dia e manda os dias
para o banco (Azure SQL):

  python robo/historico.py juntar            # a cada rodada: junta as notícias do mapa nos arquivos do dia
  python robo/historico.py carregar          # 1x por dia: manda os dias recentes para o banco
  python robo/historico.py carregar --forcar # agora, sem esperar o dia virar (rodada manual "carregar_banco")
  python robo/historico.py carregar --tudo   # todos os arquivos (primeira carga ou banco refeito)

Arquivos: historico/AAAA/MM/AAAA-MM-DD.json.gz (dia em UTC). Cada um tem:
  itens      as notícias vistas naquele dia (a versão mais recente de cada uma, por id);
  contagens  matérias candidatas por arquivo do GDELT e país (chave AAAAMMDDhhmmss, com "t" no fluxo traduzido);
  tons       soma do tom dessas matérias, com as mesmas chaves;
  conflitos  a classificação dos conflitos e dos países (site/data/conflitos.json) como estava no dia.
Os arquivos de hoje e de ontem viajam no cache entre as rodadas (robo/estado.py) e vão para o repositório no
registro diário. Os arquivos são a cópia de segurança: o banco pode ser refeito a partir deles (--tudo).

O banco só é usado quando os quatro segredos existem no GitHub: AZURE_SQL_SERVIDOR, AZURE_SQL_BANCO,
AZURE_SQL_USUARIO e AZURE_SQL_SENHA. A estrutura do banco está em sql/esquema.sql e é aplicada a cada carga
(só cria o que falta). A oferta grátis do Azure SQL tem uma cota de processamento por mês e o banco pausa
sozinho quando fica parado; por isso a carga é 1x por dia, e uma carga que falhou só é tentada de novo 3 h depois.
"""
import datetime as dt
import glob
import gzip
import json
import os
import re
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, "historico")
NOTICIAS = os.path.join(RAIZ, "site", "data", "noticias.json")
CONFLITOS = os.path.join(RAIZ, "site", "data", "conflitos.json")
PAISES = os.path.join(RAIZ, "site", "data", "paises.json")
REGIOES = os.path.join(RAIZ, "site", "data", "macrorregioes.json")
ESQUEMA = os.path.join(RAIZ, "sql", "esquema.sql")
MARCA_BANCO = os.path.join(RAIZ, ".estado-robo", "banco.json")
SEGREDOS = ("AZURE_SQL_SERVIDOR", "AZURE_SQL_BANCO", "AZURE_SQL_USUARIO", "AZURE_SQL_SENHA")
ESPERA_NOVA_TENTATIVA_H = 3


# ---------------------------------------------------------------- arquivos do dia

def caminho_dia(dia):
    return os.path.join(PASTA, dia[:4], dia[5:7], f"{dia}.json.gz")


def vazio(dia):
    return {"data": dia, "itens": {}, "contagens": {}, "tons": {}, "conflitos": None}


def ler_dia(caminho, dia=None):
    try:
        with gzip.open(caminho, "rt", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return vazio(dia or os.path.basename(caminho)[:10])
    for k, v in vazio(d.get("data") or dia).items():
        d.setdefault(k, v)
    return d


def gravar_dia(d, caminho=None):
    """Grava só se mudou. gzip sem data e JSON ordenado: o mesmo conteúdo dá o mesmo arquivo (o Git não vê mudança)."""
    caminho = caminho or caminho_dia(d["data"])
    dados = gzip.compress(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"),
                          mtime=0)
    try:
        with open(caminho, "rb") as f:
            if f.read() == dados:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(dados)
    return True


def unir(velho, novo):
    """Junta dois registros do mesmo dia; o novo vence (traz traduções corrigidas e níveis revistos)."""
    for k in ("itens", "contagens", "tons"):
        velho[k] = {**(velho.get(k) or {}), **(novo.get(k) or {})}
    if novo.get("conflitos"):
        velho["conflitos"] = novo["conflitos"]
    return velho


def dia_da_chave(chave):
    return f"{chave[:4]}-{chave[4:6]}-{chave[6:8]}"


def foto_conflitos():
    try:
        with open(CONFLITOS, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        return None
    return {
        "atualizado": c.get("atualizado"),
        "conflitos": [{k: v for k, v in x.items() if k != "nomes"} for x in c.get("conflitos", [])],
        "paises": c.get("paises", {}),
    }


def juntar():
    with open(NOTICIAS, encoding="utf-8") as f:
        mapa = json.load(f)
    novos = {}
    for it in mapa.get("itens", []):
        dia = (it.get("visto_em") or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", dia):
            novos.setdefault(dia, vazio(dia))["itens"][it["id"]] = it
    for campo in ("contagens", "tons"):
        for chave, valor in (mapa.get(campo) or {}).items():
            if re.fullmatch(r"\d{14}t?", chave):
                dia = dia_da_chave(chave)
                novos.setdefault(dia, vazio(dia))[campo][chave] = valor
    hoje = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    novos.setdefault(hoje, vazio(hoje))["conflitos"] = foto_conflitos()
    for dia in sorted(novos):
        registro = unir(ler_dia(caminho_dia(dia), dia), novos[dia])
        mudou = gravar_dia(registro)
        print(f"Histórico {dia}: {len(registro['itens'])} notícias, {len(registro['contagens'])} arquivos do GDELT"
              f"{' (atualizado)' if mudou else ' (sem mudança)'}")


# Entre as rodadas, os dias recentes ficam no cache (robo/estado.py chama estas duas funções)

def guardar_no_cache(pasta_cache, dias=3):
    limite = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)).strftime("%Y-%m-%d")
    destino = os.path.join(pasta_cache, "historico")
    for velho in glob.glob(os.path.join(destino, "*.json.gz")):
        if os.path.basename(velho)[:10] < limite:
            os.remove(velho)
    n = 0
    for caminho in glob.glob(os.path.join(PASTA, "*", "*", "*.json.gz")):
        if os.path.basename(caminho)[:10] >= limite:
            os.makedirs(destino, exist_ok=True)
            with open(caminho, "rb") as a, open(os.path.join(destino, os.path.basename(caminho)), "wb") as b:
                b.write(a.read())
            n += 1
    print(f"guardado: {n} dias do histórico")


def restaurar_do_cache(pasta_cache):
    for caminho in sorted(glob.glob(os.path.join(pasta_cache, "historico", "*.json.gz"))):
        dia = os.path.basename(caminho)[:10]
        registro = unir(ler_dia(caminho_dia(dia), dia), ler_dia(caminho, dia))
        gravar_dia(registro)
        print(f"histórico {dia}: {len(registro['itens'])} notícias (cache + repositório)")


# ---------------------------------------------------------------- banco (Azure SQL)

def ler_marca():
    try:
        with open(MARCA_BANCO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def gravar_marca(m):
    os.makedirs(os.path.dirname(MARCA_BANCO), exist_ok=True)
    with open(MARCA_BANCO, "w", encoding="utf-8") as f:
        json.dump(m, f)


def erro_curto(e):
    return str(e).replace("\n", " ")[:300]


def conectar():
    import pymssql
    for tentativa in range(1, 7):
        try:
            return pymssql.connect(
                server=os.environ["AZURE_SQL_SERVIDOR"], database=os.environ["AZURE_SQL_BANCO"],
                user=os.environ["AZURE_SQL_USUARIO"], password=os.environ["AZURE_SQL_SENHA"],
                login_timeout=60, timeout=600, tds_version="7.4", charset="UTF-8")
        except pymssql.Error as e:
            if tentativa == 6:
                raise
            print(f"Banco: tentativa {tentativa} de conexão falhou ({erro_curto(e)}). "
                  "Se estava pausado, ele leva até 1 min para acordar; tentando de novo em 20 s.")
            time.sleep(20)


def aplicar_esquema(cur):
    with open(ESQUEMA, encoding="utf-8") as f:
        texto = f.read()
    lotes = [b.strip() for b in re.split(r"^\s*GO\s*$", texto, flags=re.M | re.I)]
    for lote in lotes:
        if lote and not all(l.strip().startswith("--") or not l.strip() for l in lote.splitlines()):
            cur.execute(lote)


def referencias():
    with open(PAISES, encoding="utf-8") as f:
        paises = json.load(f)
    with open(REGIOES, encoding="utf-8") as f:
        regioes = json.load(f)
    return (json.dumps([{k: r.get(k) for k in ("id", "nome_pt", "nome_en", "nome_es")} for r in regioes],
                       ensure_ascii=False),
            json.dumps([{"codigo": c, "nome_pt": p.get("nome_pt"), "nome_en": p.get("nome_en"),
                         "nome_es": p.get("nome_es"), "regiao_id": p.get("r")} for c, p in paises.items()],
                       ensure_ascii=False))


def carga_do_dia(d):
    itens, marcas = [], []
    for it in d["itens"].values():
        n = {k: it.get(k) for k in ("id", "pais", "estado", "nivel", "idioma", "lc", "veiculo", "veiculo_nome",
                                     "titulo_original", "titulo_en", "titulo_pt", "titulo_es", "url", "tom",
                                     "pontos", "ex", "motor")}
        n["visto_em"] = (it.get("visto_em") or "").replace("Z", "")
        n["midia_estatal"] = bool(it.get("midia_estatal"))
        n["midia_exilio"] = bool(it.get("midia_exilio"))
        itens.append(n)
        for tipo in ("temas", "areas"):
            for v in it.get(tipo) or []:
                marcas.append({"id": it["id"], "tipo": tipo[:-1], "valor": str(v)[:80]})
    por_pais = {}
    for chave, cont in d["contagens"].items():
        for pais, n in cont.items():
            p = por_pais.setdefault(pais, {"pais": pais, "materias": 0, "soma_tom": 0.0, "arquivos": 0})
            p["materias"] += n
            p["soma_tom"] += (d["tons"].get(chave) or {}).get(pais, 0.0)
            p["arquivos"] += 1
    c = d.get("conflitos") or {}
    conflitos = [{**x, "paises": json.dumps(x.get("paises"), ensure_ascii=False)} for x in c.get("conflitos", [])]
    situacao = [{"pais": p, "situacao": v.get("situacao"), "conflitos": ",".join(v.get("conflitos") or [])}
                for p, v in (c.get("paises") or {}).items()]
    return json.dumps({"itens": itens, "marcas": marcas, "contagem": list(por_pais.values()),
                       "conflitos": conflitos, "situacao": situacao}, ensure_ascii=False)


def carregar(tudo=False, forcar=False):
    faltam = [s for s in SEGREDOS if not os.environ.get(s)]
    if faltam:
        print(f"Banco não configurado (faltam os segredos {', '.join(faltam)}): nada a carregar. "
              "Os arquivos do histórico continuam sendo gravados.")
        return 0
    agora = dt.datetime.now(dt.timezone.utc)
    hoje = agora.strftime("%Y-%m-%d")
    marca = ler_marca()
    if not (tudo or forcar):
        if marca.get("ultima_carga_ok") == hoje:
            print(f"Banco: já carregado hoje ({hoje} UTC); próxima carga no primeiro horário depois das 00:00 UTC.")
            return 0
        tentou = marca.get("ultima_tentativa")
        if tentou and agora - dt.datetime.fromisoformat(tentou) < dt.timedelta(hours=ESPERA_NOVA_TENTATIVA_H):
            print(f"Banco: a última tentativa falhou às {tentou}; nova tentativa {ESPERA_NOVA_TENTATIVA_H} h depois dela.")
            return 0
    arquivos = sorted(glob.glob(os.path.join(PASTA, "*", "*", "*.json.gz")))
    if not (tudo or not marca.get("ultima_carga_ok")):
        desde = (dt.date.fromisoformat(marca["ultima_carga_ok"]) - dt.timedelta(days=1)).isoformat()
        arquivos = [a for a in arquivos if os.path.basename(a)[:10] >= desde]
    marca["ultima_tentativa"] = agora.isoformat(timespec="seconds")
    gravar_marca(marca)
    inicio = time.time()
    try:
        con = conectar()
        cur = con.cursor()
        aplicar_esquema(cur)
        con.commit()
        reg, pai = referencias()
        cur.execute("EXEC hist.carregar_referencias @regioes=%s, @paises=%s", (reg, pai))
        con.commit()
        total = novas = 0
        for a in arquivos:
            d = ler_dia(a)
            cur.execute("EXEC hist.carregar_dia @data=%s, @dados=%s", (d["data"], carga_do_dia(d)))
            linha = cur.fetchone() or (0, 0)
            con.commit()
            total += linha[0]
            novas += linha[1]
            print(f"Banco {d['data']}: {linha[0]} notícias no arquivo, {linha[1]} novas no banco")
        cur.execute("INSERT hist.carga (dias, noticias, novas, segundos, origem) VALUES (%s, %s, %s, %s, %s)",
                    (len(arquivos), total, novas, int(time.time() - inicio),
                     "tudo" if tudo else ("manual" if forcar else "diaria")))
        con.commit()
        con.close()
    except Exception as e:  # não derruba a rodada: o mapa continua; tenta de novo daqui a 3 h
        print(f"Banco: a carga falhou ({type(e).__name__}: {erro_curto(e)}). "
              f"Os arquivos do histórico estão salvos; nova tentativa em {ESPERA_NOVA_TENTATIVA_H} h.")
        return 1
    marca["ultima_carga_ok"] = hoje
    marca.pop("ultima_tentativa", None)
    gravar_marca(marca)
    print(f"Banco: {len(arquivos)} dias, {total} notícias, {novas} novas, em {int(time.time() - inicio)} s.")
    return 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else ""
    if acao == "juntar":
        juntar()
    elif acao == "carregar":
        sys.exit(carregar(tudo="--tudo" in sys.argv, forcar="--forcar" in sys.argv))
    else:
        print(__doc__)
        sys.exit(2)
