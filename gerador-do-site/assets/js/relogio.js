/* Barra de data e hora no topo de todas as páginas (igual ao biblialivre.app.br, 03/12/2026).
   Usa a data e a hora LOCAIS do aparelho, em pt-BR.
   Ex.: "quinta-feira, 3 de dezembro de 2026 - 10:52". Atualiza na virada de cada minuto. */
(function () {
    var caixa = document.getElementById('data-hora');
    if (!caixa) return;
    var dois = function (n) { return (n < 10 ? '0' : '') + n; };
    function mostrar() {
        var agora = new Date();
        var data = agora.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
        caixa.textContent = data + ' - ' + dois(agora.getHours()) + ':' + dois(agora.getMinutes());
        setTimeout(mostrar, 60000 - agora.getSeconds() * 1000 - agora.getMilliseconds() + 50);
    }
    mostrar();
})();
