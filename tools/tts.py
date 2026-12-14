"""Gera as falas de um lote com um motor de voz. Roda no ambiente Python do motor.

Uso: python tts.py <chatterbox|kokoro> <lote.json>
lote.json = {"ref": caminho do áudio de referência ou null, "voz": "pm_alex",
             "itens": [{"texto": "...", "saida": "arquivo.wav"}, ...]}
Sai com código 0 só se todas as falas foram geradas.
"""
import json
import sys
import traceback


def chatterbox(lote):
    import torchaudio as ta
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    modelo = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    extra = {"audio_prompt_path": lote["ref"]} if lote.get("ref") else {}
    for it in lote["itens"]:
        wav = modelo.generate(it["texto"], language_id="pt", exaggeration=0.6, cfg_weight=0.4, **extra)
        ta.save(it["saida"], wav, modelo.sr)
        print("ok:", it["saida"], flush=True)


def kokoro(lote):
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline

    pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
    for it in lote["itens"]:
        partes = [a.numpy() if hasattr(a, "numpy") else np.asarray(a) for _, _, a in pipe(it["texto"], voice=lote.get("voz", "pm_alex"), speed=1.1)]
        sf.write(it["saida"], np.concatenate(partes), 24000)
        print("ok:", it["saida"], flush=True)


def _dividir(pcm, sr, textos):
    """Corta a narração inteira nas pausas entre frases (uma parte por texto)."""
    import numpy as np
    n = len(textos)
    if n == 1:
        return [pcm]
    q = int(sr * 0.02)
    quadros = pcm[: len(pcm) // q * q].astype(np.float32).reshape(-1, q)
    db = 20 * np.log10(np.sqrt((quadros ** 2).mean(axis=1)) / 32768 + 1e-9)
    voz = np.where(db > db.max() - 35)[0]
    ini, fim = voz[0], voz[-1]
    silencio = db < db.max() - 35
    pausas, i = [], ini
    while i <= fim:  # trechos de silêncio dentro da fala
        if silencio[i]:
            j = i
            while j <= fim and silencio[j]:
                j += 1
            if j - i >= 5:  # 100 ms ou mais
                pausas.append(((i + j) / 2, j - i))
            i = j
        else:
            i += 1
    total = sum(len(t) for t in textos)
    acum, cortes, usadas = 0, [], set()
    for k in range(n - 1):
        acum += len(textos[k])
        alvo = ini + (fim - ini) * acum / total
        antes = cortes[-1] if cortes else ini
        cand = [(abs(c - alvo) - 2.5 * d, c) for c, d in pausas if c > antes and c not in usadas]
        if not cand:
            raise RuntimeError("não achei pausas suficientes para separar as frases")
        _, c = min(cand)
        usadas.add(c)
        cortes.append(c)
    limites = [0] + [int(c * q) for c in cortes] + [len(pcm)]
    return [pcm[limites[k]:limites[k + 1]] for k in range(n)]


def gemini(lote):
    import base64, os, time, urllib.request, urllib.error, wave
    import numpy as np

    chave = os.environ["GEMINI_API_KEY"]
    modelos = lote.get("modelos_gemini") or ["gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]
    grupos = {}
    for it in lote["itens"]:
        grupos.setdefault(it["grupo"], []).append(it)
    feitos = 0
    for g, itens in grupos.items():
        frases = "\n".join(it["texto"] for it in itens)
        pedido = ("Leia em português do Brasil, com sotaque brasileiro natural, como um apresentador animado "
                  "de ofertas num vídeo curto de Instagram: ritmo ágil, empolgado, sem exagero. "
                  "Faça uma pausa curta e clara no fim de cada linha.\n\n" + frases)
        corpo = json.dumps({"contents": [{"parts": [{"text": pedido}]}],
                            "generationConfig": {"responseModalities": ["AUDIO"],
                                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": lote.get("voz_gemini", "Puck")}}}}}).encode()
        dados, cota_acabou = None, False
        for modelo in modelos:
            for tentativa in range(2):
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                                             data=corpo, headers={"Content-Type": "application/json", "x-goog-api-key": chave})
                try:
                    with urllib.request.urlopen(req, timeout=180) as r:
                        resp = json.load(r)
                    parte = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
                    dados = (base64.b64decode(parte["data"]), parte.get("mimeType", ""))
                    print(f"gemini {g}: modelo {modelo}", flush=True)
                    break
                except urllib.error.HTTPError as e:
                    corpo_erro = e.read()[:300]
                    print(f"gemini {g}: {modelo} HTTP {e.code} {corpo_erro!r}", flush=True)
                    if e.code == 429:
                        if b"PerDay" in corpo_erro or b"per day" in corpo_erro.lower() or tentativa == 1:
                            cota_acabou = True
                            break
                        time.sleep(35)
                        continue
                    break
                except Exception as e:
                    print(f"gemini {g}: {modelo} erro {e}", flush=True)
                    break
            if dados or cota_acabou:
                break
        if cota_acabou:
            print("Cota diária do Gemini acabou; os vídeos restantes ficam para amanhã.", flush=True)
            break
        if not dados:
            continue
        try:
            sr = 24000
            if "rate=" in dados[1]:
                sr = int(dados[1].split("rate=")[1].split(";")[0])
            pcm = np.frombuffer(dados[0], dtype=np.int16)
            pedacos = _dividir(pcm, sr, [it["texto"] for it in itens])
        except Exception as e:
            print(f"gemini {g}: não consegui separar as frases ({e})", flush=True)
            continue
        for it, pedaco in zip(itens, pedacos):
            with wave.open(it["saida"], "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
                w.writeframes(pedaco.tobytes())
        feitos += 1
        print(f"ok: {g}", flush=True)
        time.sleep(22)  # respeita o limite de pedidos por minuto do plano grátis
    if not feitos:
        raise RuntimeError("nenhuma narração gerada")

if __name__ == "__main__":
    motor, caminho = sys.argv[1], sys.argv[2]
    with open(caminho, encoding="utf-8") as f:
        lote = json.load(f)
    try:
        {"chatterbox": chatterbox, "kokoro": kokoro, "gemini": gemini}[motor](lote)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
