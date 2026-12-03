#!/usr/bin/env python3
"""Monta o template offline dos Stories (um único HTML, com fontes, logo e foto embutidos).
Uso: python3 ferramentas/noticias/montar_template.py SAIDA.html"""
import base64, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; A = Path(__file__).resolve().parent
b = lambda p: base64.b64encode(Path(p).read_bytes()).decode()
t = (A / "template-stories.src.html").read_text(encoding="utf-8")
for k, p in {"F700": R/"assets/fonts/montserrat-latin-700-normal.woff2", "F800": R/"assets/fonts/montserrat-latin-800-normal.woff2",
             "F900": R/"assets/fonts/montserrat-latin-900-normal.woff2", "LOGO": R/"assets/logotipo-44.webp", "FOTO": A/"fotos/drone-centro-rio.jpg"}.items():
    t = t.replace("{{%s}}" % k, b(p))
Path(sys.argv[1]).write_text(t, encoding="utf-8"); print("ok", sys.argv[1], len(t)//1024, "KB")
