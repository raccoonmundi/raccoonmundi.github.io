/* MapLibre vem como módulo; o restante da página (globo.js) continua como script comum.
   Fica num arquivo por causa da política de segurança de conteúdo (mudança 76). A versão carimbada na
   publicação (inicio.js?v=...) passa para o globo.js, para o navegador não usar uma cópia velha. */
import * as maplibregl from './vendor/maplibre/maplibre-gl.mjs';
window.maplibregl = maplibregl;
var versao = new URL(import.meta.url).searchParams.get('v') || 'dev';
var s = document.createElement('script');
s.src = 'globo.js?v=' + encodeURIComponent(versao);
document.body.appendChild(s);
