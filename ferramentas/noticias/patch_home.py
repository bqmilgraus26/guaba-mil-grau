#!/usr/bin/env python3
"""Liga a página de notícias à home (index.html). Pode rodar mais de uma vez.
Uso: python3 ferramentas/noticias/patch_home.py caminho/para/index.html
- menu "Notícias" passa a abrir /noticias/
- a seção Notícias da home ganha as 3 matérias mais recentes (lidas de /noticias/lista.json) e o botão "Todas as notícias"
"""
import sys

CSS = """
/* MATERIAS-CSS: matérias próprias (página /noticias/) */
.materias{display:grid;gap:1rem;grid-template-columns:minmax(0,1fr);margin-bottom:2.2rem}
@media (min-width:760px){.materias{grid-template-columns:repeat(3,minmax(0,1fr))}}
.mt{background:var(--card);color:var(--fg);border-radius:calc(var(--raio) + 4px);overflow:hidden;text-decoration:none;display:flex;flex-direction:column;box-shadow:0 1px 0 var(--linha),0 10px 30px -18px rgba(0,0,0,.35);transition:transform .25s}
.mt:hover{transform:translateY(-5px)}
.mt img{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;background:var(--linha)}
.mt div{padding:1rem 1.1rem 1.2rem;display:grid;gap:.45rem}
.mt .tag{justify-self:start;background:var(--amarelo);color:var(--preto);font-family:var(--f-display);font-weight:900;font-size:.68rem;letter-spacing:.06em;text-transform:uppercase;padding:.3rem .6rem;border-radius:999px}
.mt h3{font-size:1.15rem;font-weight:900;line-height:1.18}
.mt h3 mark{background:none;color:var(--vermelho)}
.mt small{font-size:.78rem;font-weight:700;color:var(--suave)}
.mt:first-child{background:var(--preto);color:var(--branco)}
.mt:first-child small{color:#d8d2c2}
@media (max-width:759px){.mt:not(:first-child){flex-direction:row}.mt:not(:first-child) img{width:38%;aspect-ratio:1;flex:none}.mt:not(:first-child) h3{font-size:1rem}}
.todas{margin:0 0 3rem}
/* /MATERIAS-CSS */
"""

BLOCO = """    <!-- MATERIAS (preenchido por /noticias/lista.json) -->
    <div class="cab rev">
      <span class="chapeu">Notícias da Guaba</span>
      <h2>O que acontece em Guabiruba</h2>
      <p>Matérias completas da nossa redação, com contexto e serviço.</p>
    </div>
    <div class="materias" id="materias" aria-label="Matérias da Guaba"></div>
    <div class="todas acoes"><a class="btn btn-vermelho" href="/noticias/">Todas as notícias →</a></div>
    <!-- /MATERIAS -->
"""

JS = """
  /* matérias próprias: as 3 mais recentes de /noticias/lista.json */
  (function () {
    var box = $("#materias"); if (!box) return;
    fetch("/noticias/lista.json").then(function (r) { return r.json(); }).then(function (l) {
      var esc = function (t) { var d = document.createElement("div"); d.textContent = t; return d.innerHTML; };
      box.innerHTML = l.slice(0, 3).map(function (m) {
        return '<a class="mt" href="' + m.url + '"><img src="' + m.mini + '" alt="" width="640" height="360" loading="lazy"><div><span class="tag">' + esc(m.chapeu) + '</span><h3>' + esc(m.titulo).replace(/\\*(.+?)\\*/g, "<mark>$1</mark>") + '</h3><small>' + esc(m.dataCurta) + '</small></div></a>';
      }).join("");
    }).catch(function () {});
  })();
"""


def main(p):
    t = open(p, encoding="utf-8").read()
    import re
    t = re.sub(r"    <!-- MATERIAS.*?<!-- /MATERIAS -->\n", "", t, flags=re.S)
    t = re.sub(r"\n/\* (MATERIAS-CSS: )?matérias próprias.*?\.sub-cab\{[^\n]*\n|\n/\* MATERIAS-CSS.*?/\* /MATERIAS-CSS \*/\n", "\n", t, flags=re.S)
    t = re.sub(r"\n  /\* matérias próprias: .*?\}\)\(\);\n", "\n", t, flags=re.S)
    a = '<li><a href="#noticias">Notícias</a></li>'
    t = t.replace(a, '<li><a href="/noticias/">Notícias</a></li>')
    t = t.replace("</style>\n</head>", CSS + "</style>\n</head>", 1)
    marco = '    <div class="cab-linha cab rev">'
    assert marco in t, "cabeçalho das notícias não encontrado"
    t = t.replace(marco, BLOCO + marco, 1)
    velho = 'var links = $$(".menu nav a"), secoes = links.map(function (a) { return $(a.getAttribute("href")); });'
    t = t.replace(velho, 'var links = $$(".menu nav a"), secoes = links.map(function (a) { var h = a.getAttribute("href"); return h.charAt(0) === "#" ? $(h) : (h === "/noticias/" ? $("#noticias") : null); });')
    t = t.replace('  carrossel("news");', '  carrossel("news");' + JS, 1)
    open(p, "w", encoding="utf-8").write(t)
    print(p, ": ok")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
