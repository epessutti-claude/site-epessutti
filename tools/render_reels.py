"""Gera Reels narrados (1080x1920, 30 fps) a partir de ofertas/videos/roteiros.json.

Para cada vídeo: baixa a foto do produto, gera a narração cena a cena
(Kokoro, voz pt-BR; se falhar, espeak-ng), cronometra as legendas pela
duração real de cada fala e monta o vídeo com ffmpeg.

Saída: ofertas/videos/out/<id>.mp4, <id>.jpg (capa) e <id>.txt (legenda do post).
Variáveis para teste local: SEM_VOZ=1 (silêncio no lugar da voz), IMG_LOCAL=arquivo.
"""
import io, json, os, pathlib, subprocess, sys, tempfile, urllib.request, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FONTES = RAIZ / "tools" / "fonts"
SAIDA = RAIZ / "ofertas" / "videos" / "out"
W, H, FPS = 1080, 1920, 30
AZUL, AZUL2, AMARELO, TINTA, BRANCO = (35, 70, 255), (14, 34, 170), (255, 212, 0), (18, 19, 26), (255, 255, 255)
PAUSA, CAUDA = 0.14, 1.0  # segundos entre falas e depois da última


def anton(t):
    return ImageFont.truetype(str(FONTES / "Anton-Regular.ttf"), t)


def mont(t, peso="Black"):
    f = ImageFont.truetype(str(FONTES / "Montserrat-VF.ttf"), t)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        pass
    return f


def brl(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + (s[:-3] if s.endswith(",00") else s)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = min(max(x, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------- voz ----------
VOZ_GEMINI = "Puck"
PYS = {"chatterbox": os.environ.get("CB_PY", sys.executable), "kokoro": os.environ.get("KK_PY", sys.executable), "gemini": sys.executable}


def gerar_vozes(itens, motor, voz, tmp):
    """Gera todas as falas do dia num lote só. Tenta o motor escolhido, depois o Kokoro,
    e por último o espeak-ng para o que faltar. Devolve {saida: duração}."""
    if os.environ.get("SEM_VOZ"):
        for it in itens:
            dur = max(1.0, len(it["texto"].split()) * 0.32)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{dur:.2f}", it["bruto"]], check=True)
    else:
        ref = RAIZ / "ofertas" / "videos" / "voz" / "referencia.wav"
        for m in dict.fromkeys([motor, "chatterbox", "kokoro"]):
            falta = [it for it in itens if not os.path.exists(it["bruto"])]
            if not falta:
                break
            lote = os.path.join(tmp, f"lote-{m}.json")
            with open(lote, "w", encoding="utf-8") as f:
                json.dump({"ref": str(ref) if ref.exists() else None, "voz": voz, "voz_gemini": VOZ_GEMINI,
                           "itens": [{"texto": it["texto"], "saida": it["bruto"], "grupo": it["grupo"]} for it in falta]}, f, ensure_ascii=False)
            r = subprocess.run([PYS[m], str(RAIZ / "tools" / "tts.py"), m, lote])
            print(f"motor {m}: código {r.returncode}", file=sys.stderr)
        for it in itens:
            if not os.path.exists(it["bruto"]):
                print("usando espeak-ng em:", it["texto"], file=sys.stderr)
                subprocess.run(["espeak-ng", "-v", "pt-br", "-s", "175", "-w", it["bruto"], it["texto"]], check=True)
    duracoes = {}
    for it in itens:
        filtro = "anull" if os.environ.get("SEM_VOZ") else "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-14:TP=-1.5"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", it["bruto"], "-ar", "48000", "-ac", "1", "-af", filtro, it["wav"]], check=True)
        with wave.open(it["wav"]) as w:
            duracoes[it["wav"]] = w.getnframes() / w.getframerate()
    return duracoes


def ler_wav(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


# ---------- imagens fixas ----------
def fundo():
    y = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(AZUL) * (1 - y) + np.array(AZUL2) * y) * np.ones((1, W, 1))
    yy, xx = np.mgrid[0:H, 0:W]
    listras = ((xx + yy) // 60) % 2 == 0
    g[listras] += 6
    brilho = np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 700) / 520) ** 2))[..., None] * 40
    g = np.clip(g + brilho, 0, 255).astype(np.uint8)
    return Image.fromarray(g, "RGB").convert("RGBA")


def retangulo(w, h, r, cor):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=cor)
    return im


def texto_rico(texto, fonte, largura, cor=BRANCO, destaque=AMARELO, contorno=7, entrelinha=6):
    palavras = []
    texto = texto.replace("R$ ", "R$\u00a7")  # valor nunca quebra de linha
    for i, trecho in enumerate(texto.split("*")):
        for p in [x.replace("\u00a7", " ") for x in trecho.split()]:
            if palavras and all(ch in "?!.,:;" for ch in p):
                palavras[-1] = (palavras[-1][0] + p, palavras[-1][1])
            else:
                palavras.append((p, i % 2 == 1))
    esp = fonte.getlength(" ")
    linhas, atual, larg = [], [], 0
    for p, d in palavras:
        lp = fonte.getlength(p)
        if atual and larg + esp + lp > largura:
            linhas.append((atual, larg))
            atual, larg = [], 0
        larg = lp if not atual else larg + esp + lp
        atual.append((p, d, lp))
    if atual:
        linhas.append((atual, larg))
    asc, desc = fonte.getmetrics()
    alt = asc + desc + entrelinha
    im = Image.new("RGBA", (largura + contorno * 4, alt * len(linhas) + contorno * 4), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for i, (ps, lg) in enumerate(linhas):
        x, y = (im.width - lg) / 2, contorno * 2 + i * alt
        for p, d, lp in ps:
            dr.text((x, y), p, font=fonte, fill=destaque if d else cor, stroke_width=contorno, stroke_fill=(0, 0, 0))
            x += lp + esp
    return im, len(linhas)


def selo(pct):
    f = anton(120)
    t = f"-{pct}%"
    w = int(f.getlength(t)) + 70
    im = retangulo(w, 170, 34, AMARELO)
    ImageDraw.Draw(im).text((w / 2, 88), t, font=f, fill=TINTA, anchor="mm")
    return im.rotate(8, resample=Image.BICUBIC, expand=True)


def colar(quadro, camada, cx, cy, s=1.0):
    if s != 1.0:
        camada = camada.resize((max(1, int(camada.width * s)), max(1, int(camada.height * s))), Image.BICUBIC)
    x, y = int(cx - camada.width / 2), int(cy - camada.height / 2)
    quadro.paste(camada, (x, y), camada)


# ---------- vídeo ----------
CARD = (130, 280, 950, 1000)  # x0, y0, x1, y1


def renderizar(v, duracoes, tmp):
    # foto
    if os.environ.get("IMG_LOCAL"):
        prod = Image.open(os.environ["IMG_LOCAL"]).convert("RGBA")
    else:
        req = urllib.request.Request(v["img"], headers={"User-Agent": "Mozilla/5.0"})
        prod = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=40).read())).convert("RGBA")
    cw, ch = CARD[2] - CARD[0], CARD[3] - CARD[1]
    k = min((cw - 90) / prod.width, (ch - 90) / prod.height)
    prod = prod.resize((int(prod.width * k), int(prod.height * k)), Image.LANCZOS)
    cartao = retangulo(cw, ch, 44, (255, 255, 255, 255))
    mascara = cartao.getchannel("A")

    # voz e tempos
    faixas, tempos, t = [], [], 0.0
    for i, c in enumerate(v["cenas"]):
        p = os.path.join(tmp, f"{v['id']}-{i}.wav")
        d = duracoes[p]
        faixas.append(ler_wav(p))
        tempos.append((t, t + d))
        t += d + PAUSA
    total = tempos[-1][1] + CAUDA
    silencio = np.zeros(int(PAUSA * 48000), dtype=np.int16)
    audio = []
    for a in faixas:
        audio += [a, silencio]
    audio.append(np.zeros(int(CAUDA * 48000), dtype=np.int16))
    audio_p = os.path.join(tmp, f"{v['id']}.wav")
    with wave.open(audio_p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes(np.concatenate(audio).tobytes())

    # camadas
    base = fundo()
    etiqueta = retangulo(500, 76, 38, (255, 255, 255, 40))
    ImageDraw.Draw(etiqueta).text((250, 39), "OFERTA DO DIA", font=mont(34, "ExtraBold"), fill=BRANCO, anchor="mm")
    colar(base, etiqueta, W / 2, 190)
    camada_selo = selo(v["pct"])
    legendas = []
    for c in v["cenas"]:
        if c["tipo"] == "gancho":
            f = anton(118)
            im, n = texto_rico(c["tela"].upper(), f, 960, contorno=8)
            while n > 2 and f.size > 80:
                f = anton(f.size - 8)
                im, n = texto_rico(c["tela"].upper(), f, 960, contorno=8)
        else:
            im, _ = texto_rico(c["tela"], mont(74), 940)
        legendas.append(im)
    velho = mont(60, "ExtraBold")
    preco_velho = Image.new("RGBA", (int(velho.getlength(brl(v["de"]))) + 20, 90), (0, 0, 0, 0))
    ImageDraw.Draw(preco_velho).text((10, 8), brl(v["de"]), font=velho, fill=(225, 230, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    novo = anton(150)
    preco_novo = Image.new("RGBA", (int(novo.getlength(brl(v["por"]))) + 40, 220), (0, 0, 0, 0))
    ImageDraw.Draw(preco_novo).text((20, 0), brl(v["por"]), font=novo, fill=AMARELO, stroke_width=9, stroke_fill=(0, 0, 0))
    bloco_cta = retangulo(820, 210, 48, AMARELO)
    ImageDraw.Draw(bloco_cta).text((410, 108), "LINK NA BIO", font=anton(140), fill=TINTA, anchor="mm")
    seta = Image.new("RGBA", (180, 150), (0, 0, 0, 0))
    ImageDraw.Draw(seta).polygon([(90, 0), (180, 90), (125, 90), (125, 150), (55, 150), (55, 90), (0, 90)], fill=AMARELO, outline=(0, 0, 0), width=6)
    sub = texto_rico("Ofertas novas *todo dia*", mont(52, "ExtraBold"), 900, contorno=5)[0]
    i_preco = next((i for i, c in enumerate(v["cenas"]) if c["tipo"] == "preco"), None)
    i_cta = len(v["cenas"]) - 1

    def cena_em(t):
        for i, (a, b) in enumerate(tempos):
            if t < b + PAUSA:
                return i, t - a
        return len(tempos) - 1, t - tempos[-1][0]

    def quadro(t):
        fr = base.copy()
        i, tl = cena_em(t)
        # produto com zoom lento e "soco" no início
        s = 1.0 + 0.07 * t / total
        if t < 0.35:
            s *= 1 + 0.22 * (1 - ease_out(t / 0.35))
        p = prod.resize((int(prod.width * s), int(prod.height * s)), Image.BICUBIC)
        camada = Image.new("RGBA", (CARD[2] - CARD[0], CARD[3] - CARD[1]), (0, 0, 0, 0))
        camada.paste(p, ((camada.width - p.width) // 2, (camada.height - p.height) // 2), p)
        camada.putalpha(ImageChops.multiply(camada.getchannel("A"), mascara))
        c2 = cartao.copy()
        c2.alpha_composite(camada)
        fr.paste(c2, CARD[:2], c2)
        # selo de desconto
        if t >= 0.12:
            colar(fr, camada_selo, 865, 320, 1 + 1.2 * (1 - ease_back((t - 0.12) / 0.38)))
        if i == i_cta:  # chamada final
            pulso = 1 + 0.035 * np.sin(tl * 7)
            colar(fr, seta, W / 2, 1110 - 18 * abs(np.sin(tl * 5)))
            colar(fr, bloco_cta, W / 2, 1300, pulso * (0.7 + 0.3 * ease_back(tl / 0.3)))
            colar(fr, sub, W / 2, 1460)
            return fr
        # preço riscado e preço novo
        if i_preco is not None and i >= i_preco:
            tp = t - tempos[i_preco][0]
            y0 = 1050
            colar(fr, preco_velho, W / 2, y0)
            risco = ease_out(tp / 0.4)
            x0 = W / 2 - preco_velho.width / 2 + 6
            ImageDraw.Draw(fr).line((x0, y0 + 6, x0 + (preco_velho.width - 12) * risco, y0 + 6), fill=(255, 60, 60), width=9)
            if tp >= 0.3:
                colar(fr, preco_novo, W / 2, y0 + 140, 0.6 + 0.4 * ease_back((tp - 0.3) / 0.3))
            cy = 1405
        else:
            cy = 1250 if v["cenas"][i]["tipo"] == "gancho" else 1300
        leg = legendas[i]
        esc = 1.0 if (i == 0 and tl < 0.05) else 0.85 + 0.15 * ease_back(tl / 0.16)
        colar(fr, leg, W / 2, cy, esc)
        return fr

    SAIDA.mkdir(parents=True, exist_ok=True)
    mp4 = SAIDA / f"{v['id']}.mp4"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio_p, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(total * FPS)
    for f in range(n):
        proc.stdin.write(quadro(f / FPS).convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    quadro(0.7).convert("RGB").save(SAIDA / f"{v['id']}.jpg", quality=90)
    (SAIDA / f"{v['id']}.txt").write_text(v.get("legenda", ""), encoding="utf-8")
    print(f"{mp4.name}: {total:.1f}s")


def main():
    roteiros = json.loads((RAIZ / "ofertas" / "videos" / "roteiros.json").read_text(encoding="utf-8"))
    so = sys.argv[1:] or os.environ.get("SO_IDS", "").split()
    videos = [v for v in roteiros["videos"] if not so or v["id"] in so]
    with tempfile.TemporaryDirectory() as tmp:
        global VOZ_GEMINI
        VOZ_GEMINI = roteiros.get("voz_gemini", "Puck")
        itens = [{"grupo": v["id"], "texto": c["fala"], "wav": os.path.join(tmp, f"{v['id']}-{i}.wav"), "bruto": os.path.join(tmp, f"{v['id']}-{i}.raw.wav")}
                 for v in videos for i, c in enumerate(v["cenas"])]
        duracoes = gerar_vozes(itens, roteiros.get("motor_voz", "kokoro"), roteiros.get("voz", "pm_alex"), tmp)
        for v in videos:
            renderizar(v, duracoes, tmp)


if __name__ == "__main__":
    main()
