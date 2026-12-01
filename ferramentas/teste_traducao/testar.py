"""Teste lado a lado das traduções (01/12/2026): Argos (o atual) × NLLB-200 distilled 600M × NLLB-200 distilled 1.3B.

Lê ferramentas/teste_traducao/amostra.json (52 títulos de 13 línguas, com os casos ruins já vistos no mapa),
traduz cada título do ORIGINAL direto para inglês e direto para português (sem passar pelo inglês)
e grava resultado.md (tabelas para comparar) e resultado.json, com o tempo de cada modelo.
Não mexe no site. Roda no workflow "Teste de tradução" (só manual).

Os modelos (Meta, licença CC-BY-NC 4.0: uso sem fins lucrativos, com crédito) são convertidos para
CTranslate2 int8 no workflow, que é como rodariam no robô.
Uso: python ferramentas/teste_traducao/testar.py "NLLB 600M=modelos/nllb-600m" "NLLB 1.3B=modelos/nllb-1.3b"
"""
import json
import os
import sys
import time

import ctranslate2
import transformers

AQUI = os.path.dirname(os.path.abspath(__file__))
# código do idioma no GDELT (ISO 639-1) -> código do NLLB (FLORES-200)
NLLB = {"en": "eng_Latn", "pt": "por_Latn", "es": "spa_Latn", "ru": "rus_Cyrl", "de": "deu_Latn", "zh": "zho_Hans",
        "uk": "ukr_Cyrl", "he": "heb_Hebr", "fa": "pes_Arab", "sw": "swh_Latn", "hi": "hin_Deva", "mr": "mar_Deva",
        "ar": "arb_Arab", "fr": "fra_Latn", "it": "ita_Latn", "ja": "jpn_Jpan", "ko": "kor_Hang", "tr": "tur_Latn"}
ALVOS = ("en", "pt")


def celula(t):
    return (t or "—").replace("|", "\\|").replace("\n", " ")


def main():
    modelos = [a.split("=", 1) for a in sys.argv[1:]]
    amostra = json.load(open(os.path.join(AQUI, "amostra.json"), encoding="utf-8"))
    tok = transformers.AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M")
    res = {it["id"]: {"en": {}, "pt": {}} for it in amostra}
    tempos = {}
    for nome, pasta in modelos:
        t0 = time.time()
        tr = ctranslate2.Translator(pasta, device="cpu", compute_type="int8", intra_threads=os.cpu_count() or 4)
        carga = time.time() - t0
        t1, n = time.time(), 0
        for alvo in ALVOS:
            grupos = {}
            for it in amostra:
                if it["lc"] != alvo:
                    grupos.setdefault(it["lc"], []).append(it)
            for lc, its in grupos.items():
                if lc not in NLLB:
                    for it in its:
                        res[it["id"]][alvo][nome] = "(idioma sem código no teste)"
                    continue
                tok.src_lang = NLLB[lc]
                fontes = [tok.convert_ids_to_tokens(tok.encode(it["titulo_original"])) for it in its]
                saidas = tr.translate_batch(fontes, target_prefix=[[NLLB[alvo]]] * len(fontes), beam_size=4,
                                            max_decoding_length=200)
                for it, s in zip(its, saidas):
                    res[it["id"]][alvo][nome] = tok.decode(tok.convert_tokens_to_ids(s.hypotheses[0][1:]),
                                                           skip_special_tokens=True).strip()
                n += len(its)
        tempos[nome] = {"carga_s": round(carga, 1), "traducao_s": round(time.time() - t1, 1), "traducoes": n,
                        "s_por_traducao": round((time.time() - t1) / max(1, n), 2)}
        print(nome, tempos[nome], flush=True)

    nomes = [m[0] for m in modelos]
    linhas = ["# Teste de tradução: Argos (atual) × " + " × ".join(nomes), "",
              f"{len(amostra)} títulos de {len({i['lc'] for i in amostra})} línguas. O NLLB traduz do original direto para "
              "cada idioma; o Argos faz original → inglês → português.", "", "## Tempo", "",
              "| Modelo | Carregar | Traduzir | Traduções | Segundos por tradução |", "| --- | --- | --- | --- | --- |"]
    for nome in nomes:
        t = tempos[nome]
        linhas.append(f"| {nome} | {t['carga_s']} s | {t['traducao_s']} s | {t['traducoes']} | {t['s_por_traducao']} |")
    for alvo, titulo in (("en", "Para inglês"), ("pt", "Para português")):
        linhas += ["", f"## {titulo}", "", "| Idioma | Original | Argos (hoje) | " + " | ".join(nomes) + " |",
                   "| --- | --- | --- | " + " | ".join("---" for _ in nomes) + " |"]
        for it in amostra:
            if it["lc"] == alvo:
                continue
            atual = it.get("titulo_en") if alvo == "en" else it.get("titulo_pt")
            linhas.append(f"| {it['lc']} | {celula(it['titulo_original'])} | {celula(atual)} | "
                          + " | ".join(celula(res[it['id']][alvo].get(n)) for n in nomes) + " |")
    open("resultado.md", "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    json.dump({"tempos": tempos, "itens": [dict(it, nllb=res[it["id"]]) for it in amostra]},
              open("resultado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok: resultado.md e resultado.json")


if __name__ == "__main__":
    main()
