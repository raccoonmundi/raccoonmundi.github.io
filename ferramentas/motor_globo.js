  /* ---------- mapa em globo (MapLibre GL JS) ----------
     Mesmo conteúdo do mapa plano, desenhado num globo: de longe aparece o planeta, de perto vira mapa plano.
     O zoom do MapLibre (blocos de 512 px) fica 1 abaixo do zoom do Leaflet usado nos valores herdados. */
  var mapa = null, MAPA_PRONTO = false, DZ = 1, ultimaChaveRotulos = '';
  var VAZIO = { type: 'FeatureCollection', features: [] };
  var regiaoDoPais = {}; // k -> r, para pintar cada país pelo estado da feição
  var hover = { pais: null, area: null, estado: null };
  /* Teste do 3D: a seleção sobe do globo (extrusão) e a câmera inclina para mostrar o relevo.
     ?3d=0 volta ao destaque plano (sombra, área erguida e contorno). */
  var TRES_D = !/[?&]3d=0(&|$)/.test(location.search), INCLINACAO = 40;
  // altura da extrusão em metros, caindo pela metade a cada nível de zoom: fica com ~9 px em qualquer zoom
  // (um degrau por nível; o "exponential" do MapLibre não divide o valor, só acelera a transição)
  var ALTURA = ['interpolate', ['linear'], ['zoom']].concat([0, 1, 2, 3, 4, 5, 6, 7, 8].reduce(function (a, z) { return a.concat([z, 700000 / Math.pow(2, z)]); }, []));
  function tom(hex, i) { // varia um pouco o tom de áreas vizinhas da mesma cor, para a divisa aparecer no 3D
    var f = [0, 0.08, -0.07, 0.04][i % 4], m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
    if (!m || !f) return hex;
    var n = parseInt(m[1], 16), c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (v) {
      return Math.max(0, Math.min(255, Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f))));
    });
    return '#' + c.map(function (v) { return ('0' + v.toString(16)).slice(-2); }).join('');
  }

  function tresMundos(fc) { return fc; } // o globo já é contínuo: não precisa repetir o mundo

  /* Dia e noite pelo horário real. O relógio do aparelho é corrigido pela hora do servidor do site
     (cabeçalho Date da resposta), e a sombra da noite é redesenhada a cada minuto.
     ?noite=0 desliga. */
  var NOITE = !/[?&]noite=0(&|$)/.test(location.search), desvioRelogio = 0;
  function agoraReal() { return new Date(Date.now() + desvioRelogio); }
  function sincronizarRelogio() {
    var antes = Date.now();
    return fetch('data/paises.json', { method: 'HEAD', cache: 'no-store' }).then(function (r) {
      var d = Date.parse(r.headers.get('Date') || '');
      if (d) desvioRelogio = d + (Date.now() - antes) / 2 - Date.now();
    }).catch(function () { /* sem resposta: fica o relógio do aparelho */ });
  }
  function posicaoSol(d) { // aproximação da NOAA: ponto da Terra onde o sol está a pino
    var dia = (d - Date.UTC(d.getUTCFullYear(), 0, 1)) / 864e5;
    var g = 2 * Math.PI / 365 * dia;
    var eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    var dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g)
      - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
    var min = d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60;
    var lon = -15 * ((min + eqt) / 60 - 12);
    return { lat: dec * 180 / Math.PI, lon: ((lon % 360) + 540) % 360 - 180 };
  }
  function areaNoite(sol) { // lado da Terra sem sol: além da linha onde o sol está no horizonte
    var r = Math.PI / 180, tanDec = Math.tan((Math.abs(sol.lat) < 0.01 ? 0.01 : sol.lat) * r), pts = [];
    for (var lon = -180; lon <= 180; lon += 2) pts.push([lon, Math.atan(-Math.cos((lon - sol.lon) * r) / tanDec) / r]);
    var polo = sol.lat > 0 ? -90 : 90;
    var linha = { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: pts.slice() } };
    pts.push([180, polo], [-180, polo], pts[0]);
    return { type: 'FeatureCollection', features: [{ type: 'Feature', properties: { tipo: 'noite' }, geometry: { type: 'Polygon', coordinates: [pts] } },
      Object.assign(linha, { properties: { tipo: 'linha' } })] };
  }
  var relogio = null;
  function atualizarNoite() {
    if (!NOITE || !MAPA_PRONTO) return;
    var agora = agoraReal();
    mapa.getSource('noite').setData(areaNoite(posicaoSol(agora)));
    if (!relogio) { relogio = el('div', { class: 'relogio-mapa' }); document.getElementById('mapa').appendChild(relogio); }
    var h = new Intl.DateTimeFormat(estado.l === 'en' ? 'en-GB' : LOCALE[estado.l], { timeZone: 'America/Sao_Paulo', hour: '2-digit', minute: '2-digit' }).format(agora);
    relogio.textContent = ''; // duas partes: no celular ficam uma embaixo da outra, ao lado do botão Notícias
    relogio.appendChild(el('span', { text: t('relogioDia') }));
    relogio.appendChild(el('span', { class: 'hora', text: t('relogioHora')(h) }));
    if (typeof agendarMonumentos === 'function') agendarMonumentos(); // a luz dos monumentos segue o horário
  }
  function base() { return location.href.replace(/[#?].*$/, '').replace(/[^/]*$/, ''); }
  function pequeno() { return window.innerWidth < 820; }
  function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }

  function corDoPais(k) {
    var r = regiaoDoPais[k], grupo = paisesDoGrupo(estado.sel);
    if (!r) return { cor: P.semRegiao, op: 1 };
    var c = corDoValor(k, r);
    var linha = estado.cor === 'aliancas' ? (corAlianca(k) || {}).linha : null; // mudança 85: segunda aliança vira contorno
    var so = estado.cor === 'aliancas' && estado.sel && estado.sel.tipo === 'b';
    return { cor: c, op: grupo && grupo.indexOf(k) < 0 && !so ? 0.35 : 1, fora: (estado.cor === 'conflitos' && situacaoDe(k) === 'fora') || linha ? 1 : 0,
             corLinha: linha || null };
  }
  function estiloDisputa() { return { color: P.disputa, weight: 1.1 }; }
  function estiloGuerra(f) { return { color: P.guerra, weight: f && f.properties.tipo === 'ocupado' ? 1.4 : 0.8 }; }

  /* hachuras desenhadas num canvas e usadas como padrão de preenchimento */
  function imagemHachura(tam, sobe, fundo, traco, larg, opac) {
    var px = 2, n = Math.round(tam * px), c = document.createElement('canvas'); c.width = c.height = n;
    var g = c.getContext('2d');
    g.clearRect(0, 0, n, n); g.fillStyle = fundo; g.fillRect(0, 0, n, n);
    g.globalAlpha = opac; g.strokeStyle = traco; g.lineWidth = larg * px; g.lineCap = 'square';
    g.beginPath();
    for (var i = -n; i <= n; i += n) {
      if (sobe) { g.moveTo(i, n); g.lineTo(i + n, 0); } else { g.moveTo(i, 0); g.lineTo(i + n, n); }
    }
    g.stroke();
    return g.getImageData(0, 0, n, n);
  }
  function imagens() {
    return {
      'hachura': imagemHachura(7, true, P.disputaFundo, P.disputa, 1.3, 0.75),
      'hachura-guerra': imagemHachura(8, false, P.guerraFundo, P.guerra, 1.9, 0.85),
      'hachura-contestada': imagemHachura(5, false, P.contestFundo, P.guerra, 0.8, 0.5)
    };
  }
  function criarHachura() {
    if (!mapa) return;
    var im = imagens();
    Object.keys(im).forEach(function (id) {
      if (mapa.hasImage(id)) mapa.updateImage(id, im[id]); else mapa.addImage(id, im[id], { pixelRatio: 2 });
    });
  }

  var COR_EVENTO = '#d7263d';
  /* Mudança 81: pontos de eventos e alerta. Os pontos pulsam nas primeiras horas; o anel do alerta, enquanto ele vale.
     Quem prefere menos movimento vê tudo parado. */
  var MENOS_MOVIMENTO = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var animandoEventos = false;
  function atualizarEventos() {
    if (!MAPA_PRONTO) return;
    var fs = (D.eventos || []).map(function (e) {
      return { type: 'Feature', properties: { id: e.id, n: e.n, recente: !!e.recente, alerta: !!e.alerta, pais: e.pais }, geometry: { type: 'Point', coordinates: [e.lon, e.lat] } };
    });
    mapa.getSource('eventos').setData({ type: 'FeatureCollection', features: fs });
    var conf = estado.cor === 'conflitos' ? 'visible' : 'none';
    mapa.setLayoutProperty('eventos', 'visibility', conf);
    mapa.setLayoutProperty('eventos-pulso', 'visibility', conf);
    mapa.setLayoutProperty('linhas-apoio', 'visibility', conf);
    mapa.setLayoutProperty('linhas-ataque', 'visibility', conf);
    mapa.setLayoutProperty('pontos-estr', 'visibility', conf);
    mapa.setLayoutProperty('pontos-estr-nome', 'visibility', conf);
    mapa.getSource('pontosEstr').setData({ type: 'FeatureCollection', features: ((D.conf && D.conf.pontos) || []).map(function (p) {
      return { type: 'Feature', properties: { id: p.id, situacao: p.situacao, nome: L(p, 'nome') }, geometry: { type: 'Point', coordinates: [p.lon, p.lat] } };
    }) });
    if (!animandoEventos && !MENOS_MOVIMENTO && fs.length) { animandoEventos = true; requestAnimationFrame(animarEventos); }
  }
  var ultimoQuadroEv = 0;
  function animarEventos(ts) {
    if (!mapa) return;
    if (ts - ultimoQuadroEv > 70) {
      ultimoQuadroEv = ts;
      var f = (ts % 2200) / 2200;
      mapa.setPaintProperty('eventos-pulso', 'circle-radius', 5 + 13 * f);
      mapa.setPaintProperty('eventos-pulso', 'circle-opacity', 0.4 * (1 - f));
      var g = (ts % 1600) / 1600;
      mapa.setPaintProperty('alerta-anel', 'circle-radius', 11 + 12 * g);
      mapa.setPaintProperty('alerta-anel', 'circle-stroke-opacity', 0.95 * (1 - g) + 0.05);
    }
    requestAnimationFrame(animarEventos);
  }
  function pontoEstrEm(pt) { // mudança 83
    if (!MAPA_PRONTO || estado.cor !== 'conflitos') return null;
    var fs = mapa.queryRenderedFeatures([[pt.x - 7, pt.y - 7], [pt.x + 7, pt.y + 7]], { layers: ['pontos-estr'] });
    if (!fs.length) return null;
    var id = fs[0].properties.id;
    return ((D.conf && D.conf.pontos) || []).filter(function (p) { return p.id === id; })[0] || null;
  }
  function linhaEm(pt) { // mudança 82
    if (!MAPA_PRONTO || estado.cor !== 'conflitos') return null;
    var fs = mapa.queryRenderedFeatures([[pt.x - 4, pt.y - 4], [pt.x + 4, pt.y + 4]], { layers: ['linhas-ataque', 'linhas-apoio'] });
    return fs.length ? fs[0].properties : null;
  }
  function eventoEm(pt) {
    if (!MAPA_PRONTO) return null;
    var fs = mapa.queryRenderedFeatures([[pt.x - 6, pt.y - 6], [pt.x + 6, pt.y + 6]], { layers: ['eventos', 'alerta-anel'] });
    if (!fs.length) return null;
    var id = fs[0].properties.id;
    return (D.eventos || []).filter(function (e) { return e.id === id; })[0] || null;
  }

  function estiloDoMapa() {
    return {
      version: 8,
      projection: { type: 'globe' },
      light: { anchor: 'viewport', color: '#ffffff', intensity: 0.45, position: [1.3, 200, 35] },
      sky: { 'atmosphere-blend': 0 }, // sem o brilho de atmosfera: parecia luz do sol, sem seguir o horário real
      glyphs: base() + 'fonts/{fontstack}/{range}.pbf',
      sources: {
        paises: { type: 'geojson', data: G.paises, promoteId: 'k' },
        macros: { type: 'geojson', data: G.macros },
        disputa: { type: 'geojson', data: G.disputa || VAZIO },
        guerra: { type: 'geojson', data: G.guerra || VAZIO },
        estados: { type: 'geojson', data: G.estados || VAZIO },
        selPreench: { type: 'geojson', data: VAZIO },
        noite: { type: 'geojson', data: VAZIO },
        selContorno: { type: 'geojson', data: VAZIO },
        monumentos: { type: 'geojson', data: VAZIO },
        eventos: { type: 'geojson', data: VAZIO },
        linhas: { type: 'geojson', data: G.linhas || VAZIO },
        pontosEstr: { type: 'geojson', data: VAZIO },
        rotulos: { type: 'geojson', data: VAZIO }
      },
      layers: [
        { id: 'oceano', type: 'background', paint: { 'background-color': css('--oceano') } },
        { id: 'paises', type: 'fill', source: 'paises',
          paint: { 'fill-color': ['coalesce', ['feature-state', 'cor'], P.semRegiao], 'fill-opacity': ['coalesce', ['feature-state', 'op'], 1] } },
        { id: 'paises-linha', type: 'line', source: 'paises', layout: { 'line-join': 'round' },
          paint: { 'line-color': P.bordaRegiao, 'line-width': 0.4, 'line-opacity': 0.9 } },
        // lente Conflitos: contorno vermelho em quem luta fora do próprio território
        { id: 'paises-fora', type: 'line', source: 'paises', layout: { 'line-join': 'round' },
          paint: { 'line-color': ['coalesce', ['feature-state', 'corLinha'], P.conf.foraLinha], 'line-width': 2.2, 'line-opacity': ['coalesce', ['feature-state', 'fora'], 0] } },
        { id: 'macros-linha', type: 'line', source: 'macros', layout: { 'line-join': 'round' },
          paint: { 'line-color': P.bordaMacro, 'line-width': 1.6 } },
        { id: 'estados', type: 'fill', source: 'estados', layout: { visibility: 'none' }, paint: { 'fill-color': '#000', 'fill-opacity': 0 } },
        { id: 'disputa', type: 'fill', source: 'disputa', paint: { 'fill-pattern': 'hachura' } },
        { id: 'disputa-linha', type: 'line', source: 'disputa', paint: { 'line-color': P.disputa, 'line-width': 1.1, 'line-opacity': 0.85, 'line-dasharray': [3.5, 2.5] } },
        { id: 'guerra', type: 'fill', source: 'guerra', paint: { 'fill-pattern': ['match', ['get', 'tipo'], 'ocupado', 'hachura-guerra', 'hachura-contestada'] } },
        { id: 'guerra-linha', type: 'line', source: 'guerra',
          paint: { 'line-color': P.guerra, 'line-width': ['match', ['get', 'tipo'], 'ocupado', 1.4, 0.8], 'line-opacity': ['match', ['get', 'tipo'], 'ocupado', 0.95, 0.7] } },
        // noite pelo horário real: sombra sobre o lado sem sol, com a borda suavizada
        { id: 'noite', type: 'fill', source: 'noite', filter: ['==', ['get', 'tipo'], 'noite'], layout: { visibility: NOITE ? 'visible' : 'none' },
          paint: { 'fill-color': '#06102a', 'fill-opacity': temaAtual() === 'escuro' ? 0.42 : 0.3 } },
        { id: 'noite-borda', type: 'line', source: 'noite', filter: ['==', ['get', 'tipo'], 'linha'], layout: { visibility: NOITE ? 'visible' : 'none' },
          paint: { 'line-color': '#06102a', 'line-width': 22, 'line-blur': 18, 'line-opacity': 0.18 } },
        // destaque da seleção: sombra desfocada um pouco abaixo, preenchimento erguido e contorno escuro (como no mapa plano)
        { id: 'sel-sombra-base', type: 'fill', source: 'selContorno',
          paint: { 'fill-color': P.sombra, 'fill-opacity': P.sombraOp * 0.55, 'fill-translate': [0, 5] } },
        { id: 'sel-sombra', type: 'line', source: 'selContorno', layout: { 'line-join': 'round', 'line-cap': 'round' },
          paint: { 'line-color': P.sombra, 'line-opacity': P.sombraOp * 0.45, 'line-width': 7, 'line-blur': 7, 'line-translate': [0, 5] } },
        { id: 'sel-cor', type: 'fill', source: 'selPreench', filter: ['!', ['has', 'padrao']],
          paint: { 'fill-color': ['get', 'cor'], 'fill-translate': [0, -2] } },
        { id: 'sel-padrao', type: 'fill', source: 'selPreench', filter: ['has', 'padrao'],
          paint: { 'fill-pattern': ['get', 'padrao'], 'fill-translate': [0, -2] } },
        { id: 'sel-interna', type: 'line', source: 'selPreench', filter: ['!', ['has', 'padrao']],
          paint: { 'line-color': ['get', 'linha'], 'line-width': ['get', 'larg'], 'line-translate': [0, -2] } },
        { id: 'estados-linha', type: 'line', source: 'estados', layout: { visibility: 'none', 'line-join': 'round' },
          paint: { 'line-color': P.bordaEstado, 'line-width': 0.9 } },
        { id: 'sel-3d', type: 'fill-extrusion', source: 'selPreench', filter: ['!', ['has', 'padrao']], layout: { visibility: TRES_D ? 'visible' : 'none' },
          paint: { 'fill-extrusion-color': ['get', 'cor'], 'fill-extrusion-height': ALTURA, 'fill-extrusion-base': 0,
            'fill-extrusion-opacity': 1, 'fill-extrusion-vertical-gradient': true } },
        { id: 'sel-3d-padrao', type: 'fill-extrusion', source: 'selPreench', filter: ['has', 'padrao'], layout: { visibility: TRES_D ? 'visible' : 'none' },
          paint: { 'fill-extrusion-pattern': ['get', 'padrao'], 'fill-extrusion-height': ALTURA, 'fill-extrusion-base': 0, 'fill-extrusion-opacity': 1 } },
        // monumentos 3D (maquete): peças com base e topo próprios, recalculados conforme o zoom
        { id: 'monumentos', type: 'fill-extrusion', source: 'monumentos',
          paint: { 'fill-extrusion-color': ['get', 'cor'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-base': ['get', 'b'],
            'fill-extrusion-opacity': 1, 'fill-extrusion-vertical-gradient': false } },
        { id: 'sel-borda', type: 'line', source: 'selContorno', layout: { 'line-join': 'round' },
          paint: { 'line-color': P.destaque, 'line-width': 2, 'line-translate': [0, -2] } },
        { id: 'hover-pais', type: 'line', source: 'paises', filter: ['==', ['get', 'k'], ''], paint: { 'line-color': P.destaque, 'line-width': 2 } },
        { id: 'hover-estado', type: 'line', source: 'estados', filter: ['==', ['get', 'id'], ''], paint: { 'line-color': P.destaque, 'line-width': 2.2 } },
        { id: 'hover-area-d', type: 'line', source: 'disputa', filter: ['==', ['get', 'a'], ''], paint: { 'line-color': P.disputa, 'line-width': 2.4 } },
        { id: 'hover-area-g', type: 'line', source: 'guerra', filter: ['==', ['get', 'a'], ''], paint: { 'line-color': P.guerra, 'line-width': 2.4 } },
        // mudança 82: linhas de ataque (tracejada vermelha) e de apoio (pontilhada cinza), só na lente Conflitos
        { id: 'linhas-apoio', type: 'line', source: 'linhas', filter: ['==', ['get', 'tipo'], 'apoio'], layout: { visibility: 'none', 'line-cap': 'round' },
          paint: { 'line-color': '#6b6f76', 'line-width': 1.6, 'line-opacity': 0.85, 'line-dasharray': [0.6, 2.2] } },
        { id: 'linhas-ataque', type: 'line', source: 'linhas', filter: ['==', ['get', 'tipo'], 'ataque'], layout: { visibility: 'none' },
          paint: { 'line-color': COR_EVENTO, 'line-width': 2, 'line-opacity': 0.9, 'line-dasharray': [3, 2] } },
        // mudança 83: pontos estratégicos (passagens marítimas), só na lente Conflitos
        { id: 'pontos-estr', type: 'circle', source: 'pontosEstr', layout: { visibility: 'none' },
          paint: { 'circle-color': ['match', ['get', 'situacao'], 'fechado', '#9b1027', 'restrito', '#e0631a', 'ameacado', '#e8a317', '#2f8f5b'],
                   'circle-radius': 6.5, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2, 'circle-pitch-alignment': 'map' } },
        { id: 'pontos-estr-nome', type: 'symbol', source: 'pontosEstr', layout: { visibility: 'none', 'text-field': ['get', 'nome'], 'text-font': ['Open Sans Bold'],
            'text-size': 10, 'text-offset': [0, 1.2], 'text-anchor': 'top', 'text-allow-overlap': false, 'text-optional': true },
          paint: { 'text-color': css('--rotulo'), 'text-halo-color': css('--halo'), 'text-halo-width': 1.4 } },
        // mudança 81: pontos de eventos (só na lente Conflitos) e anel do alerta "atacado agora" (nas duas lentes)
        { id: 'eventos-pulso', type: 'circle', source: 'eventos', filter: ['==', ['get', 'recente'], true], layout: { visibility: 'none' },
          paint: { 'circle-color': COR_EVENTO, 'circle-opacity': 0.25, 'circle-radius': 9, 'circle-pitch-alignment': 'map' } },
        { id: 'eventos', type: 'circle', source: 'eventos', layout: { visibility: 'none' },
          paint: { 'circle-color': COR_EVENTO, 'circle-radius': ['interpolate', ['linear'], ['get', 'n'], 3, 3.6, 25, 7.5],
                   'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1, 'circle-pitch-alignment': 'map' } },
        { id: 'alerta-anel', type: 'circle', source: 'eventos', filter: ['==', ['get', 'alerta'], true],
          paint: { 'circle-color': 'rgba(0,0,0,0)', 'circle-radius': 15, 'circle-stroke-color': COR_EVENTO, 'circle-stroke-width': 2.6,
                   'circle-stroke-opacity': 0.9, 'circle-pitch-alignment': 'map' } },
        { id: 'rotulos', type: 'symbol', source: 'rotulos', filter: ['>=', ['zoom'], ['get', 'mz']],
          layout: {
            'text-field': ['step', ['zoom'], ['case', ['==', ['get', 'tipo'], 'estado'], ['get', 'uf'], ['get', 'nome']], 4, ['get', 'nome']],
            'text-font': ['Open Sans Bold'],
            'text-size': ['match', ['get', 'tipo'], 'regiao', pequeno() ? 10.5 : 12, 'estado', pequeno() ? 9 : 10, pequeno() ? 9.5 : 10.5],
            'text-letter-spacing': ['match', ['get', 'tipo'], 'regiao', 0.12, 0.07],
            'text-transform': 'uppercase', 'text-max-width': 9, 'text-line-height': 1.15,
            'symbol-sort-key': ['get', 'prio'], 'text-padding': 3,
            'text-offset': ['coalesce', ['get', 'off'], ['literal', [0, 0]]]
          },
          paint: { 'text-color': css('--rotulo'), 'text-halo-color': css('--halo'), 'text-halo-width': 1.6, 'text-halo-blur': 0.6 } }
      ]
    };
  }

  /* cores que dependem do tema (claro/escuro) */
  function aplicarModo3D() {
    ['sel-cor', 'sel-padrao', 'sel-interna', 'sel-borda'].forEach(function (id) { mapa.setLayoutProperty(id, 'visibility', TRES_D ? 'none' : 'visible'); });
  }
  function atualizarCoresMapa() {
    if (!MAPA_PRONTO) return;
    criarHachura();
    var p = function (l, k, v) { mapa.setPaintProperty(l, k, v); };
    p('oceano', 'background-color', css('--oceano'));
    p('disputa-linha', 'line-color', P.disputa); p('guerra-linha', 'line-color', P.guerra);
    p('sel-sombra', 'line-color', P.sombra); p('sel-sombra', 'line-opacity', P.sombraOp * 0.45);
    p('sel-sombra-base', 'fill-color', P.sombra); p('sel-sombra-base', 'fill-opacity', P.sombraOp * 0.55);
    p('sel-borda', 'line-color', P.destaque); p('hover-pais', 'line-color', P.destaque); p('hover-estado', 'line-color', P.destaque);
    p('hover-area-d', 'line-color', P.disputa); p('hover-area-g', 'line-color', P.guerra);
    p('estados-linha', 'line-color', P.bordaEstado);
    p('paises', 'fill-color', ['coalesce', ['feature-state', 'cor'], P.semRegiao]);
    p('rotulos', 'text-color', css('--rotulo')); p('rotulos', 'text-halo-color', css('--halo'));
    p('noite', 'fill-opacity', temaAtual() === 'escuro' ? 0.42 : 0.3);
    p('paises-fora', 'line-color', ['coalesce', ['feature-state', 'corLinha'], P.conf.foraLinha]);
  }

  function restyle() {
    if (!MAPA_PRONTO) return;
    Object.keys(regiaoDoPais).forEach(function (k) { mapa.setFeatureState({ source: 'paises', id: k }, corDoPais(k)); });
    var reg = estado.modo === 'regioes';
    mapa.setPaintProperty('paises-linha', 'line-color', reg ? P.bordaRegiao : P.bordaPais);
    mapa.setPaintProperty('paises-linha', 'line-width', reg ? 0.4 : 0.8);
    mapa.setPaintProperty('paises-linha', 'line-opacity', reg ? 0.9 : 0.85);
    mapa.setPaintProperty('macros-linha', 'line-color', P.bordaMacro);
    mapa.setPaintProperty('macros-linha', 'line-width', reg ? 1.6 : 1);
    atualizarEstados();
    atualizarDestaque();
    atualizarRotulos();
    atualizarNoite();
    atualizarMonumentos();
    atualizarEventos();
  }

  function featuresDaArea(id) {
    var a = D.areaPorId[id] || {};
    var fs = (G.disputa ? G.disputa.features : []).filter(function (f) { return f.properties.a === id; });
    if (G.guerra) fs = fs.concat(G.guerra.features.filter(function (f) { return f.properties.a === id; }));
    return a.deepstate && G.guerra ? fs.filter(function (f) { return f.properties.tipo; }) : fs;
  }
  function atualizarDestaque() {
    var s = estado.sel, preench = [], contorno = [];
    if (s) {
      if (s.tipo === 'r') {
        contorno = G.macros.features.filter(function (f) { return f.properties.r === s.id; });
        preench = G.paises.features.filter(function (f) { return f.properties.r === s.id; });
      } else if (s.tipo === 'a') {
        preench = contorno = featuresDaArea(s.id);
      } else if (s.tipo === 'e') {
        preench = contorno = (G.estados ? G.estados.features : []).filter(function (f) { return f.properties.id === s.id; });
      } else {
        var alvo = s.tipo === 'p' ? [s.id] : (paisesDoGrupo(s) || []);
        preench = contorno = G.paises.features.filter(function (f) { return alvo.indexOf(f.properties.k) >= 0; });
      }
    }
    var reg = estado.modo === 'regioes';
    // no 3D, país com estados (piloto: Brasil) sobe estado por estado, para as divisas continuarem visíveis
    if (TRES_D && s && s.tipo === 'p' && D.estados[s.id] && G.estados) {
      var corBR = corDoPais(s.id).cor;
      preench = G.estados.features.filter(function (f) { return (D.estadoPorId[f.properties.id] || {}).pais === s.id; })
        .map(function (f, i) { return { type: 'Feature', properties: { cor: tom(corBR, i) }, geometry: f.geometry }; });
    }
    var fill = preench.map(function (f, i) {
      var pr = {};
      if (f.properties.cor && !f.properties.k) return f; // já preparado (estados do país)
      if (s.tipo === 'a') pr.padrao = f.properties.tipo ? (f.properties.tipo === 'ocupado' ? 'hachura-guerra' : 'hachura-contestada') : 'hachura';
      else if (s.tipo === 'e') pr.cor = corDoPais(D.estadoPorId[s.id].pais).cor;
      else {
        pr.cor = corDoPais(f.properties.k).cor; pr.linha = reg ? P.bordaRegiao : P.bordaPais; pr.larg = reg ? 0.4 : 0.8;
        if (TRES_D && s.tipo === 'r') pr.cor = tom(pr.cor, i); // países da região: tons alternados para ver as divisas
      }
      return { type: 'Feature', properties: pr, geometry: f.geometry };
    });
    mapa.getSource('selPreench').setData({ type: 'FeatureCollection', features: fill });
    mapa.getSource('selContorno').setData({ type: 'FeatureCollection', features: contorno.map(function (f) { return { type: 'Feature', properties: {}, geometry: f.geometry }; }) });
    // com o país erguido, as linhas dos estados sobem junto (no destaque plano)
    mapa.setPaintProperty('estados-linha', 'line-translate', !TRES_D && s && s.tipo === 'p' ? [0, -2] : [0, 0]);
    if (TRES_D) { // câmera inclinada enquanto há seleção, reta no mundo inteiro
      if (s && mapa.getPitch() < 5 && !mapa.isMoving() && inclinacao() >= 5) mapa.easeTo({ pitch: inclinacao(), duration: 700 });
      if (!s && mapa.getPitch() > 0) mapa.easeTo({ pitch: 0, duration: 700 });
    }
  }

  function atualizarEstados() {
    var k = paisDaSelecao(), vis = k ? 'visible' : 'none';
    mapa.setLayoutProperty('estados', 'visibility', vis);
    mapa.setLayoutProperty('estados-linha', 'visibility', vis);
  }

  function ponto(ll, props) { return { type: 'Feature', properties: props, geometry: { type: 'Point', coordinates: [ll[1], ll[0]] } }; }
  function atualizarRotulos() {
    var pe = estado.modo === 'paises' ? paisDaSelecao() : null;
    var estSel = estado.sel && estado.sel.tipo === 'e' ? estado.sel.id : '';
    var chave = estado.modo + '|' + estado.l + '|' + pe + '|' + estSel;
    if (chave === ultimaChaveRotulos) return;
    ultimaChaveRotulos = chave;
    var fs = [];
    if (estado.modo === 'regioes') {
      Object.keys(ROTULOS_REGIAO).forEach(function (id, i) {
        if (D.macroPorId[id]) fs.push(ponto(ROTULOS_REGIAO[id], { nome: nomeRegiao(id), tipo: 'regiao', prio: i, mz: 0 }));
      });
    } else {
      if (pe) D.estados[pe].forEach(function (e) {
        var temMon = MON.some(function (m) { return m.estado === e.id && (m.nivel !== 'estado' || estSel === e.id); }); // o rótulo desce para não cobrir a maquete
        fs.push(ponto([e.ly, e.lx], { nome: e.nome, uf: e.uf, tipo: 'estado', prio: 50, mz: 0, off: temMon ? [0, 1.6] : [0, 0] }));
      });
      Object.keys(D.paises).forEach(function (k) {
        var p = D.paises[k];
        if (!p.r || p.lx === undefined || k === pe) return;
        fs.push(ponto([p.ly, p.lx], { nome: nomePais(k), tipo: 'pais', prio: 100 + p.rank * 10 + p.mz, mz: p.mz - DZ + (pequeno() ? 1 : 0.3) }));
      });
    }
    mapa.getSource('rotulos').setData({ type: 'FeatureCollection', features: fs });
  }

  function rotuloHover(f) {
    var k = f.properties.k, r = f.properties.r;
    if (!r) return null;
    return textoHover(k, r);
  }

  /* ---------- monumentos 3D (maquete) ----------
     Blocos próprios em fill-extrusion, lidos de data/monumentos.json (sem modelos de terceiros).
     As medidas das peças são "unidades de tela" (≈ 1 px no zoom 3), convertidas em metros conforme o zoom:
     o monumento fica com tamanho de tela quase fixo, crescendo um pouco ao aproximar.
     Referência do país: aparece a partir do zoom de país (MapLibre ≥ 3) ou quando o país está na seleção.
     Referência de estado ("nivel": "estado", piloto Brasil): só aparece com aquele estado selecionado;
     com a seleção erguida no 3D, ficam em cima dela. À noite (horário real), ficam mais escuros.
     ?monumentos=0 desliga. */
  var MONUMENTOS = !/[?&]monumentos=0(&|$)/.test(location.search), ZOOM_MONUMENTOS = 3;
  // mudança 65: o monumento do país selecionado só aparece a partir deste zoom (antes aparecia em qualquer zoom e, com a
  // Rússia inteira na tela do celular, o Kremlin virava um bloco de milhares de quilômetros)
  var ZOOM_MONUMENTOS_SELECAO = 1.6;
  var MON = [], MON_POR_ID = {}, monDesde = {}, monQuadro = 0, monChave = '';
  function alturaSelecao(z) { // mesmo valor da expressão ALTURA (linear entre os níveis inteiros)
    z = Math.max(0, Math.min(8, z));
    var a = Math.floor(z), b = Math.min(8, a + 1), f = z - a;
    return 700000 / Math.pow(2, a) * (1 - f) + 700000 / Math.pow(2, b) * f;
  }
  function escalaMonumento(z) { return 2 * Math.pow(2, (Math.max(1.5, Math.min(7, z)) - 3) * 0.45); }
  function anelRet(x, y, w, d) { var a = w / 2, b = d / 2; return [[x - a, y - b], [x + a, y - b], [x + a, y + b], [x - a, y + b], [x - a, y - b]]; }
  function anelCirc(x, y, r, n) {
    var pts = [];
    for (var i = 0; i < n; i++) { var g = (i + 0.5) / n * 2 * Math.PI; pts.push([x + r * Math.cos(g), y + r * Math.sin(g)]); }
    pts.push(pts[0]); return pts;
  }
  function anelOcto(x, y, l, c) {
    var a = l / 2, k = a - c;
    var pts = [[x - k, y - a], [x + k, y - a], [x + a, y - k], [x + a, y + k], [x + k, y + a], [x - k, y + a], [x - a, y + k], [x - a, y - k]];
    pts.push(pts[0]); return pts;
  }
  function anelEstrela(x, y, r1, r2, n) {
    var pts = [];
    for (var i = 0; i < n * 2; i++) { var g = Math.PI / 2 + i / (n * 2) * 2 * Math.PI, r = i % 2 ? r2 : r1; pts.push([x + r * Math.cos(g), y + r * Math.sin(g)]); }
    pts.push(pts[0]); return pts;
  }
  function anelElipse(x, y, rx, ry, n, a0, a1, sentido) { // arco de elipse (graus), sem fechar
    var pts = [], ini = a0 === undefined ? 0 : a0, fim = a1 === undefined ? 360 : a1, k = Math.max(3, Math.round(n * (fim - ini) / 360));
    for (var i = 0; i <= k; i++) { var g = (sentido > 0 ? ini + (fim - ini) * i / k : fim - (fim - ini) * i / k) * Math.PI / 180; pts.push([x + rx * Math.cos(g), y + ry * Math.sin(g)]); }
    return pts;
  }
  function fechar(anel) { var a = anel[0], z = anel[anel.length - 1]; return a[0] === z[0] && a[1] === z[1] ? anel : anel.concat([a]); }
  function pecasDe(m) { // cada peça vira { aneis, b, t, c } (em unidades); o primeiro anel é o contorno, os outros são furos
    if (m._pecas) return m._pecas;
    var out = [];
    (m.pecas || []).forEach(function (p) {
      var f = p[0];
      if (f === 'r') out.push({ aneis: [anelRet(p[1], p[2], p[3], p[4])], b: p[5], t: p[6], c: p[7] });
      else if (f === 'c') out.push({ aneis: [anelCirc(p[1], p[2], p[3], p[7] || 10)], b: p[4], t: p[5], c: p[6] });
      else if (f === 'o') out.push({ aneis: [anelOcto(p[1], p[2], p[3], p[4])], b: p[5], t: p[6], c: p[7] });
      else if (f === 'e') out.push({ aneis: [anelEstrela(p[1], p[2], p[3], p[4], p[5])], b: p[6], t: p[7], c: p[8] });
      else if (f === 'p') out.push({ aneis: p[1].map(fechar), b: p[2], t: p[3], c: p[4] });
      else if (f === 'a') { // anel elíptico [a, x, y, rx, ry, rx interno, ry interno, base, topo, cor, lados, ângulo inicial, ângulo final]
        var n = p[10] || 24, setor = p[11] !== undefined;
        if (!setor) {
          var fora = fechar(anelElipse(p[1], p[2], p[3], p[4], n, 0, 360, 1).slice(0, -1));
          out.push({ aneis: p[5] > 0 ? [fora, fechar(anelElipse(p[1], p[2], p[5], p[6], n, 0, 360, -1).slice(0, -1))] : [fora], b: p[7], t: p[8], c: p[9] });
        } else {
          var arco = anelElipse(p[1], p[2], p[3], p[4], n, p[11], p[12], 1);
          arco = arco.concat(p[5] > 0 ? anelElipse(p[1], p[2], p[5], p[6], n, p[11], p[12], -1) : [[p[1], p[2]]]);
          out.push({ aneis: [fechar(arco)], b: p[7], t: p[8], c: p[9] });
        }
      } else if (f === 'deg') { // pirâmide em degraus: cada degrau é um bloco um pouco menor
        var nd = p[4], h = p[5] / nd, b0 = p[8] || 0;
        for (var i = 0; i < nd; i++) { var l = p[3] * (1 - i / nd); out.push({ aneis: [anelRet(p[1], p[2], l, l)], b: b0 + i * h, t: b0 + (i + 1) * h, c: i % 2 && p[7] ? p[7] : p[6] }); }
      }
    });
    var raio = 0; // alcance da maquete a partir do ponto (para não encavalar com a vizinha)
    out.forEach(function (q) { q.aneis[0].forEach(function (pt) { raio = Math.max(raio, Math.sqrt(pt[0] * pt[0] + pt[1] * pt[1])); }); });
    m._raio = raio; // em unidades (a escala do monumento entra em kmPorUnidade)
    return (m._pecas = out);
  }
  function distanciaKm(a, b) {
    var r = Math.PI / 180, dl = (b.lat - a.lat) * r, dg = (b.lon - a.lon) * r;
    var h = Math.sin(dl / 2) * Math.sin(dl / 2) + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dg / 2) * Math.sin(dg / 2);
    return 12742 * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  /* Mudança 93: abaixo do zoom 2 a maquete fica do mesmo tamanho em km e encolhe junto com o globo (antes ficava do mesmo
     tamanho na tela e, no zoom mínimo, as 7 maravilhas saíam do globo, gigantes). */
  var Z_MAQUETE_FIXA = 2;
  function kmPorUnidade(m, z) { z = Math.max(z, Z_MAQUETE_FIXA); return 40075.016686 * Math.cos(m.lat * Math.PI / 180) / (512 * Math.pow(2, z)) * escalaMonumento(z) * (m.escala || 1); }
  function escurecer(hex, k) {
    var n = parseInt(hex.slice(1), 16);
    return '#' + [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (v) { return ('0' + Math.round(v * k).toString(16)).slice(-2); }).join('');
  }
  function luzDoLugar(m, sol) { // 1 de dia; mais escuro à noite, com crepúsculo entre o sol a −6° e a +4°
    if (!sol) return 1;
    var r = Math.PI / 180;
    var alt = Math.asin(Math.sin(m.lat * r) * Math.sin(sol.lat * r) + Math.cos(m.lat * r) * Math.cos(sol.lat * r) * Math.cos((m.lon - sol.lon) * r)) / r;
    return 0.68 + 0.32 * Math.max(0, Math.min(1, (alt + 6) / 10)); // à noite, ~o mesmo escurecimento da sombra do mapa
  }
  function selecaoDosMonumentos() { // países da seleção e o que está erguido no 3D
    var s = estado.sel;
    if (!s) return { paises: [], estado: null };
    if (s.tipo === 'p') return { paises: [s.id], estado: null };
    if (s.tipo === 'e') return { paises: [], estado: s.id, pais: (D.estadoPorId[s.id] || {}).pais };
    if (s.tipo === 'r') return { paises: Object.keys(regiaoDoPais).filter(function (k) { return regiaoDoPais[k] === s.id; }), estado: null };
    if (s.tipo === 't' || s.tipo === 'n' || s.tipo === 'g') return { paises: paisesDoGrupo(s) || [], estado: null };
    return { paises: [], estado: null };
  }
  function atualizarMonumentos() {
    if (!MAPA_PRONTO || !MON.length || !mapa.getSource('monumentos')) return;
    var z = Math.round(mapa.getZoom() * 20) / 20, agora = performance.now(), sel = selecaoDosMonumentos();
    var sol = NOITE ? posicaoSol(agoraReal()) : null, escuro = temaAtual() === 'escuro', animando = false, lista = [];
    var c = mapa.getCenter(), centro = { lat: c.lat, lon: c.lng }, cv = mapa.getCanvas();
    var alcance = Math.sqrt(cv.clientWidth * cv.clientWidth + cv.clientHeight * cv.clientHeight) * 0.75 * 40075.016686 / (512 * Math.pow(2, z)); // km até a borda da tela, com folga
    var candidatos = [];
    MON.forEach(function (m) {
      pecasDe(m);
      var naSelecao = sel.paises.indexOf(m.pais) >= 0 || sel.pais === m.pais;
      // mudança 88: as 7 maravilhas sempre; as outras referências só com o país (ou um estado dele) selecionado
      var doPaisAberto = estado.sel && (estado.sel.tipo === 'p' || estado.sel.tipo === 'e') && naSelecao;
      var ligado = m.nivel === 'estado' ? sel.estado === m.estado : m.maravilha ? true : (doPaisAberto && z >= ZOOM_MONUMENTOS_SELECAO);
      if (ligado && !(m.nivel === 'estado' || sel.estado === m.estado) && distanciaKm(centro, m) > alcance) ligado = false; // fora da vista
      if (MONUMENTOS && ligado) candidatos.push({ m: m, sel: m.nivel === 'estado' || naSelecao ? 0 : 1 });
    });
    candidatos.sort(function (a, b) { return a.sel - b.sel || (a.m.prio || 5) - (b.m.prio || 5); });
    var aceitos = [];
    candidatos.forEach(function (x) {
      var m = x.m, livre = aceitos.every(function (o) { return distanciaKm(m, o) > (m._raio * kmPorUnidade(m, z) + o._raio * kmPorUnidade(o, z)) * 0.85; });
      if (livre) aceitos.push(m);
    });
    MON.forEach(function (m) {
      if (aceitos.indexOf(m) < 0) { delete monDesde[m.id]; return; }
      if (!monDesde[m.id]) monDesde[m.id] = agora;
      var f = Math.min(1, (agora - monDesde[m.id]) / 450);
      if (f < 1) animando = true;
      var erguido = TRES_D && (sel.estado ? sel.estado === m.estado : sel.paises.indexOf(m.pais) >= 0);
      lista.push({ m: m, cresce: 1 - Math.pow(1 - f, 3), base: erguido ? alturaSelecao(z) : 0, luz: Math.round(luzDoLugar(m, sol) * (escuro ? 0.88 : 1) * 40) / 40 });
    });
    var chave = z + '|' + lista.map(function (x) { return x.m.id + ':' + x.cresce.toFixed(3) + ':' + Math.round(x.base) + ':' + x.luz; }).join(',');
    if (chave !== monChave) {
      monChave = chave;
      var fs = [];
      lista.forEach(function (x) {
        var m = x.m, u = kmPorUnidade(m, z) * 1000; // metros por unidade
        var kx = u / (111320 * Math.cos(m.lat * Math.PI / 180)), ky = u / 110574;
        pecasDe(m).forEach(function (p) {
          fs.push({ type: 'Feature', properties: { m: m.id, cor: x.luz < 1 ? escurecer(p.c, x.luz) : p.c, b: x.base + p.b * u * x.cresce, h: x.base + p.t * u * x.cresce },
            geometry: { type: 'Polygon', coordinates: p.aneis.map(function (a) { return a.map(function (q) { return [m.lon + q[0] * kx, m.lat + q[1] * ky]; }); }) } });
        });
      });
      mapa.getSource('monumentos').setData({ type: 'FeatureCollection', features: fs });
    }
    if (animando) agendarMonumentos();
  }
  function agendarMonumentos() {
    if (!monQuadro) monQuadro = requestAnimationFrame(function () { monQuadro = 0; atualizarMonumentos(); });
  }
  function carregarMonumentos() {
    if (!MONUMENTOS) return;
    fetch('data/monumentos.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : { monumentos: [] }; }).then(function (j) {
      MON = j.monumentos || [];
      MON.forEach(function (m) { MON_POR_ID[m.id] = m; });
      ultimaChaveRotulos = ''; atualizarRotulos();
      atualizarMonumentos();
    }).catch(function () { /* sem monumentos: o resto do mapa segue igual */ });
  }
  function monumentoEm(pt) {
    if (!MON.length || !mapa.getLayer('monumentos')) return null;
    var fs = mapa.queryRenderedFeatures(pt, { layers: ['monumentos'] });
    return fs.length ? MON_POR_ID[fs[0].properties.m] || null : null;
  }
  function textoMonumento(m) {
    if (m.maravilha) return el('div', {}, [el('strong', { text: L(m, 'nome') }), el('br'), L(m, 'lugar'), el('br'), el('span', { class: 'dica', text: t('maravilha') })]);
    return el('div', {}, [el('strong', { text: L(m, 'nome') }), el('br'), L(m, 'lugar')]);
  }

  /* câmera */
  function margemGaveta() { return 0; } // celular: as notícias só abrem pelo botão e cobrem o mapa (mudança 44)
  function folga(extra) { var m = margemGaveta(); return { top: extra, left: extra, right: extra, bottom: extra + m }; }
  /* Mudança 65: a inclinação depende do zoom. Com o globo inteiro na tela (Rússia, América do Norte, regiões no celular),
     inclinar empurrava o globo para baixo e deixava metade da tela vazia; agora a câmera só inclina a partir do zoom de
     país: 0° até o zoom 1,3 e os 40° completos a partir de 2,8 (zoom do MapLibre). */
  var Z_SEM_INCLINAR = 1.3, Z_INCLINACAO_TODA = 2.8;
  function inclinacao(z) {
    if (!TRES_D || !estado.sel) return 0;
    if (z === undefined) z = mapa ? mapa.getZoom() : Z_INCLINACAO_TODA;
    return Math.round(INCLINACAO * Math.max(0, Math.min(1, (z - Z_SEM_INCLINAR) / (Z_INCLINACAO_TODA - Z_SEM_INCLINAR))));
  }
  function voarPara(centro, zoom) {
    if (!mapa) return;
    var z = zoom - DZ, inc = inclinacao(z);
    mapa.flyTo({ center: [centro[1], centro[0]], zoom: z - 0.25 * inc / INCLINACAO, pitch: inc, padding: folga(0), duration: 900 });
  }
  function zoomInicial() { return pequeno() ? 1.12 : 2; } // o globo inteiro ocupa a área do mapa
  function voarInicio() { if (!mapa) return; mapa.flyTo({ center: [15, 22], zoom: zoomInicial(), pitch: 0, padding: folga(0), duration: 900 }); }
  /* Mudança 80: "← Mundo" não volta mais à posição inicial do globo. Fica onde está e só se afasta até o zoom de
     região (o inicial + 1: no celular, mais ou menos um continente na tela), sem inclinação. Mais longe que isso, não mexe. */
  function voarMundo() {
    if (!mapa) return;
    var z = Math.min(mapa.getZoom(), zoomInicial() + 1);
    mapa.easeTo({ center: mapa.getCenter(), zoom: z, pitch: 0, padding: folga(0), duration: 700 });
  }
  function caixa(features) {
    var c = [180, 90, -180, -90];
    var anda = function (co) {
      if (typeof co[0] === 'number') { c[0] = Math.min(c[0], co[0]); c[1] = Math.min(c[1], co[1]); c[2] = Math.max(c[2], co[0]); c[3] = Math.max(c[3], co[1]); }
      else co.forEach(anda);
    };
    features.forEach(function (f) { anda(f.geometry.coordinates); });
    return c[0] > c[2] ? null : [[c[0], c[1]], [c[2], c[3]]];
  }
  /* Mudança 65: só os polígonos a até 3.500 km do centro da região (o ponto do nome), para o enquadramento ignorar
     ultramar (Guiana Francesa, Reunião, Caribe holandês). Sem centro conhecido, fica tudo. */
  function partesPerto(features, centro) {
    if (!centro) return features;
    var alvo = { lat: centro[0], lon: centro[1] }, saida = [];
    features.forEach(function (f) {
      var g = f.geometry, polis = g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates];
      var perto = polis.filter(function (pl) {
        var anel = pl[0], sx = 0, sy = 0;
        anel.forEach(function (q) { sx += q[0]; sy += q[1]; });
        return distanciaKm(alvo, { lat: sy / anel.length, lon: sx / anel.length }) < 3500;
      });
      if (perto.length) saida.push({ type: 'Feature', properties: f.properties, geometry: { type: 'MultiPolygon', coordinates: perto } });
    });
    return saida.length ? saida : features;
  }
  function amplia(b, fr) {
    var dx = (b[1][0] - b[0][0]) * fr, dy = (b[1][1] - b[0][1]) * fr;
    return [[b[0][0] - dx, Math.max(-85, b[0][1] - dy)], [b[1][0] + dx, Math.min(85, b[1][1] + dy)]];
  }
  function voarParaArea(b, zmax) {
    if (!b) return;
    mapa.setPadding({ top: 0, bottom: 0, left: 0, right: 0 }); // a folga do fitBounds soma com a do mapa: zera antes
    var cam = mapa.cameraForBounds(b, { padding: folga(24), maxZoom: zmax - DZ, pitch: 0, bearing: 0 });
    if (!cam) return;
    var inc = inclinacao(cam.zoom); // inclinado, a área ocupa mais altura na tela: afasta um pouco
    mapa.flyTo({ center: cam.center, zoom: cam.zoom - 0.35 * inc / INCLINACAO, pitch: inc, bearing: 0, duration: 900 });
  }
  function enquadrar(tipo, id) {
    if (!MAPA_PRONTO) return;
    if (tipo === 'r') {
      if (VISTAS[id]) voarPara(VISTAS[id][0], VISTAS[id][1] - (pequeno() ? 0.5 : 0));
      else voarParaArea(caixa(partesPerto(G.macros.features.filter(function (f) { return f.properties.r === id; }), ROTULOS_REGIAO[id])), 5);
    } else if (tipo === 't' || tipo === 'n' || tipo === 'g' || tipo === 'b') {
      var pts = focoDoGrupo({ tipo: tipo, id: id }).map(function (k) { var p = D.paises[k]; return p && p.lx !== undefined ? ponto([p.ly, p.lx], {}) : null; }).filter(Boolean);
      if (pts.length) voarParaArea(amplia(caixa(pts), 0.35), 4);
    } else if (tipo === 'e') {
      voarParaArea(amplia(caixa(G.estados.features.filter(function (f) { return f.properties.id === id; })), 0.2), 6);
    } else if (tipo === 'a') {
      voarParaArea(amplia(caixa(featuresDaArea(id)), 0.15), 6);
    } else if (tipo === 'p') {
      if (VISTAS_PAIS[id]) { voarPara(VISTAS_PAIS[id][0], VISTAS_PAIS[id][1]); return; }
      var b = caixa(G.paises.features.filter(function (f) { return f.properties.k === id; }));
      if (b && b[1][0] - b[0][0] < 180) voarParaArea(b, 6);
    }
  }

  /* dica ao passar o mouse e cliques: área > estado > país */
  var dica = null;
  function mostrarDica(pt, conteudo) {
    if (!dica) { dica = el('div', { class: 'dica-mapa', role: 'presentation' }); document.getElementById('mapa').appendChild(dica); }
    dica.textContent = '';
    if (typeof conteudo === 'string') dica.textContent = conteudo; else dica.appendChild(conteudo);
    dica.style.display = 'block';
    dica.style.left = pt.x + 'px'; dica.style.top = (pt.y - 14) + 'px';
  }
  function esconderDica() { if (dica) dica.style.display = 'none'; }
  // O ponto do mouse está em cima do globo? Fora dele (no espaço), o MapLibre devolve o ponto mais
  // próximo da borda, e a dica mostrava o país da borda. Ida e volta (tela -> globo -> tela): em cima
  // do globo o ponto volta ao mesmo lugar; no espaço, volta para a borda.
  function sobreOGlobo(pt) {
    var ll = mapa.unproject(pt); if (!ll) return false;
    var v = mapa.project(ll);
    return Math.abs(v.x - pt.x) <= 2 && Math.abs(v.y - pt.y) <= 2;
  }
  function alvo(pt) {
    var fs = mapa.queryRenderedFeatures(pt, { layers: ['guerra', 'disputa', 'estados', 'paises'] });
    var ordem = { guerra: 0, disputa: 1, estados: 2, paises: 3 };
    fs.sort(function (a, b) { return ordem[a.layer.id] - ordem[b.layer.id]; });
    for (var i = 0; i < fs.length; i++) {
      var f = fs[i];
      if ((f.layer.id === 'guerra' || f.layer.id === 'disputa') && D.areaPorId[f.properties.a]) return { tipo: 'a', f: f };
      if (f.layer.id === 'guerra' && f.properties.g && D.confPorId && D.confPorId[f.properties.g]) return { tipo: 'g', f: f }; // mudança 82
      if (f.layer.id === 'estados' && f.properties.id) return { tipo: 'e', f: f };
      if (f.layer.id === 'paises' && f.properties.r) return { tipo: 'p', f: f };
    }
    return null;
  }
  function marcarHover(x) {
    var pais = x && x.tipo === 'p' && estado.modo === 'paises' ? x.f.properties.k : '';
    var area = x && x.tipo === 'a' ? x.f.properties.a : '';
    var est = x && x.tipo === 'e' ? x.f.properties.id : '';
    if (pais !== hover.pais) { hover.pais = pais; mapa.setFilter('hover-pais', ['==', ['get', 'k'], pais]); }
    if (area !== hover.area) { hover.area = area; mapa.setFilter('hover-area-d', ['==', ['get', 'a'], area]); mapa.setFilter('hover-area-g', ['==', ['get', 'a'], area]); }
    if (est !== hover.estado) { hover.estado = est; mapa.setFilter('hover-estado', ['==', ['get', 'id'], est]); }
  }
  function textoDica(x) {
    if (x.tipo === 'g') return el('div', {}, [el('strong', { text: L(x.f.properties, 'nome') }), el('br'), el('span', { class: 'dica', text: t('zonaAprox') })]);
    if (x.tipo === 'a') {
      var a = D.areaPorId[x.f.properties.a];
      return el('div', {}, [el('strong', { text: nomeArea(a) }), el('br'), campoArea(a, 'quem') || '', el('br'), el('span', { class: 'dica', text: t('dicaArea') })]);
    }
    if (x.tipo === 'e') return x.f.properties.nome + ' · ' + t('noticiasLocais')(itensDoEstado(x.f.properties.id).length);
    return rotuloHover(x.f);
  }

  /* Mudança 53: o globo é o único mapa. Sem WebGL (navegador antigo ou com a placa de vídeo bloqueada), não há globo,
     mas o resto funciona: aviso no lugar do mapa e notícias pelos menus. */
  function temWebGL() {
    try { var c = document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); }
    catch (e) { return false; }
  }
  function semGlobo() {
    var a = document.getElementById('sem-globo'); if (!a) return;
    a.textContent = ''; a.hidden = false;
    a.appendChild(el('p', { class: 'titulo', text: t('semGloboTitulo') }));
    a.appendChild(el('p', { text: t('semGloboTexto') }));
  }
  function montarMapa() {
    D.itens.length; // (os dados já foram lidos)
    if (!temWebGL()) { semGlobo(); return; }
    G.paises.features.forEach(function (f) { if (f.properties.k) regiaoDoPais[f.properties.k] = f.properties.r || null; });
    mapa = new maplibregl.Map({
      container: 'mapa', style: estiloDoMapa(), center: [15, 22], zoom: zoomInicial(),
      minZoom: 0, maxZoom: 7, attributionControl: false, dragRotate: false, pitchWithRotate: false, maxPitch: 60,
      renderWorldCopies: true, fadeDuration: 150
    });
    mapa.touchZoomRotate.disableRotation();
    mapa.setPadding(folga(0)); // no celular, o globo fica no espaço acima da gaveta do painel
    mapa.keyboard.disableRotation();
    mapa.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left');
    mapa.on('styleimagemissing', function () { criarHachura(); });
    mapa.on('load', function () {
      MAPA_PRONTO = true;
      criarHachura();
      aplicarModo3D();
      if (NOITE) { atualizarNoite(); sincronizarRelogio().then(atualizarNoite); setInterval(atualizarNoite, 60000); }
      ultimaChaveRotulos = '';
      restyle();
      if (estado.sel) enquadrar(estado.sel.tipo, estado.sel.id);
      carregarMonumentos();
    });
    mapa.on('move', agendarMonumentos); // zoom e arrasto: entram os monumentos que chegam à vista
    mapa.on('mousemove', function (e) {
      if (!sobreOGlobo(e.point)) { mapa.getCanvas().style.cursor = ''; marcarHover(null); esconderDica(); return; }
      var pe = pontoEstrEm(e.point);
      if (pe) { mapa.getCanvas().style.cursor = pe.g ? 'pointer' : ''; marcarHover(null); mostrarDica(e.point, textoPontoEstr(pe)); return; }
      var lin = linhaEm(e.point);
      if (lin) { mapa.getCanvas().style.cursor = 'pointer'; marcarHover(null); mostrarDica(e.point, L(lin, 'nome')); return; }
      var evm = eventoEm(e.point);
      if (evm) { mapa.getCanvas().style.cursor = 'pointer'; marcarHover(null); mostrarDica(e.point, textoEvento(evm)); return; }
      var mon = monumentoEm(e.point);
      if (mon) { mapa.getCanvas().style.cursor = 'pointer'; marcarHover(null); mostrarDica(e.point, textoMonumento(mon)); return; }
      var x = alvo(e.point);
      mapa.getCanvas().style.cursor = x ? 'pointer' : '';
      marcarHover(x);
      var txt = x ? textoDica(x) : null;
      if (txt) mostrarDica(e.point, txt); else esconderDica();
    });
    mapa.on('mouseout', function () { esconderDica(); marcarHover(null); });
    mapa.on('movestart', esconderDica);
    mapa.on('click', function (e) {
      esconderDica();
      if (!sobreOGlobo(e.point)) return; // clique no espaço não seleciona nada
      var pec = pontoEstrEm(e.point); // ponto estratégico: mostra a situação; com conflito ligado, abre o conflito
      if (pec) { if (pec.g && D.confPorId[pec.g]) selecionar({ tipo: 'g', id: pec.g }, true); else mostrarDica(e.point, textoPontoEstr(pec)); return; }
      var lic = linhaEm(e.point); // linha de ataque ou de apoio: abre o conflito
      if (lic && D.confPorId[lic.g]) { selecionar({ tipo: 'g', id: lic.g }, true); return; }
      var evc = eventoEm(e.point); // ponto de evento: abre o país (o painel lista os ataques noticiados)
      if (evc && D.paises[evc.pais]) { selecionar({ tipo: 'p', id: evc.pais }, false); return; }
      var mon = monumentoEm(e.point); // monumento: abre o estado (ou o país) onde ele fica
      if (mon) { selecionar(mon.estado && D.estadoPorId[mon.estado] ? { tipo: 'e', id: mon.estado } : { tipo: 'p', id: mon.pais }, false); return; }
      var x = alvo(e.point); if (!x) return;
      if (x.tipo === 'a') selecionar({ tipo: 'a', id: x.f.properties.a }, mapa.getZoom() + DZ < 4);
      else if (x.tipo === 'g') selecionar({ tipo: 'g', id: x.f.properties.g }, true);
      else if (x.tipo === 'e') selecionar({ tipo: 'e', id: x.f.properties.id }, false);
      else if (estado.modo === 'regioes') selecionar({ tipo: 'r', id: x.f.properties.r }, true);
      else selecionar({ tipo: 'p', id: x.f.properties.k }, false);
    });
    mapa.on('zoomend', function () {
      var m = mapa.getZoom() + DZ >= LIMIAR_PAISES ? 'paises' : 'regioes';
      if (m !== modoAuto) { modoAuto = m; if (estado.modo !== m) { estado.modo = m; atualizarModo(); restyle(); } }
    });
  }

