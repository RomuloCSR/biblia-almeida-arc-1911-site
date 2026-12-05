/* Bíblia Almeida ARC-1911 — JS opcional: cor (Padrão, Azul, Vinho, Verde), modo (claro/escuro)
   e tamanho da letra, guardados no navegador (localStorage).
   Sem este arquivo o texto aparece igual, em Padrão claro; só os botões de cor, modo e A−/A+ somem. */
(function () {
  "use strict";
  var raiz = document.documentElement;
  var CORES = ["padrao", "azul", "vinho", "verde"];
  var NOMES = { padrao: "Padrão", azul: "Azul", vinho: "Vinho", verde: "Verde" };
  var MODOS = ["claro", "escuro"];
  function ler(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function guardar(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }

  raiz.classList.add("js");
  var cor = ler("arc1911-cor");
  if (CORES.indexOf(cor) < 0) cor = "padrao";
  var modo = ler("arc1911-modo");
  if (MODOS.indexOf(modo) < 0) modo = "claro";
  raiz.setAttribute("data-cor", cor);
  raiz.setAttribute("data-modo", modo);
  var fonte = parseInt(ler("arc1911-fonte"), 10);
  if (fonte >= 14 && fonte <= 40) raiz.style.setProperty("--fonte", fonte + "px");

  function rotular() {
    var b = document.querySelector('[data-acao="cor"]');
    if (b) b.setAttribute("aria-label", "Trocar a cor (agora: " + NOMES[cor] + ")");
    var m = document.querySelector('[data-acao="modo"]');
    if (m) m.setAttribute("aria-label", "Trocar o modo (agora: " + modo + ")");
  }
  document.addEventListener("DOMContentLoaded", rotular);

  function fonteAtual() {
    var el = document.querySelector(".texto");
    return el ? Math.round(parseFloat(getComputedStyle(el).fontSize)) : 18;
  }
  function mudarFonte(d) {
    var n = Math.max(14, Math.min(40, fonteAtual() + d));
    raiz.style.setProperty("--fonte", n + "px");
    guardar("arc1911-fonte", n);
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-acao]");
    if (!b) return;
    var a = b.getAttribute("data-acao");
    if (a === "cor") {
      cor = CORES[(CORES.indexOf(cor) + 1) % CORES.length];
      raiz.setAttribute("data-cor", cor);
      guardar("arc1911-cor", cor);
      rotular();
    } else if (a === "modo") {
      modo = modo === "claro" ? "escuro" : "claro";
      raiz.setAttribute("data-modo", modo);
      guardar("arc1911-modo", modo);
      rotular();
    } else if (a === "maior") mudarFonte(2);
    else if (a === "menor") mudarFonte(-2);
    else if (a === "copiar") copiar();
    else if (a === "enviar") compartilhar();
  });

  /* ---------- Marcar versículos (toque/clique), como nos apps Windows e Linux ---------- */
  document.addEventListener("click", function (e) {
    if (window.getSelection && String(window.getSelection()).length) return;
    var p = e.target.closest && e.target.closest(".texto p[id]");
    if (p) p.classList.toggle("marcado");
  });

  /* ---------- Copiar / Enviar: mesmo formato do texto dos apps ---------- */
  function montarTexto() {
    var h1 = document.querySelector(".leitura h1");
    if (!h1) return null;
    var todos = document.querySelectorAll(".texto p[id]");
    var marc = document.querySelectorAll(".texto p.marcado");
    var lista = marc.length ? marc : todos;
    var ref = h1.textContent, nums = [], linhas = [];
    for (var i = 0; i < lista.length; i++) {
      linhas.push(lista[i].textContent);
      nums.push(lista[i].id.slice(1));
    }
    if (marc.length) ref += ":" + nums.join(",");
    var canon = document.querySelector('link[rel="canonical"]');
    var url = canon ? canon.href : location.href;
    var texto = ref + "\n\n" + linhas.join("\n\n") + "\n\n" + url +
      "\n\n—\nBíblia Almeida ARC-1911\nAtualização ortográfica e gramatical • Edição 11/2026\n" +
      "Projeto aberto: https://github.com/RomuloCSR\n" +
      "Doação espontânea para a obra via PIX: 21980934118";
    return { ref: ref, url: url, texto: texto, versos: marc.length };
  }
  function aviso(txt) {
    var a = document.getElementById("aviso");
    if (!a) {
      a = document.createElement("div");
      a.id = "aviso"; a.setAttribute("role", "status");
      document.body.appendChild(a);
    }
    a.textContent = txt;
    a.classList.add("visivel");
    clearTimeout(aviso.t);
    aviso.t = setTimeout(function () { a.classList.remove("visivel"); }, 1800);
  }
  function paraArea(texto, ok) {
    function reserva() {
      var t = document.createElement("textarea");
      t.value = texto; t.setAttribute("readonly", "");
      t.style.position = "fixed"; t.style.opacity = "0";
      document.body.appendChild(t); t.select();
      var deu = false;
      try { deu = document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(t);
      aviso(deu ? ok : "Não foi possível copiar");
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(texto).then(function () { aviso(ok); }, reserva);
    } else reserva();
  }
  function copiar() {
    var m = montarTexto();
    if (m) paraArea(m.texto, m.versos ? "Versículos copiados" : "Capítulo copiado");
  }
  function compartilhar() {
    var m = montarTexto();
    if (!m) return;
    if (navigator.share) {
      navigator.share({ title: m.ref + " - Bíblia Almeida ARC-1911", text: m.texto })
        .catch(function () {});
    } else paraArea(m.texto, "Copiado: cole na rede social");
  }

  /* Setas do teclado trocam o capítulo, como nos apps */
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    var t = e.target.tagName;
    if (t === "INPUT" || t === "TEXTAREA") return;
    var rel = e.key === "ArrowRight" ? "next" : e.key === "ArrowLeft" ? "prev" : null;
    if (!rel) return;
    var l = document.querySelector('.barra-baixo a[rel="' + rel + '"]');
    if (l) location.href = l.href;
  });
})();
