/* Aplica o tema (claro/escuro) antes de desenhar a página: escolha guardada, senão o do sistema.
   Fica num arquivo (e não dentro do index.html) por causa da política de segurança de conteúdo (mudança 76). */
(function () {
  var t = null;
  try { t = localStorage.getItem('mapa-tema'); } catch (e) {}
  if (t !== 'claro' && t !== 'escuro') {
    try { t = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro'; } catch (e) { t = 'claro'; }
  }
  document.documentElement.setAttribute('data-tema', t);
})();
