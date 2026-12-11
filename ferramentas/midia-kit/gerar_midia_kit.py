"""Gera o mídia kit da Guabiruba Mil Grau (HTML + PDF A4).

Precisa de: pip install qrcode pillow; Chrome/Chromium (ou variável CHROME com o caminho).
Uso (na raiz do repo):
  python3 ferramentas/midia-kit/gerar_midia_kit.py   # -> midia-kit.pdf na raiz
Preços em AVULSOS/PRODUCAO; combos e planos são calculados com o desconto de cada um.

Os números de audiência ficam em DADOS, logo abaixo. Atualize lá.
"""
import base64, io, os, pathlib, shutil, subprocess, sys

import qrcode

RAIZ = pathlib.Path(__file__).resolve().parents[2]
AQUI = pathlib.Path(__file__).resolve().parent

DADOS = {
    "periodo": "31/08 a 28/11/2026",
    "views": "2,6 mi",
    "alcance": "89 mil",
    "seguidores": "7,3 mil",
    "crescimento": "+16%",
    "guabiruba": "40%",
    "mulheres": 52.7,
    "idades": [("25 a 34", 29.7), ("35 a 44", 30.3), ("45 a 54", 18.6), ("Outras", 21.4)],
    "reels_pico": "1 mi",
}
WHATSAPP = "5547988558980"
WHATS_TXT = "(47) 98855-8980"
LINK_WHATS = f"https://wa.me/{WHATSAPP}?text=Ol%C3%A1!%20Vi%20o%20m%C3%ADdia%20kit%20e%20quero%20uma%20proposta%20de%20parceria."

# Valores avulsos SEM produção (o cliente manda a arte ou o vídeo pronto). Definidos pelo Jean em 11/12/2026.
AVULSOS = [
    ("Stories", "Divulgação rápida, com link direto para o seu WhatsApp ou site. Fica 24 horas no ar.", 99.90),
    ("Post no feed", "Arte ou carrossel publicado no perfil. Fica permanente na página.", 299.90),
    ("Reels", "Vídeo no feed e na aba Reels, o formato que mais alcança gente nova.", 299.90),
]
PRODUCAO = [("Criação da arte", "Feed ou Stories feito pela página", 100.00),
            ("Produção do vídeo", "Gravação e edição do Reels pela página", 300.00)]
PRECO = {n: v for n, _, v in AVULSOS}
# (nome, descrição, itens {formato: quantidade}, desconto)
COMBOS = [
    ("Combo Divulgação", "Para anunciar uma promoção ou novidade.", {"Post no feed": 1, "Stories": 3}, 0.15),
    ("Combo Lançamento", "Para inaugurar, lançar produto ou evento.", {"Reels": 1, "Post no feed": 1, "Stories": 3}, 0.15),
]
PLANOS = [
    ("Plano Presença", "Sua marca aparecendo todo mês.", {"Post no feed": 2, "Stories": 4}, 0.20),
    ("Plano Destaque", "Para ser lembrado na cidade o mês inteiro.", {"Reels": 2, "Post no feed": 2, "Stories": 8}, 0.20),
]


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pacote(nome, desc, itens, desc_pct, mensal=False):
    cheio = round(sum(PRECO[k] * q for k, q in itens.items()), 2)
    final = round(cheio * (1 - desc_pct), 2)
    lista = "".join(f"<li>{q}x {k}</li>" for k, q in itens.items())
    suf = "<small>/mês</small>" if mensal else ""
    return (f'<div class="pk"><span class="off">-{int(desc_pct*100)}%</span><b>{nome}</b><p>{desc}</p><ul>{lista}</ul>'
            f'<s>{brl(cheio)}</s><em>{brl(final)}{suf}</em></div>')


def qr_data_uri(url):
    q = qrcode.QRCode(border=1, box_size=10)
    q.add_data(url)
    img = q.make_image(fill_color="#111111", back_color="white")
    b = io.BytesIO()
    img.save(b, format="PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def rel(p):
    return os.path.relpath(RAIZ / p, AQUI).replace(os.sep, "/")


def html():
    d = DADOS
    fonts = "".join(
        f"@font-face{{font-family:M;font-weight:{w};src:url({rel(f'assets/fonts/montserrat-latin-{w}-normal.woff2')})}}"
        for w in (500, 700, 800, 900)
    )
    idades = "".join(
        f'<div class="bar"><span>{n}</span><i><u style="width:{v/32*100:.0f}%"></u></i><b>{str(v).replace(".", ",")}%</b></div>'
        for n, v in d["idades"]
    )
    posts = "".join(f'<img src="{rel(f"ferramentas/midia-kit/img/post-{i}.jpg")}">' for i in range(1, 9))
    fmts = "".join(f'<div class="f"><b>{t}</b><span>{d_}</span><em>{brl(v)}</em></div>' for t, d_, v in AVULSOS)
    prod = "".join(f'<div class="pr"><b>{t}</b><span>{d_}</span><em>+ {brl(v)}</em></div>' for t, d_, v in PRODUCAO)
    combos = "".join(pacote(*c) for c in COMBOS)
    planos = "".join(pacote(*c, mensal=True) for c in PLANOS)
    qr = qr_data_uri(LINK_WHATS)
    mulheres = str(d["mulheres"]).replace(".", ",")
    homens = str(round(100 - d["mulheres"], 1)).replace(".", ",")

    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Mídia kit Guabiruba Mil Grau</title>
<style>
{fonts}
@page{{size:A4;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:M,Arial,sans-serif;color:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.pg{{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;background:#FFF6E6}}
.pg:last-child{{page-break-after:auto}}
.etq{{display:inline-block;background:#FFD600;color:#111;font-weight:900;font-size:9.5pt;letter-spacing:.12em;text-transform:uppercase;padding:1.8mm 4mm;border-radius:99px}}
.etq.v{{background:#FE2A2A;color:#fff}}
.etq.a{{background:#1F5FC8;color:#fff}}
h2{{font-weight:900;font-size:27pt;line-height:1.02;text-transform:uppercase;margin:5mm 0 5mm}}
p.t{{font-size:12.5pt;line-height:1.6;font-weight:500;color:#2b2a22}}
.pad{{padding:18mm 18mm 0}}
.rod{{position:absolute;left:18mm;right:18mm;bottom:9mm;display:flex;justify-content:space-between;font-size:8pt;font-weight:700;color:#8a836f;letter-spacing:.06em;text-transform:uppercase}}
.escuro .rod{{color:rgba(255,255,255,.6)}}

/* capa */
.capa{{background:#111 url({rel('ferramentas/midia-kit/img/capa-portal.jpg')}) center/cover;color:#fff}}
.capa::after{{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(17,17,17,.55),rgba(17,17,17,.1) 30%,rgba(17,17,17,.35) 55%,rgba(17,17,17,.97) 88%)}}
.capa .topo{{position:absolute;top:16mm;left:18mm;right:18mm;z-index:2;display:flex;justify-content:space-between;align-items:center;font-weight:800;font-size:10pt;letter-spacing:.1em;text-transform:uppercase}}
.capa .in{{position:absolute;left:18mm;right:18mm;bottom:24mm;z-index:2}}
.capa img.logo{{width:128mm;display:block;margin:0 0 8mm -2mm;filter:drop-shadow(0 2.5mm 0 rgba(0,0,0,.4))}}
.capa h1{{font-weight:900;font-size:34pt;line-height:1.02;text-transform:uppercase;margin-bottom:5mm}}
.capa h1 span{{color:#FFD600}}
.capa p{{font-weight:600;font-size:13pt;max-width:150mm;line-height:1.45;opacity:.92}}
.capa .tags{{margin-top:8mm;display:flex;gap:2.5mm;flex-wrap:wrap}}
.capa .tags span{{border:.5mm solid rgba(255,255,255,.7);border-radius:99px;padding:1.6mm 4mm;font-size:9pt;font-weight:800;letter-spacing:.06em;text-transform:uppercase}}

/* quem somos */
.foto{{height:128mm;background:url({rel('ferramentas/midia-kit/img/drone-portal.jpg')}) center 30%/cover;position:relative}}
.foto::after{{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,246,230,0) 60%,#FFF6E6)}}
.pilares{{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:7mm}}
.pil{{background:#fff;border:.6mm solid #111;border-radius:5mm;padding:6mm 5mm;box-shadow:0 1.5mm 0 #111}}
.pil b{{display:block;font-weight:900;font-size:14pt;text-transform:uppercase;margin-bottom:2mm}}
.pil:nth-child(1) b{{color:#FE2A2A}}.pil:nth-child(2) b{{color:#1F5FC8}}.pil:nth-child(3) b{{color:#5C623B}}
.pil span{{font-size:10.5pt;line-height:1.45;color:#4a4634;font-weight:500}}

/* números */
.azul{{background:#1F5FC8;color:#fff}}
.azul h2{{color:#fff}}
.azul p.t{{color:rgba(255,255,255,.9)}}
.grande{{display:flex;align-items:flex-end;gap:6mm;margin:12mm 0 10mm}}
.grande b{{font-weight:900;font-size:96pt;line-height:.85;color:#FFD600}}
.grande span{{font-weight:800;font-size:16pt;line-height:1.25;padding-bottom:2mm}}
.nums{{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm}}
.num{{background:#fff;color:#1F5FC8;border-radius:4mm;padding:6mm 4.5mm}}
.num b{{display:block;font-weight:900;font-size:24pt;line-height:1}}
.num span{{display:block;color:#111;font-weight:700;font-size:9.5pt;line-height:1.3;margin-top:1.5mm}}
.publico{{display:grid;grid-template-columns:1fr 1.35fr;gap:5mm;margin-top:9mm}}
.cx{{background:rgba(255,255,255,.1);border:.4mm solid rgba(255,255,255,.3);border-radius:5mm;padding:7mm 6mm}}
.cx h3{{font-weight:900;font-size:10pt;letter-spacing:.12em;text-transform:uppercase;color:#FFD600;margin-bottom:4mm}}
.gen{{display:flex;height:12mm;border-radius:99px;overflow:hidden;margin:2mm 0 3mm}}
.gen i{{background:#FE2A2A}}.gen u{{background:#73C4E9;flex:1}}
.leg{{display:flex;justify-content:space-between;font-weight:800;font-size:10pt}}
.leg small{{display:block;font-weight:600;font-size:8.5pt;opacity:.8}}
.bar{{display:grid;grid-template-columns:20mm 1fr 14mm;align-items:center;gap:3mm;margin:3.5mm 0;font-size:10.5pt;font-weight:700}}
.bar i{{display:block;height:7mm;background:rgba(255,255,255,.15);border-radius:99px;overflow:hidden}}
.bar u{{display:block;height:100%;background:#FFD600;border-radius:99px}}
.bar b{{text-align:right;font-weight:900}}
.fonte{{font-size:9pt;opacity:.75;margin-top:8mm;font-weight:600}}

/* onde aparece */
.canais{{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:6mm}}
.can{{border-radius:5mm;padding:5mm;color:#fff;min-height:44mm}}
.can:nth-child(1){{background:#FE2A2A}}.can:nth-child(2){{background:#1F5FC8}}.can:nth-child(3){{background:#5C623B}}
.can small{{display:block;font-weight:800;font-size:8pt;letter-spacing:.12em;text-transform:uppercase;opacity:.85}}
.can b{{display:block;font-weight:900;font-size:13pt;margin:1.5mm 0 2mm}}
.can span{{font-size:9.2pt;line-height:1.45;font-weight:500}}
.posts{{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm;margin-top:7mm}}
.posts img{{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:3mm;display:block}}
.cap{{font-size:9pt;font-weight:700;color:#8a836f;margin-top:3mm}}

/* formatos */
.fmts{{display:grid;grid-template-columns:1fr 1fr;gap:4mm;margin-top:6mm}}
.f{{background:#fff;border:.6mm solid #111;border-radius:5mm;padding:5mm 6mm;box-shadow:0 1.5mm 0 #111}}
.f b{{font-weight:900;font-size:13.5pt;display:block}}
.f span{{display:block;font-size:9.8pt;line-height:1.45;margin-top:1.5mm;color:#4a4634;font-weight:500}}
.f em{{display:block;font-style:normal;font-weight:900;font-size:17pt;color:#C8121A;margin-top:3mm}}
.fmts.tres{{grid-template-columns:repeat(3,1fr)}}
.prod{{display:grid;grid-template-columns:1fr 1fr;gap:4mm;margin-top:4mm}}
.pr{{background:#111;color:#fff;border-radius:5mm;padding:5mm 6mm}}
.pr b{{display:block;font-weight:900;font-size:12pt}}
.pr span{{display:block;font-size:9.5pt;opacity:.8;margin-top:1mm;font-weight:500}}
.pr em{{display:block;font-style:normal;font-weight:900;font-size:16pt;color:#FFD600;margin-top:2mm}}
h3.sub{{font-weight:900;font-size:13pt;text-transform:uppercase;margin:8mm 0 1mm}}
h3.sub small{{font-weight:700;font-size:9.5pt;text-transform:none;color:#8a836f;margin-left:2mm}}
.pks{{display:grid;grid-template-columns:1fr 1fr;gap:4mm;margin-top:3mm}}
.pk{{position:relative;background:#fff;border:.6mm solid #111;border-radius:5mm;padding:5mm 6mm;box-shadow:0 1.5mm 0 #111}}
.pk.az{{background:#1F5FC8;color:#fff;border-color:#0d3a85;box-shadow:0 1.5mm 0 #0d3a85}}
.pk .off{{position:absolute;top:4mm;right:4mm;background:#FFD600;color:#111;font-weight:900;font-size:10pt;padding:1mm 3mm;border-radius:99px}}
.pk b{{display:block;font-weight:900;font-size:13.5pt}}
.pk p{{font-size:9.3pt;margin-top:1mm;font-weight:500;opacity:.85}}
.pk ul{{list-style:none;margin:3mm 0;font-size:10pt;font-weight:700;line-height:1.6}}
.pk ul li::before{{content:"✓ ";color:#FE2A2A}}
.pk.az ul li::before{{color:#FFD600}}
.pk s{{display:block;font-size:9.5pt;font-weight:600;opacity:.6}}
.pk em{{display:block;font-style:normal;font-weight:900;font-size:19pt;color:#C8121A;line-height:1.1}}
.pk.az em{{color:#FFD600}}
.pk em small{{font-size:10pt;font-weight:800}}
.extras{{margin-top:5mm;font-size:10.5pt;line-height:1.55;font-weight:500}}
.passos{{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:6mm}}
.passo b{{display:inline-flex;align-items:center;justify-content:center;width:9mm;height:9mm;border-radius:50%;background:#111;color:#FFD600;font-weight:900;font-size:11pt;margin-bottom:2mm}}
.passo span{{display:block;font-size:9.5pt;line-height:1.45;font-weight:600}}
.contato{{position:absolute;left:0;right:0;bottom:0;background:#D0121A;color:#fff;padding:9mm 18mm 15mm;display:grid;grid-template-columns:1fr auto;gap:8mm;align-items:center}}
.contato h3{{font-weight:900;font-size:21pt;text-transform:uppercase;line-height:1.05}}
.contato p{{font-size:10.5pt;font-weight:600;margin:2mm 0 4mm;opacity:.95}}
.contato .r{{font-size:11pt;font-weight:800;line-height:1.7}}
.contato .qr{{background:#fff;border-radius:4mm;padding:2.5mm;text-align:center;color:#111;font-size:7.5pt;font-weight:800;text-transform:uppercase;letter-spacing:.06em}}
.contato .qr img{{width:34mm;display:block;margin-bottom:1mm}}
.contato .rod{{bottom:5mm;color:rgba(255,255,255,.65)}}
</style></head><body>

<section class="pg capa escuro">
<div class="topo"><span>Mídia kit 2026</span><span>@guabamilgrau</span></div>
<div class="in">
<img class="logo" src="{rel('ferramentas/midia-kit/img/logo-44.png')}" alt="Guabiruba Mil Grau">
<h1>A cidade inteira<br>passa por <span>aqui.</span></h1>
<p>Humor e notícia de Guabiruba, SC. A página que a cidade acompanha, comenta e compartilha.</p>
<div class="tags"><span>Instagram verificado</span><span>Site de notícias</span><span>Grupo no WhatsApp</span></div>
</div></section>

<section class="pg">
<div class="foto"></div>
<div class="pad" style="padding-top:2mm">
<span class="etq v">Quem somos</span>
<h2>Feita em Guabiruba,<br>para Guabiruba</h2>
<p class="t">A Guabiruba Mil Grau faz parte da família Brusque Mil Grau e tem o olhar voltado para quem vive em Guabiruba. Contamos o que acontece nos bairros, da mudança no trânsito à passagem do Pelznickel em dezembro, com informação conferida e o bom humor que é a cara da página. Por isso o público não só segue: comenta, marca os amigos e manda conteúdo.</p>
<div class="pilares">
<div class="pil"><b>Humor</b><span>Memes com o sotaque e as tradições da cidade, que viralizam e trazem gente nova todo mês.</span></div>
<div class="pil"><b>Notícia</b><span>Matérias completas no site, com contexto e serviço, divulgadas no Instagram e no grupo.</span></div>
<div class="pil"><b>Serviço</b><span>Clima, nível do rio, falta de luz e ocorrências dos Bombeiros, atualizados todos os dias.</span></div>
</div></div>
<div class="rod"><span>Guabiruba Mil Grau</span><span>Mídia kit 2026</span></div>
</section>

<section class="pg azul escuro">
<div class="pad">
<span class="etq">Audiência</span>
<h2>Números que a<br>Guaba entrega</h2>
<div class="grande"><b>{d['views']}</b><span>visualizações<br>em 90 dias</span></div>
<div class="nums">
<div class="num"><b>{d['alcance']}</b><span>pessoas alcançadas em 90 dias</span></div>
<div class="num"><b>{d['seguidores']}</b><span>seguidores, {d['crescimento']} no período</span></div>
<div class="num"><b>{d['guabiruba']}</b><span>do público mora em Guabiruba</span></div>
<div class="num"><b>{d['reels_pico']}</b><span>de views no Reels de maior alcance</span></div>
</div>
<div class="publico">
<div class="cx"><h3>Gênero</h3>
<div class="gen"><i style="width:{d['mulheres']}%"></i><u></u></div>
<div class="leg"><div>{mulheres}%<small>mulheres</small></div><div style="text-align:right">{homens}%<small>homens</small></div></div>
<p style="font-size:9.3pt;line-height:1.45;margin-top:4mm;font-weight:600;opacity:.9">Público equilibrado, com leve maioria feminina: quem decide boa parte das compras da casa.</p>
</div>
<div class="cx"><h3>Faixa etária</h3>{idades}
<p style="font-size:9.3pt;line-height:1.45;margin-top:3mm;font-weight:600;opacity:.9">60% tem entre 25 e 44 anos: adultos com renda, família e poder de compra.</p></div>
</div>
<p class="fonte">Dados do Instagram da página (Insights), de {d['periodo']}.</p>
</div>
<div class="rod"><span>Guabiruba Mil Grau</span><span>Mídia kit 2026</span></div>
</section>

<section class="pg">
<div class="pad">
<span class="etq a">Onde sua marca aparece</span>
<h2>Três canais, um<br>só público</h2>
<p class="t">Cada parceria pode circular pelo Instagram, pelo site e pelo grupo da página. Você fala com o morador de Guabiruba onde ele já está todos os dias.</p>
<div class="canais">
<div class="can"><small>Instagram</small><b>@guabamilgrau</b><span>Perfil verificado, com feed, Reels e Stories. Collabs com a @bqmilgrau ampliam o alcance para toda a região.</span></div>
<div class="can"><small>Site</small><b>guabirubamilgrau.com.br</b><span>Notícias da cidade, clima, nível do rio, falta de luz e ocorrências, atualizados todos os dias.</span></div>
<div class="can"><small>WhatsApp</small><b>Grupo da Guaba</b><span>Notícias, avisos e memes direto no celular dos moradores, de graça.</span></div>
</div>
<div class="posts">{posts}</div>
<p class="cap">Alguns posts recentes da página.</p>
</div>
<div class="rod"><span>Guabiruba Mil Grau</span><span>Mídia kit 2026</span></div>
</section>

<section class="pg">
<div class="pad">
<span class="etq v">Formatos avulsos</span>
<h2>Como divulgar<br>com a Guaba</h2>
<p class="t">Valores por publicação, com o material pronto enviado por você (arte ou vídeo).</p>
<div class="fmts tres">{fmts}</div>
<h3 class="sub">Produção pela página <small>quando você não tem o material pronto</small></h3>
<div class="prod">{prod}</div>
<h3 class="sub">Como funciona</h3>
<div class="passos" style="margin-top:3mm">
<div class="passo"><b>1</b><span>Você chama no WhatsApp e conta o que quer divulgar.</span></div>
<div class="passo"><b>2</b><span>A gente monta a ideia na linguagem da página e envia para aprovação.</span></div>
<div class="passo"><b>3</b><span>Publicamos na data combinada, no perfil e nos canais acertados.</span></div>
</div>
</div>
<div class="rod"><span>Guabiruba Mil Grau</span><span>Mídia kit 2026</span></div>
</section>

<section class="pg">
<div class="pad">
<span class="etq a">Combos e planos</span>
<h2>Mais divulgação,<br>menos investimento</h2>
<h3 class="sub" style="margin-top:4mm">Combos <small>15% de desconto sobre os avulsos</small></h3>
<div class="pks">{combos}</div>
<h3 class="sub">Planos mensais <small>20% de desconto sobre os avulsos</small></h3>
<div class="pks">{planos.replace('class="pk"', 'class="pk az"')}</div>
<p class="extras" style="font-size:9.5pt">Valores sem produção. Criação da arte (+ R$ 100,00) e produção de vídeo (+ R$ 300,00) são cobradas à parte.</p>
</div>
<div class="contato">
<div><h3>Vamos conversar?</h3>
<p>Mande o nome da sua empresa e o que quer divulgar.</p>
<div class="r">WhatsApp {WHATS_TXT}<br>@guabamilgrau · guabirubamilgrau.com.br</div></div>
<div class="qr"><img src="{qr}">Aponte a câmera</div>
<div class="rod"><span>Guabiruba Mil Grau</span><span>Mídia kit 2026</span></div>
</div>
</section>
</body></html>"""


def main():
    out_html = AQUI / "midia-kit.html"
    out_html.write_text(html(), encoding="utf-8")
    out_pdf = RAIZ / "midia-kit.pdf"
    chrome = os.environ.get("CHROME") or shutil.which("chromium") or shutil.which("google-chrome") or "/opt/pw-browsers/chromium"
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", "--virtual-time-budget=5000",
                    f"--print-to-pdf={out_pdf}", out_html.as_uri()], check=True, capture_output=True)
    print(out_pdf)


if __name__ == "__main__":
    main()
