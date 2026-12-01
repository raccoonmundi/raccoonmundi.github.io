"""Teste rodada 2 (01/12/2026): português direto do original × português a partir do inglês do NLLB.

Usa robo/traducao_nllb.py (o mesmo módulo que o robô usaria), com o NLLB-200 distilled 1.3B em CTranslate2 int8,
já com os ajustes (tradução em partes, pontuação, português do Brasil). Mesma amostra da rodada 1.
Grava resultado_pt.json e imprime no log entre RESULTADO-JSON-INICIO e RESULTADO-JSON-FIM.
Uso: python ferramentas/teste_traducao/testar_pt.py modelos/nllb-1.3b
"""
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "robo"))
from traducao_nllb import TradutorNLLB  # noqa: E402


def main():
    amostra = json.load(open(os.path.join(AQUI, "amostra.json"), encoding="utf-8"))
    t0 = time.time()
    tr = TradutorNLLB(sys.argv[1])
    carga = time.time() - t0
    grupos = {}
    for it in amostra:
        grupos.setdefault(it["lc"], []).append(it)
    res, tempo, n = {}, {"en": 0.0, "pt_direto": 0.0, "pt_via_en": 0.0}, {"en": 0, "pt_direto": 0, "pt_via_en": 0}
    for lc, its in grupos.items():
        textos = [it["titulo_original"] for it in its]
        if not tr.sabe(lc):
            continue
        en = textos if lc == "en" else None
        if lc != "en":
            a = time.time(); en = tr.traduzir(textos, lc, "en"); tempo["en"] += time.time() - a; n["en"] += len(textos)
        pt_dir = pt_via = textos if lc == "pt" else None
        if lc != "pt":
            a = time.time(); pt_dir = tr.traduzir(textos, lc, "pt"); tempo["pt_direto"] += time.time() - a; n["pt_direto"] += len(textos)
            if lc == "en":
                pt_via = pt_dir
            else:
                a = time.time(); pt_via = tr.traduzir([e or "" for e in en], "en", "pt"); tempo["pt_via_en"] += time.time() - a; n["pt_via_en"] += len(textos)
        for it, e, d, v in zip(its, en, pt_dir, pt_via):
            res[it["id"]] = {"en": e, "pt_direto": d, "pt_via_en": v}
    tempos = {k: {"s": round(tempo[k], 1), "n": n[k], "s_por": round(tempo[k] / max(1, n[k]), 2)} for k in tempo}
    tempos["carga_s"] = round(carga, 1)
    print("tempos", tempos, flush=True)
    saida = {"tempos": tempos, "itens": [dict(it, rodada2=res.get(it["id"])) for it in amostra]}
    json.dump(saida, open("resultado_pt.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("===== RESULTADO-JSON-INICIO =====")
    print(json.dumps(saida, ensure_ascii=False))
    print("===== RESULTADO-JSON-FIM =====")


if __name__ == "__main__":
    main()
