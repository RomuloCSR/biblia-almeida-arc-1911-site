#!/usr/bin/env python3
"""Exporta a Bíblia Almeida ARC-1911 (atualização 11/2026) em txt, json e md.

Fonte: ../Biblia-ARC1911-varredura/aplicacao/depois/NN-XXX.txt (a mesma do site).
Rodar de novo sempre que o texto mudar:  python3 ferramentas/exportar.py
Formato da fonte: linha 1 = nome do livro; "Livro N" = capítulo; "Livro N:V texto" = versículo.
"""
import json
import pathlib
import re
import shutil

AQUI = pathlib.Path(__file__).resolve().parent.parent
FONTE = AQUI.parent / "Biblia-ARC1911-varredura" / "aplicacao" / "depois"
TEXTO = AQUI / "texto"
EDICAO = "Atualização ortográfica e gramatical 11/2026"
VERSO = re.compile(r"^(.+?) (\d+):(\d+) ?(.*)$")

for formato in ("txt", "json", "md"):
    pasta = TEXTO / formato
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)

arquivos = sorted(FONTE.glob("[0-9][0-9]-*.txt"))
assert len(arquivos) == 66, f"esperava 66 livros, achei {len(arquivos)}"

total = 0
completo = []
indice = []
for arq in arquivos:
    bruto = arq.read_bytes()
    linhas = bruto.decode("utf-8").splitlines()
    nome = linhas[0].strip()
    versos = []
    for ln in linhas:
        m = VERSO.match(ln)
        if m and m.group(1) == nome:
            versos.append({"livro": nome, "cap": int(m.group(2)), "vers": int(m.group(3)), "texto": m.group(4)})
    assert versos, f"nenhum versículo em {arq.name}"
    base = arq.stem
    total += len(versos)
    indice.append((base, nome, max(v["cap"] for v in versos), len(versos)))

    (TEXTO / "txt" / arq.name).write_bytes(bruto)  # cópia byte a byte da fonte
    completo.append(bruto.decode("utf-8").rstrip("\n"))
    (TEXTO / "json" / f"{base}.json").write_text(
        json.dumps(versos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [f"# {nome}", "", f"Bíblia Almeida ARC-1911 – {EDICAO}", ""]
    cap = None
    for v in versos:
        if v["cap"] != cap:
            cap = v["cap"]
            md += ["", f"## {nome} {cap}", ""]
        md.append(f"**{v['vers']}** {v['texto']}  ")
    (TEXTO / "md" / f"{base}.md").write_text("\n".join(md).strip() + "\n", encoding="utf-8")

(TEXTO / "txt" / "Biblia-ARC1911-completa.txt").write_text("\n\n".join(completo) + "\n", encoding="utf-8")

tab = ["# Índice dos livros", "", f"Bíblia Almeida ARC-1911 – {EDICAO}. {total:,} versículos.".replace(",", "."), "",
       "| Nº | Livro | Capítulos | Versículos | Arquivos |", "|---|---|---|---|---|"]
for base, nome, caps, n in indice:
    tab.append(f"| {base[:2]} | {nome} | {caps} | {n} | "
               f"[txt](txt/{base}.txt) · [json](json/{base}.json) · [md](md/{base}.md) |")
(TEXTO / "INDICE.md").write_text("\n".join(tab) + "\n", encoding="utf-8")

print(f"OK: 66 livros, {total} versículos, 3 formatos em {TEXTO}")
