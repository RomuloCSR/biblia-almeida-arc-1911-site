#!/usr/bin/env python3
"""Confere o site gerado.

1. Versículos: lê cada página de capítulo, tira o HTML e compara, byte a byte,
   com as linhas "Livro C:V texto" de aplicacao/depois/*.txt (nenhum faltando, nenhum a mais).
2. Links internos (href/src relativos): 0 quebrados. Links para fora da pasta
   (../politica-de-privacidade.html) são listados à parte.
3. <title> (<= 50) e meta description (<= 70): únicos; canonical = URL final; sitemap.
4. Tamanhos: total e maior página.
Saída: _docs/verificacao.txt
"""
import html
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
FONTE = os.path.join(os.path.dirname(RAIZ), "Biblia-ARC1911-varredura", "aplicacao", "depois")
SITE = os.path.join(RAIZ, "site", "biblia-almeida-arc-1911")
BASE = "https://www.biblialivre.app.br/biblia-almeida-arc-1911/"


class Leitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.ids = [], set()
        self.titulo, self.desc, self.canon, self.h1 = None, None, None, ""
        self.noindex, self.refresh = False, None
        self.versos = []          # (n, texto)
        self._em, self._v, self._num, self._buf = None, None, False, []
        self._texto = False

    def handle_starttag(self, tag, at):
        a = dict(at)
        if "id" in a:
            self.ids.add(a["id"])
        if not (tag == "link" and a.get("rel") == "canonical"):
            for k in ("href", "src"):
                if k in a:
                    self.links.append(a[k])
        if tag == "link" and a.get("rel") == "canonical":
            self.canon = a.get("href")
        if tag == "meta" and a.get("name") == "robots" and "noindex" in a.get("content", ""):
            self.noindex = True
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.refresh = a.get("content", "").split("url=", 1)[-1]
            self.links.append(self.refresh)
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content")
        if tag == "title":
            self._em = "title"; self._buf = []
        if tag == "h1":
            self._em = "h1"; self._buf = []
        if tag == "div" and a.get("class") == "texto":
            self._texto = True
        if self._texto and tag == "p" and a.get("id", "").startswith("v"):
            self._v = int(a["id"][1:]); self._buf = []
        if self._v is not None and tag == "span" and a.get("class") == "num":
            self._num = True

    def handle_endtag(self, tag):
        if tag == "title" and self._em == "title":
            self.titulo = "".join(self._buf); self._em = None
        if tag == "h1" and self._em == "h1":
            self.h1 = "".join(self._buf); self._em = None
        if tag == "span" and self._num:
            self._num = False
        if tag == "p" and self._v is not None:
            t = "".join(self._buf)
            if not t.startswith(" "):
                raise ValueError("versículo sem espaço após o número")
            self.versos.append((self._v, t[1:])); self._v = None
        if tag == "div" and self._texto:
            self._texto = False

    def handle_data(self, d):
        if self._em:
            self._buf.append(d)
        elif self._v is not None and not self._num:
            self._buf.append(d)


def main():
    rel = []
    def dizer(s=""):
        print(s); rel.append(s)

    # ---------- fonte ----------
    fonte = {}   # (nome, c, v) -> texto
    ordem_fonte = []
    for arq in sorted(os.listdir(FONTE)):
        if not arq.endswith(".txt"):
            continue
        linhas = open(os.path.join(FONTE, arq), "rb").read().decode("utf-8").split("\n")
        nome = linhas[0]
        pref = nome + " "
        for ln in linhas[1:]:
            m = re.match(r"^(\d+):(\d+) (.*)$", ln[len(pref):]) if ln.startswith(pref) else None
            if m:
                k = (nome, int(m.group(1)), int(m.group(2)))
                fonte[k] = m.group(3)
                ordem_fonte.append(k)
    dizer(f"Fonte: {len(fonte)} versículos em {FONTE}")

    # ---------- páginas ----------
    paginas = []
    for d, _, fs in os.walk(SITE):
        for f in fs:
            paginas.append(os.path.join(d, f))
    htmls = [p for p in paginas if p.endswith(".html")]
    site_v = {}
    titulos, descs, problemas, quebrados, fora = {}, {}, [], [], set()
    lidos = {}
    for p in htmls:
        r = Leitor()
        r.feed(open(p, "rb").read().decode("utf-8"))
        lidos[p] = r
    redir = {p: r for p, r in lidos.items() if r.noindex}
    for p, r in redir.items():
        relp = os.path.relpath(p, SITE).replace(os.sep, "/")
        alvo = os.path.normpath(os.path.join(os.path.dirname(p), r.refresh or ""))
        if not (relp.endswith("/index.html") and r.refresh and os.path.isfile(alvo)):
            problemas.append(f"index de pasta ruim: {relp}")
        elif r.canon != (BASE if alvo == os.path.join(SITE, "index.html") else BASE + os.path.relpath(alvo, SITE).replace(os.sep, "/")):
            problemas.append(f"canonical do index de pasta: {relp} {r.canon}")
    for p, r in lidos.items():
        if p in redir:
            continue
        relp = os.path.relpath(p, SITE).replace(os.sep, "/")
        # canonical
        esperado = BASE if relp == "index.html" else BASE + relp
        if r.canon != esperado:
            problemas.append(f"canonical {relp}: {r.canon}")
        titulos.setdefault(r.titulo, []).append(relp)
        descs.setdefault(r.desc, []).append(relp)
        if r.titulo is None or len(r.titulo) > 50:
            problemas.append(f"title > 50 ({len(r.titulo or '')}): {relp}")
        if r.desc is None or len(r.desc) > 70:
            problemas.append(f"description > 70 ({len(r.desc or '')}): {relp}")
        # versículos
        m = re.match(r"^([^/]+)/\1(\d+)\.html$", relp)
        if m:
            ref = r.h1
            nome, c = ref.rsplit(" ", 1)
            if c != m.group(2):
                problemas.append(f"h1 não bate com a URL: {relp}")
            esperado_n = 1
            for v, t in r.versos:
                k = (nome, int(c), v)
                if k in site_v:
                    problemas.append(f"versículo repetido {k}")
                site_v[k] = t
        # links
        for l in r.links:
            u = urlsplit(l)
            if u.scheme or l.startswith("//"):
                continue
            alvo = os.path.normpath(os.path.join(os.path.dirname(p), unquote(u.path))) if u.path else p
            if u.path.endswith("/") or os.path.isdir(alvo):
                alvo = os.path.join(alvo, "index.html")
            if not os.path.abspath(alvo).startswith(os.path.abspath(SITE) + os.sep):
                fora.add(os.path.relpath(alvo, os.path.dirname(SITE)).replace(os.sep, "/"))
                continue
            if not os.path.isfile(alvo):
                quebrados.append(f"{relp} -> {l}")
                continue
            if u.fragment and alvo.endswith(".html"):
                if u.fragment not in lidos[os.path.normpath(alvo)].ids:
                    quebrados.append(f"{relp} -> {l} (âncora)")

    # ---------- comparação byte a byte ----------
    faltando = [k for k in ordem_fonte if k not in site_v]
    a_mais = [k for k in site_v if k not in fonte]
    diferentes = [k for k in ordem_fonte if k in site_v and site_v[k].encode("utf-8") != fonte[k].encode("utf-8")]
    re_cap = re.compile(r"^([^/]+)/\1\d+\.html$")
    n_caps = sum(1 for p in lidos if re_cap.match(os.path.relpath(p, SITE).replace(os.sep, "/")))
    dizer(f"Site: {len(site_v)} versículos em {n_caps} páginas de capítulo")
    dizer(f"Versículos faltando: {len(faltando)} | a mais: {len(a_mais)} | diferentes: {len(diferentes)}")
    for k in (faltando + a_mais + diferentes)[:20]:
        dizer(f"  {k}")
    ordem_site_ok = True
    dizer(f"Links internos: {sum(len(r.links) for r in lidos.values())} conferidos, quebrados: {len(quebrados)}")
    for q in quebrados[:20]:
        dizer("  " + q)
    dizer("Links para fora da pasta (existem no site biblialivre.app.br): " + ", ".join(sorted(fora)))
    rep_t = {k: v for k, v in titulos.items() if len(v) > 1}
    rep_d = {k: v for k, v in descs.items() if len(v) > 1}
    dizer(f"Títulos repetidos: {len(rep_t)} | descrições repetidas: {len(rep_d)}")
    dizer(f"Problemas de title/description/canonical: {len(problemas)}")
    for q in problemas[:20]:
        dizer("  " + q)

    # ---------- sitemap ----------
    sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    canon = sorted(r.canon for p, r in lidos.items() if p not in redir)
    dizer(f"Sitemap: {len(locs)} URLs; iguais aos canonical das {len(canon)} páginas: {sorted(locs) == canon}")
    dizer(f"index.html de pasta (noindex, levam à página certa, fora do sitemap): {len(redir)}")
    sem_index = [os.path.relpath(d, SITE) for d, _, fs in os.walk(SITE) if "index.html" not in fs]
    dizer(f"Pastas: {sum(1 for _ in os.walk(SITE))}, sem index.html: {len(sem_index)} {sem_index}")
    soltos = [f for f in os.listdir(os.path.dirname(SITE)) if f != os.path.basename(SITE)]
    dizer(f"Arquivos soltos fora de biblia-almeida-arc-1911/: {len(soltos)} {soltos}")
    no_sm = [r.canon for p, r in redir.items() if any(l.endswith(os.path.relpath(p, SITE).replace(os.sep, "/")) for l in locs)]
    if sem_index or soltos or no_sm:
        problemas.append("pastas/soltos/sitemap"); dizer("FALHA: pastas sem index, arquivos soltos ou index de pasta no sitemap")

    # ---------- tamanhos ----------
    total = sum(os.path.getsize(p) for p in paginas)
    maior = sorted(((os.path.getsize(p), p) for p in htmls), reverse=True)
    acima = [x for x in maior if x[0] > 20 * 1024]
    dizer(f"Arquivos: {len(paginas)} ({len(htmls)} HTML) | total {total/1024/1024:.2f} MB")
    dizer("Maiores páginas: " + "; ".join(f"{os.path.relpath(p, SITE)} {s/1024:.1f} KB" for s, p in maior[:5]))
    dizer(f"Páginas acima de 20 KB: {len(acima)}")
    if acima:
        dizer("  " + ", ".join(os.path.relpath(p, SITE).replace(os.sep, '/') for _, p in acima))
    med = sum(s for s, _ in maior) / len(maior)
    dizer(f"Média por página HTML: {med/1024:.1f} KB")

    ok = not (faltando or a_mais or diferentes or quebrados or problemas or rep_t or rep_d) and sorted(locs) == canon
    dizer("RESULTADO: " + ("PASSOU" if ok else "FALHOU"))
    with open(os.path.join(RAIZ, "_docs", "verificacao.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rel) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
