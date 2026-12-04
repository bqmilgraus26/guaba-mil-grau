"""Manda para o Telegram, a cada matéria nova do site, a arte do Stories (com o espaço da
figurinha de link no meio) e o link curto da matéria. Roda no GitHub Actions
(.github/workflows/telegram-materias.yml) a cada push no main que mexe em noticias/lista.json.

Matéria nova = id que está em noticias/lista.json agora e não estava no commit anterior ($ANTES).
Teste: escreva um id em ferramentas/noticias/telegram-teste.txt e dê push; ele reenvia esse id.
"""
import json, os, re, subprocess, sys, urllib.error, urllib.request, uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SITE = "https://guabirubamilgrau.com.br"
_bruto = os.environ.get("TELEGRAM_BOT_TOKEN", "")
# aceita o token colado com espaço, aspas, "bot" na frente ou o texto inteiro do BotFather
_achado = re.search(r"\d{6,}:[A-Za-z0-9_-]{30,}", _bruto)
TOKEN = _achado.group(0) if _achado else _bruto.strip()
ARQ_CHAT = RAIZ / "ferramentas/noticias/telegram-chat.txt"
API = f"https://api.telegram.org/bot{TOKEN}/"


def chamar(metodo, campos=None, arquivo=None):
    if arquivo:
        limite = uuid.uuid4().hex
        corpo = b""
        for k, v in (campos or {}).items():
            corpo += f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        nome, dados = arquivo
        corpo += (f'--{limite}\r\nContent-Disposition: form-data; name="document"; filename="{nome}"\r\n'
                  f"Content-Type: image/jpeg\r\n\r\n").encode() + dados + f"\r\n--{limite}--\r\n".encode()
        req = urllib.request.Request(API + metodo, corpo, {"Content-Type": f"multipart/form-data; boundary={limite}"})
    else:
        req = urllib.request.Request(API + metodo, json.dumps(campos or {}).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (401, 404):
            sys.exit(f"Telegram recusou o token (HTTP {e.code}). Confira o segredo TELEGRAM_BOT_TOKEN: "
                     f"precisa ser só o código do BotFather, no formato 123456789:ABC... "
                     f"(recebido: {len(_bruto)} caracteres, formato {'ok' if _achado else 'diferente'}).")
        raise
    if not resp.get("ok"):
        raise RuntimeError(f"Telegram {metodo}: {resp}")
    return resp["result"]


def chat_destino():
    if os.environ.get("TELEGRAM_CHAT_ID", "").strip():
        return os.environ["TELEGRAM_CHAT_ID"].strip()
    if ARQ_CHAT.exists() and ARQ_CHAT.read_text().strip():
        return ARQ_CHAT.read_text().strip()
    # primeira vez: pega a última conversa (privada ou grupo) que mandou mensagem para o bot
    chats = []
    for u in chamar("getUpdates", {"limit": 100}):
        m = u.get("message") or u.get("channel_post") or u.get("my_chat_member") or {}
        if m.get("chat", {}).get("id"):
            chats.append(m["chat"])
    if not chats:
        sys.exit("Nenhuma conversa encontrada: mande uma mensagem para o bot (ou no grupo onde ele está) e rode de novo.")
    chat = chats[-1]
    ARQ_CHAT.write_text(str(chat["id"]) + "\n")
    print("Chat descoberto:", chat.get("title") or chat.get("first_name"), chat["id"])
    return str(chat["id"])


def ids(texto):
    try:
        return {m["id"] for m in json.loads(texto)}
    except Exception:
        return set()


def main():
    if not TOKEN:
        print("Sem TELEGRAM_BOT_TOKEN: nada a fazer.")
        return
    lista = json.loads((RAIZ / "noticias/lista.json").read_text())
    agora = {m["id"] for m in lista}
    antes_sha = os.environ.get("ANTES", "")
    novos = set()
    if antes_sha and set(antes_sha) != {"0"}:
        r = subprocess.run(["git", "show", f"{antes_sha}:noticias/lista.json"], cwd=RAIZ, capture_output=True, text=True)
        if r.returncode == 0:
            novos = agora - ids(r.stdout)
        teste_antes = subprocess.run(["git", "show", f"{antes_sha}:ferramentas/noticias/telegram-teste.txt"], cwd=RAIZ, capture_output=True, text=True).stdout
    else:
        teste_antes = ""
    teste = RAIZ / "ferramentas/noticias/telegram-teste.txt"
    if teste.exists() and teste.read_text() != teste_antes:
        novos |= {int(x) for x in teste.read_text().split() if x.isdigit()} & agora
    if not novos:
        print("Nenhuma matéria nova.")
        return
    chat = chat_destino()
    for m in sorted((m for m in lista if m["id"] in novos), key=lambda m: m["id"]):
        pasta = RAIZ / "noticias" / m["slug"]
        img = pasta / "stories-figurinha.jpg"
        if not img.exists():
            img = pasta / "stories.jpg"
        link = f"{SITE}{m['url']}"
        titulo = m["titulo"].replace("*", "")
        legenda = (f"📰 Nova matéria no site\n\n{titulo}\n\n🔗 Link para a figurinha:\n{link}\n\n"
                   f"A arte já tem o espaço da figurinha de link embaixo, logo depois do texto.")
        if img.exists():
            chamar("sendDocument", {"chat_id": chat, "caption": legenda}, (f"stories-n{m['id']}.jpg", img.read_bytes()))
        else:
            chamar("sendMessage", {"chat_id": chat, "text": legenda})
        print("Enviada:", m["id"], titulo)


if __name__ == "__main__":
    main()
