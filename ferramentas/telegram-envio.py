"""Envio avulso para o Telegram: manda as artes (como arquivo, sem compressão) e a legenda
de cada pasta nova ou alterada em ferramentas/telegram-envios/<pasta>/.
Uso no GitHub Actions (.github/workflows/telegram-envio.yml). Reaproveita token e chat das matérias.
"""
import os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "noticias"))
import telegram as tg  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "ferramentas/telegram-envios"


def pastas_alteradas():
    antes = os.environ.get("ANTES", "")
    if antes and set(antes) != {"0"}:
        r = subprocess.run(["git", "diff", "--name-only", antes, "HEAD", "--", str(BASE)], cwd=RAIZ, capture_output=True, text=True)
        nomes = r.stdout.split()
    else:
        nomes = subprocess.run(["git", "show", "--name-only", "--format=", "HEAD", "--", str(BASE)], cwd=RAIZ, capture_output=True, text=True).stdout.split()
    return sorted({(RAIZ / n).parent for n in nomes if (RAIZ / n).exists()})


def main():
    if not tg.TOKEN:
        sys.exit("Sem TELEGRAM_BOT_TOKEN.")
    chat = tg.chat_destino()
    for pasta in pastas_alteradas():
        imgs = sorted(p for p in pasta.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        leg = pasta / "legenda.txt"
        for img in imgs:
            tg.chamar("sendDocument", {"chat_id": chat, "caption": f"🖼️ {pasta.name}"}, (img.name, img.read_bytes()))
        if leg.exists():
            tg.chamar("sendMessage", {"chat_id": chat, "text": leg.read_text().strip()})
        print("Enviado:", pasta.name, len(imgs), "imagem(ns)")


if __name__ == "__main__":
    main()
