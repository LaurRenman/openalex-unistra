"""Étape 4 – Conversion de la note de synthèse (Markdown) en PDF via Chrome headless."""
import os
import subprocess

import markdown

import config as C

CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CSS = """
@page { size: A4; margin: 11mm 14mm; }
body { font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 9pt;
       line-height: 1.38; color: #191919; }
h1 { font-size: 15pt; margin: 0 0 2pt; color: #1a3d6d; }
h2 { font-size: 11pt; margin: 9pt 0 3pt; color: #1a3d6d; border-bottom: 1px solid #ddd; }
p, li { margin: 2pt 0; }
ul, ol { padding-left: 15pt; margin: 3pt 0; }
img { display: block; margin: 4pt auto; max-height: 50mm; max-width: 70%; }
em { color: #666; }
p:has(img + img) { display: flex; gap: 8pt; align-items: center; }
p:has(img + img) img { max-width: 49%; max-height: 58mm; margin: 2pt 0; }
"""

src = C.RACINE / "outputs" / "note_de_synthese.md"
html = markdown.markdown(src.read_text(encoding="utf-8"))
page = C.RACINE / "outputs" / "note_de_synthese.html"
page.write_text(f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
                f"<style>{CSS}</style></head><body>{html}</body></html>", encoding="utf-8")
pdf = page.with_suffix(".pdf")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf}", page.as_uri()], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"PDF : {pdf}")
