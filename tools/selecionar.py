"""Escolhe as ofertas do dia para virar Reel.

Regra: ordena por % de desconto (empate: maior economia em R$),
no máximo MAX_POR_CATEGORIA por categoria, e devolve as N primeiras.
Nunca repete produto que já virou Reel nos últimos DIAS_SEM_REPETIR dias
(compara código MLB, foto e título com as versões anteriores de roteiros.json no git).
Uso: python3 tools/selecionar.py [N] [MAX_POR_CATEGORIA]
"""
import json, re, subprocess, sys, pathlib, unicodedata

RAIZ = pathlib.Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
MAX_CAT = int(sys.argv[2]) if len(sys.argv) > 2 else 2

DIAS_SEM_REPETIR = 7


def norm(t):
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", t))[:40]


def chaves(o):
    k = set()
    m = re.search(r"(\d+-ML[AB]\d+_\d+)", o.get("img", ""))
    if m:
        k.add(("img", m.group(1)))
    if o.get("id"):
        k.add(("id", o["id"]))
    if o.get("t"):
        k.add(("t", norm(o["t"])))
    return k


def ja_viraram_reel():
    """Produtos dos roteiros dos últimos dias, lidos do histórico do git."""
    k = set()
    try:
        revs = subprocess.run(["git", "-C", str(RAIZ), "log", f"--since={DIAS_SEM_REPETIR}.days", "--format=%H", "--",
                               "ofertas/videos/roteiros.json"], capture_output=True, text=True, check=True).stdout.split()
    except Exception:
        revs = []
    textos = [subprocess.run(["git", "-C", str(RAIZ), "show", f"{r}:ofertas/videos/roteiros.json"], capture_output=True, text=True).stdout for r in revs]
    textos.append((RAIZ / "ofertas" / "videos" / "roteiros.json").read_text(encoding="utf-8"))
    for txt in textos:
        try:
            for v in json.loads(txt).get("videos", []):
                k |= chaves({"img": v.get("img", ""), "id": v.get("ml_id")})
        except Exception:
            pass
    return k


usados = ja_viraram_reel()
dados = json.loads((RAIZ / "ofertas" / "ofertas.json").read_text(encoding="utf-8"))
ofertas = []
for o in dados["ofertas"]:
    if chaves({"img": o["img"], "id": o.get("id")}) & usados:
        continue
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
