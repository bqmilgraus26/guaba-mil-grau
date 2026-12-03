// Gera a arte dos Stories de uma notícia: vídeo 1080x1920 (7 s) + imagem estática.
// Uso (na raiz do repositório, depois de rodar gerar.py):
//   node ferramentas/noticias/arte.js <slug>
// Saída: noticias/<slug>/stories.mp4, stories.jpg e stories-figurinha.jpg
// Por que vídeo: a API do Instagram (via Publora) só publica Stories como vídeo.
// Precisa de: playwright (Chromium) e ffmpeg.
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const { chromium } = require("playwright");

const RAIZ = path.resolve(__dirname, "..", "..");
// --figurinha: troca o cartão do link por um espaço para a figurinha de link (post pelo app ou Business Suite); só gera o JPG
const FIG = process.argv.includes("--figurinha");
const slug = process.argv[2];
if (!slug) { console.error("Uso: node ferramentas/noticias/arte.js <slug>"); process.exit(1); }
const dados = JSON.parse(fs.readFileSync(path.join(__dirname, "arte", slug + ".json"), "utf8"));
const saida = path.join(RAIZ, "noticias", slug);
const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "arte-"));
const fonte = (p) => "file://" + path.join(RAIZ, "assets", "fonts", p);
const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const marca = (t) => esc(t).replace(/\*(.+?)\*/g, "<mark>$1</mark>");

// camada = "texto" (tudo menos o link), "link" (só o cartão do link) ou "tudo" (foto + tudo, para o JPG)
function html(camada) {
  const foto = "file://" + path.join(tmp, "foto.png");
  const [fx, fy] = ["50", "50"];
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:M;font-weight:600;src:url(${fonte("montserrat-latin-700-normal.woff2")})}
@font-face{font-family:M;font-weight:800;src:url(${fonte("montserrat-latin-800-normal.woff2")})}
@font-face{font-family:M;font-weight:900;src:url(${fonte("montserrat-latin-900-normal.woff2")})}
*{box-sizing:border-box;margin:0}
html,body{width:1080px;height:1920px;background:transparent;overflow:hidden;font-family:M,Arial,sans-serif;color:#fff}
.foto{position:absolute;inset:0;background:url("${foto}") ${fx}% ${fy}%/cover}
.sombra{position:absolute;inset:0;background:
  linear-gradient(180deg,rgba(17,17,17,.72) 0%,rgba(17,17,17,0) 22%),
  linear-gradient(180deg,rgba(17,17,17,0) 36%,rgba(17,17,17,.78) 54%,#111 70%)}
.logo{position:absolute;top:210px;left:50%;transform:translateX(-50%);width:400px;filter:drop-shadow(0 8px 0 rgba(0,0,0,.35))}
.bloco{position:absolute;left:72px;right:72px;bottom:240px;display:flex;flex-direction:column;gap:34px}
.selo{align-self:flex-start;display:flex;gap:14px;align-items:center}
.selo span{font-weight:900;font-size:30px;letter-spacing:.06em;text-transform:uppercase;padding:14px 24px;border-radius:999px;line-height:1}
.selo .n{background:#FE2A2A;color:#fff}
.selo .c{background:#FFD600;color:#111}
h1{font-weight:900;line-height:1.02;letter-spacing:-.02em;font-size:112px;text-wrap:balance}
h1 mark{background:none;color:#FFD600}
p.lf{font-weight:600;font-size:40px;line-height:1.32;color:#eee6d2;text-wrap:pretty}
.link{background:#fff;color:#111;border-radius:30px;padding:30px 34px 32px;display:flex;align-items:center;gap:26px;box-shadow:0 12px 0 #FE2A2A}
.link .seta{flex:none;width:92px;height:92px;border-radius:50%;background:#FE2A2A;display:grid;place-items:center}
.link .seta svg{width:52px;height:52px}
.link small{display:block;font-weight:900;font-size:26px;letter-spacing:.08em;text-transform:uppercase;color:#FE2A2A;margin-bottom:8px}
.link b{display:block;font-weight:900;font-size:40px;letter-spacing:-.01em;line-height:1.1}
.link em{display:block;font-style:normal;font-weight:600;font-size:26px;color:#4a4634;margin-top:8px}
.oculto{visibility:hidden}
/* a figurinha de link entra no centro da tela (960px); o espaço fica lá para ninguém precisar arrastar */
.fig{position:absolute;left:0;right:0;top:828px;font-weight:900;font-size:34px;letter-spacing:.06em;text-transform:uppercase;color:#FFD600;text-align:center;display:grid;gap:20px;justify-items:center;text-shadow:0 3px 12px rgba(0,0,0,.6)}
.fig span{display:block;width:600px;height:150px;border:4px dashed rgba(255,255,255,.6);border-radius:30px;background:rgba(17,17,17,.35)}
</style></head><body>
${camada === "tudo" ? '<div class="foto"></div>' : ""}
${camada !== "link" ? '<div class="sombra"></div><img class="logo" src="file://' + path.join(RAIZ, "assets", "logotipo-44.webp") + '">' : ""}
${FIG ? `<div class="fig">Leia a matéria completa ↓<span></span></div>` : ""}
<div class="bloco"${FIG ? ' style="top:1080px;bottom:auto"' : ""}>
  <div class="selo ${camada === "link" ? "oculto" : ""}"><span class="n">Notícia</span><span class="c">${esc(dados.chapeu)}</span></div>
  <h1 class="${camada === "link" ? "oculto" : ""}" id="t">${marca(dados.titulo)}</h1>
  <p class="lf ${camada === "link" ? "oculto" : ""}">${esc(dados.linha_fina)}</p>
  <div class="link ${camada === "texto" ? "oculto" : ""}"${FIG ? ' style="display:none"' : ""}>
    <span class="seta"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span>
    <span><small>Leia a matéria completa</small><b>${esc(dados.link)}</b><em>ou toque no link da bio</em></span>
  </div>
</div>
<script>
// título encolhe até caber (roda depois das fontes carregarem):
// normal: o bloco não pode subir além de 760px do topo; com figurinha: o bloco começa em 1080px e não pode passar de 1800px
window.ajusta=()=>{const t=document.getElementById("t"),b=document.querySelector(".bloco");let f=112;t.style.fontSize=f+"px";
  const passou=()=>${FIG ? 'b.getBoundingClientRect().bottom>1800' : 'b.getBoundingClientRect().top<760'};
  while(passou()&&f>56){f-=4;t.style.fontSize=f+"px"}};
</script></body></html>`;
}

(async () => {
  // foto 2160x3840 (o dobro, para o zoom lento do vídeo ficar nítido).
  // Foto deitada (paisagem): vai inteira no alto, sobre a mesma foto desfocada e escurecida.
  const [fx, fy] = (dados.foco || "50 50").split(" ").map(Number);
  const orig = path.join(RAIZ, dados.foto);
  const dim = execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", orig]).toString().trim().split(",").map(Number);
  const deitada = dados.layout === "caixa" || (dados.layout !== "cheia" && dim[0] / dim[1] > 0.8);
  const vf = deitada
    ? `split[a][b];[a]scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,boxblur=40:2,eq=brightness=-0.12:saturation=1.1[bg];[b]scale=2160:-2[fg];[bg][fg]overlay=0:400`
    : `scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840:(iw-2160)*${fx / 100}:(ih-3840)*${fy / 100}`;
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", orig, "-filter_complex", vf, "-frames:v", "1", path.join(tmp, "foto.png")]);

  const nav = await chromium.launch();
  const pg = await nav.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const camada of ["texto", "link", "tudo"]) {
    const arq = path.join(tmp, camada + ".html");
    fs.writeFileSync(arq, html(camada));
    await pg.goto("file://" + arq);
    await pg.evaluate(async () => { await document.fonts.ready; window.ajusta(); });
    await pg.waitForTimeout(150);
    await pg.screenshot({ path: path.join(tmp, camada + ".png"), omitBackground: camada !== "tudo" });
  }
  await nav.close();
  if (FIG) {
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", path.join(tmp, "tudo.png"), "-q:v", "2", path.join(saida, "stories-figurinha.jpg")]);
    fs.rmSync(tmp, { recursive: true, force: true });
    console.log("Pronto: noticias/" + slug + "/stories-figurinha.jpg");
    return;
  }

  const D = 7;
  execFileSync("ffmpeg", ["-v", "error", "-y",
    "-loop", "1", "-framerate", "30", "-t", String(D), "-i", path.join(tmp, "foto.png"),
    "-loop", "1", "-framerate", "30", "-t", String(D), "-i", path.join(tmp, "texto.png"),
    "-loop", "1", "-framerate", "30", "-t", String(D), "-i", path.join(tmp, "link.png"),
    "-f", "lavfi", "-t", String(D), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
    "-filter_complex",
    // zoom suave de 100% a 108% na foto; texto entra subindo; link aparece em 1,2 s
    `[0:v]scale=w='trunc(1080*(1+0.08*t/${D})/2)*2':h=-2:eval=frame,crop=1080:1920,setsar=1[f];` +
    `[1:v]format=rgba,fade=in:st=0.15:d=0.5:alpha=1[tx];` +
    `[2:v]format=rgba,fade=in:st=1.2:d=0.45:alpha=1[lk];` +
    `[f][tx]overlay=x=0:y='max(0,60-60*min(1,(t-0.15)/0.5))'[a];[a][lk]overlay=0:0,format=yuv420p[v]`,
    "-map", "[v]", "-map", "3:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30",
    "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart",
    path.join(saida, "stories.mp4")]);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", path.join(tmp, "tudo.png"), "-q:v", "3", path.join(saida, "stories.jpg")]);
  fs.rmSync(tmp, { recursive: true, force: true });
  // também gera a versão com o espaço da figurinha de link no meio (vai para o Telegram)
  execFileSync(process.execPath, [__filename, slug, "--figurinha"], { stdio: "inherit" });
  console.log("Pronto: noticias/" + slug + "/stories.mp4 e stories.jpg");
})().catch((e) => { console.error(e); process.exit(1); });
