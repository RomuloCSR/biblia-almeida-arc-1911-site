#!/usr/bin/env python3
"""Gera o site estático da Bíblia Almeida ARC-1911 (edição 11/2026).

Fonte única do texto: Biblia-ARC1911-varredura/aplicacao/depois/NN-XXX.txt
(66 livros gerados pelo kernel novo, commit 6787f08). O texto dos versículos
é copiado como está (só escapado para HTML). Nada é reescrito.

Uso (WSL ou Windows):  python3 scripts/gerar_site.py
Saída: site/biblia-almeida-arc-1911/
"""
import html
import os
import re
import shutil
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DOCS = os.path.dirname(RAIZ)  # .../Documents
FONTE = os.path.join(DOCS, "Biblia-ARC1911-varredura", "aplicacao", "depois")
ASSETS = os.path.join(RAIZ, "assets")
SAIDA = os.path.join(RAIZ, "site", "biblia-almeida-arc-1911")

BASE = "https://www.biblialivre.app.br/biblia-almeida-arc-1911/"
EDICAO = "versão com atualização ortográfica e gramatical 11/2026"
NOME = "Bíblia Almeida ARC-1911"
N_AT = 39

APPS = [
    ("App Windows", "https://github.com/RomuloCSR/biblia-almeida-1911-windows-app"),
    ("Android APK", "https://github.com/RomuloCSR/biblia-almeida-1911-celular-android-apk"),
    ("App Linux", "https://github.com/RomuloCSR/biblia-almeida-arc1911-aplicativo-linux"),
]
GITHUB = "https://github.com/RomuloCSR"
PIX = "21980934118"

RE_VERSO = re.compile(r"^(.+) (\d+):(\d+) (.*)$")
RE_CAP = re.compile(r"^(.+) (\d+)$")


def slug(nome):
    s = unicodedata.normalize("NFD", nome)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def ler_livros():
    arquivos = sorted(f for f in os.listdir(FONTE) if re.match(r"^\d\d-.+\.txt$", f))
    if len(arquivos) != 66:
        sys.exit("esperava 66 livros, achei %d" % len(arquivos))
    livros = []
    for i, arq in enumerate(arquivos):
        with open(os.path.join(FONTE, arq), "rb") as fh:
            bruto = fh.read().decode("utf-8")
        linhas = bruto.split("\n")
        nome = linhas[0].rstrip("\r")
        caps = {}
        for ln in linhas[1:]:
            ln = ln.rstrip("\r")
            if not ln:
                continue
            m = RE_VERSO.match(ln)
            if m and m.group(1) == nome:
                c, v = int(m.group(2)), int(m.group(3))
                caps.setdefault(c, []).append((v, m.group(4)))
                continue
            m = RE_CAP.match(ln)
            if m and m.group(1) == nome:
                caps.setdefault(int(m.group(2)), [])
                continue
            sys.exit("linha não reconhecida em %s: %r" % (arq, ln[:80]))
        ordem = sorted(caps)
        if ordem != list(range(1, len(ordem) + 1)):
            sys.exit("capítulos fora de ordem em " + arq)
        livros.append({
            "i": i, "arq": arq, "nome": nome, "slug": slug(nome),
            "t": 1 if i < N_AT else 2, "caps": [caps[c] for c in ordem],
        })
    slugs = [l["slug"] for l in livros]
    if len(set(slugs)) != 66:
        sys.exit("slugs repetidos")
    return livros


E = html.escape


def pag_livro(livro):
    """Página do livro: mateus/livro-de-mateus.html (pedido do dono, 01/12/2026)."""
    return f"livro-de-{livro['slug']}.html"


def pag_cap(livro, c):
    """Página do capítulo: mateus/mateus5.html, 1-samuel/1-samuel3.html."""
    return f"{livro['slug']}{c}.html"


def cabeca(titulo, desc, url, prefixo, tipo="website"):
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR" data-cor="padrao" data-modo="claro">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{E(titulo)}</title>\n"
        f'<meta name="description" content="{E(desc)}">\n'
        f'<link rel="canonical" href="{url}">\n'
        f'<meta property="og:type" content="{tipo}">\n'
        f'<meta property="og:locale" content="pt_BR">\n'
        f'<meta property="og:site_name" content="{E(NOME)}">\n'
        f'<meta property="og:title" content="{E(titulo)}">\n'
        f'<meta property="og:description" content="{E(desc)}">\n'
        f'<meta property="og:url" content="{url}">\n'
        f'<meta property="og:image" content="{BASE}imagens/icone.png">\n'
        '<meta name="theme-color" content="#3700B3">\n'
        f'<link rel="icon" href="{prefixo}imagens/icone.png" type="image/png">\n'
        # ?v=: o navegador busca o estilo novo logo depois de cada envio (03/12/2026)
        f'<link rel="stylesheet" href="{prefixo}css/estilo.css?v=20261203c">\n'
        f'<script src="{prefixo}js/site.js"></script>\n'
        f'<script src="{prefixo}js/relogio.js" defer></script>\n'
        "</head>\n<body>\n"
        '<a class="pular" href="#conteudo">Ir para o texto</a>\n'
    )


def banner_quiz(prefixo, livro=None):
    """Banner roxo que leva ao Quiz Bíblico (dono, 03/12/2026: "banner apontando para o
    quiz-biblico, no sentido reverso"). Nas páginas de um livro, leva ao quiz daquele livro."""
    if livro is None:
        href = f"{prefixo}../quiz-biblico/"
        texto = ("Novidade: <strong>Quiz Bíblico</strong>, 1.338 perguntas dos 66 livros, "
                 "com dica e versículo. Jogue grátis &rarr;")
    else:
        href = f"{prefixo}../quiz-biblico/{livro['slug']}/quiz-de-{livro['slug']}.html"
        texto = (f"Novidade: <strong>Quiz de {E(livro['nome'])}</strong>, perguntas do livro, "
                 "com dica e versículo. Jogue grátis &rarr;")
    # Barra de data e hora antes do banner (PADRAO-SITES.md, item 2.1; dono, 03/12/2026)
    return ('<div id="data-hora" class="data-hora" aria-live="off"></div>\n'
            f'<a class="banner-quiz" href="{href}">{texto}</a>\n')


def topo(prefixo, onde, livro=None):
    return (
        banner_quiz(prefixo, livro)
        + '<header class="topo">\n'
        # Logo da Bíblia ARC-1911 no topo, leva ao início (dono, 03/12/2026)
        + f'<a class="logo" href="{prefixo}index.html" title="Início"><img src="{prefixo}imagens/icone.png" '
        f'width="44" height="44" alt="Bíblia Almeida ARC-1911 - Início"></a>\n'
        + '<div class="info">\n'
        f'<p class="marca"><a href="{prefixo}index.html">{E(NOME)}</a></p>\n'
        f'<p class="edicao">Atualização ortográfica e gramatical • Edição 11/2026</p>\n'
        f'<p class="onde">{onde}</p>\n</div>\n'
        '<button class="icone js-so" type="button" data-acao="cor" '
        'title="Cor: Padrão, Azul, Vinho ou Verde" aria-label="Trocar a cor"><span class="amostra"></span></button>\n'
        '<button class="icone js-so" type="button" data-acao="modo" '
        'title="Modo: claro ou escuro" aria-label="Trocar modo claro ou escuro">◐</button>\n'
        f'<a class="botao icone" href="{prefixo}sobre.html" title="Sobre o projeto" '
        'aria-label="Sobre o projeto"><span class="info-i">i</span></a>\n'
        "</header>\n"
    )


def rodape(prefixo):
    apps = "".join(
        f'<li><a class="botao contorno" href="{u}" target="_blank" rel="noopener noreferrer">{E(n)} <span aria-hidden="true">→</span></a></li>\n'
        for n, u in APPS
    )
    return (
        '<footer class="rodape">\n'
        f'<p class="rodape-titulo">{E(NOME)}, {EDICAO}, grátis:</p>\n'
        f'<ul class="rodape-apps">\n{apps}</ul>\n'
        f'<p><a class="botao" href="{GITHUB}" target="_blank" rel="noopener noreferrer">'
        'Veja todos os projetos no GitHub (código aberto, para conferir) <span aria-hidden="true">→</span></a></p>\n'
        '<p class="rodape-aberto">Projeto aberto: github.com/RomuloCSR</p>\n'
        f'<p><a class="botao contorno" href="{prefixo}../politica-de-privacidade.html">Política de privacidade</a></p>\n'
        "</footer>\n</body>\n</html>\n"
    )


def seletores(prefixo, livro=None, cap=None):
    """Barra igual à dos apps: Testamento | Livro | Capítulo."""
    if livro is None:
        return (
            '<nav class="seletores" aria-label="Testamentos">\n'
            '<a class="botao" href="#at">Antigo Testamento</a>\n'
            '<a class="botao" href="#nt">Novo Testamento</a>\n</nav>\n'
        )
    t = "at" if livro["t"] == 1 else "nt"
    sigla = "AT" if livro["t"] == 1 else "NT"
    nome_t = "Antigo Testamento" if livro["t"] == 1 else "Novo Testamento"
    capb = (f'<a class="botao" href="{pag_livro(livro)}" title="Escolher o capítulo">Cap. {cap}</a>\n'
            if cap else '<span class="botao ativo" aria-current="page">Capítulos</span>\n')
    livro_href = pag_livro(livro)
    return (
        '<nav class="seletores" aria-label="Escolher testamento, livro e capítulo">\n'
        f'<a class="botao" href="{prefixo}index.html#{t}" title="{nome_t}">{sigla}</a>\n'
        f'<a class="botao" href="{livro_href}" title="Escolher o capítulo">{E(livro["nome"])}</a>\n'
        f"{capb}</nav>\n"
    )


def href_cap(de_livro, para_livro, c):
    if de_livro["slug"] == para_livro["slug"]:
        return pag_cap(para_livro, c)
    return f"../{para_livro['slug']}/{pag_cap(para_livro, c)}"


def pagina_capitulo(livros, livro, c):
    pre = "../"
    nome = livro["nome"]
    ref = f"{nome} {c}"
    url = f"{BASE}{livro['slug']}/{pag_cap(livro, c)}"
    titulo = f"{ref} | {NOME}"
    if len(titulo) > 50:
        titulo = f"{ref} | ARC-1911"
    desc = f"{ref} na {NOME}, com atualização ortográfica 11/2026."
    if len(desc) > 70:
        desc = f"{ref} na {NOME}, edição 11/2026."
    if len(desc) > 70:
        desc = f"{ref}, ARC-1911, edição 11/2026."
    # anterior / próximo (igual aos apps: passa de livro e de testamento)
    i = livro["i"]
    if c > 1:
        ant = (href_cap(livro, livro, c - 1), f"{nome} {c - 1}")
    elif i > 0:
        lv = livros[i - 1]
        ant = (href_cap(livro, lv, len(lv["caps"])), f"{lv['nome']} {len(lv['caps'])}")
    else:
        ant = None
    if c < len(livro["caps"]):
        prox = (href_cap(livro, livro, c + 1), f"{nome} {c + 1}")
    elif i < 65:
        lv = livros[i + 1]
        prox = (href_cap(livro, lv, 1), f"{lv['nome']} 1")
    else:
        prox = None
    versos = "".join(
        f'<p id="v{v}"><span class="num">[{v}]</span> {E(t, quote=False)}</p>\n'
        for v, t in livro["caps"][c - 1]
    )
    def lado(par, rotulo, cls):
        if not par:
            return f'<span class="botao desligado {cls}" aria-disabled="true">{rotulo}</span>\n'
        return f'<a class="botao {cls}" href="{par[0]}" rel="{ "prev" if cls == "ant" else "next" }" title="{E(par[1])}">{rotulo}</a>\n'
    return (
        cabeca(titulo, desc, url, pre, "article")
        + topo(pre, f"{E(nome)} • Capítulo {c}", livro)
        + seletores(pre, livro, c)
        + f'<main id="conteudo" class="leitura">\n<h1>{E(ref)}</h1>\n<div class="texto">\n{versos}</div>\n</main>\n'
        + '<nav class="barra-baixo" aria-label="Capítulos">\n'
        + lado(ant, "‹ Ant.", "ant")
        + '<button class="meio js-so" type="button" data-acao="menor" title="Letra menor" aria-label="Letra menor">A−</button>\n'
        + '<button class="meio js-so" type="button" data-acao="maior" title="Letra maior" aria-label="Letra maior">A+</button>\n'
        + '<button class="js-so" type="button" data-acao="copiar" title="Copiar o capítulo ou os versículos marcados">Copiar</button>\n'
        + '<button class="js-so" type="button" data-acao="enviar" title="Enviar o capítulo ou os versículos marcados">Enviar</button>\n'
        + lado(prox, "Próx. ›", "prox")
        + "</nav>\n"
        + rodape(pre)
    )


def pagina_livro(livro):
    pre = "../"
    nome = livro["nome"]
    n = len(livro["caps"])
    url = f"{BASE}{livro['slug']}/{pag_livro(livro)}"
    ln = f"Livro de {nome}"
    titulo = f"{ln} | {NOME}"
    if len(titulo) > 50:
        titulo = f"{ln} | ARC-1911"
    pl = f"{n} capítulo{'s' if n > 1 else ''}"
    desc = f"{ln}: {pl} na {NOME}, edição 11/2026."
    if len(desc) > 70:
        desc = f"{ln}: {pl}, ARC-1911, edição 11/2026."
    if len(desc) > 70:
        desc = f"{ln}: {pl}, ARC-1911 11/2026."
    caps = "".join(f'<li><a class="botao" href="{pag_cap(livro, c)}">{c}</a></li>\n' for c in range(1, n + 1))
    return (
        cabeca(titulo, desc, url, pre)
        + topo(pre, f"{E(nome)} • {n} capítulo{'s' if n > 1 else ''}", livro)
        + seletores(pre, livro)
        + f'<main id="conteudo" class="painel">\n<h1>{E(ln)}</h1>\n<p class="dica">Escolha o capítulo:</p>\n'
        + f'<ul class="grade caps">\n{caps}</ul>\n</main>\n'
        + rodape(pre)
    )


def pagina_inicio(livros):
    pre = ""
    desc = f"{NOME} online, com atualização ortográfica e gramatical 11/2026."
    if len(desc) > 70:
        desc = f"{NOME} online, com atualização ortográfica 11/2026."

    def grade(t):
        return "".join(
            f'<li><a class="botao" href="{l["slug"]}/{pag_livro(l)}">{E(l["nome"])}</a></li>\n'
            for l in livros if l["t"] == t
        )
    return (
        cabeca(NOME, desc, BASE, pre)
        + topo(pre, "66 livros • Antigo e Novo Testamento")
        + seletores(pre)
        + '<main id="conteudo" class="painel">\n'
        + f'<h1>{E(NOME)}</h1>\n<p class="destaque">{EDICAO.capitalize()}</p>\n'
        + f'<section id="at" aria-labelledby="t-at">\n<h2 id="t-at">Antigo Testamento</h2>\n<ul class="grade livros">\n{grade(1)}</ul>\n</section>\n'
        + f'<section id="nt" aria-labelledby="t-nt">\n<h2 id="t-nt">Novo Testamento</h2>\n<ul class="grade livros">\n{grade(2)}</ul>\n</section>\n'
        + "</main>\n"
        + rodape(pre)
    )


def pagina_sobre():
    # Dono (01/12/2026): "igual aos dos aplicativos" = o "Sobre" do Android APK
    # (MainActivity.kt, btnSobre), mesma ordem e mesmas palavras. Ficam de fora só as 2 linhas
    # que não valem para o site: "Funcionamento 100% offline..." e "Motor nativo... em linguagem C.".
    pre = ""
    url = BASE + "sobre.html"
    return (
        cabeca(f"Sobre | {NOME}", f"Sobre a {NOME}, edição 11/2026, e os apps grátis.", url, pre)
        + topo(pre, "Sobre o Projeto")
        + '<nav class="seletores" aria-label="Voltar">\n<a class="botao" href="index.html">‹ Início</a>\n</nav>\n'
        + '<main id="conteudo" class="painel sobre">\n<h1>Sobre o Projeto</h1>\n'
        + f"<p><b>{E(NOME)}</b><br>\nAtualização ortográfica e gramatical • Edição 11/2026</p>\n"
        + "<p>Projeto aberto e contribuições:<br>\ngithub.com/RomuloCSR</p>\n"
        + f"<p>Doação espontânea para a obra via PIX: {PIX}</p>\n"
        + f'<div class="acoes">\n<a class="botao" href="{GITHUB}" target="_blank" rel="noopener noreferrer">Abrir GitHub</a>\n'
        + '<a class="botao contorno" href="index.html">Voltar ao início</a>\n</div>\n</main>\n'
        + rodape(pre)
    )


def pagina_redir(destino, canonico, rotulo):
    """index.html mínimo de pasta (dono, 01/12/2026: "nada de pontas soltas"):
    abrir a pasta leva à página certa, sem 403 e sem lista de arquivos. Fica fora do sitemap."""
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{E(rotulo)}</title>\n"
        '<meta name="robots" content="noindex">\n'
        f'<link rel="canonical" href="{canonico}">\n'
        f'<meta http-equiv="refresh" content="0; url={destino}">\n'
        "</head>\n<body>\n"
        f'<p><a href="{destino}">{E(rotulo)}</a></p>\n'
        "</body>\n</html>\n"
    )


def sitemap(urls):
    corpo = "".join(f"<url><loc>{u}</loc></url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{corpo}</urlset>\n")


def gravar(rel, texto):
    caminho = os.path.join(SAIDA, rel)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as fh:
        fh.write(texto.encode("utf-8"))


def main():
    livros = ler_livros()
    if os.path.isdir(SAIDA):
        shutil.rmtree(SAIDA)
    os.makedirs(SAIDA)
    for sub in ("css", "js", "imagens"):
        shutil.copytree(os.path.join(ASSETS, sub), os.path.join(SAIDA, sub))
        gravar(f"{sub}/index.html", pagina_redir("../index.html", BASE, NOME))
    urls = [BASE, BASE + "sobre.html"]
    gravar("index.html", pagina_inicio(livros))
    gravar("sobre.html", pagina_sobre())
    total_caps = total_versos = 0
    for lv in livros:
        gravar(f"{lv['slug']}/{pag_livro(lv)}", pagina_livro(lv))
        gravar(f"{lv['slug']}/index.html", pagina_redir(
            pag_livro(lv), f"{BASE}{lv['slug']}/{pag_livro(lv)}", f"Livro de {lv['nome']}"))
        urls.append(f"{BASE}{lv['slug']}/{pag_livro(lv)}")
        for c in range(1, len(lv["caps"]) + 1):
            gravar(f"{lv['slug']}/{pag_cap(lv, c)}", pagina_capitulo(livros, lv, c))
            urls.append(f"{BASE}{lv['slug']}/{pag_cap(lv, c)}")
            total_caps += 1
            total_versos += len(lv["caps"][c - 1])
    gravar("sitemap.xml", sitemap(urls))
    print(f"livros=66 capitulos={total_caps} versiculos={total_versos} urls={len(urls)}")
    with open(os.path.join(RAIZ, "_docs", "livros-urls.tsv"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("arquivo\tnome\tpasta\tpagina_do_livro\tcapitulos\tprimeiro_capitulo\n")
        for lv in livros:
            fh.write(f"{lv['arq']}\t{lv['nome']}\t{lv['slug']}/\t{pag_livro(lv)}\t{len(lv['caps'])}\t{pag_cap(lv, 1)}\n")


if __name__ == "__main__":
    main()
