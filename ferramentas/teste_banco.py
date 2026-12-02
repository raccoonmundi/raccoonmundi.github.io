#!/usr/bin/env python3
"""Teste do banco do histórico (mudanças 68 e 69) contra um SQL Server descartável (workflow "Teste do banco").

Carrega todos os arquivos de historico/ duas vezes (a segunda não pode criar nada novo), confere as contagens
contra os arquivos e confere se títulos em alfabetos não latinos voltam iguais do banco.
Usa as mesmas variáveis AZURE_SQL_* do robô, apontando para o SQL Server de teste.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "robo"))
import historico as h  # noqa: E402

erros = []
arquivos = sorted(glob.glob(os.path.join(h.PASTA, "*", "*", "*.json.gz")))
dias = [h.ler_dia(a) for a in arquivos]
itens = {i: it for d in dias for i, it in d["itens"].items()}
print(f"Arquivos: {len(arquivos)} dias, {len(itens)} notícias")

for rodada in (1, 2):
    if h.carregar(h.PASTA, "tudo") != 0:
        erros.append(f"carga {rodada} falhou")

con = h.conectar()
cur = con.cursor()
cur.execute("SELECT COUNT(*) FROM hist.noticia")
n = cur.fetchone()[0]
print(f"hist.noticia: {n}")
if n != len(itens):
    erros.append(f"noticia: {n} no banco, {len(itens)} nos arquivos")
cur.execute("SELECT TOP 2 novas, noticias, dias, origem FROM hist.carga ORDER BY id DESC")
ultimas = cur.fetchall()
print(f"hist.carga (últimas): {ultimas}")
if ultimas and ultimas[0][0] != 0:
    erros.append(f"a segunda carga criou {ultimas[0][0]} notícias (deveria ser 0)")
for tabela in ("regiao", "pais", "noticia_marca", "contagem_dia", "conflito_dia", "pais_situacao_dia"):
    cur.execute(f"SELECT COUNT(*) FROM hist.{tabela}")
    print(f"hist.{tabela}: {cur.fetchone()[0]}")

amostra = [it for it in itens.values() if any(ord(c) > 0x2FF for c in it["titulo_original"])][:8]
for it in amostra:
    cur.execute("SELECT titulo_original, titulo_pt FROM hist.noticia WHERE id = ?", it["id"])
    linha = cur.fetchone()
    ok = linha and linha[0] == it["titulo_original"] and linha[1] == it.get("titulo_pt")
    print(f"{'ok ' if ok else 'ERRO'} {it['lc']}: {linha[0] if linha else None}")
    if not ok:
        erros.append(f"título diferente no banco: {it['id']}")

cur.execute("SELECT TOP 5 data, regiao_nome, COUNT(*) FROM hist.v_noticia GROUP BY data, regiao_nome "
            "ORDER BY COUNT(*) DESC")
print("v_noticia (dia, região, notícias):", cur.fetchall())
cur.execute("SELECT TOP 3 data, pais, materias, ROUND(soma_tom / NULLIF(materias, 0), 2) FROM hist.contagem_dia "
            "ORDER BY materias DESC")
print("contagem_dia (maiores):", cur.fetchall())
con.close()

print("\n" + ("TUDO CERTO" if not erros else "ERROS:\n- " + "\n- ".join(erros)))
sys.exit(1 if erros else 0)
