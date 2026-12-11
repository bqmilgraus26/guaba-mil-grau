# Notícias da Guabiruba Mil Grau

Página: https://guabirubamilgrau.com.br/noticias/ · cada matéria tem link curto `guabirubamilgrau.com.br/n/<id>`.

## Regras do Jean (02/12/2026)

- **Site automático, Stories com ok.** A matéria entra no site sem aprovação. O Stories fica como **rascunho na Publora** e só é publicado depois que o Jean responder ok no thread.
- Matéria completa, rica em informação, escrita com palavras próprias, **só com fatos que estão nas fontes**. Nada inventado: sem citação, número ou data que não esteja numa fonte.
- **Nunca** pautar a Pelznickelplatz por conta própria (não patrocina a página). Só quando o Jean pedir (como em 11/12/2026, /n/11).
- Crime, acidente e tragédia: tom sóbrio, sem humor, sem nome de vítima menor, sem foto de vítima.
- Na arte dos Stories: **sem** "Fonte: ..." e sem selo de "imagem ilustrativa". No site, o crédito vai na legenda da foto e as fontes no fim da matéria.
- Fotos, nesta ordem: (1) foto da própria notícia enviada pelo Jean ou pela fonte; (2) do Jean (drone, em `fotos/`); (3) **banco de imagens do Jean** em `fotos/banco/<tema>/` (pedido dele em 04/12), quando o assunto for água, energia, granizo, segurança (Defesa Civil, Bombeiros, Samu, PM) ou tempestade; (4) do site da prefeitura (só em notícias, crédito "Foto: Prefeitura de Guabiruba", nunca foto de banco de imagens de lá). **Não** usar fotos de jornais/portais.
- Banco de imagens: a lista com descrição de cada foto está em `fotos/banco/banco.json`. Algumas são geradas por IA (`origem: ia`) ou de banco de imagens (`banco`): no site use `foto_credito: Imagem ilustrativa`. Na arte dos Stories não vai selo nenhum. **Não repita imagem** (pedido do Jean em 04/12): cada matéria tem foto própria; o gerar.py avisa quando uma foto aparece em duas matérias. Antes de escolher, veja quais fotos já estão em uso (`grep -h "^foto:" materias/*.md`). Se nada do Jean ou do banco servir, (5) busque na web uma imagem de uso livre (Wikimedia Commons, Unsplash, Pexels, Agência Brasil/Gov.br com licença aberta, logotipo oficial do programa), salve em `fotos/` e use `foto_credito: Imagem ilustrativa` (ou o crédito que a licença pedir). O drone de Guabiruba fica só para matérias sobre a cidade em si.
- Tratamento "você/sua", português correto, frases curtas.

## Formato de uma matéria (`materias/AAAA-MM-DD-assunto.md`)

```
---
id: 3                         # número seguinte ao maior já usado (vira o link /n/3)
slug: assunto-em-minusculas-com-hifens
data: 2026-12-03T09:30:00-03:00
tags: Futebol amador, Daronco # assuntos para o Google (vírgula); editoria e "Guabiruba" entram sozinhas. Cada tag vira /noticias/tag/<tag>/
chapeu: Cidade                # Serviço, Cidade, Política, Esporte, Agenda, Trânsito, Saúde, Educação, Segurança...
titulo: Título com *uma expressão* em destaque
titulo_seo: Título curto para o Google, até 60 caracteres, sem asteriscos (opcional, mas recomendado)
titulo_arte: Título curto para o Stories, com *destaque* (até ~45 caracteres)
linha_fina_arte: Uma frase curta para o Stories (até ~110 caracteres)
linha_fina: Subtítulo da matéria, 1 a 2 frases.
foto: fotos/drone-portal.jpg  # caminho a partir desta pasta
foto_foco: 50 50              # ponto de interesse da foto (x y, em %)
foto_legenda: O que aparece na foto
foto_credito: Foto: Guabiruba Mil Grau
resumo:
- 3 a 5 pontos principais, com **negrito** no essencial
fontes:
- Veículo: Título da matéria (dd/mm/aaaa) | https://link
---
Texto em markdown: parágrafos, ## intertítulos, > citação (última linha "> — Nome, cargo"),
listas com "- ", tabelas com "|", **negrito**, [links](https://...).
Fotos no meio do texto: uma linha sozinha `![legenda](fotos/pasta/arquivo.jpg)`. Duas ou mais linhas seguidas viram galeria lado a lado (bom para fotos em pé). O gerar.py cria `foto-N.webp` na pasta da matéria.
Bloco de serviço:
:::servico
### Serviço   (deixe uma linha em branco depois deste título)
- **Onde:** ...
:::
```

`publicar: não` no cabeçalho deixa a matéria como rascunho (gera a página, mas fora da lista e sem link curto).

## Comandos (na raiz do repositório)

```
python3 ferramentas/noticias/gerar.py          # páginas, lista, links curtos, imagens
node ferramentas/noticias/arte.js <slug>       # Stories: stories.mp4, stories.jpg e stories-figurinha.jpg
python3 ferramentas/noticias/patch_home.py index.html   # liga as matérias à home (pode repetir)
```

Precisa de Python com Pillow, Node com Playwright e ffmpeg.

## Rotina diária automática (tarefa agendada "Matérias do site + Stories")

1. Ler as novidades do dia em `/mnt/project-files/guaba/pautas/monitoramento.md` (rodada das 7h41) e as matérias que já existem em `materias/` (não repetir assunto, a não ser para atualizar a matéria existente com fato novo, mudando `atualizado:`).
2. Escolher até 2 notícias novas de Guabiruba que rendam matéria (serviço, cidade, política, esporte, agenda, segurança). Sem novidade boa, não publica nada.
3. Apurar: ler a fonte pelo agente web-fetch e procurar a mesma notícia em outro veículo e no site da prefeitura. Juntar todos os fatos.
4. Escrever a matéria no formato acima, rodar `gerar.py` e `arte.js`, conferir prints da página (celular) e do Stories.
5. Commit e `git push origin main` (o site atualiza em 1 a 2 minutos).
6. Stories: criar **rascunho** na Publora com o `stories.mp4` (upload por get_upload_url + curl PUT + complete_media), `platformSettings.instagram.videoType = "STORIES"`, plataforma Instagram da página. **Não publicar.**
7. O Telegram é automático: o GitHub Actions (`.github/workflows/telegram-materias.yml` + `telegram.py`) manda o `stories-figurinha.jpg` e o link `/n/<id>` de cada matéria nova para a conversa do Jean, a cada push que muda `noticias/lista.json`. Precisa do segredo `TELEGRAM_BOT_TOKEN` no repositório. Depois de um push, se o push seguinte for recusado, faça `git pull --rebase` (a Action pode ter salvo `telegram-chat.txt`).
8. Mandar no thread "Criar página de notícias com Stories automáticos" o link da matéria e o `stories.jpg` anexado, pedindo o ok. Com o ok do Jean: `update_post` com `publishNow: true`.

Por que vídeo: a API do Instagram (via Publora) só publica Stories em vídeo, e não coloca figurinha de link. O link vai escrito na arte (`/n/<id>`) e "link da bio". Se o Jean postar pelo app, ele pode pôr a figurinha de link.

A atualização diária das 8h17 (`/mnt/project-files/guaba/site/ATUALIZACAO-DIARIA.md`) copia o `index.html` de `/mnt/project-files/guaba/site/` para o repositório. Esse index já tem o bloco `<!-- MATERIAS -->`; se ele sumir, rode `patch_home.py` de novo nas duas cópias.

## Template manual dos Stories

`template-stories.src.html` + `montar_template.py` geram um HTML offline (fontes, logo e foto embutidos) para o Jean montar o Stories na mão: escolhe a foto, digita editoria, título (com *destaque*), linha fina e o modo do link (escrito, espaço para a figurinha de link do app, ou sem link) e baixa o PNG 1080x1920 ou só a moldura transparente. Cópia pronta em `/mnt/project-files/guaba/noticias/template-stories/`.

## Painel do Jean (/admin/)

`https://guabirubamilgrau.com.br/admin/` (pedido do Jean em 04/12). Ele entra com uma chave fine-grained do GitHub (conta bqmilgraus26, só o repositório, Contents: Read and write), que fica salva no aparelho dele. O painel lista as matérias, cria, edita, tira do ar (`publicar: não`), exclui (apaga o `.md`), troca a foto (sobe em `fotos/`), escolhe do banco e recorta a capa (`foto_recorte: x y largura altura`, em % da foto; vale também para a arte dos Stories).

O painel só grava o `.md` e a foto, num commit que começa com "Painel:". O GitHub Actions `.github/workflows/gerar-site.yml` roda `gerar.py`, faz a arte das matérias alteradas, publica e manda as matérias novas para o Telegram (2 a 4 minutos). Commits do Claude não começam com "Painel:" e não disparam esse fluxo. Antes de mexer numa matéria, dê `git pull`: o Jean pode ter editado pelo painel.

## Novidades da auditoria (04/12/2026)

- **titulo_seo**: título curto (até 60 caracteres) que vai para o Google. O título completo continua na página e no compartilhamento.
- A descrição do Google é cortada sozinha em ~155 caracteres; a linha fina continua inteira na página.
- `lista.json` agora leva as `fontes` de cada matéria. A home usa isso: card de "O que deu o que falar" cuja fonte é a mesma de uma matéria nossa ganha o link "Leia a matéria completa". Para ligar um card a uma matéria sem fonte igual, ponha `data-materia="/n/<id>"` no `<article class="card">`.
- Páginas fixas em `paginas/*.md` (privacidade, política editorial, sobre). `publicar: não` mantém fora do site. **Sobre** está como rascunho até o Jean aprovar o texto.
- Grupo de WhatsApp: quando houver link, preencher `GRUPO_WHATSAPP` aqui no gerar.py e `CONFIG.GRUPO_WHATSAPP` na home.
- Mídia kit: `/midia-kit.pdf`, feito a partir de `ferramentas/midia-kit/midia-kit.html`. Atualizar os números todo mês.
- Cliques medidos (eventos no dataLayer do Tag Manager): clique_whatsapp, clique_enviar_conteudo, clique_solicitar_proposta, clique_instagram, clique_grupo_whatsapp, compartilhar, clique_avisar_erro, baixar_midia_kit.
- Home: a atualização diária deve sempre partir do `index.html` do repositório e mexer só entre os marcadores `<!-- NOTICIAS -->` e `<!-- AGORA -->`. Os blocos `AUDITORIA-CSS` e `AUDITORIA-JS` não podem sumir.
