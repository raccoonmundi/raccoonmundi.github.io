"""Teste rodada 3 (01/12/2026): a receita final de robo/traducao_nllb.py (TradutorNLLB.titulos) na mesma amostra.

Inglês do original; português direto só de línguas próximas e, das outras, a partir do inglês do NLLB;
divisão do título só entre partes longas; pontuação e português do Brasil ajustados.
Imprime no log entre RESULTADO-JSON-INICIO e RESULTADO-JSON-FIM.
Uso: python ferramentas/teste_traducao/testar_final.py modelos/nllb-1.3b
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
    tr = TradutorNLLB(sys.argv[1])
    grupos = {}
    for it in amostra:
        grupos.setdefault(it["lc"], []).append(it)
    res, t0 = {}, time.time()
    for lc, its in grupos.items():
        en, pt = tr.titulos([it["titulo_original"] for it in its], lc)
        for it, e, p in zip(its, en, pt):
            res[it["id"]] = {"en": e, "pt": p}
    tempo = round(time.time() - t0, 1)
    print("tempo total", tempo, "s para", len(amostra), "títulos", flush=True)
    saida = {"tempo_s": tempo, "itens": [dict(it, final=res.get(it["id"])) for it in amostra]}
    print("===== RESULTADO-JSON-INICIO =====")
    print(json.dumps(saida, ensure_ascii=False))
    print("===== RESULTADO-JSON-FIM =====")


if __name__ == "__main__":
    main()
