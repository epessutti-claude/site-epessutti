"""Escolhe as ofertas do dia para virar Reel.

Regra: ordena por % de desconto (empate: maior economia em R$),
no máximo MAX_POR_CATEGORIA por categoria, e devolve as N primeiras.
Uso: python3 tools/selecionar.py [N] [MAX_POR_CATEGORIA]
"""
import json, sys, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
MAX_CAT = int(sys.argv[2]) if len(sys.argv) > 2 else 2

dados = json.loads((RAIZ / "ofertas" / "ofertas.json").read_text(encoding="utf-8"))
ofertas = []
for o in dados["ofertas"]:
    pct = int((1 - o["por"] / o["de"]) * 100)
    ofertas.append({**o, "pct": pct, "economia": round(o["de"] - o["por"], 2)})

ofertas.sort(key=lambda o: (o["pct"], o["economia"]), reverse=True)
escolhidas, por_cat = [], {}
for o in ofertas:
    if por_cat.get(o["c"], 0) >= MAX_CAT:
        continue
    escolhidas.append(o)
    por_cat[o["c"]] = por_cat.get(o["c"], 0) + 1
    if len(escolhidas) == N:
        break

print(json.dumps(escolhidas, ensure_ascii=False, indent=1))
