"""Genera narración con TU voz (clon local, Chatterbox multilingüe, MIT). Corre con el entorno aparte .venv-voz.

Uso: .venv-voz/Scripts/python.exe scripts/voz.py <salida.wav|carpeta> "texto" ["otro texto" ...]  [--ref voz/referencia.wav]
Con varios textos genera narracion_1.wav, narracion_2.wav... dentro de la carpeta indicada.
La muestra de tu voz (voz/) está fuera de git; el modelo se baja solo la primera vez (Hugging Face).
"""
import faulthandler, os, sys
faulthandler.enable()  # sin esto el modelo se cayó (segfault) de forma intermitente en esta PC
import truststore
truststore.inject_into_ssl()  # usa los certificados de Windows (antivirus/proxy); NO desactiva la verificación
import torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS


def main(argv):
    ref = "voz/referencia.wav"
    if "--ref" in argv:
        i = argv.index("--ref"); ref = argv[i + 1]; del argv[i:i + 2]
    out, texts = argv[0], argv[1:]
    model = ChatterboxMultilingualTTS.from_pretrained(device=torch.device("cuda"))
    for n, t in enumerate(texts, 1):
        path = out if len(texts) == 1 and out.endswith(".wav") else os.path.join(out, f"narracion_{n}.wav")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        wav = model.generate(t, language_id="es", audio_prompt_path=ref, exaggeration=0.6, cfg_weight=0.4)  # más expresivo y algo más ágil
        ta.save(path, wav.cpu(), model.sr)
        print("ok", path, f"{wav.shape[-1] / model.sr:.1f} s")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
