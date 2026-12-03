/* Raccoon Mundi · Mapa geopolítico
 * Site estático: lê os arquivos de site/data e site/geo e monta o mapa com Leaflet.
 * Dois níveis de clique (macrorregião e país), temas em foco, botão EN/PT e links próprios (#r=, #p=, #t=).
 */
(function () {
  'use strict';

  var T = {
    en: {
      mapa: 'MAP', titulo: 'The world through its local press', irPara: 'Go to', escolha: 'Go to…', filtroRegiao: 'Region', filtroPais: 'Country', escolhaRegiao: 'Region…', escolhaPais: 'Country…', filtroEstado: 'State', escolhaEstado: 'State…',
      filtroArea: 'Conflicts', escolhaArea: 'Conflicts…', grupoGuerras: 'Wars', grupoConflitos: 'Armed conflicts', grupoTensoes: 'Tensions', grupoDisputas: 'Territorial disputes',
      tipoConf: { guerra: 'War', conflito: 'Armed conflict', tensao: 'Tension' }, papeis: 'Countries and their role', noticiasConflito: 'News about the conflict',
      semNoticiasConflito: function (h) { return 'No news about this conflict in the last ' + h + ' h.'; }, verConflito: 'See the conflict', verOcupada: 'See the occupied area',
      regioes: 'Regions', paises: 'Countries', mundo: 'World', regiao: 'Region', pais: 'Country',
      tema: 'In focus', emFoco: 'IN FOCUS', emFocoConflitos: 'IN FOCUS · CONFLICTS', emFocoAliancas: 'IN FOCUS · ALLIANCES', maravilha: 'One of the New Seven Wonders of the World', focoAriaAliancas: 'Most-covered stories about alliances and blocs', noticiasBloco: 'News that cite the bloc', semNoticiasBloco: function (h) { return 'No news citing the bloc in the last ' + h + ' h.'; }, agoraRotulo: 'NOW · being verified', agoraConfirmado: 'NOW · confirmed', alertaConfirmadoAviso: function (n, por) { return (por === 'locais' ? 'Confirmed: reference outlets and local or neighbouring press from more than one country have reported it. ' : por === 'agencia_e_locais' ? 'Confirmed: a news agency (AP, Reuters or AFP) and local or neighbouring press have reported it. ' : 'Confirmed: AP, Reuters and AFP have all reported it. ') + n + ' outlets so far; the rest only add up.'; }, legAtaqueLinha: 'Long-range attack', legPontos: 'Strategic passage:', sitPonto: { aberto: 'open', ameacado: 'threatened', restrito: 'restricted', fechado: 'closed' }, fontePontos: function (d) { return 'UKMTO, Lloyd\'s List and news reports · ' + d; }, legApoioLinha: 'Military support', legZonaCombate: 'Combat zone (approximate)', zonaAprox: 'Approximate area · click to open the conflict', ataquesPais: 'Attacks reported (last 12 h)', legEvento: 'Attack reported (last 12 h; pulses in the first 3 h)', legAlerta: 'Attacked now (being verified)', eventoMeta: function (n, q) { return n + ' outlets · ' + q; }, eventoDica: 'Click to open the country', alertaAviso: 'Attacked now: reported by news agencies in the last few hours. The map classification only changes after the review.', fonteEventos: 'Points: GDELT (news from around the world with a location), 3+ outlets from 2+ countries.', focoAriaConflitos: 'Most-covered stories about wars and armed conflicts', focoConflito: 'Conflict', ultimas: 'Latest from the local press',
      focoAria: 'Most-covered world stories', focoTipo: 'Story in focus', posFoco: function (i, n) { return i + ' of ' + n; },
      veiculosCurto: function (v) { return v === 1 ? '1 outlet' : v + ' outlets'; },
      repercussao: function (v, p) { return (v === 1 ? '1 outlet' : v + ' outlets') + ' in ' + (p === 1 ? '1 country' : p + ' countries'); },
      comoCadaPais: "How each country's press covered it", focoSumiu: 'This story is no longer in the selected period.',
      focoDica: 'Same story, grouped from the local press of different countries. The more countries and outlets, the higher it ranks.',
      noticias: function (n) { return n === 1 ? '1 story' : num(n) + ' stories'; },
      dePaises: function (m) { return m === 1 ? 'from 1 country' : 'from ' + m + ' countries'; },
      periodo: function (h) { return 'last ' + h + ' h'; },
      voltar: function (nome) { return '← ' + nome; },
      paisesDaRegiao: 'Countries', regioesMaisAtivas: 'Most active regions', destaques: 'Latest stories',
      destaquesMundo: 'Global geopolitics', nivel1: 'The country and the world', nivel2: 'At home', abaExterior: 'Abroad', abaDentro: 'At home', abaDentroRegiao: 'In the region', abasNoticias: 'Country news',
      estado: 'State', estadosLocais: 'States · local news', estadosIrPara: function (p) { return 'States of ' + p; },
      noticiasLocais: function (n) { return n === 1 ? '1 local story' : num(n) + ' local stories'; },
      dicaEstado: 'Local news, in the original language, with no geopolitics filter.',
      semLocais: function (h) { return 'No local stories from this state in the last ' + h + ' h.'; },
      nivelMundoDica: 'Stories that involve more than one country.',
      semNoticias: 'No stories from the local press in this period.',
      semColeta: 'This country is not collected yet in the test phase.',
      semFonte: 'GDELT has no source code for this territory.',
      ver: 'No separate collection for this territory. See ',
      abrir: 'Open story ↗', estatal: 'State media', exilio: 'Media in exile', exterior: 'Abroad', sobrePaises: 'About', original: 'Original',
      atualizado: function (t) { return 'Updated ' + t + ' (Brasília time).'; },
      aindaNao: 'The first collection has not run yet.',
      teste: function (n) { return 'Test phase: ' + n + ' countries collected.'; },
      aviso: 'Automatic collection (GDELT), not checked item by item. Headlines are machine-translated.',
      avisoFontes: 'Only well-known outlets from each country, from a reviewed list. Automatic collection (GDELT), not checked item by item. Headlines are machine-translated.',
      fronteiras: 'Borders: Natural Earth (de facto status); disputed areas are hatched.',
      creditos: 'Map: Raccoon Mundi, with data from ', creditosE: ' and ',
      relogioDia: 'Day and night now', relogioHora: function (h) { return h + ' Brasília time'; },
      legTitulo: 'Geopolitical stories, last 24 h', menos: 'fewer', mais: 'more',
      corPor: 'Color by', corPaises: 'World', corConflitos: 'Conflicts', corAliancas: 'Alliances', filtroAlianca: 'Alliances and blocs', escolhaAlianca: 'Alliance…', tipoAlianca: 'Alliance or bloc', membrosBloco: function (n) { return n + ' members'; }, legContornoBloco: 'Outline: second alliance of the country', dicaFiltroAlianca: 'Pick an alliance in the filter at the top to see only it.', fonteAliancasGeral: function (d) { return 'NATO, news agencies and the blocs\' own sites · updated ' + d; }, legAliancas: 'Alliances and blocs', legMembro: 'Member', legParcial: 'Partner or suspended', parcialCurto: 'partner or suspended', blocosPais: 'Alliances and blocs: ', fonteAliancas: function (f, d) { return 'Source: ' + f + ' · updated ' + d; }, corNoticias: 'News',
      sit: { guerra: 'At war on its territory', conflito: 'Armed conflict on its territory', fora: 'At war abroad', atingido: 'Hit as a third party', tensao: 'Tension, no fighting', nenhum: 'No conflict' },
      legConflitos: 'Conflict status', situacaoPais: 'Conflict status', desde: 'since', mortos26: function (n) { return n.toLocaleString('en-US') + ' killed in 2026 (to 31 Oct)'; },
      fonteConf: function (d) { return 'Raccoon Mundi classification based on UCDP, ACLED and Crisis Group, reviewed weekly. Updated ' + d + '.'; },
      foraDica: 'outline only', terceiroDica: 'e.g. US bases hit in the Gulf', corVolume: 'Volume', corTom: 'Tone', legTituloTom: 'Tone of the coverage, last 24 h',
      tomMenos: 'more negative', tomMais: 'less negative', tomMedio: function (v) { return 'tone ' + v; },
      tomPainel: function (v) { return 'Average tone of the coverage (24 h): ' + v + ' (GDELT scale, negative = more negative wording).'; },
      legSem: 'No stories', legSemColeta: 'Not collected yet', legDisputa: 'Disputed area (Natural Earth)',
      legOcupado: function (d) { return 'Military occupation (DeepStateMap, ' + d + ')'; }, legContestado: 'Contested zone', legClique: 'Click a hatched area for its news',
      areaGuerra: 'War zone', areaDisputa: 'Disputed area', areasDoPais: 'Wars and disputes', areasIrPara: 'Wars and disputes',
      paisesEnvolvidos: 'Countries involved', noticiasArea: 'News about the area', verArea: 'See the occupied area',
      semNoticiasArea: function (h) { return 'No stories about this area in the last ' + h + ' h from the countries collected so far.'; },
      ocupadoKm: function (km, pct) { return km + ' km² occupied (' + pct + ' of Ukraine)'; },
      contestadoKm: function (km) { return km + ' km² contested (grey zone)'; },
      variacao: function (v, d) { return (v > 0 ? '+' : v < 0 ? '−' : '±') + num(Math.abs(v)) + ' km² occupied since ' + d; },
      fonteGuerra: function (d) { return 'DeepStateMap, ' + d + '. Includes Crimea and the parts of Donetsk and Luhansk occupied since 2014.'; },
      dicaArea: 'click for news', quemDisputa: 'Disputed by', emGuerra: 'At war', quemControla: 'Who controls it', porque: 'Why',
      disputasDoPais: 'Territorial disputes involving this country',
      ocupacaoUA: function (d) { return 'Part of the territory is under Russian military occupation, according to DeepStateMap (Ukrainian front-line mapping project) on ' + d + '.'; },
      creditoGuerra: 'Occupied areas: ',
      agora: 'just now', ha: function (n, u) { return n + ' ' + u + ' ago'; }, u: { m: 'min', h: 'h', d: 'd' },
      erro: 'Could not load the map data. Try reloading the page.', expandir: 'Expand panel', legenda: 'Legend', modoEscuro: 'Dark mode',
      semGloboTitulo: 'The 3D globe could not open in this browser.', semGloboTexto: 'The news is all still here: pick a region or a country in the menus at the top. On the phone, tap “News”.',
      noticiasBotao: 'News', voltarMundo: '← World', fecharNoticias: 'Map ✕', creditoTraducao: 'Machine translation: ',
      abrirNoticias: function (n) { return 'Open the news (' + n + ')'; }
    },
    pt: {
      mapa: 'MAPA', titulo: 'O mundo pela imprensa local', irPara: 'Ir para', escolha: 'Ir para…', filtroRegiao: 'Região', filtroPais: 'País', escolhaRegiao: 'Região…', escolhaPais: 'País…', filtroEstado: 'Estado', escolhaEstado: 'Estado…',
      filtroArea: 'Conflitos', escolhaArea: 'Conflitos…', grupoGuerras: 'Guerras', grupoConflitos: 'Conflitos armados', grupoTensoes: 'Tensões', grupoDisputas: 'Disputas territoriais',
      tipoConf: { guerra: 'Guerra', conflito: 'Conflito armado', tensao: 'Tensão' }, papeis: 'Países e o papel de cada um', noticiasConflito: 'Notícias sobre o conflito',
      semNoticiasConflito: function (h) { return 'Sem notícias sobre este conflito nas últimas ' + h + ' h.'; }, verConflito: 'Ver o conflito', verOcupada: 'Ver a área ocupada',
      regioes: 'Regiões', paises: 'Países', mundo: 'Mundo', regiao: 'Região', pais: 'País',
      tema: 'Em foco', emFoco: 'EM FOCO', emFocoConflitos: 'EM FOCO · CONFLITOS', emFocoAliancas: 'EM FOCO · ALIANÇAS', maravilha: 'Uma das 7 maravilhas do mundo moderno', focoAriaAliancas: 'Notícias mais repercutidas sobre alianças e blocos', noticiasBloco: 'Notícias que citam o bloco', semNoticiasBloco: function (h) { return 'Nenhuma notícia citando o bloco nas últimas ' + h + ' h.'; }, agoraRotulo: 'AGORA · em apuração', agoraConfirmado: 'AGORA · confirmado', alertaConfirmadoAviso: function (n, por) { return (por === 'locais' ? 'Confirmado: veículos de referência e a imprensa local ou vizinha de mais de um país noticiaram. ' : por === 'agencia_e_locais' ? 'Confirmado: uma agência (AP, Reuters ou AFP) e a imprensa local ou vizinha noticiaram. ' : 'Confirmado: AP, Reuters e AFP noticiaram. ') + n + ' veículos até agora; os outros só somam.'; }, legAtaqueLinha: 'Ataque à distância', legPontos: 'Passagem estratégica:', sitPonto: { aberto: 'aberto', ameacado: 'ameaçado', restrito: 'restrito', fechado: 'fechado' }, fontePontos: function (d) { return 'UKMTO, Lloyd\'s List e noticiário · ' + d; }, legApoioLinha: 'Apoio militar', legZonaCombate: 'Zona de combate (aproximada)', zonaAprox: 'Área aproximada · clique para abrir o conflito', ataquesPais: 'Ataques noticiados (últimas 12 h)', legEvento: 'Ataque noticiado (últimas 12 h; pulsa nas 3 primeiras)', legAlerta: 'Atacado agora (em apuração)', eventoMeta: function (n, q) { return n + ' veículos · ' + q; }, eventoDica: 'Clique para abrir o país', alertaAviso: 'Atacado agora: noticiado por agências nas últimas horas. A classificação do mapa só muda depois da revisão.', fonteEventos: 'Pontos: GDELT (notícias do mundo todo com local), 3+ veículos de 2+ países.', focoAriaConflitos: 'Notícias mais repercutidas sobre guerras e conflitos armados', focoConflito: 'Conflito', ultimas: 'O mais recente da imprensa local',
      focoAria: 'Notícias do mundo mais repercutidas', focoTipo: 'Notícia em foco', posFoco: function (i, n) { return i + ' de ' + n; },
      veiculosCurto: function (v) { return v === 1 ? '1 veículo' : v + ' veículos'; },
      repercussao: function (v, p) { return (v === 1 ? '1 veículo' : v + ' veículos') + ' em ' + (p === 1 ? '1 país' : p + ' países'); },
      comoCadaPais: 'Como a imprensa de cada país noticiou', focoSumiu: 'Esta notícia saiu do período escolhido.',
      focoDica: 'A mesma história, juntada da imprensa local de vários países. Quanto mais países e veículos, mais alto fica.',
      noticias: function (n) { return n === 1 ? '1 notícia' : num(n) + ' notícias'; },
      dePaises: function (m) { return m === 1 ? 'de 1 país' : 'de ' + m + ' países'; },
      periodo: function (h) { return 'últimas ' + h + ' h'; },
      voltar: function (nome) { return '← ' + nome; },
      paisesDaRegiao: 'Países', regioesMaisAtivas: 'Regiões mais ativas', destaques: 'Notícias recentes',
      destaquesMundo: 'Geopolítica global', nivel1: 'O país e o mundo', nivel2: 'Dentro do país', abaExterior: 'Exterior', abaDentro: 'Dentro do país', abaDentroRegiao: 'Dentro da região', abasNoticias: 'Notícias do país',
      estado: 'Estado', estadosLocais: 'Estados · notícias locais', estadosIrPara: function (p) { return 'Estados: ' + p; },
      noticiasLocais: function (n) { return n === 1 ? '1 notícia local' : num(n) + ' notícias locais'; },
      dicaEstado: 'Notícias locais, no idioma original, sem filtro geopolítico.',
      semLocais: function (h) { return 'Nenhuma notícia local deste estado nas últimas ' + h + ' h.'; },
      nivelMundoDica: 'Notícias que envolvem mais de um país.',
      semNoticias: 'Nenhuma notícia da imprensa local neste período.',
      semColeta: 'Este país ainda não é coletado na fase de teste.',
      semFonte: 'O GDELT não tem código de fonte para este território.',
      ver: 'Território sem coleta própria. Veja ',
      abrir: 'Abrir matéria ↗', estatal: 'Mídia estatal', exilio: 'Mídia no exílio', exterior: 'Exterior', sobrePaises: 'Sobre', original: 'Original',
      atualizado: function (t) { return 'Atualizado em ' + t + ' (horário de Brasília).'; },
      aindaNao: 'A primeira coleta ainda não rodou.',
      teste: function (n) { return 'Fase de teste: ' + n + ' países coletados.'; },
      aviso: 'Coleta automática da imprensa local (GDELT), sem checagem item a item. Títulos com tradução automática.',
      avisoFontes: 'Só veículos conhecidos de cada país, de uma lista revisada. Coleta automática (GDELT), sem checagem item a item. Títulos com tradução automática.',
      fronteiras: 'Fronteiras: Natural Earth (situação de fato); áreas disputadas hachuradas.',
      creditos: 'Mapa: Raccoon Mundi, com dados do ', creditosE: ' e do ',
      relogioDia: 'Dia e noite agora', relogioHora: function (h) { return h + ' em Brasília'; },
      legTitulo: 'Notícias geopolíticas, últimas 24 h', menos: 'menos', mais: 'mais',
      corPor: 'Cor por', corPaises: 'Mundo', corConflitos: 'Conflitos', corAliancas: 'Alianças', filtroAlianca: 'Alianças e blocos', escolhaAlianca: 'Aliança…', tipoAlianca: 'Aliança ou bloco', membrosBloco: function (n) { return n + ' membros'; }, legContornoBloco: 'Contorno: segunda aliança do país', dicaFiltroAlianca: 'Escolha uma aliança no filtro do topo para ver só ela.', fonteAliancasGeral: function (d) { return 'OTAN, agências e sites dos blocos · atualizado em ' + d; }, legAliancas: 'Alianças e blocos', legMembro: 'Membro', legParcial: 'Parceiro ou suspenso', parcialCurto: 'parceiro ou suspenso', blocosPais: 'Alianças e blocos: ', fonteAliancas: function (f, d) { return 'Fonte: ' + f + ' · atualizado em ' + d; }, corNoticias: 'Notícias',
      sit: { guerra: 'Em guerra no território', conflito: 'Conflito armado no território', fora: 'Em guerra fora do território', atingido: 'Terceiro atingido', tensao: 'Tensão, sem combate', nenhum: 'Sem conflito' },
      legConflitos: 'Situação de conflito', situacaoPais: 'Situação de conflito', desde: 'desde', mortos26: function (n) { return n.toLocaleString('pt-BR') + ' mortos em 2026 (até 31/10)'; },
      fonteConf: function (d) { return 'Classificação do Raccoon Mundi com base em UCDP, ACLED e Crisis Group, revista toda semana. Atualizada em ' + d + '.'; },
      foraDica: 'só contorno', terceiroDica: 'ex.: bases dos EUA atingidas no Golfo', corVolume: 'Quantidade', corTom: 'Tom', legTituloTom: 'Tom da cobertura, últimas 24 h',
      tomMenos: 'mais negativo', tomMais: 'menos negativo', tomMedio: function (v) { return 'tom ' + v; },
      tomPainel: function (v) { return 'Tom médio da cobertura (24 h): ' + v + ' (escala do GDELT; negativo = linguagem mais negativa).'; },
      legSem: 'Sem notícias', legSemColeta: 'Ainda sem coleta', legDisputa: 'Área disputada (Natural Earth)',
      legOcupado: function (d) { return 'Ocupação militar (DeepStateMap, ' + d + ')'; }, legContestado: 'Zona contestada', legClique: 'Clique numa área hachurada para ver as notícias',
      areaGuerra: 'Área em guerra', areaDisputa: 'Área disputada', areasDoPais: 'Guerras e disputas', areasIrPara: 'Guerras e disputas',
      paisesEnvolvidos: 'Países envolvidos', noticiasArea: 'Notícias sobre a área', verArea: 'Ver a área ocupada',
      semNoticiasArea: function (h) { return 'Nenhuma notícia sobre a área nas últimas ' + h + ' h, entre os países coletados até agora.'; },
      ocupadoKm: function (km, pct) { return km + ' km² ocupados (' + pct + ' da Ucrânia)'; },
      contestadoKm: function (km) { return km + ' km² em zona contestada'; },
      variacao: function (v, d) { return (v > 0 ? '+' : v < 0 ? '−' : '±') + num(Math.abs(v)) + ' km² ocupados desde ' + d; },
      fonteGuerra: function (d) { return 'DeepStateMap, ' + d + '. Inclui a Crimeia e as partes de Donetsk e Luhansk ocupadas desde 2014.'; },
      dicaArea: 'clique para ver as notícias', quemDisputa: 'Quem disputa', emGuerra: 'Em guerra', quemControla: 'Quem controla hoje', porque: 'Por quê',
      disputasDoPais: 'Disputas territoriais envolvendo o país',
      ocupacaoUA: function (d) { return 'Parte do território está sob ocupação militar russa, segundo o DeepStateMap (projeto ucraniano de mapeamento da linha de frente) em ' + d + '.'; },
      creditoGuerra: 'Áreas ocupadas: ',
      agora: 'agora', ha: function (n, u) { return 'há ' + n + ' ' + u; }, u: { m: 'min', h: 'h', d: 'd' },
      erro: 'Não foi possível carregar os dados do mapa. Tente recarregar a página.', expandir: 'Expandir painel', legenda: 'Legenda', modoEscuro: 'Modo escuro',
      semGloboTitulo: 'Este navegador não conseguiu abrir o globo em 3D.', semGloboTexto: 'As notícias continuam todas aqui: escolha uma região ou um país nos menus do topo. No celular, toque em “Notícias”.',
      noticiasBotao: 'Notícias', voltarMundo: '← Mundo', fecharNoticias: 'Mapa ✕', creditoTraducao: 'Tradução automática: ',
      abrirNoticias: function (n) { return 'Abrir as notícias (' + n + ')'; }
    },
    es: {
      mapa: 'MAPA', titulo: 'El mundo a través de su prensa local', irPara: 'Ir a', escolha: 'Ir a…', filtroRegiao: 'Región', filtroPais: 'País', escolhaRegiao: 'Región…', escolhaPais: 'País…', filtroEstado: 'Estado', escolhaEstado: 'Estado…',
      filtroArea: 'Conflictos', escolhaArea: 'Conflictos…', grupoGuerras: 'Guerras', grupoConflitos: 'Conflictos armados', grupoTensoes: 'Tensiones', grupoDisputas: 'Disputas territoriales',
      tipoConf: { guerra: 'Guerra', conflito: 'Conflicto armado', tensao: 'Tensión' }, papeis: 'Países y el papel de cada uno', noticiasConflito: 'Noticias sobre el conflicto',
      semNoticiasConflito: function (h) { return 'Sin noticias sobre este conflicto en las últimas ' + h + ' h.'; }, verConflito: 'Ver el conflicto', verOcupada: 'Ver el área ocupada',
      regioes: 'Regiones', paises: 'Países', mundo: 'Mundo', regiao: 'Región', pais: 'País',
      tema: 'En foco', emFoco: 'EN FOCO', emFocoConflitos: 'EN FOCO · CONFLICTOS', emFocoAliancas: 'EN FOCO · ALIANZAS', maravilha: 'Una de las 7 maravillas del mundo moderno', focoAriaAliancas: 'Noticias más difundidas sobre alianzas y bloques', noticiasBloco: 'Noticias que citan el bloque', semNoticiasBloco: function (h) { return 'Ninguna noticia que cite el bloque en las últimas ' + h + ' h.'; }, agoraRotulo: 'AHORA · en verificación', agoraConfirmado: 'AHORA · confirmado', alertaConfirmadoAviso: function (n, por) { return (por === 'locais' ? 'Confirmado: medios de referencia y la prensa local o vecina de más de un país lo reportaron. ' : por === 'agencia_e_locais' ? 'Confirmado: una agencia (AP, Reuters o AFP) y la prensa local o vecina lo reportaron. ' : 'Confirmado: AP, Reuters y AFP lo reportaron. ') + n + ' medios hasta ahora; los demás solo suman.'; }, legAtaqueLinha: 'Ataque a distancia', legPontos: 'Paso estratégico:', sitPonto: { aberto: 'abierto', ameacado: 'amenazado', restrito: 'restringido', fechado: 'cerrado' }, fontePontos: function (d) { return 'UKMTO, Lloyd\'s List y noticias · ' + d; }, legApoioLinha: 'Apoyo militar', legZonaCombate: 'Zona de combate (aproximada)', zonaAprox: 'Área aproximada · haz clic para abrir el conflicto', ataquesPais: 'Ataques reportados (últimas 12 h)', legEvento: 'Ataque reportado (últimas 12 h; late en las 3 primeras)', legAlerta: 'Atacado ahora (en verificación)', eventoMeta: function (n, q) { return n + ' medios · ' + q; }, eventoDica: 'Haz clic para abrir el país', alertaAviso: 'Atacado ahora: reportado por agencias en las últimas horas. La clasificación del mapa solo cambia después de la revisión.', fonteEventos: 'Puntos: GDELT (noticias de todo el mundo con lugar), 3+ medios de 2+ países.', focoAriaConflitos: 'Noticias más difundidas sobre guerras y conflictos armados', focoConflito: 'Conflicto', ultimas: 'Lo más reciente de la prensa local',
      focoAria: 'Noticias del mundo más difundidas', focoTipo: 'Noticia en foco', posFoco: function (i, n) { return i + ' de ' + n; },
      veiculosCurto: function (v) { return v === 1 ? '1 medio' : v + ' medios'; },
      repercussao: function (v, p) { return (v === 1 ? '1 medio' : v + ' medios') + ' en ' + (p === 1 ? '1 país' : p + ' países'); },
      comoCadaPais: 'Cómo informó la prensa de cada país', focoSumiu: 'Esta noticia ya no está en el período elegido.',
      focoDica: 'La misma historia, reunida de la prensa local de varios países. Cuantos más países y medios, más arriba aparece.',
      noticias: function (n) { return n === 1 ? '1 noticia' : num(n) + ' noticias'; },
      dePaises: function (m) { return m === 1 ? 'de 1 país' : 'de ' + m + ' países'; },
      periodo: function (h) { return 'últimas ' + h + ' h'; },
      voltar: function (nome) { return '← ' + nome; },
      paisesDaRegiao: 'Países', regioesMaisAtivas: 'Regiones más activas', destaques: 'Noticias recientes',
      destaquesMundo: 'Geopolítica global', nivel1: 'El país y el mundo', nivel2: 'Dentro del país', abaExterior: 'Exterior', abaDentro: 'Dentro del país', abaDentroRegiao: 'Dentro de la región', abasNoticias: 'Noticias del país',
      estado: 'Estado', estadosLocais: 'Estados · noticias locales', estadosIrPara: function (p) { return 'Estados: ' + p; },
      noticiasLocais: function (n) { return n === 1 ? '1 noticia local' : num(n) + ' noticias locales'; },
      dicaEstado: 'Noticias locales, en el idioma original, sin filtro geopolítico.',
      semLocais: function (h) { return 'Ninguna noticia local de este estado en las últimas ' + h + ' h.'; },
      nivelMundoDica: 'Noticias que involucran a más de un país.',
      semNoticias: 'Ninguna noticia de la prensa local en este período.',
      semColeta: 'Este país todavía no se recopila en la fase de prueba.',
      semFonte: 'El GDELT no tiene código de fuente para este territorio.',
      ver: 'Territorio sin recopilación propia. Vea ',
      abrir: 'Abrir la nota ↗', estatal: 'Medio estatal', exilio: 'Medio en el exilio', exterior: 'Exterior', sobrePaises: 'Sobre', original: 'Original',
      atualizado: function (t) { return 'Actualizado el ' + t + ' (hora de Brasilia).'; },
      aindaNao: 'La primera recopilación todavía no se hizo.',
      teste: function (n) { return 'Fase de prueba: ' + n + ' países recopilados.'; },
      aviso: 'Recopilación automática de la prensa local (GDELT), sin verificación nota por nota. Títulos con traducción automática.',
      avisoFontes: 'Solo medios conocidos de cada país, de una lista revisada. Recopilación automática (GDELT), sin verificación nota por nota. Títulos con traducción automática.',
      fronteiras: 'Fronteras: Natural Earth (situación de hecho); áreas en disputa rayadas.',
      creditos: 'Mapa: Raccoon Mundi, con datos de ', creditosE: ' y del ',
      relogioDia: 'Día y noche ahora', relogioHora: function (h) { return h + ' en Brasilia'; },
      legTitulo: 'Noticias geopolíticas, últimas 24 h', menos: 'menos', mais: 'más',
      corPor: 'Color por', corPaises: 'Mundo', corConflitos: 'Conflictos', corAliancas: 'Alianzas', filtroAlianca: 'Alianzas y bloques', escolhaAlianca: 'Alianza…', tipoAlianca: 'Alianza o bloque', membrosBloco: function (n) { return n + ' miembros'; }, legContornoBloco: 'Contorno: segunda alianza del país', dicaFiltroAlianca: 'Elige una alianza en el filtro de arriba para ver solo esa.', fonteAliancasGeral: function (d) { return 'OTAN, agencias y sitios de los bloques · actualizado el ' + d; }, legAliancas: 'Alianzas y bloques', legMembro: 'Miembro', legParcial: 'Socio o suspendido', parcialCurto: 'socio o suspendido', blocosPais: 'Alianzas y bloques: ', fonteAliancas: function (f, d) { return 'Fuente: ' + f + ' · actualizado el ' + d; }, corNoticias: 'Noticias',
      sit: { guerra: 'En guerra en su territorio', conflito: 'Conflicto armado en su territorio', fora: 'En guerra fuera de su territorio', atingido: 'Tercero afectado', tensao: 'Tensión, sin combate', nenhum: 'Sin conflicto' },
      legConflitos: 'Situación de conflicto', situacaoPais: 'Situación de conflicto', desde: 'desde', mortos26: function (n) { return n.toLocaleString('es-ES') + ' muertos en 2026 (hasta el 31/10)'; },
      fonteConf: function (d) { return 'Clasificación de Raccoon Mundi basada en UCDP, ACLED y Crisis Group, revisada cada semana. Actualizada el ' + d + '.'; },
      foraDica: 'solo el contorno', terceiroDica: 'ej.: bases de EE. UU. atacadas en el Golfo', corVolume: 'Cantidad', corTom: 'Tono', legTituloTom: 'Tono de la cobertura, últimas 24 h',
      tomMenos: 'más negativo', tomMais: 'menos negativo', tomMedio: function (v) { return 'tono ' + v; },
      tomPainel: function (v) { return 'Tono medio de la cobertura (24 h): ' + v + ' (escala del GDELT; negativo = lenguaje más negativo).'; },
      legSem: 'Sin noticias', legSemColeta: 'Todavía sin recopilación', legDisputa: 'Área en disputa (Natural Earth)',
      legOcupado: function (d) { return 'Ocupación militar (DeepStateMap, ' + d + ')'; }, legContestado: 'Zona disputada', legClique: 'Toque un área rayada para ver sus noticias',
      areaGuerra: 'Área en guerra', areaDisputa: 'Área en disputa', areasDoPais: 'Guerras y disputas', areasIrPara: 'Guerras y disputas',
      paisesEnvolvidos: 'Países involucrados', noticiasArea: 'Noticias sobre el área', verArea: 'Ver el área ocupada',
      semNoticiasArea: function (h) { return 'Ninguna noticia sobre el área en las últimas ' + h + ' h, entre los países recopilados hasta ahora.'; },
      ocupadoKm: function (km, pct) { return km + ' km² ocupados (' + pct + ' de Ucrania)'; },
      contestadoKm: function (km) { return km + ' km² en zona disputada'; },
      variacao: function (v, d) { return (v > 0 ? '+' : v < 0 ? '−' : '±') + num(Math.abs(v)) + ' km² ocupados desde el ' + d; },
      fonteGuerra: function (d) { return 'DeepStateMap, ' + d + '. Incluye Crimea y las partes de Donetsk y Lugansk ocupadas desde 2014.'; },
      dicaArea: 'toque para ver las noticias', quemDisputa: 'Quién la disputa', emGuerra: 'En guerra', quemControla: 'Quién la controla hoy', porque: 'Por qué',
      disputasDoPais: 'Disputas territoriales que involucran al país',
      ocupacaoUA: function (d) { return 'Parte del territorio está bajo ocupación militar rusa, según el DeepStateMap (proyecto ucraniano que mapea la línea del frente) al ' + d + '.'; },
      creditoGuerra: 'Áreas ocupadas: ',
      agora: 'ahora', ha: function (n, u) { return 'hace ' + n + ' ' + u; }, u: { m: 'min', h: 'h', d: 'd' },
      erro: 'No se pudieron cargar los datos del mapa. Intente recargar la página.', expandir: 'Expandir panel', legenda: 'Leyenda', modoEscuro: 'Modo oscuro',
      semGloboTitulo: 'Este navegador no pudo abrir el globo en 3D.', semGloboTexto: 'Todas las noticias siguen aquí: elija una región o un país en los menús de arriba. En el celular, toque “Noticias”.',
      noticiasBotao: 'Noticias', voltarMundo: '← Mundo', fecharNoticias: 'Mapa ✕', creditoTraducao: 'Traducción automática: ',
      abrirNoticias: function (n) { return 'Abrir las noticias (' + n + ')'; }
    }
  };
  var IDIOMAS_PT = {
    English: 'Inglês', Spanish: 'Espanhol', Portuguese: 'Português', French: 'Francês', German: 'Alemão',
    Russian: 'Russo', Ukrainian: 'Ucraniano', Chinese: 'Chinês', Arabic: 'Árabe', Persian: 'Persa',
    Hebrew: 'Hebraico', Turkish: 'Turco', Hindi: 'Hindi', Japanese: 'Japonês', Korean: 'Coreano',
    Italian: 'Italiano', Indonesian: 'Indonésio', Polish: 'Polonês', Dutch: 'Holandês', Urdu: 'Urdu',
    Bengali: 'Bengali', Vietnamese: 'Vietnamita', Thai: 'Tailandês', Greek: 'Grego', Romanian: 'Romeno',
    Hungarian: 'Húngaro', Czech: 'Tcheco', Swedish: 'Sueco', Hausa: 'Hauçá', Swahili: 'Suaíli'
  };

  var IDIOMAS_ES = { // mudança 59
    English: 'Inglés', Spanish: 'Español', Portuguese: 'Portugués', French: 'Francés', German: 'Alemán',
    Russian: 'Ruso', Ukrainian: 'Ucraniano', Chinese: 'Chino', Arabic: 'Árabe', Persian: 'Persa',
    Hebrew: 'Hebreo', Turkish: 'Turco', Hindi: 'Hindi', Japanese: 'Japonés', Korean: 'Coreano',
    Italian: 'Italiano', Indonesian: 'Indonesio', Polish: 'Polaco', Dutch: 'Neerlandés', Urdu: 'Urdu',
    Bengali: 'Bengalí', Vietnamese: 'Vietnamita', Thai: 'Tailandés', Greek: 'Griego', Romanian: 'Rumano',
    Hungarian: 'Húngaro', Czech: 'Checo', Swedish: 'Sueco', Hausa: 'Hausa', Swahili: 'Suajili'
  };
  var IDIOMAS = { pt: IDIOMAS_PT, es: IDIOMAS_ES };
  var LOCALE = { en: 'en-US', pt: 'pt-BR', es: 'es-ES' };
  var IDIOMAS_SITE = ['en', 'pt', 'es'];
  /* Campo no idioma da página: x_es, x_pt ou x_en, com o inglês (e depois o português) como reserva. */
  function L(o, k) { if (!o) return ''; return o[k + '_' + estado.l] || o[k + '_en'] || o[k + '_pt'] || o[k] || ''; }

  /* Cores do mapa por tema. O significado não muda: mais notícias = laranja mais intenso, que no claro
     escurece e no escuro clareia (sempre contrastando mais com o fundo). */
  var PALETAS = {
    claro: {
      cores: ['#f6e3d6', '#eebfa2', '#e0916a', '#c9643a', '#a8400f'],
      tons: ['#a8352c', '#dc8a76', '#eee5d9', '#93c3bf', '#2f8580'],
      paises: ['#efe0a8', '#c5dba8', '#f3c7a4', '#d8c9e6', '#e9bfc8', '#d9c9a9'], // mapa político: vizinhos com cores diferentes
      conf: { guerra: '#a32d2d', conflito: '#e07a3f', atingido: '#eab0bf', tensao: '#f2d38a', nenhum: '#e4e0d6', foraLinha: '#a32d2d' },
      zero: '#e9e3d7', semColeta: '#dcd7ce', semRegiao: '#e4dfd6', amostraBorda: '#d6cfc2',
      bordaRegiao: '#ffffff', bordaMacro: '#ffffff', bordaPais: '#7d776c', bordaEstado: 'rgba(255,255,255,0.95)',
      destaque: '#1f2a33', sombra: '#1f2a33', sombraOp: 0.45,
      disputa: '#2b3a44', disputaFundo: 'rgba(255,255,255,0.35)',
      guerra: '#8f1d0d', guerraFundo: 'rgba(143,29,13,0.16)', contestFundo: 'rgba(143,29,13,0.06)',
      legDisputa: 'repeating-linear-gradient(45deg,#efe9df 0 3px,#2b3a44 3px 4.5px);border:1px dashed #2b3a44',
      legOcupado: 'repeating-linear-gradient(-45deg,#f1d9d2 0 3px,#8f1d0d 3px 5px);border:1px solid #8f1d0d',
      legContestado: 'repeating-linear-gradient(-45deg,#f7ece8 0 2px,#c08070 2px 3px);border:1px dashed #8f1d0d'
    },
    escuro: {
      cores: ['#4b3126', '#713c23', '#9d4b23', '#cc602b', '#f3874e'],
      tons: ['#d2604f', '#8a4a40', '#3b4046', '#3e706c', '#6ec0b8'],
      paises: ['#6d6440', '#4c6140', '#70523e', '#574c69', '#6a4651', '#5f5444'],
      conf: { guerra: '#d9534a', conflito: '#c86a35', atingido: '#8a4f60', tensao: '#7a6638', nenhum: '#2f363d', foraLinha: '#ff7b5a' },
      zero: '#2c333a', semColeta: '#20272e', semRegiao: '#262d34', amostraBorda: '#454f58',
      bordaRegiao: '#111820', bordaMacro: '#0d151b', bordaPais: '#5b656e', bordaEstado: 'rgba(13,21,27,0.95)',
      destaque: '#f3ede3', sombra: '#000000', sombraOp: 0.8,
      disputa: '#d3dbe0', disputaFundo: 'rgba(0,0,0,0.28)',
      guerra: '#ff7b5a', guerraFundo: 'rgba(255,123,90,0.18)', contestFundo: 'rgba(255,123,90,0.07)',
      legDisputa: 'repeating-linear-gradient(45deg,#2c333a 0 3px,#d3dbe0 3px 4.5px);border:1px dashed #d3dbe0',
      legOcupado: 'repeating-linear-gradient(-45deg,#3b2421 0 3px,#ff7b5a 3px 5px);border:1px solid #ff7b5a',
      legContestado: 'repeating-linear-gradient(-45deg,#2b2523 0 2px,#a8604f 2px 3px);border:1px dashed #ff7b5a'
    }
  };
  function temaAtual() { return document.documentElement.getAttribute('data-tema') === 'escuro' ? 'escuro' : 'claro'; }
  var P = PALETAS[temaAtual()];
  var LIMITES_PAIS = [1, 2, 3, 4], LIMITES_REGIAO = [1, 2, 3, 4]; // recalculados pelos dados (quintis)
  var VISTAS = { // regiões que cruzam a linha de data: enquadramento manual
    'russia': [[62, 95], 2.5], 'oceania': [[-22, 155], 3], 'america-do-norte': [[46, -100], 2.5]
  };
  var VISTAS_PAIS = { 'US': [[40, -98], 3], 'RU': [[62, 95], 2.5], 'NZ': [[-41, 173], 4.5], 'FJ': [[-17.8, 178], 6], 'FR': [[46.6, 2.4], 5] };
  var LIMIAR_PAISES = 4;

  var estado = { l: 'en', h: 24, modo: 'regioes', sel: null, cor: 'paises' };
  var LIMITES_TOM = [-4, -3, -2, -1];
  var D = { paises: {}, macros: [], macroPorId: {}, temas: [], temaPorId: {}, areas: [], areaPorId: {}, estados: {}, estadoPorId: {}, itens: [], porPais: {},
            volume: {}, coletados: null, gerado: null, teste: false };
  var camadaGuerra = null, camadaEstados = null;
  var mapa, svg, camadaPaises, camadaMacros, camadaDisputa, camadaDestaque = null, macroLayer = {}, modoAuto = 'regioes';
  var G = {}; // contornos carregados (países e macrorregiões)
  var camadaRotulos = null;
  // posição dos nomes das macrorregiões [lat, lng], em ordem de prioridade quando não cabem todos
  var ROTULOS_REGIAO = {
    'russia': [62, 95], 'america-do-norte': [50, -102], 'america-do-sul': [-14, -60], 'africa-central-austral': [-14, 24],
    'oriente-medio': [28, 46], 'leste-asiatico': [36, 106], 'sul-da-asia': [21, 78], 'oceania': [-26, 134],
    'norte-da-africa': [26, 10], 'sahel-africa-ocidental': [14, -4], 'chifre-africa-oriental': [5, 39],
    'europa-ocidental': [49, -1], 'europa-oriental': [53, 31], 'europa-central-balcas': [45, 19],
    'caucaso-asia-central': [44, 63], 'sudeste-asiatico': [8, 110], 'america-central-caribe': [15, -80]
  };

  function t(k) { return T[estado.l][k]; }
  function num(n) { return Number(n).toLocaleString(LOCALE[estado.l]); }
  function el(tag, attrs, filhos) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'on') Object.keys(attrs.on).forEach(function (ev) { e.addEventListener(ev, attrs.on[ev]); });
      else if (k === 'style') e.style.cssText = attrs[k]; // pelo CSSOM: a política de segurança barra o atributo style (mudança 76)
      else e.setAttribute(k, attrs[k]);
    });
    (filhos || []).forEach(function (f) { if (f) e.appendChild(typeof f === 'string' ? document.createTextNode(f) : f); });
    return e;
  }
  function urlSegura(u) { return typeof u === 'string' && /^https?:\/\//i.test(u); }
  function tem(obj, k) { return !!obj && Object.prototype.hasOwnProperty.call(obj, k); }
  function nomePais(iso) { var p = D.paises[iso]; return p ? (L(p, 'nome') || iso) : iso; }
  function nomeRegiao(id) { var r = D.macroPorId[id]; return r ? (L(r, 'nome') || id) : id; }
  function itensDoEstado(id) {
    return D.itens.filter(function (i) { return i.nivel === 3 && i.estado === id && noPeriodo(i); })
      .sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; });
  }
  function paisDaSelecao() { // país cujos estados aparecem no mapa (piloto: Brasil)
    var s = estado.sel; if (!s) return null;
    var k = s.tipo === 'p' ? s.id : s.tipo === 'e' ? D.estadoPorId[s.id].pais : null;
    return k && D.estados[k] ? k : null;
  }
  function nomeArea(a) { return L(a, 'nome'); }
  function campoArea(a, k) { return L(a, k); }
  function itensDaArea(id) { // notícias que citam o lugar e, numa guerra, as do tema em foco ligado a ela
    var tema = (D.areaPorId[id] || {}).tema;
    return D.itens.filter(function (i) { return i.nivel !== 3 && ((i.areas || []).indexOf(id) >= 0 || (tema && (i.temas || []).indexOf(tema) >= 0)) && noPeriodo(i); })
      .sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; });
  }
  var buscaConflito = {};
  function itensDoConflito(cf) { // notícias que citam o conflito nos títulos (e, se houver, as da área hachurada ligada a ele)
    if (!buscaConflito[cf.id]) buscaConflito[cf.id] = (cf.nomes || []).map(function (nome) {
      return new RegExp('(^|[^A-Za-zÀ-ÿ])' + nome.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])');
    });
    var res = buscaConflito[cf.id], daArea = cf.area ? itensDaArea(cf.area) : [];
    var vistos = {}; daArea.forEach(function (i) { vistos[i.id] = 1; });
    return daArea.concat(D.itens.filter(function (i) {
      if (vistos[i.id] || i.nivel === 3 || !noPeriodo(i)) return false;
      var txt = (i.titulo_en || '') + ' ' + (i.titulo_original || '');
      return res.some(function (re) { return re.test(txt); });
    })).sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; });
  }
  function nomeTema(tm) { return L(tm, 'nome'); }

  /* ---------- dados ---------- */
  function referencia() { return D.gerado ? Date.parse(D.gerado) : Date.now(); }
  function noPeriodo(it) { return Date.parse(it.visto_em) >= referencia() - estado.h * 3600e3; }
  function itensDe(isos) {
    var out = [];
    isos.forEach(function (iso) { (D.porPais[iso] || []).forEach(function (it) { if (noPeriodo(it) && it.nivel !== 3) out.push(it); }); });
    return out.sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; });
  }
  function variar(itens, limite, maxPorPais) { // evita repetição e que um país domine a lista
    var cont = {}, vistos = {}, out = [];
    for (var i = 0; i < itens.length && out.length < limite; i++) {
      var k = (itens[i].titulo_original || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
      if (vistos[k]) continue;
      var p = itens[i].pais; cont[p] = (cont[p] || 0) + 1;
      if (cont[p] <= maxPorPais) { out.push(itens[i]); vistos[k] = 1; }
    }
    return out;
  }
  function volPais(iso) { return D.volume[iso]; }
  function coletado(iso) { return D.coletados ? D.coletados.indexOf(iso) >= 0 : false; }
  function volRegiao(id) {
    var r = D.macroPorId[id], s = 0, algum = false;
    r.paises.forEach(function (iso) { if (coletado(iso)) { algum = true; s += volPais(iso) || 0; } });
    return algum ? s : null;
  }
  function cor(v, limites) {
    if (v === null || v === undefined) return P.semColeta;
    if (v === 0) return P.zero;
    for (var i = 0; i < limites.length; i++) if (v <= limites[i]) return P.cores[i];
    return P.cores[P.cores.length - 1];
  }
  function quintis(valores) { // cinco faixas com quantidades parecidas de países (ou regiões)
    var v = valores.filter(function (x) { return x > 0; }).sort(function (a, b) { return a - b; });
    if (!v.length) return [1, 2, 3, 4];
    return [0.2, 0.4, 0.6, 0.8].map(function (q) { return v[Math.floor(q * (v.length - 1))]; });
  }
  function textoHover(k, r) { // nome + notícias (+ tom, no modo de cor por tom; situação, na lente de conflitos)
    if (estado.cor === 'conflitos' && k) return nomePais(k) + ' · ' + t('sit')[situacaoDe(k)];
    var tom = estado.cor === 'tom' ? (estado.modo === 'regioes' ? tomRegiao(r) : (coletado(k) ? D.tom[k] : null)) : null;
    var sufixo = tom === null || tom === undefined ? '' : ' · ' + t('tomMedio')(fmtTom(tom));
    if (estado.modo === 'regioes') { var vr = volRegiao(r); return nomeRegiao(r) + (vr === null ? '' : ' · ' + t('noticias')(vr)) + sufixo; }
    var vp = coletado(k) ? (volPais(k) || 0) : null;
    return nomePais(k) + (vp === null ? '' : ' · ' + t('noticias')(vp)) + sufixo;
  }
  function tomRegiao(id) { // média dos países da região, pesada pela quantidade de notícias
    var r = D.macroPorId[id], s = 0, n = 0;
    r.paises.forEach(function (iso) { var t = D.tom[iso], v = volPais(iso) || 0; if (t !== undefined && v) { s += t * v; n += v; } });
    return n ? s / n : null;
  }
  function corTom(v) {
    if (v === null || v === undefined) return P.semColeta;
    for (var i = 0; i < LIMITES_TOM.length; i++) if (v <= LIMITES_TOM[i]) return P.tons[i];
    return P.tons[P.tons.length - 1];
  }
  /* cor de um país (modo Países) ou da região dele (modo Regiões), por quantidade ou por tom */
  function situacaoDe(k) { var x = D.conf && D.conf.paises && D.conf.paises[k]; return x ? x.situacao : 'nenhum'; }
  function corDoValor(k, r) {
    if (estado.cor === 'conflitos') { var sc = situacaoDe(k); return P.conf[sc === 'fora' ? 'nenhum' : sc] || P.conf.nenhum; } // quem luta fora ganha só o contorno
    if (estado.cor === 'aliancas') { var ca = corAlianca(k); return ca ? ca.cor : P.semRegiao; }
    if (estado.cor === 'paises') return D.corPais && D.corPais[k] !== undefined ? P.paises[D.corPais[k] % P.paises.length] : P.semRegiao;
    if (estado.cor === 'tom') return estado.modo === 'regioes' ? corTom(tomRegiao(r)) : corTom(coletado(k) ? D.tom[k] : null);
    return estado.modo === 'regioes' ? cor(volRegiao(r), LIMITES_REGIAO) : cor(coletado(k) ? (volPais(k) || 0) : null, LIMITES_PAIS);
  }
  function fmtTom(v) { return (v > 0 ? '+' : '') + Number(v).toLocaleString(LOCALE[estado.l], { minimumFractionDigits: 1, maximumFractionDigits: 1 }); }
  function calcularEscalas() {
    var ts = Object.keys(D.tom).filter(coletado).map(function (k) { return D.tom[k]; }).sort(function (a, b) { return a - b; });
    if (ts.length >= 5) LIMITES_TOM = [0.2, 0.4, 0.6, 0.8].map(function (q) { return ts[Math.floor(q * (ts.length - 1))]; });
    LIMITES_PAIS = quintis((D.coletados || []).map(function (iso) { return volPais(iso) || 0; }));
    LIMITES_REGIAO = quintis(D.macros.map(function (r) { return volRegiao(r.id) || 0; }));
  }

  /* ---------- tempo ---------- */
  var fmtData = { en: new Intl.DateTimeFormat('en-GB', { timeZone: 'America/Sao_Paulo', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }),
                  pt: new Intl.DateTimeFormat('pt-BR', { timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }),
                  es: new Intl.DateTimeFormat('es-ES', { timeZone: 'America/Sao_Paulo', day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) };
  function dataCurta(d) { // '2026-11-24' -> 24/11/2026 (PT) ou 24 Nov 2026 (EN)
    if (!d || !/^\d{4}-\d{2}-\d{2}/.test(d)) return d || '';
    var dt = new Date(d.slice(0, 10) + 'T12:00:00Z');
    return dt.toLocaleDateString(estado.l === 'en' ? 'en-GB' : LOCALE[estado.l], { day: '2-digit', month: estado.l === 'pt' ? '2-digit' : 'short', year: 'numeric', timeZone: 'UTC' });
  }
  function relativo(iso) {
    var min = Math.round((Date.now() - Date.parse(iso)) / 60000);
    if (min < 2) return t('agora');
    if (min < 60) return t('ha')(min, t('u').m);
    var h = Math.round(min / 60);
    if (h < 48) return t('ha')(h, t('u').h);
    return t('ha')(Math.round(h / 24), t('u').d);
  }

  /* ---------- em foco: as notícias do mundo mais repercutidas ----------
     Junta as matérias (níveis 1 e 2) que contam a mesma história: títulos em inglês parecidos, com mais peso
     para nomes próprios, números e palavras raras no período. A história sobe pelos países e veículos que
     noticiaram; precisa ter ao menos uma matéria do nível 1 (Mundo). As 5 primeiras passam na esteira. */
  var PARADA = {};
  ('a an the of to in on for and or but with at by from as is are was were be been has have had will would could should may might can it its ' +
   'this that these those after before over under into amid about against than then their his her they them he she we our you your not no new ' +
   'says said say more most up out off what who why how when where which while just also first last two three one year years day days week news ' +
   'report reports via per vs within during least people xinhua').split(' ').forEach(function (w) { PARADA[w] = 1; });
  function palavrasDoTitulo(txt) {
    var out = {}, pal = (txt || '').match(/[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9'’.\-]*/g) || [];
    pal.forEach(function (x, k) {
      var b = x.toLowerCase().replace(/['’]s$/, '').replace(/^['’.\-]+|['’.\-]+$/g, '');
      if (b === 'u.s' || b === 'us' || b === 'usa') b = 'united';
      if (b === 'states' || b.length < 3 || PARADA[b]) return;
      if (b.length > 4 && b.charAt(b.length - 1) === 's') b = b.slice(0, -1);
      out[b] = (k > 0 && /^[A-ZÀ-Þ]/.test(x)) || /^[0-9]/.test(x) ? 1.5 : 1;
    });
    return out;
  }
  // países citados nos títulos (nome em inglês e português, e alguns atalhos comuns nas manchetes)
  var ATALHOS_PAIS = { 'U.S.': 'US', 'US': 'US', 'USA': 'US', 'American': 'US', 'Washington': 'US', 'Trump': 'US', 'Pentagon': 'US', 'White House': 'US',
    'Russian': 'RU', 'Moscow': 'RU', 'Kremlin': 'RU', 'Putin': 'RU', 'Chinese': 'CN', 'Beijing': 'CN', 'Xi': 'CN',
    'Ukrainian': 'UA', 'Kyiv': 'UA', 'Kiev': 'UA', 'Zelensky': 'UA', 'Zelenskyy': 'UA', 'Iranian': 'IR', 'Tehran': 'IR',
    'Israeli': 'IL', 'Netanyahu': 'IL', 'Gaza': 'PS', 'Palestinian': 'PS', 'Saudi': 'SA', 'Riyadh': 'SA', 'Egyptian': 'EG', 'Cairo': 'EG', 'Giza': 'EG',
    'Indian': 'IN', 'New Delhi': 'IN', 'Modi': 'IN', 'Brazilian': 'BR', 'Lula': 'BR', 'German': 'DE', 'Berlin': 'DE', 'Nigerian': 'NG', 'Abuja': 'NG',
    'Houthis': 'YE', 'Houthi': 'YE', 'Yemeni': 'YE', 'Syrian': 'SY', 'Lebanese': 'LB', 'Hezbollah': 'LB', 'Turkish': 'TR', 'Japanese': 'JP', 'Tokyo': 'JP',
    'British': 'GB', 'London': 'GB', 'UK': 'GB', 'French': 'FR', 'Paris': 'FR', 'Macron': 'FR', 'Taiwanese': 'TW', 'Taipei': 'TW',
    'Pequim': 'CN', 'Moscou': 'RU', 'Teerã': 'IR', 'Casa Branca': 'US', 'Pentágono': 'US', 'EUA': 'US', 'Lisboa': 'PT', 'Lisbon': 'PT', 'Londres': 'GB',
    'North Korea': 'KP', 'Pyongyang': 'KP', 'South Korea': 'KR', 'Seoul': 'KR', 'Pakistani': 'PK', 'Venezuelan': 'VE', 'Mexican': 'MX',
    'Abkhazia': 'GE', 'South Ossetia': 'GE', 'Georgian': 'GE' };
  // Mudança 50: adjetivos de país em português (argentinas, russos, chinês...) e alguns líderes, para achar o país citado
  (function () {
    var formas = function (raiz, k, fins) { fins.forEach(function (f) { ATALHOS_PAIS[raiz + f] = k; }); };
    var oa = ['o', 'a', 'os', 'as'];
    [['argentin', 'AR'], ['venezuelan', 'VE'], ['colombian', 'CO'], ['mexican', 'MX'], ['paraguai', 'PY'], ['bolivian', 'BO'],
     ['chilen', 'CL'], ['peruan', 'PE'], ['uruguai', 'UY'], ['cuban', 'CU'], ['ucranian', 'UA'], ['iranian', 'IR'],
     ['palestin', 'PS'], ['russ', 'RU'], ['britânic', 'GB'], ['indian', 'IN'], ['turc', 'TR'], ['egípci', 'EG'],
     ['nigerian', 'NG'], ['norte-american', 'US'], ['sul-corean', 'KR'], ['norte-corean', 'KP'], ['iraquian', 'IQ'],
     ['afeg', 'AF'], ['paquistan', 'PK'], ['sudanes', 'SD'], ['etíope', 'ET']].forEach(function (x) { formas(x[0], x[1], x[0] === 'afeg' ? ['ão', 'ã', 'ãos', 'ãs'] : x[0] === 'etíope' ? ['', 's'] : oa); });
    [['israelense', 'IL'], ['estadunidense', 'US'], ['saudita', 'SA'], ['iemenita', 'YE'], ['israelita', 'IL']].forEach(function (x) { formas(x[0], x[1], ['', 's']); });
    [['chines', 'CN', ['a', 'es', 'as']], ['japones', 'JP', ['a', 'es', 'as']], ['frances', 'FR', ['a', 'es', 'as']], ['libanes', 'LB', ['a', 'es', 'as']]]
      .forEach(function (x) { formas(x[0], x[1], x[2]); });
    ATALHOS_PAIS['chinês'] = 'CN'; ATALHOS_PAIS['japonês'] = 'JP'; ATALHOS_PAIS['francês'] = 'FR'; ATALHOS_PAIS['libanês'] = 'LB';
    ['alemão', 'alemã', 'alemães', 'alemãs'].forEach(function (w) { ATALHOS_PAIS[w] = 'DE'; });
    [['Kim Jong-un', 'KP'], ['Kim Jong Un', 'KP'], ['Pyongyang', 'KP'], ['Erdogan', 'TR'], ['Erdoğan', 'TR'], ['Milei', 'AR'],
     ['Maduro', 'VE'], ['Khamenei', 'IR'], ['Pezeshkian', 'IR'], ['Starmer', 'GB'], ['Meloni', 'IT'], ['Eisenkot', 'IL'],
     ['Hamas', 'PS'], ['Talibã', 'AF'], ['Taliban', 'AF']].forEach(function (x) { ATALHOS_PAIS[x[0]] = x[1]; });
  })();
  var buscaPais = null;
  function paisesCitados(txt) {
    if (!buscaPais) {
      buscaPais = [];
      var junta = function (nome, k) { if (nome && nome.length > 2) buscaPais.push({ k: k, re: new RegExp('(^|[^A-Za-zÀ-ÿ])' + nome.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])') }); };
      Object.keys(D.paises).forEach(function (k) { var p = D.paises[k]; if (p.r) { junta(p.nome_en, k); junta(p.nome_pt, k); } });
      Object.keys(ATALHOS_PAIS).forEach(function (a) { if (D.paises[ATALHOS_PAIS[a]]) junta(a, ATALHOS_PAIS[a]); });
    }
    var achou = {};
    buscaPais.forEach(function (b) { if (b.re.test(txt)) achou[b.k] = 1; });
    return Object.keys(achou);
  }
  var cacheFoco = { chave: null, lista: [] };
  function historias() {
    var chave = estado.h + '|' + D.itens.length + '|' + D.gerado;
    if (cacheFoco.chave === chave) return cacheFoco.lista;
    var its = D.itens.filter(function (i) { return (i.nivel === 1 || i.nivel === 2) && noPeriodo(i); });
    var df = {}, n = its.length;
    var pal = its.map(function (i) { var w = palavrasDoTitulo(i.titulo_en || i.titulo_original); Object.keys(w).forEach(function (k) { df[k] = (df[k] || 0) + 1; }); return w; });
    var pesos = pal.map(function (w) {
      var o = { w: {}, s: 0 };
      Object.keys(w).forEach(function (k) { o.w[k] = w[k] * Math.log((n + 1) / (df[k] + 0.5)); o.s += o.w[k]; });
      return o;
    });
    var sim = function (a, b) {
      var sh = 0; Object.keys(a.w).forEach(function (k) { if (b.w[k] !== undefined) sh += Math.min(a.w[k], b.w[k]); });
      return [sh, sh / Math.max(1e-9, Math.min(a.s, b.s))];
    };
    var ordem = its.map(function (x, k) { return k; }).sort(function (a, b) { return its[a].visto_em < its[b].visto_em ? 1 : its[a].visto_em > its[b].visto_em ? -1 : 0; });
    var grupos = [];
    ordem.forEach(function (k) { // entra no grupo mais parecido: média de semelhança ≥ 0,3 e ao menos um par forte
      var melhor = null, bs = 0;
      grupos.forEach(function (g) {
        var soma = 0, forte = 0;
        g.forEach(function (j) { var r = sim(pesos[k], pesos[j]); soma += r[1]; if (r[0] > forte) forte = r[0]; });
        var media = soma / g.length;
        if (forte >= 5 && media >= 0.3 && media > bs) { melhor = g; bs = media; }
      });
      if (melhor) melhor.push(k); else grupos.push([k]);
    });
    var juntou = true, cruzar = function (ga, gb) { // semelhança média entre dois grupos e o par mais forte
      var soma = 0, forte = 0, q = 0;
      ga.forEach(function (x) { gb.forEach(function (y) { var r = sim(pesos[x], pesos[y]); soma += r[1]; q++; if (r[0] > forte) forte = r[0]; }); });
      return [forte, soma / q];
    };
    while (juntou) { // segunda passada: junta grupos da mesma história que a ordem de chegada separou
      juntou = false;
      for (var a = 0; a < grupos.length && !juntou; a++) {
        for (var b = a + 1; b < grupos.length && !juntou; b++) {
          var c = cruzar(grupos[a], grupos[b]);
          if (c[0] >= 6 && c[1] >= 0.25) { grupos[a] = grupos[a].concat(grupos[b]); grupos.splice(b, 1); juntou = true; }
        }
      }
    }
    var lista = grupos.map(function (g) {
      var membros = g.map(function (k) { return its[k]; }).sort(function (x, y) { return x.visto_em < y.visto_em ? 1 : -1; });
      var n1 = membros.some(function (i) { return i.nivel === 1; }); // a lente Países só usa as que têm nível 1 (Mundo)
      var fontes = {}, veiculos = {}, citados = {};
      membros.forEach(function (i) {
        fontes[i.pais] = (fontes[i.pais] || 0) + 1; veiculos[i.veiculo] = 1;
        paisesCitados(i.titulo_en || '').forEach(function (k) { citados[k] = (citados[k] || 0) + 1; });
      });
      var mk = g[0], ms = -1; // manchete: a matéria do nível 1 mais parecida com as demais
      g.forEach(function (k) {
        if (its[k].nivel !== 1) return;
        var s2 = 0; g.forEach(function (j) { if (j !== k) s2 += sim(pesos[k], pesos[j])[1]; });
        if (s2 > ms) { ms = s2; mk = k; }
      });
      var minimo = Math.max(1, Math.ceil(membros.length * 0.3));
      var envolvidos = Object.keys(citados).filter(function (k) { return citados[k] >= minimo; }).sort(function (a, b) { return citados[b] - citados[a]; });
      var paisesFonte = Object.keys(fontes).sort(function (a, b) { return fontes[b] - fontes[a] || nomePais(a).localeCompare(nomePais(b)); });
      return { id: its[mk].id, manchete: its[mk], itens: membros, n1: n1, paisesFonte: paisesFonte, nVeiculos: Object.keys(veiculos).length,
        envolvidos: envolvidos, pontos: 2 * paisesFonte.length + Object.keys(veiculos).length, recente: membros[0].visto_em };
    }).filter(Boolean);
    lista.sort(function (a, b) { return b.pontos - a.pontos || (a.recente < b.recente ? 1 : -1); });
    cacheFoco = { chave: chave, lista: lista };
    return lista;
  }
  function historiasFoco() { return estado.cor === 'conflitos' ? historiasConflito() : estado.cor === 'aliancas' ? historiasAlianca() : historiasMundo(); }
  /* Mudança 86: Em foco · Alianças, no mesmo molde do de conflitos. Uma matéria é do bloco quando o título cita o nome dele
     (NATO, BRICS, "Mecca pact"... lista "nomes" em aliancas.json): força 2 se o assunto é a aliança (palavra de aliança no
     título ou nenhuma palavra de guerra), 1 se é só citada numa notícia de guerra; ou cita um país do bloco junto com uma
     palavra de aliança (força 1). A história é do bloco com 30% das matérias ou a manchete; no máximo 2 por bloco. */
  var RE_ALIANCA = /(^|[^A-Za-zÀ-ÿ])(alliances?|allies|ally|allied|summit|membership|member states?|accession|join(s|ed|ing)?|leav(e|es|ing)|withdraw\w*|exit|suspend\w*|expan(d|ds|sion)|enlargement|defen[cs]e (pact|spending|budget|agreement|ministers?)|mutual defen[cs]e|collective defen[cs]e|joint (military )?(exercises?|drills)|bloc|aliança|aliados?|cúpula|adesão|alianza|aliados?|cumbre|adhesión)(?![A-Za-zÀ-ÿ])/i;
  var buscaAlianca = null;
  function blocoDaMateria(it) { // { id: força }
    if (!buscaAlianca) buscaAlianca = (D.aliancas || []).map(function (b) {
      return { b: b, res: (b.nomes || []).map(function (n) { return new RegExp('(^|[^A-Za-zÀ-ÿ])' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])'); }),
               todos: b.membros.concat(b.parciais || []) };
    });
    var tit = it.titulo_en || it.titulo_original || '', txt = (it.titulo_en || '') + ' ' + (it.titulo_original || '');
    var ali = RE_ALIANCA.test(tit), guerra = RE_GUERRA.test(tit), out = {}, cit = null;
    buscaAlianca.forEach(function (x) {
      if (x.res.some(function (r) { return r.test(txt); })) out[x.b.id] = ali || !guerra ? 2 : 1;
      else if (ali) {
        cit = cit || paisesCitados(tit);
        if (cit.some(function (k) { return x.todos.indexOf(k) >= 0; }) && /(alliances?|allies|ally|membership|accession|defen[cs]e pact|mutual defen[cs]e|collective defen[cs]e|aliança|alianza)/i.test(tit)) out[x.b.id] = 1;
      }
    });
    return out;
  }
  function blocoDaHistoria(h) {
    if (h.bloco !== undefined) return h.bloco;
    var soma = {}, qtd = {}, porItem = h.itens.map(blocoDaMateria), daManchete = porItem[h.itens.indexOf(h.manchete)] || {};
    porItem.forEach(function (m) { Object.keys(m).forEach(function (id) { soma[id] = (soma[id] || 0) + m[id]; qtd[id] = (qtd[id] || 0) + 1; }); });
    var minimo = Math.max(1, Math.ceil(h.itens.length * 0.3)), melhor = null;
    Object.keys(soma).forEach(function (id) {
      if (qtd[id] < minimo && !daManchete[id]) return;
      if (!melhor || soma[id] > soma[melhor]) melhor = id;
    });
    h.bloco = melhor ? blocoPorId(melhor) : null;
    h.forcaBloco = melhor ? soma[melhor] / h.itens.length : 0;
    if (melhor) {
      var nota = function (k) { return (porItem[k][melhor] || 0) * 4 + (h.itens[k].nivel === 1 ? 2 : 0) + (h.itens[k] === h.manchete ? 1 : 0); }, mk = 0;
      h.itens.forEach(function (i, k) { if (nota(k) > nota(mk)) mk = k; });
      h.mancheteBloco = h.itens[mk];
    }
    return h.bloco;
  }
  function historiasAlianca() {
    var so = estado.sel && estado.sel.tipo === 'b' ? estado.sel.id : null, top = [], porBloco = {};
    historias().filter(function (h) { var b = blocoDaHistoria(h); return b && h.forcaBloco >= 0.5 && (!so || b.id === so); }).sort(function (a, b) {
      return (b.pontos + 2 * b.forcaBloco) - (a.pontos + 2 * a.forcaBloco) || (a.recente < b.recente ? 1 : -1);
    }).forEach(function (h) {
      if (top.length >= 5 || (!so && (porBloco[h.bloco.id] || 0) >= 2)) return;
      top.push(h); porBloco[h.bloco.id] = (porBloco[h.bloco.id] || 0) + 1;
    });
    return top;
  }
  function itensDoBloco(b) {
    return D.itens.filter(function (i) { return i.nivel !== 3 && noPeriodo(i) && blocoDaMateria(i)[b.id] === 2; })
      .sort(function (a, c) { return c.visto_em < a.visto_em ? -1 : 1; });
  }
  function historiasMundo() { // as 5 da esteira; sem repercussão suficiente, completa com as do Mundo mais recentes de outros países
    var top = [], vistos = {};
    historias().forEach(function (h) {
      if (top.length >= 5 || !h.n1) return;
      if (h.nVeiculos < 2 && vistos[h.paisesFonte[0]]) return;
      top.push(h); vistos[h.paisesFonte[0]] = 1;
    });
    return top;
  }
  /* Mudança 54: na lente Conflitos, o Em foco mostra as histórias mais repercutidas sobre as guerras e os conflitos
     armados de conflitos.json (as tensões ficam de fora), no máximo 2 por conflito, inclusive as só do nível 2
     (ex.: ataque de bandidos noticiado pela imprensa da Nigéria). Uma matéria é do conflito quando o título cita
     um nome próprio dele (Houthi, RSF, M23, Hamas...) ou cita o país dele junto com uma palavra de guerra;
     a história precisa ter ao menos 30% das matérias assim, ou a manchete. Na lente Conflitos, a manchete exibida é a
     matéria que fala do conflito, e a ordem soma à repercussão o quanto a história é do conflito (forcaConf, de 0 a 2). */
  var RE_GUERRA = /(^|[^A-Za-z])(wars?|warfare|attack\w*|strikes?|struck|airstrikes?|missiles?|drones?|bomb\w*|shell(ing|ed|s)|rockets?|troops|soldiers?|militants?|fighters|offensive|cease-?fire|truce|invasion|invad\w*|front ?line|clash(es)?|rebels?|insurgen\w*|militias?|army|military|ambush\w*|hostages?|siege|raids?|shot down|casualties|kill(s|ed|ing)?|dead|deaths?|war crimes?|genocide|occupation|occupied|annex\w*|peace (talks|deal|plan|agreement|process)|weapons|arms|ammunition|air defen[cs]e|mobili[sz]\w*|kidnap\w*|abduct\w*|jihadis\w*|terroris\w*|explosions?|blasts?|warships?|blockade|retaliat\w*|escalat\w*)(?![A-Za-z])/i;
  var buscaFocoConf = null;
  function prepararFocoConf() {
    buscaFocoConf = ((D.conf && D.conf.conflitos) || []).filter(function (cf) { return cf.tipo === 'guerra' || cf.tipo === 'conflito'; }).map(function (cf) {
      var re = function (nome) { return new RegExp('(^|[^A-Za-zÀ-ÿ])' + nome.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])'); };
      var proprios = [], genericos = [];
      (cf.nomes || []).forEach(function (nome) { (paisesCitados(nome).length || ehGentilico(nome) ? genericos : proprios).push(re(nome)); });
      return { cf: cf, proprios: proprios, genericos: genericos };
    });
  }
  /* Mudança 61: gentílico (Colombian, Ukrainian, Iranian, Afghan...) vale como o nome do país: só conta com palavra de guerra.
     Reconhece pela raiz do nome do país em inglês (Colomb-ia/Colomb-ian) ou pelo começo dele (Afghan-istan). */
  function ehGentilico(nome) {
    var n = nome.toLowerCase();
    return Object.keys(D.paises).some(function (k) {
      var p = (D.paises[k].nome_en || '').toLowerCase();
      if (p.length < 4) return false;
      return n.indexOf(p.slice(0, Math.max(4, p.length - 2))) === 0 || (n.length >= 5 && p.indexOf(n) === 0);
    });
  }
  function conflitoDaMateria(it) { // { id: força } dos conflitos que a matéria cita (2 = nome próprio, 1 = país + palavra de guerra)
    if (!buscaFocoConf) prepararFocoConf();
    var txt = (it.titulo_en || '') + ' ' + (it.titulo_original || ''), guerra = RE_GUERRA.test(it.titulo_en || it.titulo_original || ''), out = {};
    buscaFocoConf.forEach(function (b) {
      if (b.proprios.some(function (r) { return r.test(txt); })) out[b.cf.id] = 2;
      else if (guerra && b.genericos.some(function (r) { return r.test(txt); })) out[b.cf.id] = 1;
    });
    return out;
  }
  function conflitoDaHistoria(h) {
    if (h.conflito !== undefined) return h.conflito;
    var soma = {}, qtd = {}, porItem = h.itens.map(conflitoDaMateria), daManchete = porItem[h.itens.indexOf(h.manchete)] || {};
    porItem.forEach(function (m) { Object.keys(m).forEach(function (id) { soma[id] = (soma[id] || 0) + m[id]; qtd[id] = (qtd[id] || 0) + 1; }); });
    var minimo = Math.max(1, Math.ceil(h.itens.length * 0.3)), melhor = null;
    Object.keys(soma).forEach(function (id) {
      if (qtd[id] < minimo && !daManchete[id]) return;
      if (!melhor || soma[id] > soma[melhor]) melhor = id;
    });
    h.conflito = melhor ? D.confPorId[melhor] : null;
    h.forcaConf = melhor ? soma[melhor] / h.itens.length : 0;
    if (melhor) { // manchete do conflito: a matéria que cita o conflito com mais força (nível 1 e a manchete normal desempatam)
      var nota = function (k) { return (porItem[k][melhor] || 0) * 4 + (h.itens[k].nivel === 1 ? 2 : 0) + (h.itens[k] === h.manchete ? 1 : 0); }, mk = 0;
      h.itens.forEach(function (i, k) { if (nota(k) > nota(mk)) mk = k; });
      h.mancheteConf = h.itens[mk];
    }
    return h.conflito;
  }
  function mancheteDe(h) { return estado.cor === 'conflitos' && h.mancheteConf ? h.mancheteConf : estado.cor === 'aliancas' && h.mancheteBloco ? h.mancheteBloco : h.manchete; }
  function historiasConflito() {
    var top = [], porConf = {}, vistos = {};
    var cand = historias().filter(function (h) { return conflitoDaHistoria(h); }).sort(function (a, b) {
      return (b.pontos + 2 * b.forcaConf) - (a.pontos + 2 * a.forcaConf) || (a.recente < b.recente ? 1 : -1);
    });
    cand.forEach(function (h) {
      if (top.length >= 5) return;
      var cf = h.conflito; if ((porConf[cf.id] || 0) >= 2) return;
      if (h.nVeiculos < 2 && vistos[cf.id + '|' + h.paisesFonte[0]]) return;
      top.push(h); porConf[cf.id] = (porConf[cf.id] || 0) + 1; vistos[cf.id + '|' + h.paisesFonte[0]] = 1;
    });
    return top;
  }
  function nomeConflito(cf) { return L(cf, 'nome'); }
  function historiaPorId(id) {
    var hs = historias();
    for (var i = 0; i < hs.length; i++) if (hs[i].id === id || hs[i].itens.some(function (x) { return x.id === id; })) return hs[i];
    return null;
  }
  function paisesDoGrupo(s) { // tema ou notícia em foco: países destacados no mapa
    if (!s) return null;
    if (s.tipo === 't') return (D.temaPorId[s.id] || {}).paises || [];
    if (s.tipo === 'n') { var h = historiaPorId(s.id); return h ? (h.envolvidos.length ? h.envolvidos : h.paisesFonte) : []; }
    if (s.tipo === 'g') { var cg = D.confPorId && D.confPorId[s.id]; return cg ? Object.keys(cg.paises) : []; }
    if (s.tipo === 'b') { var bg = blocoPorId(s.id); return bg ? bg.membros.concat(bg.parciais || []) : []; } // mudança 85
    return null;
  }
  function focoDoGrupo(s) { // países para enquadrar: num conflito, onde se luta (sem quem só luta fora, como os EUA no Irã)
    if (s && s.tipo === 'g' && D.confPorId && D.confPorId[s.id]) {
      var ps = D.confPorId[s.id].paises, dentro = Object.keys(ps).filter(function (k) { return ps[k] !== 'fora'; });
      return dentro.length ? dentro : Object.keys(ps);
    }
    return paisesDoGrupo(s) || [];
  }
  /* Mudança 81: pontos de eventos e alerta "atacado agora" (data/eventos.json, gerado por robo/eventos.py) */
  function lugarEvento(e) { return (e.lugar || '').split(',')[0] + ', ' + (D.paises[e.pais] ? nomePais(e.pais) : e.nome_pais || e.pais); }
  function eventosDe(k) { return (D.eventos || []).filter(function (e) { return e.pais === k; }); }
  function alertas() { return (D.eventos || []).filter(function (e) { return e.alerta; }).sort(function (a, b) { return b.ultimo < a.ultimo ? -1 : 1; }); }
  /* Mudança 84: lente Alianças e blocos (data/aliancas.json) */
  function blocoPorId(id) { return (D.aliancas || []).filter(function (b) { return b.id === id; })[0] || null; }
  function papelNoBloco(k, b) { return !b ? null : b.membros.indexOf(k) >= 0 ? 'membro' : (b.parciais || []).indexOf(k) >= 0 ? 'parcial' : null; }
  function clarear(hex, f) {
    var n = parseInt(hex.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    var m = function (c) { return Math.round(c + (255 - c) * f); };
    return 'rgb(' + m(r) + ',' + m(g) + ',' + m(b) + ')';
  }
  /* Mudança 85: todas as alianças num mapa só. O país pega a cor do primeiro bloco da lista (alianças militares antes do
     BRICS; membro antes de parceiro ou suspenso, que fica em cor clara) e, se estiver em outro, ganha o contorno dele.
     Com uma aliança escolhida no filtro, só ela aparece. */
  function corDoBloco(b, papel) { return papel === 'parcial' ? clarear(b.cor, 0.55) : b.cor; }
  function corAlianca(k) {
    var so = estado.sel && estado.sel.tipo === 'b' ? blocoPorId(estado.sel.id) : null;
    if (so) { var ps = papelNoBloco(k, so); return ps ? { cor: corDoBloco(so, ps) } : null; }
    var achados = [];
    ['membro', 'parcial'].forEach(function (papel) {
      (D.aliancas || []).forEach(function (b) { if (papelNoBloco(k, b) === papel) achados.push(corDoBloco(b, papel)); });
    });
    return achados.length ? { cor: achados[0], linha: achados[1] || null } : null;
  }
  function blocosDoPais(k) {
    return (D.aliancas || []).map(function (b) { var pt = papelNoBloco(k, b); return pt ? L(b, 'nome') + (pt === 'parcial' ? ' (' + t('parcialCurto') + ')' : '') : null; }).filter(Boolean);
  }
  function textoPontoEstr(p) { // mudança 83
    return el('div', {}, [el('strong', { text: L(p, 'nome') + ' · ' + t('sitPonto')[p.situacao] }), el('br'), L(p, 'nota'), el('br'),
      el('span', { class: 'dica', text: t('fontePontos')(dataCurta(D.conf.pontos_atualizado)) })]);
  }
  function textoEvento(e) {
    return el('div', {}, [el('strong', { text: lugarEvento(e) }), el('br'), tituloExib(e.manchete), el('br'),
      el('span', { class: 'dica', text: t('eventoMeta')(e.n, relativo(e.ultimo)) + (D.paises[e.pais] ? ' · ' + t('eventoDica') : '') })]);
  }
  function tituloExib(it) { // título no idioma da página; sem tradução para ele, o inglês (e por fim o original)
    var l = estado.l;
    if (l === 'en') return it.titulo_en || it.titulo_original;
    return it['titulo_' + l] || (it.lc === l ? it.titulo_original : null) || it.titulo_en || it.titulo_original;
  }

  /* ---------- rota (#r= #p= #t= #n= &l= &h=) ---------- */
  function lerRota() {
    var q = new URLSearchParams(location.hash.replace(/^#/, ''));
    if (IDIOMAS_SITE.indexOf(q.get('l')) >= 0) estado.l = q.get('l');
    estado.cor = ['conflitos', 'aliancas'].indexOf(q.get('c')) >= 0 ? q.get('c') : 'paises';
    if (q.get('b')) estado.cor = 'aliancas'; // aliança aberta: sempre na lente de alianças (mudança 85) // ao abrir: cada país com a sua cor (links antigos com c=volume/tom abrem em Países)
    if (q.get('g')) estado.cor = 'conflitos'; // conflito aberto: sempre na lente de conflitos
    if (['12', '24', '48'].indexOf(q.get('h')) >= 0) estado.h = +q.get('h');
    // Mudança 78: só chaves próprias (#p=constructor achava o Object.prototype e quebrava a página)
    if (q.get('e') && tem(D.estadoPorId, q.get('e'))) estado.sel = { tipo: 'e', id: q.get('e') };
    else if (q.get('a') && tem(D.areaPorId, q.get('a'))) estado.sel = { tipo: 'a', id: q.get('a') };
    else if (q.get('t') && tem(D.temaPorId, q.get('t'))) estado.sel = { tipo: 't', id: q.get('t') };
    else if (q.get('n') && historiaPorId(q.get('n'))) estado.sel = { tipo: 'n', id: q.get('n') };
    else if (q.get('g') && tem(D.confPorId, q.get('g'))) estado.sel = { tipo: 'g', id: q.get('g') };
    else if (q.get('b') && blocoPorId(q.get('b'))) estado.sel = { tipo: 'b', id: q.get('b') };
    else if (q.get('p') && tem(D.paises, q.get('p'))) estado.sel = { tipo: 'p', id: q.get('p') };
    else if (q.get('r') && tem(D.macroPorId, q.get('r'))) estado.sel = { tipo: 'r', id: q.get('r') };
    else estado.sel = null;
    if (estado.sel && estado.sel.tipo !== 'r') estado.modo = 'paises';
  }
  function gravarRota() {
    var q = new URLSearchParams();
    if (estado.sel) q.set(estado.sel.tipo, estado.sel.id);
    if (estado.l !== 'en') q.set('l', estado.l);
    if (estado.h !== 24) q.set('h', String(estado.h));
    if (estado.cor !== 'paises') q.set('c', estado.cor);
    var h = q.toString();
    history.replaceState(null, '', h ? '#' + h : location.pathname + location.search);
  }

  /* ---------- mapa ---------- */
  function estiloPais(f) {
    var k = f.properties.k, r = f.properties.r, grupo = paisesDoGrupo(estado.sel);
    if (!r) return { fillColor: P.semRegiao, fillOpacity: 1, color: P.bordaRegiao, weight: 0.4 };
    var fill = corDoValor(k, r);
    var s = estado.modo === 'regioes'
      ? { fillColor: fill, fillOpacity: 1, color: P.bordaRegiao, weight: 0.4, opacity: 0.9, lineJoin: 'round' }
      : { fillColor: fill, fillOpacity: 1, color: P.bordaPais, weight: 0.8, opacity: 0.85, lineJoin: 'round' };
    if (grupo && grupo.indexOf(k) < 0) s.fillOpacity = 0.35;
    if (estado.cor === 'conflitos' && situacaoDe(k) === 'fora') { s.color = P.conf.foraLinha; s.weight = 2.2; s.opacity = 1; }
    return s;
  }
  function estiloMacro() {
    return { fill: false, color: P.bordaMacro, weight: estado.modo === 'regioes' ? 1.6 : 1 };
  }
  function estiloDisputa() {
    return { fillColor: 'url(#hachura)', fillOpacity: 1, color: P.disputa, weight: 1.1, opacity: 0.85, dashArray: '4 3' };
  }
  function estiloGuerra(f) {
    return f.properties.tipo === 'ocupado'
      ? { fillColor: 'url(#hachura-guerra)', fillOpacity: 1, color: P.guerra, weight: 1.4, opacity: 0.95 }
      : { fillColor: 'url(#hachura-contestada)', fillOpacity: 1, color: P.guerra, weight: 0.8, opacity: 0.7, dashArray: '2 3' };
  }
  function restyle() {
    camadaPaises.setStyle(estiloPais);
    camadaMacros.setStyle(estiloMacro);
    atualizarEstados();
    atualizarDestaque();
    atualizarRotulos();
  }
  /* Destaque da seleção: a área "sai" do mapa. Três camadas: sombra desfocada um pouco abaixo,
     preenchimento erguido com a cor atual e contorno escuro. Sem retângulo de foco. */
  function atualizarDestaque() {
    if (camadaDestaque) { mapa.removeLayer(camadaDestaque); camadaDestaque = null; }
    var s = estado.sel; if (!s) return;
    var contorno, preench;
    if (s.tipo === 'r') {
      contorno = G.macros.features.filter(function (f) { return f.properties.r === s.id; });
      preench = G.paises.features.filter(function (f) { return f.properties.r === s.id; });
    } else if (s.tipo === 'a') {
      preench = contorno = featuresDaArea(s.id);
    } else if (s.tipo === 'e') {
      preench = contorno = G.estados.features.filter(function (f) { return f.properties.id === s.id; });
    } else {
      var alvo = s.tipo === 'p' ? [s.id] : (paisesDoGrupo(s) || []);
      preench = contorno = G.paises.features.filter(function (f) { return alvo.indexOf(f.properties.k) >= 0; });
    }
    if (!contorno.length) return;
    var fc = function (fs) { return { type: 'FeatureCollection', features: fs }; };
    var sombra = L.geoJSON(fc(contorno), { renderer: svg, smoothFactor: 0.4, interactive: false,
      style: { stroke: false, fillColor: P.sombra, fillOpacity: P.sombraOp } });
    var cima = L.geoJSON(fc(preench), { renderer: svg, smoothFactor: 0.4, interactive: false,
      style: function (f) {
        if (s.tipo === 'a') { var h = f.properties.tipo ? estiloGuerra(f) : estiloDisputa(); return { fillColor: h.fillColor, fillOpacity: 1, color: h.color, opacity: 1, weight: h.weight, dashArray: null }; }
        if (s.tipo === 'e') { var cp = estiloPais({ properties: { k: D.estadoPorId[s.id].pais, r: (D.paises[D.estadoPorId[s.id].pais] || {}).r } }); return { fillColor: cp.fillColor, fillOpacity: 1, stroke: false }; }
        var e = estiloPais(f); return { fillColor: e.fillColor, fillOpacity: 1, color: e.color, opacity: e.opacity, weight: e.weight };
      } });
    var borda = L.geoJSON(fc(contorno), { renderer: svg, smoothFactor: 0.4, interactive: false,
      style: { fill: false, color: P.destaque, weight: 2, lineJoin: 'round' } });
    camadaDestaque = L.layerGroup([sombra, cima, borda]).addTo(mapa);
    sombra.eachLayer(function (l) { l._path.setAttribute('filter', 'url(#sombra)'); l._path.setAttribute('transform', 'translate(0 6)'); });
    cima.eachLayer(function (l) { l._path.setAttribute('transform', 'translate(0 -2)'); });
    borda.eachLayer(function (l) { l._path.setAttribute('transform', 'translate(0 -2)'); });
    if (camadaDisputa) camadaDisputa.bringToFront();
    if (camadaGuerra) camadaGuerra.bringToFront();
    if (s.tipo === 'a') { sombra.bringToFront(); cima.bringToFront(); borda.bringToFront(); } // a área selecionada fica por cima das outras hachuras
    if (camadaEstados && mapa.hasLayer(camadaEstados)) {
      if (s.tipo === 'p') { // o país está erguido: as linhas dos estados sobem junto
        camadaEstados.bringToFront();
        camadaEstados.eachLayer(function (l) { l._path.setAttribute('transform', 'translate(0 -2)'); });
      } else {
        camadaEstados.eachLayer(function (l) { l._path.removeAttribute('transform'); });
        sombra.bringToFront(); cima.bringToFront(); borda.bringToFront();
      }
    }
  }
  /* Estados (piloto: Brasil): aparecem só com o país ou um estado dele selecionado. */
  function estiloEstado() { return { fill: true, fillColor: '#000', fillOpacity: 0, color: P.bordaEstado, weight: 0.9, opacity: 1, lineJoin: 'round' }; }
  function atualizarEstados() {
    if (!camadaEstados) return;
    var k = paisDaSelecao();
    if (k && !mapa.hasLayer(camadaEstados)) camadaEstados.addTo(mapa);
    if (!k && mapa.hasLayer(camadaEstados)) mapa.removeLayer(camadaEstados);
    if (k) camadaEstados.setStyle(estiloEstado);
  }
  function ligarEstado(f, layer) {
    layer.on('mouseover', function () {
      var n = itensDoEstado(f.properties.id).length;
      layer.bindTooltip(f.properties.nome + ' · ' + t('noticiasLocais')(n), { sticky: true, className: 'rotulo-mapa', direction: 'top', offset: [0, -8] }).openTooltip();
      layer.setStyle({ weight: 2.2, color: P.destaque });
      layer.bringToFront();
    });
    layer.on('mouseout', function () { layer.unbindTooltip(); layer.setStyle(estiloEstado()); });
    layer.on('click', function (e) {
      L.DomEvent.stopPropagation(e); layer.unbindTooltip();
      selecionar({ tipo: 'e', id: f.properties.id }, false);
    });
  }
  function featuresDaArea(id) {
    var fs = (G.disputa ? G.disputa.features : []).filter(function (f) { return f.properties.a === id; });
    if (G.guerra) fs = fs.concat(G.guerra.features.filter(function (f) { return f.properties.a === id; }));
    return fs;
  }
  /* Áreas hachuradas clicáveis: abrem o painel da área com contexto, dados e notícias. */
  function ligarArea(f, layer) {
    var a = D.areaPorId[f.properties.a]; if (!a) return;
    layer.on('mouseover', function () {
      var dica = el('div', {}, [el('strong', { text: nomeArea(a) }), el('br'), campoArea(a, 'quem') || '', el('br'), el('span', { class: 'dica', text: t('dicaArea') })]);
      layer.bindTooltip(dica, { sticky: true, className: 'rotulo-mapa', direction: 'top', offset: [0, -8] }).openTooltip();
      layer.setStyle({ weight: 2.4, opacity: 1 });
    });
    layer.on('mouseout', function () { layer.unbindTooltip(); layer.setStyle(f.properties.tipo ? estiloGuerra(f) : estiloDisputa()); });
    layer.on('click', function (e) {
      L.DomEvent.stopPropagation(e); layer.unbindTooltip();
      selecionar({ tipo: 'a', id: a.id }, mapa.getZoom() < 4);
    });
  }
  function rotuloHover(f) {
    var k = f.properties.k, r = f.properties.r;
    if (!r) return null;
    return textoHover(k, r);
  }
  // Celular (mudança 44): as notícias só sobem quando a pessoa toca em "Notícias", e aí cobrem o mapa;
  // com elas fechadas o mapa usa a tela toda. Por isso não há mais margem para a gaveta.
  function margemGaveta() { return 0; }
  function voarMundo() { mapa.flyTo([28, 15], 2, { duration: 0.6 }); }
  function voarPara(centro, zoom) {
    var m = margemGaveta();
    if (m) { var pt = mapa.project(centro, zoom).add([0, m / 2]); centro = mapa.unproject(pt, zoom); }
    mapa.flyTo(centro, zoom, { duration: 0.6 });
  }
  function voarParaArea(b, zmax) {
    mapa.flyToBounds(b, { paddingTopLeft: [24, 24], paddingBottomRight: [24, 24 + margemGaveta()], maxZoom: zmax, duration: 0.6 });
  }
  function enquadrar(tipo, id) {
    if (tipo === 'r') {
      if (VISTAS[id]) voarPara(VISTAS[id][0], VISTAS[id][1] - (window.innerWidth < 820 ? 0.5 : 0));
      else if (macroLayer[id]) voarParaArea(macroLayer[id].getBounds(), 5);
    } else if (tipo === 't' || tipo === 'n' || tipo === 'g') { // tema, notícia em foco ou conflito: enquadra os países envolvidos pelos pontos dos nomes
      var pts = focoDoGrupo({ tipo: tipo, id: id }).map(function (k) { var p = D.paises[k]; return p && p.lx !== undefined ? [p.ly, p.lx] : null; })
        .filter(Boolean);
      if (pts.length) voarParaArea(L.latLngBounds(pts).pad(0.35), 4);
    } else if (tipo === 'e') {
      var be = null;
      (G.estados ? G.estados.features : []).forEach(function (f) {
        if (f.properties.id === id && f.properties.copia === 0) { var bb = L.geoJSON(f).getBounds(); be = be ? be.extend(bb) : bb; }
      });
      if (be) voarParaArea(be.pad(0.2), 6);
    } else if (tipo === 'a') {
      var ba = null;
      featuresDaArea(id).forEach(function (f) {
        if (f.properties.copia !== 0) return;
        var bb = L.geoJSON(f).getBounds(); ba = ba ? ba.extend(bb) : bb;
      });
      if (ba) voarParaArea(ba.pad(0.15), 6);
    } else if (tipo === 'p') {
      if (VISTAS_PAIS[id]) { voarPara(VISTAS_PAIS[id][0], VISTAS_PAIS[id][1]); return; }
      var b = null;
      camadaPaises.eachLayer(function (l) {
        if (l.feature.properties.k === id && l.feature.properties.copia === 0) b = b ? b.extend(l.getBounds()) : L.latLngBounds(l.getBounds().getSouthWest(), l.getBounds().getNorthEast());
      });
      if (b && b.getEast() - b.getWest() < 180) voarParaArea(b, 6);
    }
  }
  /* Mapa contínuo: cada camada é desenhada três vezes (mundo à esquerda, central e à direita).
     Com worldCopyJump, ao cruzar a linha de data o mapa volta para o mundo central sem o usuário perceber. */
  function desloca(coords, dx) {
    return typeof coords[0] === 'number' ? [coords[0] + dx, coords[1]] : coords.map(function (c) { return desloca(c, dx); });
  }
  function tresMundos(fc) {
    var out = [];
    [-360, 0, 360].forEach(function (dx) {
      fc.features.forEach(function (f) {
        out.push({ type: 'Feature', properties: Object.assign({ copia: dx }, f.properties),
          geometry: { type: f.geometry.type, coordinates: desloca(f.geometry.coordinates, dx) } });
      });
    });
    return { type: 'FeatureCollection', features: out };
  }
  /* Nomes no mapa: regiões no zoom de longe, países no zoom de perto (a partir do MIN_LABEL do Natural Earth).
     Recalculados a cada movimento: só entram os visíveis e os que não encostam num nome já colocado. */
  function quebrar(txt, max) {
    if (txt.length <= max) return [txt];
    var p = txt.split(' '), l1 = '', l2 = '';
    p.forEach(function (w) { if ((l1 + ' ' + w).trim().length <= Math.ceil(txt.length / 2) + 2 && !l2) l1 = (l1 + ' ' + w).trim(); else l2 = (l2 + ' ' + w).trim(); });
    return l2 ? [l1, l2] : [l1];
  }
  function atualizarRotulos() {
    if (!camadaRotulos) return;
    camadaRotulos.clearLayers();
    var z = mapa.getZoom(), pequeno = window.innerWidth < 820, area = mapa.getBounds();
    var cand = [];
    if (estado.modo === 'regioes') {
      Object.keys(ROTULOS_REGIAO).forEach(function (id, i) {
        if (!D.macroPorId[id]) return;
        cand.push({ ll: ROTULOS_REGIAO[id], linhas: quebrar(nomeRegiao(id).toUpperCase(), pequeno ? 12 : 16), cls: 'rotulo rotulo-regiao', fs: pequeno ? 10.5 : 12, prio: i });
      });
    } else {
      var pe = paisDaSelecao();
      if (pe) D.estados[pe].forEach(function (e) { // estados do país selecionado: sigla de longe, nome de perto
        cand.push({ ll: [e.ly, e.lx], linhas: z >= 5 ? quebrar(e.nome.toUpperCase(), 14) : [e.uf], cls: 'rotulo rotulo-estado', fs: pequeno ? 9 : 10, prio: 50 });
      });
      Object.keys(D.paises).forEach(function (k) {
        var p = D.paises[k];
        if (!p.r || p.lx === undefined || z < p.mz + (pequeno ? 1 : 0.3) || k === pe) return;
        cand.push({ ll: [p.ly, p.lx], linhas: quebrar(nomePais(k).toUpperCase(), 14), cls: 'rotulo rotulo-pais', fs: pequeno ? 9.5 : 10.5,
          prio: 100 + p.rank * 10 + p.mz });
      });
    }
    cand.sort(function (a, b) { return a.prio - b.prio; });
    var postos = [];
    cand.forEach(function (c) {
      var larg = Math.max.apply(null, c.linhas.map(function (l) { return l.length; })) * c.fs * 0.74 + 6;
      var alt = c.linhas.length * c.fs * 1.2 + 4;
      [-360, 0, 360].forEach(function (dx) {
        var ll = L.latLng(c.ll[0], c.ll[1] + dx);
        if (!area.contains(ll)) return;
        var pt = mapa.latLngToContainerPoint(ll);
        var cx = { x1: pt.x - larg / 2, x2: pt.x + larg / 2, y1: pt.y - alt / 2, y2: pt.y + alt / 2 };
        var tam = mapa.getSize();
        if (cx.x1 < 2 || cx.y1 < 2 || cx.x2 > tam.x - 2 || cx.y2 > tam.y - 2) return; // nome cortado na borda: não mostra
        if (postos.some(function (o) { return cx.x1 < o.x2 + 4 && cx.x2 > o.x1 - 4 && cx.y1 < o.y2 + 2 && cx.y2 > o.y1 - 2; })) return;
        postos.push(cx);
        var div = el('div', { class: c.cls, style: 'font-size:' + c.fs + 'px' });
        c.linhas.forEach(function (l, i) { if (i) div.appendChild(document.createElement('br')); div.appendChild(document.createTextNode(l)); });
        camadaRotulos.addLayer(L.marker(ll, { pane: 'rotulos', interactive: false, keyboard: false,
          icon: L.divIcon({ className: 'rotulo-ancora', html: div, iconSize: [larg, alt], iconAnchor: [larg / 2, alt / 2] }) }));
      });
    });
  }
  /* Hachuras e sombra em <defs> do SVG do mapa. Criadas uma vez; ao trocar o tema só as cores mudam. */
  function criarHachura() {
    var c = svg._container; if (!c) return;
    var ns = 'http://www.w3.org/2000/svg', defs = c.querySelector('defs');
    if (!defs) { defs = document.createElementNS(ns, 'defs'); c.insertBefore(defs, c.firstChild); }
    var padrao = function (id, tam, ang, fundo, traco, larg, opac) {
      var p = defs.querySelector('#' + id), r, ln;
      if (!p) {
        p = document.createElementNS(ns, 'pattern');
        p.setAttribute('id', id); p.setAttribute('patternUnits', 'userSpaceOnUse'); p.setAttribute('width', tam); p.setAttribute('height', tam);
        p.setAttribute('patternTransform', 'rotate(' + ang + ')');
        r = document.createElementNS(ns, 'rect'); r.setAttribute('width', tam); r.setAttribute('height', tam);
        ln = document.createElementNS(ns, 'line'); ln.setAttribute('x1', '0'); ln.setAttribute('y1', '0'); ln.setAttribute('x2', '0'); ln.setAttribute('y2', tam);
        ln.setAttribute('stroke-width', larg); ln.setAttribute('stroke-opacity', opac);
        p.appendChild(r); p.appendChild(ln); defs.appendChild(p);
      }
      p.querySelector('rect').setAttribute('fill', fundo);
      p.querySelector('line').setAttribute('stroke', traco);
    };
    padrao('hachura', '7', 45, P.disputaFundo, P.disputa, '1.8', '0.75');                // área disputada
    padrao('hachura-guerra', '8', -45, P.guerraFundo, P.guerra, '2.6', '0.85');          // ocupação militar
    padrao('hachura-contestada', '5', -45, P.contestFundo, P.guerra, '1', '0.5');        // zona contestada
    if (!defs.querySelector('#sombra')) {
      var fl = document.createElementNS(ns, 'filter'); fl.setAttribute('id', 'sombra');
      fl.setAttribute('x', '-30%'); fl.setAttribute('y', '-30%'); fl.setAttribute('width', '160%'); fl.setAttribute('height', '160%');
      var bl = document.createElementNS(ns, 'feGaussianBlur'); bl.setAttribute('stdDeviation', '5');
      fl.appendChild(bl); defs.appendChild(fl);
    }
  }
  function montarMapa(geoPaises, geoMacros, geoDisputa) {
    var pequeno = window.innerWidth < 820;
    mapa = L.map('mapa', { zoomSnap: 0.5, minZoom: pequeno ? 1 : 1.5, maxZoom: 7, worldCopyJump: true,
      maxBounds: [[-75, -1e5], [88, 1e5]], maxBoundsViscosity: 1, attributionControl: false });
    svg = L.svg({ padding: 0.5 });
    mapa.setView([28, 15], pequeno ? 1 : 2);
    camadaPaises = L.geoJSON(geoPaises, { renderer: svg, smoothFactor: 0.4, style: estiloPais, onEachFeature: function (f, layer) {
      if (!f.properties.r) return;
      layer.on('mouseover', function () {
        var txt = rotuloHover(f); if (!txt) return;
        layer.bindTooltip(txt, { sticky: true, className: 'rotulo-mapa', direction: 'top', offset: [0, -8] }).openTooltip();
        if (estado.modo === 'paises') layer.setStyle({ weight: 2, color: P.destaque });
      });
      layer.on('mouseout', function () { layer.unbindTooltip(); camadaPaises.resetStyle(layer); });
      layer.on('click', function () {
        layer.unbindTooltip();
        if (estado.modo === 'regioes') selecionar({ tipo: 'r', id: f.properties.r }, true);
        else selecionar({ tipo: 'p', id: f.properties.k }, false);
      });
    } }).addTo(mapa);
    camadaMacros = L.geoJSON(geoMacros, { renderer: svg, smoothFactor: 0.4, interactive: false, style: estiloMacro,
      onEachFeature: function (f, layer) { if (f.properties.copia === 0) macroLayer[f.properties.r] = layer; } }).addTo(mapa);
    camadaDisputa = L.geoJSON(geoDisputa, { renderer: svg, smoothFactor: 0.4, style: estiloDisputa, onEachFeature: ligarArea }).addTo(mapa);
    if (G.guerra) camadaGuerra = L.geoJSON(G.guerra, { renderer: svg, smoothFactor: 0.4, style: estiloGuerra, onEachFeature: ligarArea }).addTo(mapa);
    if (G.estados) camadaEstados = L.geoJSON(G.estados, { renderer: svg, smoothFactor: 0.4, style: estiloEstado, onEachFeature: ligarEstado });
    criarHachura();
    mapa.createPane('rotulos').style.zIndex = 450;
    camadaRotulos = L.layerGroup().addTo(mapa);
    mapa.on('moveend', atualizarRotulos);
    mapa.on('movestart zoomstart', function () {
      [camadaPaises, camadaDisputa, camadaGuerra, camadaEstados].forEach(function (c) { if (c) c.eachLayer(function (l) { l.unbindTooltip(); }); });
    });
    mapa.on('zoomend', function () {
      var m = mapa.getZoom() >= LIMIAR_PAISES ? 'paises' : 'regioes';
      if (m !== modoAuto) { modoAuto = m; if (estado.modo !== m) { estado.modo = m; atualizarModo(); restyle(); } }
    });
  }

  /* ---------- painel ---------- */
  /* Cartão de notícia: o título é o único link para a matéria; numa linha só, veículo · idioma · hora e selos.
     Mudança 63: saiu o atalho "Traduzir" (Google Tradutor), a pedido do mantenedor; às vezes dava erro. */
  function cartao(it, opc) {
    var exib = tituloExib(it);
    var link = urlSegura(it.url) ? it.url : null;
    var titulo = el('h3', { class: 'titulo' }, [link ? el('a', { href: link, target: '_blank', rel: 'noopener noreferrer', text: exib }) : exib]);
    var filhos = [titulo];
    if (exib !== it.titulo_original) filhos.push(el('p', { class: 'original', lang: it.lc || '', text: it.titulo_original }));
    var fora = etiquetaExterior(it);
    if (fora) filhos.push(fora);
    var idioma = (IDIOMAS[estado.l] || {})[it.idioma] || it.idioma;
    var meta = el('div', { class: 'meta' }, [
      el('span', { class: 'veiculo', text: it.veiculo_nome || it.veiculo, title: it.veiculo }),
      idioma ? el('span', { class: 'ponto', text: idioma }) : null,
      el('time', { class: 'ponto', datetime: it.visto_em, title: fmtData[estado.l].format(new Date(it.visto_em)), text: relativo(it.visto_em) }),
      (function () { // painel da região: quantos veículos deram a mesma história
        var h = opc && opc.repercussao ? historiaDoItem(it.id) : null;
        return h && h.nVeiculos > 1 ? el('span', { class: 'ponto repercussao', text: t('veiculosCurto')(h.nVeiculos) }) : null;
      })(),
      it.midia_estatal ? el('span', { class: 'selo', text: t('estatal') }) : null,
      it.midia_exilio ? el('span', { class: 'selo exilio', text: t('exilio') }) : null
    ]);
    filhos.push(meta);
    return el('article', { class: 'item' }, filhos);
  }
  /* Mudança 51: abas "Exterior" (nível 1, envolve outro país) e "Dentro do país" (nível 2) no painel do país.
     A aba escolhida vale para os próximos países; aba vazia cede a vez para a outra. Troca sem redesenhar o painel. */
  function abasNoticias(abas) {
    var atual = estado.abaPais || 'fora';
    var achada = abas.filter(function (a) { return a.id === atual; })[0];
    if (!achada || (!achada.n && abas.some(function (a) { return a.n; }))) atual = (abas.filter(function (a) { return a.n; })[0] || abas[0]).id;
    var corpo = el('div', { class: 'aba-conteudo', role: 'tabpanel' });
    var botoes = abas.map(function (a) {
      return el('button', { type: 'button', role: 'tab', class: 'aba', id: 'aba-' + a.id, 'aria-selected': a.id === atual ? 'true' : 'false',
        on: { click: function () { estado.abaPais = a.id; mostrar(a.id); } } }, [a.rotulo, el('span', { class: 'n', text: num(a.n) })]);
    });
    function mostrar(id) {
      botoes.forEach(function (b, i) { b.setAttribute('aria-selected', abas[i].id === id ? 'true' : 'false'); });
      corpo.textContent = '';
      corpo.setAttribute('aria-labelledby', 'aba-' + id);
      var aba = abas.filter(function (a) { return a.id === id; })[0];
      lista(aba.itens, { repercussao: aba.repercussao }).forEach(function (n) { corpo.appendChild(n); });
    }
    mostrar(atual);
    return el('div', { class: 'abas-bloco' }, [el('div', { class: 'abas-noticias', role: 'tablist', 'aria-label': t('abasNoticias') }, botoes), corpo]);
  }
  /* Mudança 58: painel da macrorregião com as notícias mais repercutidas, em abas como no país.
     "Dentro da região": notícias de dentro de cada país (nível 2) e as que só envolvem países da própria região
     (ex.: Brasil × Argentina na América do Sul). "Exterior": as que envolvem algum país de fora (ou não dizem qual).
     Ordem: repercussão da história (países e veículos que noticiaram), depois a mais recente; uma notícia por história. */
  var indiceHist = { de: null, mapa: {} };
  function historiaDoItem(id) {
    var hs = historias();
    if (indiceHist.de !== hs) { indiceHist = { de: hs, mapa: {} }; hs.forEach(function (h) { h.itens.forEach(function (i) { indiceHist.mapa[i.id] = h; }); }); }
    return indiceHist.mapa[id] || null;
  }
  function topDaRegiao(itens, limite) {
    var vistos = {}, unicos = [];
    itens.forEach(function (i) { // os itens vêm do mais recente para o mais antigo: fica a matéria mais recente de cada história
      var h = historiaDoItem(i.id), chave = h ? h.id : i.id;
      if (!vistos[chave]) { vistos[chave] = 1; unicos.push({ it: i, p: h ? h.pontos : 0 }); }
    });
    unicos.sort(function (a, b) { return b.p - a.p || (b.it.visto_em < a.it.visto_em ? -1 : 1); });
    return variar(unicos.map(function (x) { return x.it; }), limite, 4);
  }
  function abasDaRegiao(r, it) {
    var daRegiao = {}; r.paises.forEach(function (k) { daRegiao[k] = 1; });
    var fora = [], dentro = [];
    it.forEach(function (i) {
      if (i.nivel !== 1) { dentro.push(i); return; }
      var outros = paisesCitados([i.titulo_en, i.titulo_pt, i.titulo_original].filter(Boolean).join(' | ')).filter(function (k) { return k !== i.pais; });
      (outros.length && outros.every(function (k) { return daRegiao[k]; }) ? dentro : fora).push(i);
    });
    return [{ id: 'fora', rotulo: t('abaExterior'), itens: topDaRegiao(fora, 12), n: fora.length, repercussao: true },
            { id: 'dentro', rotulo: t('abaDentroRegiao'), itens: topDaRegiao(dentro, 12), n: dentro.length, repercussao: true }];
  }
  /* Mudança 50: notícia do país que fala do exterior ganha uma etiqueta com os países citados no título
     (🌐 China · Coreia do Norte); tocar no nome abre o país. Sem país no título, mas só com lugares de fora: "Exterior". */
  function etiquetaExterior(it) {
    if (it.nivel !== 1 && !it.ex) return null;
    var outros = paisesCitados([it.titulo_en, it.titulo_pt, it.titulo_original].filter(Boolean).join(' | '))
      .filter(function (k) { return k !== it.pais && D.paises[k]; })
      .sort(function (a, b) { return nomePais(a).localeCompare(nomePais(b)); });
    if (!outros.length && !it.ex) return null;
    var filhos = [el('span', { class: 'globo', 'aria-hidden': 'true', text: '🌐' })];
    if (!outros.length) filhos.push(el('span', { class: 'pais-citado so-texto', text: t('exterior') }));
    outros.slice(0, 3).forEach(function (k) {
      filhos.push(el('button', { type: 'button', class: 'pais-citado', text: nomePais(k),
        on: { click: function () { selecionar({ tipo: 'p', id: k }, true); } } }));
    });
    if (outros.length > 3) filhos.push(el('span', { class: 'pais-citado so-texto', text: '+' + (outros.length - 3) }));
    return el('div', { class: 'citados', 'aria-label': t('sobrePaises') + ': ' + (outros.map(nomePais).join(', ') || t('exterior')) }, filhos);
  }
  function lista(itens, opc) {
    if (!itens.length) return [el('p', { class: 'vazio', text: t('semNoticias') })];
    return itens.map(function (it) { return cartao(it, opc); });
  }
  var PAINEL_N = null; // total de notícias do painel atual (o botão Notícias do celular mostra)
  function resumo(itens) {
    if (PAINEL_N === null) PAINEL_N = itens.length;
    var ps = {}; itens.forEach(function (i) { ps[i.pais] = 1; });
    return t('noticias')(itens.length) + ' ' + t('dePaises')(Object.keys(ps).length) + ' · ' + t('periodo')(estado.h);
  }
  function botaoPais(iso) {
    var n = itensDe([iso]).length, col = coletado(iso);
    return el('button', { type: 'button', class: col && n ? '' : 'sem', on: { click: function () { selecionar({ tipo: 'p', id: iso }, true); } } },
      [nomePais(iso), col ? el('span', { class: 'n', text: num(n) }) : null]);
  }
  function renderPainel() {
    var c = document.getElementById('painel-conteudo'); c.textContent = ''; PAINEL_N = null;
    var s = estado.sel, add = function (n) { if (n) c.appendChild(n); };
    if (!D.gerado) add(el('p', { class: 'aviso', text: t('aindaNao') }));
    if (!s) {
      var todos = itensDe(Object.keys(D.porPais));
      add(el('div', { class: 'tipo', text: t('mundo') }));
      add(el('h2', { text: t('ultimas') }));
      add(el('p', { class: 'resumo', text: resumo(todos) }));
      var regs = D.macros.map(function (r) { return { r: r, v: volRegiao(r.id) }; }).filter(function (x) { return x.v; })
        .sort(function (a, b) { return b.v - a.v; });
      if (regs.length) {
        add(el('div', { class: 'secao', text: t('regioesMaisAtivas') }));
        add(el('div', { class: 'lista-paises' }, regs.map(function (x) {
          return el('button', { type: 'button', on: { click: function () { selecionar({ tipo: 'r', id: x.r.id }, true); } } },
            [nomeRegiao(x.r.id), el('span', { class: 'n', text: num(x.v) })]);
        })));
      }
      // Mundo = nível 1: notícias que envolvem mais de um país (dados antigos sem nível: as mais geopolíticas)
      var n1 = todos.filter(function (i) { return i.nivel === 1 || (i.nivel === undefined && (i.pontos || 0) >= 3); });
      add(el('div', { class: 'secao', text: t('destaquesMundo') }));
      add(el('p', { class: 'dica-secao', text: t('nivelMundoDica') }));
      lista(variar(n1.length ? n1 : todos, 12, 2)).forEach(add);
    } else if (s.tipo === 'r') {
      var r = D.macroPorId[s.id], it = itensDe(r.paises);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); mapa.flyTo([28, 15], 2, { duration: 0.6 }); } } }));
      add(el('div', { class: 'tipo', text: t('regiao') }));
      add(el('h2', { text: nomeRegiao(s.id) }));
      add(el('p', { class: 'resumo', text: resumo(it) }));
      add(el('div', { class: 'secao', text: t('paisesDaRegiao') }));
      var membros = r.paises.slice().sort(function (a, b) { return (itensDe([b]).length - itensDe([a]).length) || nomePais(a).localeCompare(nomePais(b)); });
      add(el('div', { class: 'lista-paises' }, membros.map(botaoPais)));
      add(abasNoticias(abasDaRegiao(r, it)));
    } else if (s.tipo === 'p') {
      var p = D.paises[s.id], itp = itensDe([s.id]);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(nomeRegiao(p.r)), on: { click: function () { selecionar({ tipo: 'r', id: p.r }, true); } } }));
      add(el('div', { class: 'tipo', text: t('pais') + ' · ' + nomeRegiao(p.r) }));
      add(el('h2', { text: nomePais(s.id) }));
      var blp = blocosDoPais(s.id);
      if (blp.length) add(el('p', { class: 'blocos-pais', text: t('blocosPais') + blp.join(' · ') })); // mudança 84
      var evp = eventosDe(s.id);
      var alp = evp.filter(function (e) { return e.alerta; })[0]; // mudança 92: em apuração ou confirmado
      if (alp) add(el('div', { class: 'aviso alerta-agora' + (alp.confirmado ? ' confirmado' : '') }, [el('div', { class: 'titulo-aviso', text: t(alp.confirmado ? 'agoraConfirmado' : 'agoraRotulo') }),
        el('p', { text: alp.confirmado ? t('alertaConfirmadoAviso')(alp.n, alp.confirmado_por) : t('alertaAviso') })]));
      if (evp.length) { // mudança 81: ataques noticiados com lugar, das últimas 12 h
        add(el('div', { class: 'secao', text: t('ataquesPais') }));
        add(el('ul', { class: 'eventos-lista' }, evp.map(function (e) {
          return el('li', { class: e.alerta ? 'alerta' : '' }, [urlSegura(e.manchete.url) ? el('a', { href: e.manchete.url, target: '_blank', rel: 'noopener noreferrer', text: tituloExib(e.manchete) }) : el('span', { text: tituloExib(e.manchete) }), el('br'),
            el('span', { class: 'meta', text: lugarEvento(e) + ' · ' + t('eventoMeta')(e.n, relativo(e.ultimo)) })]);
        })));
      }
      var conf = D.conf && D.conf.paises && D.conf.paises[s.id];
      if (conf) { // situação de conflito: classificação curada, com o motivo e a fonte
        add(el('div', { class: 'aviso situacao sit-' + conf.situacao }, [el('div', { class: 'titulo-aviso', text: t('situacaoPais') + ': ' + t('sit')[conf.situacao] })]
          .concat(conf.conflitos.map(function (id) {
            var cf = D.confPorId[id]; if (!cf) return null;
            var meta = [L(cf, 'partes'), t('desde') + ' ' + L(cf, 'desde')];
            if (cf.mortos_2026) meta.push(t('mortos26')(cf.mortos_2026));
            return el('p', {}, [el('a', { href: '#g=' + cf.id, class: 'nome-conf', text: L(cf, 'nome'),
              on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'g', id: cf.id }, true); } } }), el('br'), meta.join(' · '), el('br'),
              el('span', { class: 'sit-texto', text: L(cf, 'situacao') })]);
          }).filter(Boolean)).concat([el('p', { class: 'fonte-conf', text: t('fonteConf')(dataCurta(D.conf.atualizado)) })])));
      }
      if (G.guerraMeta && s.id === 'UA') add(el('p', { class: 'aviso guerra' }, [t('ocupacaoUA')(dataCurta(G.guerraMeta.data)) + ' ',
        el('a', { href: '#a=ucrania', text: t('verArea') + ' →', on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'a', id: 'ucrania' }, true); } } })]));
      var dele = D.areas.filter(function (a) { return (a.paises || []).indexOf(s.id) >= 0 && (a.id !== 'ucrania' || s.id !== 'UA'); });
      if (dele.length) { // aviso de disputa, como o de guerra: qual área e quem disputa
        add(el('div', { class: 'aviso disputa' }, [el('div', { class: 'titulo-aviso', text: t('disputasDoPais') })].concat(dele.map(function (a) {
          return el('p', {}, [el('a', { href: '#a=' + a.id, text: nomeArea(a), on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'a', id: a.id }, true); } } }),
            ' · ' + campoArea(a, 'quem')]);
        }))));
      }
      if (p.ver !== undefined) {
        add(el('p', { class: 'aviso' }, p.ver ? [t('ver'), el('a', { href: '#p=' + p.ver, text: nomePais(p.ver), on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'p', id: p.ver }, true); } } }), '.'] : [t('semFonte')]));
      } else if (!coletado(s.id)) {
        add(el('p', { class: 'aviso', text: t('semColeta') }));
      } else {
        add(el('p', { class: 'resumo', text: resumo(itp) }));
        if (estado.cor === 'tom' && D.tom[s.id] !== undefined) add(el('p', { class: 'dica-secao', text: t('tomPainel')(fmtTom(D.tom[s.id])) }));
        if (D.estados[s.id]) { // piloto: estados com as notícias locais
          var ests = D.estados[s.id].map(function (e) { return { e: e, n: itensDoEstado(e.id).length }; })
            .sort(function (a, b) { return (b.n - a.n) || a.e.nome.localeCompare(b.e.nome); });
          add(el('div', { class: 'secao', text: t('estadosLocais') }));
          add(el('div', { class: 'lista-paises estados' }, ests.map(function (x) {
            return el('button', { type: 'button', class: x.n ? '' : 'sem', title: x.e.nome, on: { click: function () { selecionar({ tipo: 'e', id: x.e.id }, true); } } },
              [x.e.uf, x.n ? el('span', { class: 'n', text: num(x.n) }) : null]);
          })));
        }
        var p1 = itp.filter(function (i) { return i.nivel === 1; }), p2 = itp.filter(function (i) { return i.nivel !== 1; });
        add(abasNoticias([{ id: 'fora', rotulo: t('abaExterior'), itens: variar(p1, 10, 10), n: p1.length },
                          { id: 'dentro', rotulo: t('abaDentro'), itens: variar(p2, 12, 12), n: p2.length }]));
      }
    } else if (s.tipo === 'e') {
      var es = D.estadoPorId[s.id], ite = itensDoEstado(s.id);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(nomePais(es.pais)), on: { click: function () { selecionar({ tipo: 'p', id: es.pais }, true); } } }));
      add(el('div', { class: 'tipo', text: t('estado') + ' · ' + nomePais(es.pais) }));
      add(el('h2', { text: es.nome }));
      add(el('p', { class: 'resumo', text: t('noticiasLocais')(ite.length) + ' · ' + t('periodo')(estado.h) }));
      add(el('p', { class: 'dica-secao', text: t('dicaEstado') }));
      if (ite.length) lista(variar(ite, 15, 15)).forEach(add);
      else add(el('p', { class: 'vazio', text: t('semLocais')(estado.h) }));
    } else if (s.tipo === 'a') {
      var ar = D.areaPorId[s.id], ita = itensDaArea(s.id);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); } } }));
      add(el('div', { class: 'tipo', text: ar.tipo === 'guerra' ? t('areaGuerra') : t('areaDisputa') }));
      add(el('h2', { text: nomeArea(ar) }));
      add(el('dl', { class: 'ficha-area ' + ar.tipo }, [
        el('dt', { text: ar.tipo === 'guerra' ? t('emGuerra') : t('quemDisputa') }), el('dd', { class: 'lados', text: campoArea(ar, 'quem') }),
        el('dt', { text: t('quemControla') }), el('dd', { text: campoArea(ar, 'controle') }),
        el('dt', { text: t('porque') }), el('dd', { text: campoArea(ar, 'motivo') })
      ]));
      if (ar.deepstate && G.guerraMeta && G.guerraMeta.ocupado_km2) add(dadosGuerra(G.guerraMeta));
      var cfa = (D.conf && D.conf.conflitos || []).filter(function (x) { return x.area === s.id; })[0];
      if (cfa) add(el('p', {}, [el('a', { href: '#g=' + cfa.id, text: t('verConflito') + ': ' + L(cfa, 'nome') + ' →',
        on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'g', id: cfa.id }, true); } } })]));
      if (campoArea(ar, 'nota')) add(el('p', { class: 'nota-area', text: campoArea(ar, 'nota') }));
      add(el('div', { class: 'secao', text: t('paisesEnvolvidos') }));
      add(el('div', { class: 'lista-paises' }, (ar.paises || []).filter(function (i) { return D.paises[i]; }).map(botaoPais)));
      add(el('div', { class: 'secao', text: t('noticiasArea') }));
      if (ita.length) { add(el('p', { class: 'resumo', text: resumo(ita) })); lista(variar(ita, 15, 5)).forEach(add); }
      else add(el('p', { class: 'vazio', text: t('semNoticiasArea')(estado.h) }));
    } else if (s.tipo === 'b') { // mudança 85: painel da aliança
      var bb = blocoPorId(s.id);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); } } }));
      add(el('div', { class: 'tipo', text: t('tipoAlianca') }));
      add(el('h2', {}, [el('span', { class: 'amostra-bloco', style: 'background:' + bb.cor }), L(bb, 'nome')]));
      add(el('p', { class: 'resumo', text: L(bb, 'desc') }));
      add(el('div', { class: 'secao', text: t('membrosBloco')(bb.membros.length) }));
      add(el('div', { class: 'lista-paises' }, bb.membros.filter(function (k) { return D.paises[k]; }).sort(function (a, b) { return nomePais(a).localeCompare(nomePais(b), estado.l); }).map(botaoPais)));
      if ((bb.parciais || []).length) {
        add(el('div', { class: 'secao', text: t('legParcial') }));
        add(el('p', { class: 'dica-secao', text: L(bb, 'parcial') }));
        add(el('div', { class: 'lista-paises' }, bb.parciais.filter(function (k) { return D.paises[k]; }).map(botaoPais)));
      }
      add(el('p', { class: 'dica-secao', text: t('fonteAliancas')(bb.fonte, dataCurta(D.aliancasEm)) }));
      var itb = itensDoBloco(bb); // mudança 86: notícias que citam o bloco
      add(el('div', { class: 'secao', text: t('noticiasBloco') }));
      if (itb.length) lista(variar(itb, 15, 4)).forEach(add);
      else add(el('p', { class: 'vazio', text: t('semNoticiasBloco')(estado.h) }));
    } else if (s.tipo === 'g') {
      var cf = D.confPorId[s.id], itg = itensDoConflito(cf);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); } } }));
      add(el('div', { class: 'tipo', text: t('tipoConf')[cf.tipo] }));
      add(el('h2', { text: L(cf, 'nome') }));
      var metaG = [L(cf, 'partes'), t('desde') + ' ' + L(cf, 'desde')];
      if (cf.mortos_2026) metaG.push(t('mortos26')(cf.mortos_2026));
      add(el('div', { class: 'aviso situacao sit-' + cf.tipo }, [el('p', { text: metaG.join(' · ') }),
        el('p', { class: 'sit-texto', text: L(cf, 'situacao') }),
        el('p', { class: 'fonte-conf', text: t('fonteConf')(dataCurta(D.conf.atualizado)) })]));
      if (cf.area && D.areaPorId[cf.area]) { // guerra com área ocupada: dados do DeepStateMap e atalho para a área
        if (D.areaPorId[cf.area].deepstate && G.guerraMeta && G.guerraMeta.ocupado_km2) add(dadosGuerra(G.guerraMeta));
        add(el('p', {}, [el('a', { href: '#a=' + cf.area, text: t('verOcupada') + ' →', on: { click: function (e) { e.preventDefault(); selecionar({ tipo: 'a', id: cf.area }, true); } } })]));
      }
      add(el('div', { class: 'secao', text: t('papeis') }));
      ['guerra', 'fora', 'conflito', 'atingido', 'tensao'].forEach(function (papel) {
        var ks = Object.keys(cf.paises).filter(function (k) { return cf.paises[k] === papel && D.paises[k]; });
        if (!ks.length) return;
        add(el('p', { class: 'papel-conf', text: t('sit')[papel] }));
        add(el('div', { class: 'lista-paises' }, ks.map(botaoPais)));
      });
      add(el('div', { class: 'secao', text: t('noticiasConflito') }));
      if (itg.length) { add(el('p', { class: 'resumo', text: resumo(itg) })); lista(variar(itg, 15, 4)).forEach(add); }
      else add(el('p', { class: 'vazio', text: t('semNoticiasConflito')(estado.h) }));
    } else if (s.tipo === 't') {
      var tm = D.temaPorId[s.id];
      var itt = D.itens.filter(function (i) { return i.nivel !== 3 && (i.temas || []).indexOf(s.id) >= 0 && noPeriodo(i); })
        .sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; });
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); } } }));
      add(el('div', { class: 'tipo', text: t('tema') }));
      add(el('h2', { text: nomeTema(tm) }));
      var ctx = L(tm, 'contexto');
      if (ctx) add(el('p', { class: 'contexto', text: ctx }));
      add(el('div', { class: 'lista-paises' }, (tm.paises || []).filter(function (i) { return D.paises[i]; }).map(botaoPais)));
      add(el('p', { class: 'resumo', text: resumo(itt) }));
      lista(variar(itt, 15, 4)).forEach(add);
    } else if (s.tipo === 'n') {
      var hi = historiaPorId(s.id), top = historiasFoco(), pos = top.indexOf(hi);
      add(el('button', { type: 'button', class: 'voltar', text: t('voltar')(t('mundo')), on: { click: function () { selecionar(null, false); } } }));
      add(el('div', { class: 'tipo', text: t('focoTipo') + (pos >= 0 ? ' · ' + t('posFoco')(pos + 1, top.length) : '') }));
      if (!hi) { add(el('p', { class: 'vazio', text: t('focoSumiu') })); }
      else {
        add(el('h2', { text: tituloExib(mancheteDe(hi)) }));
        add(el('p', { class: 'resumo', text: t('repercussao')(hi.nVeiculos, hi.paisesFonte.length) + ' · ' + relativo(hi.recente) }));
        add(el('p', { class: 'dica-secao', text: t('focoDica') }));
        var cfh = conflitoDaHistoria(hi);
        if (cfh) {
          add(el('div', { class: 'secao', text: t('focoConflito') }));
          add(el('div', { class: 'lista-paises' }, [el('button', { type: 'button', text: nomeConflito(cfh),
            on: { click: function () { selecionar({ tipo: 'g', id: cfh.id }, true); } } })]));
        }
        if (hi.envolvidos.length) {
          add(el('div', { class: 'secao', text: t('paisesEnvolvidos') }));
          add(el('div', { class: 'lista-paises' }, hi.envolvidos.filter(function (k) { return D.paises[k]; }).map(botaoPais)));
        }
        add(el('div', { class: 'secao', text: t('comoCadaPais') }));
        hi.paisesFonte.forEach(function (k) {
          add(el('button', { type: 'button', class: 'pais-fonte', text: nomePais(k), on: { click: function () { selecionar({ tipo: 'p', id: k }, true); } } }));
          lista(hi.itens.filter(function (i) { return i.pais === k; })).forEach(add);
        });
      }
    }
    c.scrollTop = 0;
    var h2 = c.querySelector('h2'), viva = document.getElementById('anuncio');
    if (viva && h2) viva.textContent = h2.textContent;
    atualizarBotaoNoticias();
  }
  /* Celular: botão Notícias (abaixo da Legenda) abre as notícias; "← Mundo" volta para o mundo */
  function atualizarBotaoNoticias() {
    var b = document.getElementById('noticias-botao'), v = document.getElementById('voltar-mundo');
    if (b) {
      var n = PAINEL_N !== null ? PAINEL_N : document.querySelectorAll('#painel-conteudo .item').length;
      document.getElementById('noticias-botao-n').textContent = num(n);
      b.setAttribute('aria-label', t('abrirNoticias')(num(n)));
    }
    if (v) v.hidden = !estado.sel;
  }
  function abrirNoticias(abrir) {
    var p = document.getElementById('painel'), b = document.getElementById('noticias-botao');
    p.classList.toggle('aberto', abrir);
    if (b) b.setAttribute('aria-expanded', abrir ? 'true' : 'false');
    if (abrir) p.scrollTop = 0;
  }
  /* Mudança 52: no celular, arrastar as notícias para baixo fecha o painel e mostra o mapa.
     Vale pela alça ou pela lista quando ela já está no topo (aí puxar para baixo não rola nada).
     Soltando depois de 1/4 da altura, ou num puxão rápido, fecha; senão o painel volta para o lugar. */
  function arrastarParaFechar() {
    var p = document.getElementById('painel'), alca = document.getElementById('alca');
    var celular = window.matchMedia('(max-width: 820px)');
    var x0 = 0, y0 = 0, yAnt = 0, tAnt = 0, vel = 0, dy = 0, modo = 'nada', pelaAlca = false, arrastou = false;
    p.addEventListener('touchstart', function (e) {
      arrastou = false;
      if (!celular.matches || !p.classList.contains('aberto') || e.touches.length !== 1) { modo = 'nada'; return; }
      x0 = e.touches[0].clientX; y0 = yAnt = e.touches[0].clientY; tAnt = Date.now(); vel = 0; dy = 0;
      modo = 'decidir'; pelaAlca = alca.contains(e.target);
    }, { passive: true });
    p.addEventListener('touchmove', function (e) {
      if (modo !== 'decidir' && modo !== 'puxar') return;
      var y = e.touches[0].clientY, mx = e.touches[0].clientX - x0, my = y - y0, agora = Date.now();
      if (modo === 'decidir') {
        if (Math.abs(my) < 6 && Math.abs(mx) < 6) return;
        if (my <= 0 || Math.abs(my) < Math.abs(mx) || (!pelaAlca && p.scrollTop > 0)) { modo = 'rolar'; return; }
        modo = 'puxar'; arrastou = true; y0 = y; p.style.transition = 'none';
      }
      if (e.cancelable) e.preventDefault();
      vel = 0.7 * ((y - yAnt) / Math.max(1, agora - tAnt)) + 0.3 * vel; yAnt = y; tAnt = agora;
      dy = Math.max(0, y - y0);
      p.style.transform = 'translateY(' + dy + 'px)';
    }, { passive: false });
    function soltar() {
      if (modo !== 'puxar') { modo = 'nada'; return; }
      modo = 'nada';
      var fecha = dy > p.offsetHeight * 0.25 || (dy > 30 && vel > 0.35);
      p.style.transition = ''; p.style.transform = ''; // a transição do CSS leva do ponto do dedo até o fim
      if (fecha) abrirNoticias(false);
    }
    p.addEventListener('touchend', soltar);
    p.addEventListener('touchcancel', soltar);
    // "Mapa ✕" continua fechando com um toque; depois de um arrasto, o clique que o navegador às vezes solta é ignorado
    alca.addEventListener('click', function () { if (arrastou) { arrastou = false; return; } abrirNoticias(false); });
  }
  function dadosGuerra(m) { // área ocupada, zona contestada e variação na última semana
    var linhas = [el('p', { class: 'grande', text: t('ocupadoKm')(num(m.ocupado_km2), num(m.ocupado_pct) + '%') })];
    if (m.contestado_km2) linhas.push(el('p', { text: t('contestadoKm')(num(m.contestado_km2)) }));
    var h = (m.historico || []).slice().sort(function (a, b) { return a.data < b.data ? -1 : 1; }), ult = h[h.length - 1];
    if (ult) {
      var limite = new Date(Date.parse(ult.data) - 6 * 864e5).toISOString().slice(0, 10);
      var base = h.filter(function (x) { return x.data <= limite; }).pop();
      if (base) linhas.push(el('p', { text: t('variacao')(ult.ocupado_km2 - base.ocupado_km2, dataCurta(base.data)) }));
    }
    linhas.push(el('p', { class: 'fonte', text: t('fonteGuerra')(dataCurta(m.data)) }));
    return el('div', { class: 'dados-guerra' }, linhas);
  }
  function renderRodape() {
    var r = document.getElementById('rodape'); r.textContent = '';
    if (D.gerado) r.appendChild(el('p', { text: t('atualizado')(fmtData[estado.l].format(new Date(D.gerado))) }));
    if (D.teste && D.coletados) r.appendChild(el('p', { text: t('teste')(D.coletados.length) }));
    r.appendChild(el('p', { text: t(D.fontesConhecidas ? 'avisoFontes' : 'aviso') }));
    r.appendChild(el('p', { text: t('fronteiras') }));
    if (G.guerraMeta) r.appendChild(el('p', {}, [t('creditoGuerra'), el('a', { href: 'https://deepstatemap.live', target: '_blank', rel: 'noopener noreferrer', text: 'DeepStateMap' }), ', ' + dataCurta(G.guerraMeta.data) + '.']));
    r.appendChild(el('p', {}, [t('creditos'), el('a', { href: 'https://www.naturalearthdata.com', target: '_blank', rel: 'noopener noreferrer', text: 'Natural Earth' }),
      t('creditosE'), el('a', { href: 'https://www.gdeltproject.org', target: '_blank', rel: 'noopener noreferrer', text: 'GDELT' }), '.']));
    // crédito pedido pela licença do NLLB (CC-BY-NC 4.0) — mudança 48
    r.appendChild(el('p', {}, [t('creditoTraducao'), el('a', { href: 'https://ai.meta.com/research/no-language-left-behind/', target: '_blank', rel: 'noopener noreferrer', text: 'NLLB-200 (Meta)' }),
      ', CC BY-NC 4.0.']));  // o Argos saiu na mudança 77
  }
  function mudarCor(m) { estado.cor = m; gravarRota(); renderLentes(); renderLegenda(); renderTemas(); renderPainel(); restyle(); }
  /* Lentes (Cor por): no alto do mapa, à direita; no celular, uma lista compacta */
  // Fase de testes (01/12/2026): só Países e Conflitos. As lentes Notícias ('volume') e Tom saíram do menu;
  // o código delas fica, para voltar se precisar: ['volume', 'corNoticias'], ['tom', 'corTom'].
  var LENTES = [['paises', 'corPaises'], ['conflitos', 'corConflitos'], ['aliancas', 'corAliancas']]; // mudança 84: + Alianças // mudança 56: a lente "paises" aparece como "Mundo", para não repetir o "Países" de "Regiões | Países"
  function renderLentes() {
    // Mudança 55: só os dois botões (Países e Conflitos), sem o rótulo "Cor por", também no celular
    var bs = document.getElementById('lentes-botoes');
    if (!bs) return;
    bs.textContent = '';
    bs.setAttribute('aria-label', t('corPor'));
    LENTES.forEach(function (x) {
      bs.appendChild(el('button', { type: 'button', 'aria-pressed': estado.cor === x[0] ? 'true' : 'false', text: t(x[1]), on: { click: function () { mudarCor(x[0]); } } }));
    });
  }
  function renderLegenda() {
    var g = document.getElementById('legenda'); g.textContent = ''; g.removeAttribute('aria-hidden');
    var porTom = estado.cor === 'tom', soPaises = estado.cor === 'paises' || estado.cor === 'conflitos' || estado.cor === 'aliancas';
    if (estado.cor === 'aliancas' && (D.aliancas || []).length) { // mudança 85: as cores de todas as alianças; o filtro do topo escolhe uma
      g.appendChild(el('div', { text: t('legAliancas') }));
      D.aliancas.forEach(function (b) {
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + b.cor }), L(b, 'nome')]));
      });
      g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + clarear('#777777', 0.55) }), t('legParcial')]));
      g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra amostra-contorno' }), t('legContornoBloco')]));
      g.appendChild(el('div', { class: 'dica', text: t('dicaFiltroAlianca') }));
      g.appendChild(el('div', { class: 'dica', text: t('fonteAliancasGeral')(dataCurta(D.aliancasEm)) }));
    }
    if (estado.cor === 'conflitos') {
      g.appendChild(el('div', { text: t('legConflitos') }));
      ['guerra', 'conflito', 'fora', 'atingido', 'tensao', 'nenhum'].forEach(function (sc) {
        var amostra = sc === 'fora' ? 'background:' + P.conf.nenhum + ';border:2px solid ' + P.conf.foraLinha : 'background:' + P.conf[sc];
        var dica = sc === 'fora' ? ' (' + t('foraDica') + ')' : sc === 'atingido' ? ' (' + t('terceiroDica') + ')' : '';
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: amostra }), t('sit')[sc] + dica]));
      });
      if ((D.eventos || []).length) { // mudança 81
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra ponto-evento' }), t('legEvento')]));
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra anel-alerta' }), t('legAlerta')]));
        g.appendChild(el('div', { class: 'dica', text: t('fonteEventos') }));
      }
      if (G.linhas) { // mudança 82
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra linha-ataque' }), t('legAtaqueLinha')]));
        g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra linha-apoio' }), t('legApoioLinha')]));
      }
      if (D.conf && (D.conf.pontos || []).length) { // mudança 83
        var cores = { aberto: '#2f8f5b', ameacado: '#e8a317', restrito: '#e0631a', fechado: '#9b1027' };
        g.appendChild(el('div', { class: 'linha pontos-leg' }, [t('legPontos')].concat(['aberto', 'ameacado', 'restrito', 'fechado'].map(function (k) {
          return el('span', { class: 'item-ponto' }, [el('span', { class: 'amostra ponto-estr', style: 'background:' + cores[k] }), t('sitPonto')[k]]);
        }))));
      }
      if (G.temZonasExtra) g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.legContestado }), t('legZonaCombate')]));
    }
    if (estado.cor !== 'conflitos' && alertas().length) g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra anel-alerta' }), t('legAlerta')]));
    if (!soPaises) { // com cada país na sua cor, não há escala de notícias
      g.appendChild(el('div', { text: t(porTom ? 'legTituloTom' : 'legTitulo') }));
      g.appendChild(el('div', { class: 'escala' }, (porTom ? P.tons : P.cores).map(function (c) { return el('span', { style: 'background:' + c }); })));
      g.appendChild(el('div', { style: 'display:flex;justify-content:space-between' }, [el('span', { text: t(porTom ? 'tomMenos' : 'menos') }), el('span', { text: t(porTom ? 'tomMais' : 'mais') })]));
      if (!porTom) g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.zero + ';border:1px solid ' + P.amostraBorda }), t('legSem')]));
      if (D.teste || !D.gerado) g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.semColeta }), t('legSemColeta')]));
    }
    g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.legDisputa }), t('legDisputa')]));
    if (G.guerraMeta) {
      g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.legOcupado }), t('legOcupado')(dataCurta(G.guerraMeta.data))]));
      g.appendChild(el('div', { class: 'linha' }, [el('span', { class: 'amostra', style: 'background:' + P.legContestado }), t('legContestado')]));
    }
    if (D.areas.length) g.appendChild(el('div', { class: 'dica', text: t('legClique') }));
    if (estado.cor === 'conflitos' && D.conf && D.conf.atualizado) g.appendChild(el('div', { class: 'dica', text: t('fonteConf')(dataCurta(D.conf.atualizado)) }));
  }
  /* Em foco: esteira com as 5 notícias do mundo mais repercutidas. Passa sozinha e para com o mouse ou o foco;
     quem prefere menos movimento vê a lista parada, com rolagem. */
  var chaveFoco = '';
  function renderTemas() {
    var n = document.getElementById('temas'), top = historiasFoco();
    var emConf = estado.cor === 'conflitos', emAli = estado.cor === 'aliancas';
    var als = alertas();
    var chave = estado.l + '|' + estado.cor + '|' + top.map(function (h) { return h.id + ':' + h.nVeiculos; }).join(',') + '|' + als.map(function (e) { return e.id; }).join(',');
    var marcar = function () {
      n.querySelectorAll('.manchete').forEach(function (b) { b.setAttribute('aria-pressed', estado.sel && estado.sel.tipo === 'n' && historiaPorId(estado.sel.id) && historiaPorId(estado.sel.id).id === b.dataset.id ? 'true' : 'false'); });
    };
    if (chave === chaveFoco) { marcar(); return; }
    chaveFoco = chave; n.textContent = '';
    n.setAttribute('aria-label', t(emConf ? 'focoAriaConflitos' : emAli ? 'focoAriaAliancas' : 'focoAria'));
    n.hidden = !top.length && !als.length;
    if (als.length) { // mudança 81: ataque noticiado agora por agências; clica e abre o país
      var e0 = als[0];
      n.appendChild(el('button', { type: 'button', class: 'agora', title: tituloExib(e0.manchete),
        on: { click: function () { if (D.paises[e0.pais]) selecionar({ tipo: 'p', id: e0.pais }, true); } } },
        [el('span', { class: 'agora-rotulo', text: t(e0.confirmado ? 'agoraConfirmado' : 'agoraRotulo') + ' · ' + t('veiculosCurto')(e0.n) }), el('span', { class: 'txt', text: lugarEvento(e0) + ' · ' + tituloExib(e0.manchete) })]));
    }
    n.appendChild(el('span', { class: 'rotulo', text: t(emConf ? 'emFocoConflitos' : emAli ? 'emFocoAliancas' : 'emFoco') }));
    var metade = function (copia) {
      return el('div', copia ? { class: 'metade', 'aria-hidden': 'true' } : { class: 'metade' }, top.map(function (h, i) {
        var cab = mancheteDe(h);
        var b = el('button', { type: 'button', class: 'manchete', 'data-id': h.id, title: tituloExib(cab),
          on: { click: function () { selecionar({ tipo: 'n', id: h.id }, true); } } },
          [el('span', { class: 'pos', text: String(i + 1) }), el('span', { class: 'txt', text: tituloExib(cab) }),
           el('span', { class: 'meta', text: emConf && h.conflito ? nomeConflito(h.conflito) + ' · ' + t('veiculosCurto')(h.nVeiculos) : emAli && h.bloco ? L(h.bloco, 'nome') + ' · ' + t('veiculosCurto')(h.nVeiculos) : t('veiculosCurto')(h.nVeiculos) })]);
        if (copia) b.tabIndex = -1;
        return b;
      }));
    };
    var faixa = el('div', { class: 'faixa' }, [metade(false), metade(true)]);
    n.appendChild(el('div', { class: 'esteira' }, [faixa]));
    marcar();
    requestAnimationFrame(function () { faixa.style.setProperty('--duracao', Math.max(20, Math.round(faixa.scrollWidth / 2 / 45)) + 's'); });
  }
  /* Filtros: região, país, estado (só com o Brasil ou um estado dele selecionado) e conflitos. Mostram a seleção atual. */
  function regiaoDaSelecao() {
    var s = estado.sel; if (!s) return null;
    if (s.tipo === 'r') return s.id;
    var k = s.tipo === 'p' ? s.id : s.tipo === 'e' ? (D.estadoPorId[s.id] || {}).pais : null;
    return k && D.paises[k] ? D.paises[k].r || null : null;
  }
  function renderIrPara() {
    var sr = document.getElementById('filtro-regiao'), sp = document.getElementById('filtro-pais'), s = estado.sel;
    var porNome = function (a, b) { return nomePais(a).localeCompare(nomePais(b), estado.l); };
    sr.textContent = ''; sr.setAttribute('aria-label', t('filtroRegiao')); sr.parentNode.title = t('filtroRegiao');
    sr.appendChild(el('option', { value: '', text: t('escolhaRegiao') }));
    D.macros.slice().sort(function (a, b) { return nomeRegiao(a.id).localeCompare(nomeRegiao(b.id), estado.l); })
      .forEach(function (r) { sr.appendChild(el('option', { value: 'r:' + r.id, text: nomeRegiao(r.id) })); });
    var sa = document.getElementById('filtro-area');
    sa.textContent = ''; sa.setAttribute('aria-label', t('filtroArea')); sa.parentNode.title = t('filtroArea');
    sa.parentNode.hidden = !D.areas.length;
    sa.appendChild(el('option', { value: '', text: t('escolhaArea') }));
    var nomeConf = function (x) { return L(x, 'nome'); };
    [['guerra', t('grupoGuerras')], ['conflito', t('grupoConflitos')], ['tensao', t('grupoTensoes')]].forEach(function (g) {
      var cs = (D.conf && D.conf.conflitos || []).filter(function (x) { return x.tipo === g[0]; })
        .sort(function (a, b) { return (b.mortos_2026 || 0) - (a.mortos_2026 || 0) || nomeConf(a).localeCompare(nomeConf(b), estado.l); });
      if (!cs.length) return;
      var og = el('optgroup', { label: g[1] });
      cs.forEach(function (x) { og.appendChild(el('option', { value: 'g:' + x.id, text: nomeConf(x) })); });
      sa.appendChild(og);
    });
    var ad = D.areas.filter(function (a) { return a.tipo !== 'guerra'; }).sort(function (a, b) { return nomeArea(a).localeCompare(nomeArea(b), estado.l); });
    if (ad.length) { // disputas territoriais (a área em guerra fica dentro do conflito dela)
      var og2 = el('optgroup', { label: t('grupoDisputas') });
      ad.forEach(function (a) { og2.appendChild(el('option', { value: 'a:' + a.id, text: nomeArea(a) })); });
      sa.appendChild(og2);
    }
    var sb = document.getElementById('filtro-alianca'); // mudança 85: alianças e blocos
    if (sb) {
      sb.textContent = ''; sb.setAttribute('aria-label', t('filtroAlianca')); sb.parentNode.title = t('filtroAlianca');
      sb.parentNode.hidden = !(D.aliancas || []).length;
      sb.appendChild(el('option', { value: '', text: t('escolhaAlianca') }));
      (D.aliancas || []).forEach(function (b) { sb.appendChild(el('option', { value: 'b:' + b.id, text: L(b, 'nome') })); });
      sb.value = s && s.tipo === 'b' ? 'b:' + s.id : '';
    }
    sp.textContent = ''; sp.setAttribute('aria-label', t('filtroPais')); sp.parentNode.title = t('filtroPais');
    sp.appendChild(el('option', { value: '', text: t('escolhaPais') }));
    var reg = regiaoDaSelecao(); // só os países, em ordem alfabética (sem agrupar por região)
    Object.keys(D.paises).filter(function (k) { return D.paises[k].r; }).sort(porNome)
      .forEach(function (k) { sp.appendChild(el('option', { value: 'p:' + k, text: nomePais(k) })); });
    var se = document.getElementById('filtro-estado'), pe = paisDaSelecao(); // estados: só no país com estados (piloto: Brasil)
    se.textContent = ''; se.setAttribute('aria-label', t('filtroEstado')); se.parentNode.title = t('filtroEstado');
    se.parentNode.hidden = !pe;
    document.body.classList.toggle('com-estados', !!pe);
    if (pe) {
      se.appendChild(el('option', { value: '', text: t('escolhaEstado') }));
      D.estados[pe].slice().sort(function (a, b) { return a.nome.localeCompare(b.nome, estado.l); })
        .forEach(function (e) { se.appendChild(el('option', { value: 'e:' + e.id, text: e.nome })); });
      se.value = s && s.tipo === 'e' ? 'e:' + s.id : '';
    }
    sr.value = reg ? 'r:' + reg : '';
    sa.value = s && (s.tipo === 'a' || s.tipo === 'g') ? s.tipo + ':' + s.id : '';
    sp.value = s && s.tipo === 'p' ? 'p:' + s.id : s && s.tipo === 'e' && D.estadoPorId[s.id] ? 'p:' + D.estadoPorId[s.id].pais : '';
  }
  function atualizarBotoes() {
    document.querySelectorAll('#idioma button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.l === estado.l ? 'true' : 'false'); });
    document.querySelectorAll('#periodo button').forEach(function (b) { b.setAttribute('aria-pressed', +b.dataset.h === estado.h ? 'true' : 'false'); });
    atualizarModo();
  }
  function atualizarModo() {
    document.querySelectorAll('#modo button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.m === estado.modo ? 'true' : 'false'); });
  }
  function traduzirInterface() {
    document.documentElement.lang = { en: 'en', pt: 'pt-BR', es: 'es' }[estado.l];
    var si = document.getElementById('idioma-select'); if (si) si.value = estado.l;
    document.querySelectorAll('[data-i18n]').forEach(function (e) { e.textContent = t(e.dataset.i18n); });
    var alca = document.getElementById('alca'); alca.setAttribute('aria-label', t('fecharNoticias')); alca.dataset.rotulo = t('fecharNoticias');
    atualizarBotaoTema();
  }
  /* Modo claro/escuro: segue o sistema até a pessoa escolher; a escolha fica guardada neste navegador. */
  function atualizarBotaoTema() {
    var b = document.getElementById('tema'); if (!b) return;
    b.setAttribute('aria-pressed', temaAtual() === 'escuro' ? 'true' : 'false');
    b.setAttribute('aria-label', t('modoEscuro')); b.title = t('modoEscuro');
  }
  function aplicarTema(tm, gravar) {
    document.documentElement.setAttribute('data-tema', tm);
    P = PALETAS[tm];
    if (gravar) { try { localStorage.setItem('mapa-tema', tm); } catch (e) { /* sem armazenamento: vale só nesta visita */ } }
    atualizarBotaoTema();
    if (!mapa) return;
    criarHachura();
    camadaDisputa.setStyle(estiloDisputa);
    if (camadaGuerra) camadaGuerra.setStyle(estiloGuerra);
    renderLegenda(); restyle();
  }
  function renderTudo() {
    traduzirInterface(); atualizarBotoes(); renderTemas(); renderIrPara(); renderLentes(); renderLegenda(); renderPainel(); renderRodape(); restyle();
  }

  function selecionar(sel, mover) {
    estado.sel = sel;
    if (sel && sel.tipo === 'g' && estado.cor !== 'conflitos') { estado.cor = 'conflitos'; renderLegenda(); if (typeof renderLentes === 'function') renderLentes(); }
    if (sel && sel.tipo === 'b' && estado.cor !== 'aliancas') { estado.cor = 'aliancas'; if (typeof renderLentes === 'function') renderLentes(); }
    gravarRota();
    if (sel && sel.tipo !== 'r' && estado.modo !== 'paises') { estado.modo = 'paises'; atualizarModo(); }
    renderTemas(); renderIrPara(); renderPainel(); restyle();
    if (sel && mover) enquadrar(sel.tipo, sel.id);
    if (sel && sel.tipo === 'n') abrirNoticias(true); // notícia em foco (esteira): mostra direto as matérias
  }

  function ligarControles() {
    document.getElementById('idioma').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return; estado.l = b.dataset.l; gravarRota(); renderTudo();
    });
    var idiomaSel = document.getElementById('idioma-select'); // celular: EN, PT e ES num menu compacto (mudança 59)
    if (idiomaSel) idiomaSel.addEventListener('change', function () { estado.l = idiomaSel.value; gravarRota(); renderTudo(); });
    document.getElementById('periodo').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return; estado.h = +b.dataset.h; gravarRota(); atualizarBotoes(); renderTemas(); renderPainel(); restyle();
    });
    document.getElementById('modo').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return; estado.modo = b.dataset.m; atualizarModo(); restyle();
    });
    ['filtro-regiao', 'filtro-pais', 'filtro-estado', 'filtro-area', 'filtro-alianca'].forEach(function (id) {
      document.getElementById(id).addEventListener('change', function (e) {
        var v = e.target.value; if (!v) { renderIrPara(); return; }
        selecionar({ tipo: v.slice(0, 1), id: v.slice(2) }, true);
      });
    });
    arrastarParaFechar();
    document.getElementById('noticias-botao').addEventListener('click', function () { abrirNoticias(!document.getElementById('painel').classList.contains('aberto')); });
    document.getElementById('voltar-mundo').addEventListener('click', function () { selecionar(null, false); voarMundo(); });
    document.getElementById('tema').addEventListener('click', function () { aplicarTema(temaAtual() === 'escuro' ? 'claro' : 'escuro', true); });
    try {
      var mq = window.matchMedia('(prefers-color-scheme: dark)'), siga = function (e) {
        var salvo = null; try { salvo = localStorage.getItem('mapa-tema'); } catch (x) { /* nada */ }
        if (!salvo) aplicarTema(e.matches ? 'escuro' : 'claro', false);
      };
      if (mq.addEventListener) mq.addEventListener('change', siga); else if (mq.addListener) mq.addListener(siga);
    } catch (e) { /* navegador sem matchMedia */ }
    document.getElementById('legenda-botao').addEventListener('click', function () {
      var g = document.getElementById('legenda'), aberta = g.classList.toggle('aberta');
      this.setAttribute('aria-expanded', aberta ? 'true' : 'false');
    });
    window.addEventListener('hashchange', function () { lerRota(); renderTudo(); if (estado.sel) enquadrar(estado.sel.tipo, estado.sel.id); });
  }

  function carregar(u) {
    return fetch(u, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); });
  }
  function aplicarNoticias(n) {
    D.itens = n.itens || []; D.volume = n.volume || {}; D.coletados = n.paises_coletados || null;
    D.tom = n.tom_medio || {};
    D.gerado = n.gerado_em || null; D.teste = !!n.teste; D.fontesConhecidas = !!n.somente_fontes_conhecidas;
    D.porPais = {};
    D.itens.forEach(function (it) { (D.porPais[it.pais] = D.porPais[it.pais] || []).push(it); });
    Object.keys(D.porPais).forEach(function (k) { D.porPais[k].sort(function (a, b) { return b.visto_em < a.visto_em ? -1 : 1; }); });
    calcularEscalas();
  }
  /* Quase em tempo real: o robô publica a cada 15 min; a página confere a cada 5 min (e ao voltar para a aba)
     e, se os dados mudaram, atualiza cores, Em foco e rodapé sem recarregar. O painel só é redesenhado se a
     pessoa não estiver lendo mais abaixo nele. */
  function buscarNovidades() {
    if (document.hidden || !D.gerado) return;
    carregar('data/noticias.json').then(function (n) {
      if (!n || !n.gerado_em || n.gerado_em === D.gerado) return;
      var painel = document.getElementById('painel-conteudo'), lendo = painel && painel.scrollTop > 40;
      aplicarNoticias(n);
      renderTemas(); renderLegenda(); renderRodape(); restyle();
      if (!lendo) renderPainel();
    }).catch(function () { /* sem rede: tenta de novo na próxima */ });
    carregar('data/eventos.json').then(function (ev) {
      if (!ev || !ev.gerado_em || ev.gerado_em === D.eventosEm) return;
      D.eventos = ev.eventos || []; D.eventosEm = ev.gerado_em;
      renderTemas(); renderLegenda();
      if (typeof atualizarEventos === 'function') atualizarEventos();
    }).catch(function () {});
  }
  setInterval(buscarNovidades, 5 * 60 * 1000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) buscarNovidades(); });

  Promise.all([
    carregar('data/paises.json'), carregar('data/macrorregioes.json'), carregar('data/temas.json'),
    carregar('data/noticias.json').catch(function () { return {}; }),
    carregar('geo/paises.geojson'), carregar('geo/macrorregioes.geojson'), carregar('geo/disputadas.geojson'),
    carregar('geo/zonas_guerra.geojson').catch(function () { return null; }),
    carregar('data/areas.json').catch(function () { return []; }),
    carregar('data/estados.json').catch(function () { return {}; }),
    carregar('geo/estados/BR.geojson').catch(function () { return null; }),
    carregar('data/cores_paises.json').catch(function () { return {}; }),
    carregar('data/conflitos.json').catch(function () { return null; }),
    carregar('data/eventos.json').catch(function () { return null; }),
    carregar('geo/linhas_conflito.geojson').catch(function () { return null; }),
    carregar('geo/zonas_extra.geojson').catch(function () { return null; }),
    carregar('data/aliancas.json').catch(function () { return null; })
  ]).then(function (r) {
    D.aliancas = (r[16] && r[16].blocos) || []; D.aliancasEm = r[16] && r[16].atualizado; // mudanças 84 e 85
    G.linhas = r[14] && r[14].features ? r[14] : null; // mudança 82: linhas de ataque e de apoio
    D.eventos = (r[13] && r[13].eventos) || []; D.eventosEm = r[13] && r[13].gerado_em;
    D.corPais = r[11] || {};
    D.conf = r[12] || { paises: {}, conflitos: [] }; D.confPorId = {};
    (D.conf.conflitos || []).forEach(function (cf) { D.confPorId[cf.id] = cf; });
    Object.keys(r[9] || {}).forEach(function (k) {
      if (k.charAt(0) === '_') return;
      D.estados[k] = r[9][k];
      r[9][k].forEach(function (e) { e.pais = k; D.estadoPorId[e.id] = e; });
    });
    if (r[10] && r[10].features) G.estados = tresMundos(r[10]);
    D.areas = r[8] || [];
    D.areas.forEach(function (a) { D.areaPorId[a.id] = a; });
    D.paises = r[0]; D.macros = r[1]; D.temas = r[2] || [];
    D.macros.forEach(function (m) { D.macroPorId[m.id] = m; });
    D.temas.forEach(function (tm) { D.temaPorId[tm.id] = tm; });
    aplicarNoticias(r[3] || {});
    lerRota();
    var guerraOk = r[7] && r[7].features && r[7].features.length;
    var guerraComCrimeia = guerraOk && r[7].ocupado_km2 !== undefined; // arquivo novo já soma a Crimeia e o Donbas de 2014
    var areaDoNE = {}, areaDoConflito = {};
    D.areas.forEach(function (a) { (a.ne || []).forEach(function (n) { areaDoNE[n] = a; }); if (a.deepstate) areaDoConflito[a.deepstate] = a.id; });
    // com o mapa de guerra carregado, a Crimeia e o Donbas de 2014 aparecem nele (não duas vezes)
    r[6].features = r[6].features.filter(function (f) { var a = areaDoNE[f.properties.nome_en]; return !(guerraComCrimeia && a && a.deepstate); });
    r[6].features.forEach(function (f) { var a = areaDoNE[f.properties.nome_en]; if (a) f.properties.a = a.id; });
    G.paises = tresMundos(r[4]); G.macros = tresMundos(r[5]); G.disputa = tresMundos(r[6]);
    if (guerraOk) {
      r[7].features.forEach(function (f) { f.properties.a = areaDoConflito[f.properties.conflito]; });
      G.guerra = tresMundos(r[7]);
      G.guerraMeta = { data: r[7].data, paises: r[7].paises || [], ocupado_km2: r[7].ocupado_km2, contestado_km2: r[7].contestado_km2,
        ocupado_pct: r[7].ocupado_pct, historico: r[7].historico || [] };
    }
    if (r[15] && r[15].features && r[15].features.length) { // mudança 82: zonas de combate aproximadas (Gaza, sul do Líbano, Iêmen, Sudão, Kivu)
      G.guerra = { type: 'FeatureCollection', features: (G.guerra ? G.guerra.features : []).concat(r[15].features) };
      G.temZonasExtra = true;
    }
    montarMapa(G.paises, G.macros, G.disputa);
    ligarControles();
    renderTudo();
    if (estado.sel) enquadrar(estado.sel.tipo, estado.sel.id);
  }).catch(function (e) {
    console.error(e);
    document.getElementById('painel-conteudo').appendChild(el('p', { class: 'aviso', text: T[estado.l].erro }));
  });
})();
