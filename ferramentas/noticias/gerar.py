#!/usr/bin/env python3
"""Gera as páginas de notícias do site da Guabiruba Mil Grau.

Uso (na raiz do repositório):
    python3 ferramentas/noticias/gerar.py

Lê ferramentas/noticias/materias/*.md e escreve:
    noticias/<slug>/index.html   matéria completa
    noticias/<slug>/capa.jpg     foto 16:9 da matéria
    noticias/<slug>/og.jpg       imagem de compartilhamento 1200x630
    noticias/<slug>/*.webp       capa e miniatura em WebP (usadas nas páginas)
    sitemap.xml                  mapa do site para o Google
    404.html                     página de "não encontrada"
    noticias/index.html          lista de todas as notícias
    noticias/lista.json          usado pela home para mostrar as últimas
    n/<id>/index.html            link curto (guabirubamilgrau.com.br/n/7) que vai para a matéria

Formato de cada matéria: veja ferramentas/noticias/LEIA-ME.md.
"""
import html, json, os, re, shutil, sys, unicodedata
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
SITE = "https://guabirubamilgrau.com.br"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


# ---------------- leitura ----------------
def ler_materia(caminho):
    txt = caminho.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", txt, re.S)
    if not m:
        sys.exit(f"{caminho.name}: falta o cabeçalho entre ---")
    meta, chave = {}, None
    for linha in m.group(1).splitlines():
        if not linha.strip():
            continue
        if linha.startswith("- ") and chave:
            meta.setdefault(chave, [])
            if not isinstance(meta[chave], list):
                meta[chave] = []
            meta[chave].append(linha[2:].strip())
            continue
        k, _, v = linha.partition(":")
        chave = k.strip()
        meta[chave] = v.strip()
    for obrig in ("id", "slug", "data", "chapeu", "titulo", "linha_fina", "foto"):
        if not meta.get(obrig):
            sys.exit(f"{caminho.name}: falta o campo {obrig}")
    meta["id"] = int(meta["id"])
    meta["dt"] = datetime.fromisoformat(meta["data"])
    meta["corpo_md"] = m.group(2).strip()
    meta["resumo"] = meta.get("resumo") or []
    meta["fontes"] = meta.get("fontes") or []
    tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()] if isinstance(meta.get("tags"), str) else (meta.get("tags") or [])
    for t in (meta["chapeu"], "Guabiruba"):
        if t.lower() not in (x.lower() for x in tags):
            tags.append(t)
    meta["tags"] = tags
    if meta.get("publicar", "sim").lower() in ("nao", "não", "false"):
        meta["rascunho"] = True
    return meta


def slugify(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


# ---------------- markdown simples ----------------
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", lambda m: f'<a href="{html.escape(m.group(2))}"' + (' target="_blank" rel="noopener"' if m.group(2).startswith("http") else "") + f">{m.group(1)}</a>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def destaque(t):
    """*palavra* no título vira <mark> (vermelho no site, amarelo na arte)."""
    return re.sub(r"\*(.+?)\*", r"<mark>\1</mark>", html.escape(t, quote=False))


def sem_destaque(t):
    return t.replace("*", "")


IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)\s]+)\)\s*$")


def figura(legenda, src, fotos):
    arq, w, h = (fotos or {}).get(src, (src, "", ""))
    if src.lower().endswith(".mp4"):
        # vídeo no meio do texto: ![legenda](fotos/x.mp4); se existir fotos/x.jpg, vira a capa do vídeo
        cap = f"<figcaption>{inline(legenda)}</figcaption>" if legenda.strip() else ""
        capa = (fotos or {}).get(src + "#capa")
        poster = f' poster="{html.escape(capa[0])}"' if capa else ""
        dims = f' width="{capa[1]}" height="{capa[2]}"' if capa else ""
        return f'<figure class="foto video"><video src="{html.escape(arq)}" controls playsinline preload="none"{poster}{dims} aria-label="{html.escape(sem_destaque(legenda))}"></video>{cap}</figure>'
    dims = f' width="{w}" height="{h}"' if w else ""
    cap = f"<figcaption>{inline(legenda)}</figcaption>" if legenda.strip() else ""
    return f'<figure class="foto"><img src="{html.escape(arq)}" alt="{html.escape(sem_destaque(legenda))}"{dims} loading="lazy" decoding="async">{cap}</figure>'


def md(texto, fotos=None):
    out, blocos = [], re.split(r"\n\s*\n", texto.strip())
    i = 0
    while i < len(blocos):
        b = blocos[i].strip("\n")
        linhas = b.splitlines()
        if b.startswith(":::"):
            classe = b.splitlines()[0][3:].strip() or "servico"
            conteudo = [ "\n".join(linhas[1:]) ] if len(linhas) > 1 else []
            while not conteudo or not conteudo[-1].rstrip().endswith(":::"):
                i += 1
                if i >= len(blocos):
                    break
                conteudo.append(blocos[i])
            interno = "\n\n".join(conteudo).rstrip()
            interno = interno[:-3] if interno.endswith(":::") else interno
            out.append(f'<div class="{html.escape(classe)}">{md(interno, fotos)}</div>')
        elif linhas and all(IMG_RE.match(l.strip()) for l in linhas):
            # ![legenda](fotos/arquivo.jpg) numa linha sozinha = foto no meio do texto; várias juntas = galeria
            figs = "".join(figura(*IMG_RE.match(l.strip()).groups(), fotos) for l in linhas)
            out.append(f'<div class="galeria">{figs}</div>' if len(linhas) > 1 else figs)
        elif b.startswith("### "):
            out.append(f"<h3>{inline(b[4:])}</h3>")
        elif b.startswith("## "):
            out.append(f"<h2>{inline(b[3:])}</h2>")
        elif all(l.startswith("> ") or l == ">" for l in linhas):
            ls = [l[2:] if l.startswith("> ") else "" for l in linhas]
            cite = ""
            if ls and re.match(r"^[—–-] ", ls[-1]):
                cite = f"<cite>{inline(ls.pop())}</cite>"
            ps = "".join(f"<p>{inline(p)}</p>" for p in " ".join(ls).split("  ") if p.strip())
            out.append(f"<blockquote>{ps}{cite}</blockquote>")
        elif all(re.match(r"^[-*] ", l) for l in linhas):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in linhas) + "</ul>")
        elif all(re.match(r"^\d+[.)] ", l) for l in linhas):
            out.append("<ol>" + "".join(f"<li>{inline(re.sub(r'^\d+[.)] ', '', l))}</li>" for l in linhas) + "</ol>")
        elif all(l.startswith("|") for l in linhas) and len(linhas) >= 2:
            cel = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
            cab = cel(linhas[0])
            corpo = [cel(l) for l in linhas[1:] if not re.match(r"^\|?\s*:?-{2,}", l.strip())]
            t = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cab) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in corpo) + "</tbody>"
            out.append(f'<div class="tabela"><table>{t}</table></div>')
        else:
            out.append(f"<p>{inline(' '.join(l.strip() for l in linhas))}</p>")
        i += 1
    return "\n".join(out)


# ---------------- datas ----------------
def data_longa(dt):
    return f"{dt.day} de {MESES[dt.month - 1]} de {dt.year}, {dt.strftime('%Hh%M')}"


def data_curta(dt):
    return dt.strftime("%d/%m/%Y")


def minutos_leitura(m):
    palavras = len(re.findall(r"\w+", m["corpo_md"])) + 20 * len(m["resumo"])
    return max(1, round(palavras / 200))


# ---------------- imagens ----------------
def foto_origem(m):
    p = Path(m["foto"])
    return p if p.is_absolute() else (AQUI / p)


def cortar(img, w, h, foco):
    fx, fy = foco
    return ImageOps.fit(img, (w, h), Image.LANCZOS, centering=(fx, fy))


def foco(m):
    try:
        x, y = (float(v) / 100 for v in m.get("foto_foco", "50 50").split())
        return (x, y)
    except ValueError:
        return (0.5, 0.5)


def recorte(m):
    """foto_recorte: x y largura altura, em % da foto original (vem do painel /admin/)."""
    try:
        v = [float(x) for x in m.get("foto_recorte", "").split()]
        return v if len(v) == 4 and v[2] > 0 and v[3] > 0 else None
    except ValueError:
        return None


def abrir_foto(m):
    origem = foto_origem(m)
    if not origem.exists():
        sys.exit(f"Foto não encontrada: {origem}")
    img = ImageOps.exif_transpose(Image.open(origem)).convert("RGB")
    r = recorte(m)
    if r:
        W, H = img.size
        x, y, w, h = r
        img = img.crop((round(W * x / 100), round(H * y / 100), round(W * (x + w) / 100), round(H * (y + h) / 100)))
    return img


def versao(m):
    """Código curto que muda quando a foto ou o corte mudam (evita foto velha em cache)."""
    import hashlib
    base = "|".join(str(m.get(k, "")) for k in ("foto", "foto_foco", "foto_recorte"))
    try:
        base += str(foto_origem(m).stat().st_size)
    except Exception:
        pass
    return hashlib.md5(base.encode()).hexdigest()[:8]


def gerar_imagens(m, pasta):
    img = abrir_foto(m)
    if recorte(m):
        m = dict(m, foto_foco="50 50")
    cortar(img, 1600, 900, foco(m)).save(pasta / "capa.jpg", quality=82, optimize=True, progressive=True)
    cortar(img, 1200, 630, foco(m)).save(pasta / "og.jpg", quality=82, optimize=True)
    cortar(img, 640, 360, foco(m)).save(pasta / "mini.jpg", quality=78, optimize=True)
    # versões WebP, mais leves, usadas nas páginas (os .jpg ficam para links antigos e compartilhamento)
    cortar(img, 1600, 900, foco(m)).save(pasta / "capa.webp", quality=78, method=6)
    cortar(img, 640, 360, foco(m)).save(pasta / "mini.webp", quality=74, method=6)


def fotos_corpo(m, pasta):
    """Fotos do meio do texto (![legenda](fotos/x.jpg)): viram foto-N.webp na pasta da matéria."""
    fotos = {}
    for arq in [*pasta.glob("foto-*.webp"), *pasta.glob("video-*.mp4"), *pasta.glob("video-*.webp")]:
        arq.unlink()
    srcs = [IMG_RE.match(l.strip()).group(2) for l in m["corpo_md"].splitlines() if IMG_RE.match(l.strip())]
    for n, src in enumerate(dict.fromkeys(srcs), 1):
        origem = Path(src) if Path(src).is_absolute() else AQUI / src
        if not origem.exists():
            sys.exit(f"Foto do texto não encontrada: {origem}")
        if origem.suffix.lower() == ".mp4":
            shutil.copyfile(origem, pasta / f"video-{n}.mp4")
            fotos[src] = (f"video-{n}.mp4", "", "")
            capa = origem.with_suffix(".jpg")
            if capa.exists():
                img = ImageOps.exif_transpose(Image.open(capa)).convert("RGB")
                img.thumbnail((1000, 1000), Image.LANCZOS)
                img.save(pasta / f"video-{n}.webp", quality=78, method=6)
                fotos[src + "#capa"] = (f"video-{n}.webp", img.width, img.height)
            continue
        img = ImageOps.exif_transpose(Image.open(origem)).convert("RGB")
        img.thumbnail((1400, 1400), Image.LANCZOS)
        nome = f"foto-{n}.webp"
        img.save(pasta / nome, quality=80, method=6)
        fotos[src] = (nome, img.width, img.height)
    return fotos


# ---------------- pedaços de HTML ----------------
ICONE_SOL = '<svg class="sol" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
ICONE_LUA = '<svg class="lua" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5Z"/></svg>'


# Link de convite do grupo de WhatsApp (https://chat.whatsapp.com/...). Vazio = o convite não aparece nas matérias.
# Na home, o mesmo link vai em CONFIG.GRUPO_WHATSAPP (index.html).
GRUPO_WHATSAPP = "https://chat.whatsapp.com/BGWITb777mz1Egghoya5Zi"

GTM_ID = "GTM-KC8LBFZ4"  # Google Tag Manager (Analytics configurado dentro do GTM)
GTM_HEAD = "<!-- Google Tag Manager -->\n<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-KC8LBFZ4');</script>\n<!-- End Google Tag Manager -->\n"
GTM_BODY = '<!-- Google Tag Manager (noscript) -->\n<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-KC8LBFZ4" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n<!-- End Google Tag Manager (noscript) -->\n'


def resumir(texto, limite=155):
    """Corta a descrição para o Google (até ~155 caracteres) sem quebrar palavra."""
    texto = " ".join(texto.split())
    if len(texto) <= limite:
        return texto
    return texto[:limite - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def head(titulo, descricao, url, imagem, extra="", tipo="article", robots="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1", titulo_social=None):
    t, d = html.escape(titulo), html.escape(descricao)
    ts = html.escape(titulo_social or titulo)
    dg = html.escape(resumir(descricao))
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{GTM_HEAD}<title>{t}</title>
<meta name="description" content="{dg}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{tipo}">
<meta property="og:site_name" content="Guabiruba Mil Grau">
<meta property="og:title" content="{ts}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta name="robots" content="{robots}">
<meta property="og:image" content="{imagem}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="pt_BR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{ts}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{imagem}">
<link rel="alternate" type="application/rss+xml" title="Notícias de Guabiruba" href="/noticias/feed.xml">
<link rel="icon" type="image/png" sizes="192x192" href="/assets/favicon-dragao.png">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/noticias/noticias.css">
<script>try{{var t=localStorage.getItem("guaba-tema");if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>
{extra}</head>
<body>
{GTM_BODY}"""


def menu(ativo="noticias"):
    return f"""<header class="menu">
  <div class="wrap">
    <a class="marca" href="/" aria-label="Guabiruba Mil Grau, página inicial"><img src="/assets/logotipo-44.webp" alt="Guabiruba Mil Grau" width="720" height="261"></a>
    <nav aria-label="Seções">
      <ul>
        <li><a href="/noticias/"{' class="ativo"' if ativo == "noticias" else ""}>Notícias</a></li>
        <li><a href="/#flagrante">Enviar conteúdo</a></li>
        <li><a href="/#anuncie">Parcerias</a></li>
        <li><a href="/#agora">Agora</a></li>
      </ul>
    </nav>
    <button class="tema" id="tema" type="button" aria-label="Trocar tema claro ou escuro">{ICONE_SOL}{ICONE_LUA}</button>
  </div>
</header>
"""


RODAPE_MODELO = """<footer class="rodape">
  <div class="wrap">
    <a href="/"><img class="selo" src="/assets/logotipo-44.webp" alt="Guabiruba Mil Grau" width="720" height="261" loading="lazy"></a>
    <div class="redes">
      <a href="/noticias/">Todas as notícias</a>
      <a href="https://www.instagram.com/guabamilgrau/" target="_blank" rel="noopener">Instagram</a>
      <a href="https://wa.me/5547988558980?text=Oi%20Guaba%20Mil%20Grau!" target="_blank" rel="noopener">WhatsApp</a>
      {grupo}
    </div>
    <nav class="links-rodape" aria-label="Institucional">
      <a href="/sobre/">Sobre</a>
      <a href="/politica-editorial/">Política editorial</a>
      <a href="/privacidade/">Privacidade</a>
      <a href="/midia-kit.pdf" target="_blank" rel="noopener" data-evento="baixar_midia_kit">Mídia kit</a>
    </nav>
    <p>Guabiruba Mil Grau é uma página independente de humor e notícia. Não é perfil oficial da Prefeitura de Guabiruba.</p>
    <span class="etiqueta">© 2026 · Guabiruba, SC</span>
  </div>
</footer>
<script>
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a,button");if(!a)return;var h=a.href||"",ev=a.getAttribute("data-evento");if(!ev){if(/chat\\.whatsapp\\.com/.test(h))ev="clique_grupo_whatsapp";else if(/wa\\.me\\/\\?text/.test(h)||a.id==="copiar")ev="compartilhar";else if(/wa\\.me\\/\\d/.test(h))ev=/erro na mat/i.test(decodeURIComponent(h))?"clique_avisar_erro":"clique_whatsapp";else if(/instagram\\.com|ig\\.me/.test(h))ev="clique_instagram"}if(ev){window.dataLayer=window.dataLayer||[];window.dataLayer.push({event:ev,link_url:h||location.href})}},true);
document.getElementById("tema").addEventListener("click",function(){var r=document.documentElement,a=r.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"),n=a==="dark"?"light":"dark";r.setAttribute("data-theme",n);try{localStorage.setItem("guaba-tema",n)}catch(e){}});
</script>
</body>
</html>
"""


RODAPE = RODAPE_MODELO.replace("{grupo}", f'<a href="{GRUPO_WHATSAPP}" target="_blank" rel="noopener">Grupo no WhatsApp</a>' if GRUPO_WHATSAPP else "")


def cartao(m, destaque_=False):
    return f"""<a class="nc{' destaque' if destaque_ else ''}" href="/noticias/{m['slug']}/">
  <img src="/noticias/{m['slug']}/{'capa' if destaque_ else 'mini'}.webp?v={versao(m)}" alt="{html.escape(m.get('foto_alt', m.get('foto_legenda', '')))}" width="{1600 if destaque_ else 640}" height="{900 if destaque_ else 360}" loading="lazy">
  <div class="txt">
    <span class="tag">{html.escape(m['chapeu'])}</span>
    <h3>{destaque(m['titulo'])}</h3>
    <p>{html.escape(m['linha_fina'])}</p>
    <time datetime="{m['dt'].isoformat()}">{data_curta(m['dt'])}</time>
  </div>
</a>"""


def pagina_materia(m, outras):
    url = f"{SITE}/noticias/{m['slug']}/"
    titulo_txt = sem_destaque(m["titulo"])
    modificado = datetime.fromisoformat(m.get("atualizado", m["data"])).isoformat()
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle", "headline": titulo_txt[:110],
        "description": m["linha_fina"], "image": [f"{url}og.jpg", f"{url}capa.jpg"],
        "datePublished": m["dt"].isoformat(), "dateModified": modificado,
        "articleSection": m["chapeu"], "keywords": m["tags"], "inLanguage": "pt-BR", "isAccessibleForFree": True,
        "contentLocation": {"@type": "Place", "name": "Guabiruba, SC", "address": {"@type": "PostalAddress", "addressLocality": "Guabiruba", "addressRegion": "SC", "addressCountry": "BR"}},
        "author": {"@type": "Organization", "name": "Redação Guabiruba Mil Grau", "url": SITE},
        "publisher": {"@type": "Organization", "name": "Guabiruba Mil Grau", "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/favicon-44.png"}},
        "mainEntityOfPage": url,
    }
    trilha = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Início", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": "Notícias", "item": f"{SITE}/noticias/"},
        {"@type": "ListItem", "position": 3, "name": titulo_txt, "item": url}]}
    extra = (f'<meta name="keywords" content="{html.escape(", ".join(m["tags"]))}">\n'
             f'<meta property="article:published_time" content="{m["dt"].isoformat()}">\n'
             f'<meta property="article:modified_time" content="{modificado}">\n'
             f'<meta property="article:section" content="{html.escape(m["chapeu"])}">\n'
             + "".join(f'<meta property="article:tag" content="{html.escape(t)}">\n' for t in m["tags"])
             + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
             + f'<script type="application/ld+json">{json.dumps(trilha, ensure_ascii=False)}</script>\n')
    tags_html = '<nav class="tags" aria-label="Assuntos">' + "".join(f'<a href="/noticias/tag/{slugify(t)}/">#{html.escape(t)}</a>' for t in m["tags"]) + "</nav>"
    resumo = ""
    if m["resumo"]:
        resumo = '<aside class="resumo"><h2>Em resumo</h2><ul>' + "".join(f"<li>{inline(r)}</li>" for r in m["resumo"]) + "</ul></aside>"
    fontes = ""
    if m["fontes"]:
        itens = []
        for f in m["fontes"]:
            nome, _, link = f.partition("|")
            nome, link = nome.strip(), link.strip()
            itens.append(f'<li><a href="{html.escape(link)}" target="_blank" rel="noopener">{html.escape(nome)}</a></li>' if link else f"<li>{html.escape(nome)}</li>")
        fontes = f"""<aside class="fontes"><h2>Fontes consultadas</h2><ul>{''.join(itens)}</ul>
<p class="ia">Matéria escrita pela redação da Guabiruba Mil Grau com apoio de inteligência artificial, a partir das fontes acima. Viu algum erro? <a href="https://wa.me/5547988558980?text={html.escape(quote_txt('Oi! Vi um erro na matéria: ' + url))}" target="_blank" rel="noopener">Avise a gente</a>.</p></aside>"""
    legenda = " · ".join(x for x in (m.get("foto_legenda", ""), m.get("foto_credito", "")) if x)
    atualizado = ""
    if m.get("atualizado") and m["atualizado"] != m["data"]:
        atualizado = f'<span>Atualizada em {data_longa(datetime.fromisoformat(m["atualizado"]))}</span>'
    zap = "https://wa.me/?text=" + quote_txt(f"{titulo_txt} {url}")
    mais = ""
    if outras:
        mais = f"""<section class="mais">
  <div class="wrap">
    <div class="cab"><span class="chapeu">Continue lendo</span><h2>Mais notícias</h2></div>
    <div class="grade">
{chr(10).join(cartao(o) for o in outras)}
    </div>
    <p style="margin-top:1.5rem"><a class="btn btn-vermelho" href="/noticias/">Todas as notícias →</a></p>
  </div>
</section>
"""
    grupo = f'<a class="btn btn-zap" href="{GRUPO_WHATSAPP}" target="_blank" rel="noopener">Entrar no grupo do WhatsApp</a>' if GRUPO_WHATSAPP else ""
    siga = f"""<aside class="siga">
      <b>Receba as notícias de Guabiruba</b>
      <p>{'Entre no grupo da Guaba no WhatsApp ou siga' if GRUPO_WHATSAPP else 'Siga'} a @guabamilgrau no Instagram para não perder nada.</p>
      <div class="botoes">{grupo}<a class="btn" href="https://www.instagram.com/guabamilgrau/" target="_blank" rel="noopener">Seguir no Instagram</a></div>
    </aside>"""
    robots = {"robots": "noindex"} if m.get("rascunho") else {}
    # título para o Google: campo titulo_seo (até ~60 caracteres); sem ele, o título com a marca só se couber
    titulo_google = m.get("titulo_seo") or (f"{titulo_txt} | Guabiruba Mil Grau" if len(titulo_txt) <= 42 else titulo_txt)
    return head(titulo_google, m["linha_fina"], url, f"{url}og.jpg?v={versao(m)}", extra, titulo_social=f"{titulo_txt} | Guabiruba Mil Grau", **robots) + menu() + f"""<main>
<article class="materia">
  <div class="wrap estreito">
    <p class="trilha"><a href="/">Início</a> › <a href="/noticias/">Notícias</a> › <a href="/noticias/tag/{slugify(m['chapeu'])}/">{html.escape(m['chapeu'])}</a></p>
    <span class="etiqueta">{html.escape(m['chapeu'])}</span>
    <h1>{destaque(m['titulo'])}</h1>
    <p class="linha-fina">{html.escape(m['linha_fina'])}</p>
    <div class="meta"><span>Por <b>Redação Guabiruba Mil Grau</b></span><time datetime="{m['dt'].isoformat()}">{data_longa(m['dt'])}</time>{atualizado}<span>{minutos_leitura(m)} min de leitura</span></div>
  </div>
  <figure class="capa">
    <img src="capa.webp?v={versao(m)}" alt="{html.escape(m.get('foto_alt', m.get('foto_legenda', '')))}" width="1600" height="900">
    {f'<figcaption>{html.escape(legenda)}</figcaption>' if legenda else ''}
  </figure>
  <div class="wrap estreito">
    {resumo}
    <div class="corpo">
{md(m['corpo_md'], m.get('_fotos'))}
    </div>
    {tags_html}
    {fontes}
    <div class="compartilhar">
      <span>Compartilhe:</span>
      <a class="btn btn-zap" href="{zap}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Z"/></svg>WhatsApp</a>
      <button class="btn" type="button" id="copiar" data-url="{url}">Copiar link</button>
      <span class="ok" id="copiado" hidden>Link copiado!</span>
    </div>
    {siga}
  </div>
</article>
{mais}</main>
<script>
document.getElementById("copiar").addEventListener("click",function(){{var u=this.getAttribute("data-url"),ok=document.getElementById("copiado");function f(){{ok.hidden=false;setTimeout(function(){{ok.hidden=true}},2500)}}if(navigator.share){{navigator.share({{url:u,title:document.title}}).catch(function(){{}});return}}try{{navigator.clipboard.writeText(u).then(f)}}catch(e){{prompt("Copie o link:",u)}}}});
</script>
""" + RODAPE


def quote_txt(t):
    from urllib.parse import quote
    return quote(t, safe="")


def pagina_lista(ms, tag=None):
    url = f"{SITE}/noticias/" + (f"tag/{slugify(tag)}/" if tag else "")
    cards = [cartao(m, i == 0) for i, m in enumerate(ms)]
    imagem = f"{SITE}/noticias/{ms[0]['slug']}/og.jpg" if ms else f"{SITE}/assets/apple-touch-icon.png"
    if tag:
        titulo, desc = f"{tag}: notícias de Guabiruba | Guabiruba Mil Grau", f"Todas as matérias sobre {tag} em Guabiruba, SC, na Guabiruba Mil Grau."
        chapeu, h1, p = "Assunto", f"#{html.escape(tag)}", f'Matérias da Guabiruba Mil Grau sobre {html.escape(tag)}. <a href="/noticias/">Ver todas as notícias</a>.'
    else:
        titulo, desc = "Notícias de Guabiruba | Guabiruba Mil Grau", "Matérias completas sobre o que acontece em Guabiruba, SC: serviços, cidade, política, esporte e agenda."
        chapeu, h1, p = "Notícias da Guaba", "O que acontece em Guabiruba", "Matérias completas, com contexto e serviço, sobre o que acontece na cidade."
    return head(titulo, desc, url, imagem, tipo="website") + menu() + f"""<main class="lista-pagina">
  <div class="wrap">
    <div class="cab">
      <span class="chapeu">{chapeu}</span>
      <h1>{h1}</h1>
      <p>{p}</p>
    </div>
    <div class="grade">
{chr(10).join(cards) if cards else '<p>Nenhuma notícia publicada ainda.</p>'}
    </div>
  </div>
</main>
""" + RODAPE


def redirecionar(m):
    destino = f"/noticias/{m['slug']}/"
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>{html.escape(sem_destaque(m['titulo']))}</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{SITE}{destino}"><meta http-equiv="refresh" content="0; url={destino}">
<meta property="og:title" content="{html.escape(sem_destaque(m['titulo']))}"><meta property="og:description" content="{html.escape(m['linha_fina'])}">
<meta property="og:image" content="{SITE}{destino}og.jpg"><meta property="og:url" content="{SITE}{destino}">
<script>location.replace("{destino}")</script></head>
<body><a href="{destino}">Abrir a matéria</a></body></html>
"""


def pagina_404(ms):
    """Página de "não encontrada" (o GitHub Pages usa /404.html para qualquer endereço que não existe)."""
    cards = [cartao(m) for m in ms[:3]]
    extra = '<meta name="robots" content="noindex">\n'
    return head("Página não encontrada | Guabiruba Mil Grau", "Essa página não existe ou mudou de endereço.", f"{SITE}/", f"{SITE}/assets/og-home.jpg", extra, tipo="website").replace(f'<link rel="canonical" href="{SITE}/">\n', "") + menu(ativo="") + f"""<main class="lista-pagina">
  <div class="wrap">
    <div class="cab">
      <span class="chapeu">Erro 404</span>
      <h1>Essa página sumiu no mato</h1>
      <p>O endereço não existe ou mudou de lugar. Volte para o início ou veja as últimas notícias de Guabiruba.</p>
      <p><a class="btn btn-vermelho" href="/">Voltar para o início</a> <a class="btn" href="/noticias/">Ver notícias</a></p>
    </div>
    <div class="grade">
{chr(10).join(cards)}
    </div>
  </div>
</main>
""" + RODAPE


PAGINAS = AQUI / "paginas"  # páginas fixas em markdown (privacidade, política editorial...)


def pagina_fixa(arq):
    """Gera /<nome>/index.html a partir de ferramentas/noticias/paginas/<nome>.md (mesmo cabeçalho das matérias, só titulo e descricao)."""
    txt = arq.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", txt, re.S)
    meta = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    url = f"{SITE}/{arq.stem}/"
    robots = {"robots": "noindex"} if meta.get("publicar", "sim").lower() in ("nao", "não", "false") else {}
    if meta.get("layout") == "sobre":
        return head(f"{meta['titulo']} | Guabiruba Mil Grau", meta["descricao"], url, f"{SITE}/assets/og-home.jpg", SOBRE_CSS, tipo="website", **robots) + menu(ativo="") + pagina_sobre(meta, md(m.group(2).strip())) + RODAPE
    return head(f"{meta['titulo']} | Guabiruba Mil Grau", meta["descricao"], url, f"{SITE}/assets/og-home.jpg", tipo="website", **robots) + menu(ativo="") + f"""<main>
<article class="materia pagina-fixa">
  <div class="wrap estreito">
    <p class="trilha"><a href="/">Início</a> › {html.escape(meta['titulo'])}</p>
    <h1>{html.escape(meta['titulo'])}</h1>
    <div class="corpo">
{md(m.group(2).strip())}
    </div>
    <p class="atualizada">Atualizada em {html.escape(meta.get('atualizada', ''))}.</p>
  </div>
</article>
</main>
""" + RODAPE


SOBRE_CSS = """<style>
.sobre-topo{background:linear-gradient(180deg,#1F5FC8 0%,#163f8a 100%);color:#fff;overflow:hidden;position:relative}
.sobre-topo .wrap{display:grid;gap:1rem;padding-block:2rem 2.4rem;grid-template-columns:minmax(0,1fr);align-items:center}
@media (min-width:820px){.sobre-topo .wrap{grid-template-columns:1.1fr .9fr}}
.sobre-topo .chapeu{color:#FFD600}
.sobre-topo h1{font-size:clamp(2rem,7vw,3.2rem);line-height:1.02;text-transform:uppercase;letter-spacing:-.015em;margin:.5rem 0 .8rem}
.sobre-topo p.dica{font-weight:700;opacity:.92}
.palco-s{position:relative;justify-self:center;width:min(70vw,320px);aspect-ratio:535/640;perspective:800px}
.palco-s .chao{position:absolute;left:12%;right:12%;bottom:2%;height:8%;border-radius:50%;background:rgba(0,0,0,.28);filter:blur(6px)}
.dragao-s{position:absolute;inset:0;border:0;background:none;padding:0;cursor:pointer;transition:transform .25s ease-out;-webkit-tap-highlight-color:transparent}
.dragao-s img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 14px 18px rgba(0,0,0,.4));animation:flutua-s 4s ease-in-out infinite}
.dragao-s .fogo{opacity:0}
.dragao-s.cuspindo .fogo{opacity:1}.dragao-s.cuspindo .corpo{opacity:0}
.dragao-s:focus-visible{outline:3px solid #FFD600;outline-offset:6px;border-radius:20px}
@keyframes flutua-s{50%{transform:translateY(-10px)}}
.balao{position:absolute;left:50%;top:-4%;transform:translate(-50%,-100%);width:max-content;max-width:min(78vw,300px);background:#fff;color:#111;font-weight:800;font-size:.95rem;line-height:1.3;padding:.7rem .9rem;border-radius:16px;box-shadow:0 6px 0 rgba(0,0,0,.25);text-align:center;transition:opacity .2s,transform .2s;z-index:3}
.balao::after{content:"";position:absolute;left:50%;bottom:-10px;margin-left:-10px;border:10px solid transparent;border-bottom:0;border-top-color:#fff}
.balao.some{opacity:0;transform:translate(-50%,-90%)}
.palco-s{margin-top:4.2rem}
.faisca{position:absolute;width:10px;height:10px;border-radius:50%;pointer-events:none;animation:faisca .9s ease-out forwards}
@keyframes faisca{to{transform:translate(var(--x),var(--y)) scale(.2);opacity:0}}
.assuntos{display:flex;flex-wrap:wrap;gap:.5rem;margin:1.2rem 0 .4rem}
.assuntos button{font:800 .9rem/1 Montserrat,Arial,sans-serif;border:2px solid var(--fg);background:var(--card);color:var(--fg);padding:.6rem .9rem;border-radius:999px;cursor:pointer}
.assuntos button[aria-pressed="true"]{background:var(--fg);color:var(--bg)}
.sobre-corpo{padding-block:2rem 1rem}
.sobre-corpo .corpo p{font-size:1.08rem}
.manda{margin:1.4rem 0 2.6rem;padding:1.3rem;border-radius:18px;background:#FFD600;color:#111;display:grid;gap:.7rem}
.manda b{font-weight:900;font-size:1.25rem;text-transform:uppercase}
.manda .botoes{display:flex;flex-wrap:wrap;gap:.6rem}
@media (prefers-reduced-motion:reduce){.dragao-s img{animation:none}}
</style>
"""

SOBRE_FALAS = [
    ("Trânsito", "Rua fechada, desvio novo, semáforo piscando? Conta pra gente que a cidade inteira fica sabendo."),
    ("Pedido de ajuda", "Bicho perdido, documento achado, alguém precisando de uma mão: aqui tem espaço pra isso."),
    ("Festa de comunidade", "Festa da igreja, bailão, torneio no campo do bairro. Manda a data que a gente divulga!"),
    ("Pelznickel", "Em dezembro ele sai do mato. E a gente conta tudo sobre a tradição mais guabirubense que existe."),
    ("História antiga", "Foto da época do teu avô? Lembrança de como era o centro? Guabiruba tem muita história pra contar."),
]


def pagina_sobre(meta, corpo_html):
    import json as _j
    falas = _j.dumps([f for _, f in SOBRE_FALAS], ensure_ascii=False)
    botoes = "".join(f'<button type="button" data-i="{i}" aria-pressed="false">{html.escape(r)}</button>' for i, (r, _) in enumerate(SOBRE_FALAS))
    grupo = f'<a class="btn btn-zap" href="{GRUPO_WHATSAPP}" target="_blank" rel="noopener">Entrar no grupo</a>' if GRUPO_WHATSAPP else ""
    return f"""<main>
<section class="sobre-topo">
  <div class="wrap">
    <div>
      <p class="trilha" style="color:#dfe8fb"><a href="/" style="color:#fff">Início</a> › Sobre</p>
      <span class="chapeu">Família Mil Grau</span>
      <h1>{html.escape(meta['titulo'])}</h1>
      <p class="dica">Toque no dragão da Guaba. Ou escolha um assunto aqui embaixo.</p>
    </div>
    <div class="palco-s" id="palco-s">
      <div class="balao" id="balao" aria-live="polite">Oi! Eu sou o dragão da Guaba. Me toca!</div>
      <div class="chao"></div>
      <button class="dragao-s" id="dragao-s" type="button" aria-label="Fazer o dragão da Guaba falar">
        <img class="corpo" src="/assets/dragao-corpo.webp" srcset="/assets/dragao-corpo-360.webp 360w, /assets/dragao-corpo.webp 535w" sizes="320px" alt="" width="535" height="640">
        <img class="fogo" src="/assets/dragao-fogo.webp" srcset="/assets/dragao-fogo-360.webp 360w, /assets/dragao-fogo.webp 535w" sizes="320px" alt="" width="535" height="640" loading="lazy">
      </button>
      <audio id="som-s" src="/assets/som-dragao-2.mp3" preload="none"></audio>
    </div>
  </div>
</section>
<section class="sobre-corpo">
  <div class="wrap estreito">
    <div class="corpo">
{corpo_html}
    </div>
    <div class="assuntos" id="assuntos" aria-label="Assuntos">{botoes}</div>
    <div class="manda">
      <b>Manda pra gente</b>
      <span>Foto, vídeo, informação ou história. A identidade de quem envia é preservada, salvo autorização.</span>
      <div class="botoes">
        <a class="btn btn-vermelho" href="https://wa.me/5547988558980?text={quote_txt('Olá! Gostaria de enviar um conteúdo para a Guabiruba Mil Grau:')}" target="_blank" rel="noopener" data-evento="clique_enviar_conteudo">Enviar pelo WhatsApp</a>
        {grupo}
        <a class="btn" href="https://www.instagram.com/guabamilgrau/" target="_blank" rel="noopener">Seguir no Instagram</a>
      </div>
    </div>
    <p class="atualizada">Veja também a nossa <a href="/politica-editorial/">política editorial</a> e a <a href="/privacidade/">política de privacidade</a>.</p>
  </div>
</section>
</main>
<script>
(function(){{
  var falas={falas}, dg=document.getElementById("dragao-s"), palco=document.getElementById("palco-s"), balao=document.getElementById("balao"), som=document.getElementById("som-s"), k=-1;
  var reduz=matchMedia("(prefers-reduced-motion: reduce)").matches, bts=[].slice.call(document.querySelectorAll("#assuntos button"));
  function fala(i, fogo){{
    balao.classList.add("some");
    setTimeout(function(){{balao.textContent=falas[i];balao.classList.remove("some")}},160);
    bts.forEach(function(b){{b.setAttribute("aria-pressed", String(+b.getAttribute("data-i")===i))}});
    if(!fogo)return;
    dg.classList.remove("cuspindo");void dg.offsetWidth;dg.classList.add("cuspindo");
    try{{som.currentTime=0;var p=som.play();if(p&&p.catch)p.catch(function(){{}})}}catch(e){{}}
    clearTimeout(dg._t);dg._t=setTimeout(function(){{dg.classList.remove("cuspindo")}},1200);
    if(reduz)return;
    for(var n=0;n<12;n++){{var f=document.createElement("span");f.className="faisca";f.style.left=(20+Math.random()*20)+"%";f.style.top=(60+Math.random()*14)+"%";f.style.setProperty("--x",(-40-Math.random()*110)+"px");f.style.setProperty("--y",(-30+Math.random()*80)+"px");f.style.background=Math.random()>.5?"#FFD600":"#FE2A2A";palco.appendChild(f);setTimeout(f.remove.bind(f),950)}}
  }}
  dg.addEventListener("click",function(){{k=(k+1)%falas.length;fala(k,true)}});
  bts.forEach(function(b){{b.addEventListener("click",function(){{k=+b.getAttribute("data-i");fala(k,true);palco.scrollIntoView({{behavior:reduz?"auto":"smooth",block:"center"}})}})}});
  if(!reduz){{palco.addEventListener("pointermove",function(e){{var r=palco.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;dg.style.transform="rotateY("+(x*18)+"deg) rotateX("+(-y*12)+"deg)"}});palco.addEventListener("pointerleave",function(){{dg.style.transform=""}})}}
}})();
</script>
"""


def paginas_fixas():
    """Lista (nome, publicar?) das páginas fixas."""
    saida = []
    for arq in sorted(PAGINAS.glob("*.md")) if PAGINAS.exists() else []:
        publicar = not re.search(r"^publicar:\s*(nao|não|false)\s*$", arq.read_text(encoding="utf-8"), re.M | re.I)
        saida.append((arq, publicar))
    return saida


def todas_tags(ms):
    tags = {}
    for m in ms:
        for t in m["tags"]:
            tags.setdefault(slugify(t), (t, []))[1].append(m)
    return tags


def sitemap_noticias(ms):
    """Sitemap do Google Notícias: só matérias dos últimos 2 dias."""
    itens = []
    for m in ms:
        if (datetime.now(m["dt"].tzinfo) - m["dt"]).days >= 2:
            continue
        itens.append(f"""  <url><loc>{SITE}/noticias/{m['slug']}/</loc><news:news><news:publication><news:name>Guabiruba Mil Grau</news:name><news:language>pt</news:language></news:publication><news:publication_date>{m['dt'].isoformat()}</news:publication_date><news:title>{html.escape(sem_destaque(m['titulo']))}</news:title></news:news></url>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
{chr(10).join(itens)}
</urlset>
"""


def feed(ms):
    """RSS das últimas matérias (/noticias/feed.xml)."""
    from email.utils import format_datetime
    itens = "\n".join(f"""<item><title>{html.escape(sem_destaque(m['titulo']))}</title><link>{SITE}/noticias/{m['slug']}/</link><guid isPermaLink="true">{SITE}/noticias/{m['slug']}/</guid><pubDate>{format_datetime(m['dt'])}</pubDate><category>{html.escape(m['chapeu'])}</category><description>{html.escape(m['linha_fina'])}</description></item>""" for m in ms[:20])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>Notícias de Guabiruba | Guabiruba Mil Grau</title><link>{SITE}/noticias/</link><language>pt-BR</language>
<description>Matérias completas sobre o que acontece em Guabiruba, SC.</description>
<atom:link href="{SITE}/noticias/feed.xml" rel="self" type="application/rss+xml"/>
{itens}
</channel></rss>
"""


def sitemap(ms):
    """Mapa do site para o Google: home, lista de notícias e cada matéria publicada."""
    def data(m):
        return datetime.fromisoformat(m.get("atualizado", m["data"])).date().isoformat()
    ultima = data(ms[0]) if ms else datetime.now().date().isoformat()
    urls = [(f"{SITE}/", ultima), (f"{SITE}/noticias/", ultima)]
    urls += [(f"{SITE}/{arq.stem}/", datetime.fromtimestamp(arq.stat().st_mtime).date().isoformat()) for arq, pub in paginas_fixas() if pub]
    urls += [(f"{SITE}/noticias/{m['slug']}/", data(m)) for m in ms]
    urls += [(f"{SITE}/noticias/tag/{s}/", data(lst[0])) for s, (_, lst) in todas_tags(ms).items()]
    itens = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{itens}
</urlset>
"""


def limpar(materias, publicadas):
    """Apaga o que sobrou de matérias excluídas (pasta da matéria, link curto e dados da arte)."""
    slugs = {m["slug"] for m in materias}
    for pasta in (RAIZ / "noticias").iterdir():
        if pasta.is_dir() and pasta.name not in slugs and pasta.name != "tag" and (pasta / "index.html").exists():
            shutil.rmtree(pasta)
            print("Removida:", pasta.name)
    ids = {str(m["id"]) for m in publicadas}
    for pasta in (RAIZ / "n").iterdir():
        if pasta.is_dir() and pasta.name.isdigit() and pasta.name not in ids:
            shutil.rmtree(pasta)
    for arq in (AQUI / "arte").glob("*"):
        base = arq.name.removesuffix(".json").removesuffix("-foto.jpg")
        if base not in slugs:
            arq.unlink()


def main():
    materias = [ler_materia(p) for p in sorted((AQUI / "materias").glob("*.md"))]
    ids = [m["id"] for m in materias]
    if len(ids) != len(set(ids)):
        sys.exit("Há duas matérias com o mesmo id")
    usadas = {}
    for m in materias:
        usadas.setdefault(m["foto"], []).append(m["id"])
    for foto_, ids_ in usadas.items():
        if len(ids_) > 1:
            print(f"AVISO: a foto {foto_} está repetida nas matérias {ids_}. Troque por outra (banco, foto do Jean ou imagem da web liberada).")
    publicadas = sorted((m for m in materias if not m.get("rascunho")), key=lambda m: m["dt"], reverse=True)
    base = RAIZ / "noticias"
    for m in materias:
        pasta = base / m["slug"]
        pasta.mkdir(parents=True, exist_ok=True)
        gerar_imagens(m, pasta)
        m["_fotos"] = fotos_corpo(m, pasta)
        outras = [o for o in publicadas if o["slug"] != m["slug"]][:3]
        (pasta / "index.html").write_text(pagina_materia(m, outras), encoding="utf-8")
        if not m.get("rascunho"):
            curto = RAIZ / "n" / str(m["id"])
            curto.mkdir(parents=True, exist_ok=True)
            (curto / "index.html").write_text(redirecionar(m), encoding="utf-8")
    (base / "index.html").write_text(pagina_lista(publicadas), encoding="utf-8")
    pasta_tags = base / "tag"
    shutil.rmtree(pasta_tags, ignore_errors=True)
    for s_, (nome, lst) in todas_tags(publicadas).items():
        (pasta_tags / s_).mkdir(parents=True, exist_ok=True)
        (pasta_tags / s_ / "index.html").write_text(pagina_lista(lst, nome), encoding="utf-8")
    (base / "feed.xml").write_text(feed(publicadas), encoding="utf-8")
    (RAIZ / "sitemap-noticias.xml").write_text(sitemap_noticias(publicadas), encoding="utf-8")
    # dados para a arte dos Stories (ferramentas/noticias/arte.js)
    arte = AQUI / "arte"
    arte.mkdir(exist_ok=True)
    for m in materias:
        foto_arte = foto_origem(m)
        if recorte(m):  # a arte dos Stories usa a mesma foto recortada da capa
            foto_arte = arte / f"{m['slug']}-foto.jpg"
            abrir_foto(m).save(foto_arte, quality=90)
        else:
            (arte / f"{m['slug']}-foto.jpg").unlink(missing_ok=True)
        (arte / f"{m['slug']}.json").write_text(json.dumps({
            "id": m["id"], "slug": m["slug"], "chapeu": m["chapeu"],
            "titulo": m.get("titulo_arte") or m["titulo"], "linha_fina": m.get("linha_fina_arte") or m["linha_fina"],
            "foto": str(foto_arte.relative_to(RAIZ)), "foco": "50 50" if recorte(m) else m.get("foto_foco", "50 50"), "layout": m.get("foto_layout", ""),
            "link": f"guabirubamilgrau.com.br/n/{m['id']}",
        }, ensure_ascii=False, indent=1), encoding="utf-8")
    lista = [{
        "id": m["id"], "slug": m["slug"], "url": f"/noticias/{m['slug']}/", "curto": f"/n/{m['id']}",
        "chapeu": m["chapeu"], "titulo": m["titulo"], "linha_fina": m["linha_fina"],
        "data": m["dt"].isoformat(), "dataCurta": m["dt"].strftime("%d/%m"),
        "mini": f"/noticias/{m['slug']}/mini.webp?v={versao(m)}",
        "fontes": [f.partition("|")[2].strip() for f in m["fontes"] if f.partition("|")[2].strip()],
    } for m in publicadas]
    (base / "lista.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    (RAIZ / "sitemap.xml").write_text(sitemap(publicadas), encoding="utf-8")
    (RAIZ / "404.html").write_text(pagina_404(publicadas), encoding="utf-8")
    for arq, publicar in paginas_fixas():
        destino = RAIZ / arq.stem
        if publicar:
            destino.mkdir(exist_ok=True)
            (destino / "index.html").write_text(pagina_fixa(arq), encoding="utf-8")
        else:
            shutil.rmtree(destino, ignore_errors=True)  # rascunho: não vai para o site
    limpar(materias, publicadas)
    print(f"{len(publicadas)} notícia(s) publicada(s), {len(materias) - len(publicadas)} rascunho(s).")
    for m in publicadas[:5]:
        print(f"  /n/{m['id']}  →  /noticias/{m['slug']}/")


if __name__ == "__main__":
    main()
