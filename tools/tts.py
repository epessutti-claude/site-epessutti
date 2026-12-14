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


if __name__ == "__main__":
    motor, caminho = sys.argv[1], sys.argv[2]
    with open(caminho, encoding="utf-8") as f:
        lote = json.load(f)
    try:
        {"chatterbox": chatterbox, "kokoro": kokoro}[motor](lote)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
