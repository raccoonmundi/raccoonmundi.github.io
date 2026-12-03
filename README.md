# Mapa Raccoon Mundi

Mapa-múndi com as notícias recentes da **imprensa local** de cada região, para apoiar o Raccoon Mundi, o Substack de geopolítica.
Quem acessa clica numa macrorregião ou num país e vê o que os jornais de lá publicaram nas últimas 12, 24 ou 48 horas.

**Site:** https://raccoonmundi.github.io/ (o globo; o endereço antigo `/globo.html` leva para lá com o mesmo link)

Links diretos para usar nos posts:
- macrorregião: `…/mapa-raccoon-mundi/#r=oriente-medio`
- país: `…/mapa-raccoon-mundi/#p=IR`
- tema em foco: `…/mapa-raccoon-mundi/#t=eua-ira`
- em português: acrescente `&l=pt` (ex.: `#p=IR&l=pt`)

## Como funciona

1. **Robô de coleta** (`robo/coletar.py`), rodando no GitHub Actions: lê os arquivos que o [GDELT](https://www.gdeltproject.org) publica a cada 15 minutos (Global Knowledge Graph, em inglês e traduzido de 65 idiomas). Descobre o país de cada veículo pelo domínio (.ir, .br…) ou pela tabela de veículos por país do GDELT, e fica só com matérias de temas geopolíticos. Depois marca a mídia estatal e os temas em foco e traduz os títulos para inglês, português e espanhol com o [NLLB-200](https://ai.meta.com/research/no-language-left-behind/) da Meta.
   - O robô não usa a API de busca do GDELT: ela limita pedidos por endereço de rede, e os servidores do GitHub são compartilhados. No teste de 25/11/2026, quase todos os pedidos foram recusados.
2. **Dados** (`site/data/`):
   - `noticias.json`: gravado pelo robô a cada coleta.
   - `temas.json`: temas em foco, atualizados pela rodada do Raccoon Mundi.
   - `paises.json` e `macrorregioes.json`: fixos, gerados por `ferramentas/preparar_geo.py`.
3. **Site** (`site/`): página estática com o globo em [MapLibre GL JS](https://maplibre.org) e fronteiras do [Natural Earth](https://www.naturalearthdata.com), publicada no GitHub Pages.

## Rodar a coleta à mão

Na aba **Actions**, abra **Atualizar mapa** e clique em **Run workflow**. Para coletar só alguns países, informe os códigos (ex.: `US,BR,IR`).
O resultado de cada execução (países, quantidade de notícias, idiomas e traduções) aparece no resumo da execução.

O workflow também roda sozinho a cada 15 minutos (revezamento, mais abaixo) e quando algo muda em `site/` ou `robo/`.

## Ajustes comuns

| O que mudar | Onde |
| --- | --- |
| Abrir uma região da Fase 1 (1.1, 1.2…) | Passo a passo em "Fase 1 por regiões", mais abaixo |
| Passar da fase de teste (23 países em 02/12/2026) para todos, no fim da Fase 1 | `robo/config.json`: `"modo": "completo"` |
| Lista de mídia estatal ou sites bloqueados | `robo/config.json`: `midia_estatal`, `bloqueio` |
| Temas geopolíticos do GDELT que contam | `robo/config.json`: `temas_fortes` (valem 2 pontos) e `temas_gerais` (1 ponto) |
| Temas em foco | `site/data/temas.json` (a rodada do Raccoon Mundi mantém). Cada tema lista países e grupos de nomes: a matéria precisa citar ao menos um nome de cada grupo |
| Macrorregiões | `ferramentas/preparar_geo.py`; depois, rodar o script de novo e o mapshaper (abaixo) |

## Regerar os dados geográficos

```bash
python ferramentas/preparar_geo.py
npx mapshaper -i /tmp/geo_paises_full.geojson -simplify 40% keep-shapes -clean -o site/geo/paises.geojson precision=0.001 format=geojson
npx mapshaper -i /tmp/geo_paises_full.geojson -filter 'r != null' -simplify 40% keep-shapes -clean -dissolve r -o site/geo/macrorregioes.geojson precision=0.001 format=geojson
npx mapshaper -i /tmp/geo_disputadas_full.geojson -simplify 60% keep-shapes -o site/geo/disputadas.geojson precision=0.001 format=geojson
```

## Regras editoriais

- O mapa mostra só título, veículo, horário e link. O texto das matérias nunca é copiado.
- A mídia estatal aparece com selo.
- A cor do mapa mede o volume de notícias, nunca gravidade ou lado.
- As fronteiras seguem o padrão oficial do Natural Earth (situação de fato), com as áreas disputadas hachuradas.
- A coleta é automática e não é checada item a item. O rodapé do site avisa isso.

Mapa: Raccoon Mundi, com dados do Natural Earth e do GDELT.

## Arquivos do GDELT que faltam (mudança 62)

O GDELT anuncia o arquivo de 15 min (lastupdate) um pouco antes de publicá-lo, e o fluxo traduzido às vezes atrasa mais de uma hora.
Arquivo que volta 404 (ou dá erro) fica em `faltando`, no noticias.json, e é pedido de novo nas rodadas seguintes enquanto estiver
nas últimas 13 h; o log mostra "Arquivos que não vieram" e quantos foram recuperados. As contagens por arquivo (volume, tom e o vigia)
separam os dois fluxos: chave `AAAAMMDDhhmmss` para o inglês e `AAAAMMDDhhmmsst` para o traduzido.

## Fases do projeto (definidas pelo mantenedor em 02/12/2026)

- **Fase 0 · Protótipo:** feita em 25/11/2026, com 11 países de teste; validação das notícias e das traduções concluída em 03/12/2026.
- **Fase 1 · MVP:** as 17 regiões, uma subfase por região (tabela abaixo), mais as camadas de conflito (no ar desde 02/12/2026, mudanças 81 a 86).
- **Fase 2 · Editorial:** resumos por região, o mapa como fonte da pesquisa do Raccoon Mundi e os monumentos: seção Monumentos do Mundo (as 7 maravilhas antigas, com uma marcação discreta das 6 que não existem mais, e as 7 modernas) e a aba "Monumentos" no painel do país, com um texto sobre cada monumento.
- **Lançamento:** depois da Fase 2.
- **Fase 3 · Economia:** o estado da economia de cada país diante do mundo, o PIB e como isso afeta a vida da população. As fontes são pesquisadas e validadas só quando a fase começar.
- **Fase 4 · Expansão:** por país, em subfases como a Fase 1: jornais locais por RSS, regiões dentro dos países (o piloto dos estados do Brasil já existe) e vitrine no Datawrapper.
- **Em paralelo:** segurança (resolvida antes do lançamento).

### Critérios para passar de fase (aprovados pelo mantenedor em 03/12/2026)

- **Cada subfase 1.x fecha** quando: todos os países da região têm notícia nas últimas 24 h (menos territórios sem imprensa); 7 dias desde a estreia sem aviso de país zerado nem de robô falhando; a rodada normal continua com folga (até ~10 dos 15 min); o mantenedor validou uma amostra de ~20 títulos traduzidos da região, sem erro grave. **A região seguinte só abre depois desses 7 dias.**
- **Fase 1 → Fase 2:** a última região também cumpre os 7 dias; com tudo certo, passa para a Fase 2. Além disso: 17 regiões abertas e o robô no modo completo; 7 dias seguidos rodando sozinho, sem rodada acima de 15 min; camadas de conflito no ar (feito); histórico sendo guardado (feito); funciona no celular e no computador; qualquer país abre o painel; EN/PT/ES; link próprio para região, país e conflito; mídia estatal marcada; créditos no rodapé.
- **Fase 2 → lançamento:** resumos por região há 2 semanas sem correção grave; seção Monumentos do Mundo e textos dos monumentos de todos os países, nos três idiomas, aprovados pelo mantenedor; segurança toda resolvida; página "Sobre o mapa" (método, fontes, critério de mídia estatal e de fronteiras).
- **Fase 3 → Fase 4:** fontes de economia validadas pelo mantenedor; dados para todos os países que a fonte cobre, com data e fonte visíveis, nos três idiomas; uma atualização automática completa sem intervenção.
- **Cada subfase 4.x:** os mesmos critérios das subfases 1.x, mais a validação das fontes locais do país. A Fase 4 não tem fim definido.

## Fase 1 por regiões (mudanças 60, 66 e 67)

A coleta abre região por região (pedido do mantenedor em 01/12/2026), e cada região é uma subfase: Fase 1.1, 1.2 e assim por diante (pedido do mantenedor em 02/12/2026).
Ordem confirmada pelo mantenedor em 02/12/2026:

| Fase | Região | Situação |
| --- | --- | --- |
| 1.1 | América do Sul | No ar desde 01/12/2026: 177 veículos em 12 territórios, mais o Brasil, que já estava |
| 1.2 | Oriente Médio | Israel e Irã já coletados |
| 1.3 | Europa Oriental | Ucrânia já coletada |
| 1.4 | Leste Asiático | China já coletada |
| 1.5 | América do Norte | EUA já coletados |
| 1.6 | América Central e Caribe | Costa Rica já coletada |
| 1.7 | Europa Ocidental | Alemanha já coletada |
| 1.8 | Europa Central e Bálcãs | |
| 1.9 | Cáucaso e Ásia Central | |
| 1.10 | Sul da Ásia | Índia já coletada |
| 1.11 | Sudeste Asiático | |
| 1.12 | Norte da África | |
| 1.13 | Chifre da África e África Oriental | |
| 1.14 | Sahel e África Ocidental | Nigéria já coletada |
| 1.15 | África Central e Austral | |
| 1.16 | Oceania | |
| — | Rússia | Região de um país só, coletada desde a Fase 0 |

Para abrir uma região:
1. `robo/fontes.json`: só os **principais** veículos de cada país (domínio → nome; o domínio mais específico vence). Regra do mantenedor (01/12/2026): os grandes nacionais e, no máximo, os grandes jornais regionais, como Folha, Metrópoles, GZH e Estado de Minas no Brasil; sites pequenos, regionais menores e partidários ficam de fora.
2. `robo/config.json`: os países em `paises_teste`, a mídia estatal em `midia_estatal` e a data de entrada em `paises_estreia`
   (nos 7 primeiros dias, o vigia não avisa "24 h sem notícias" daquele país; territórios como as Malvinas ficam em `silencio_ignorar`).
3. `robo/sinais.json`: gentílicos, capitais e líderes em português, espanhol e inglês (confirmam o nível 1).
O resumo da coleta mostra, por país, os veículos que o GDELT viu e que estão fora da lista. Serve para achar algum grande veículo esquecido, não para incluir os pequenos.

## Segurança do site (mudanças 75 e 76)

- **Nada de fora:** a fonte Inter fica em `site/vendor/inter` (antes vinha do Google Fonts, que recebia o IP de cada visitante) e o MapLibre em `site/vendor/maplibre`. A página não faz pedido nenhum a outro domínio; os links das notícias abrem com `rel="noopener noreferrer"`.
- **Política de segurança de conteúdo** (`<meta http-equiv="Content-Security-Policy">` no `index.html`): o navegador só aceita scripts, estilos, fontes, dados e o worker do mapa vindos do próprio site. Por isso não há código nem estilo dentro do HTML: o tema fica em `tema.js`, o carregador do MapLibre em `inicio.js` (passa a versão carimbada para o `globo.js`), os estilos do globo em `globo.css`, e estilos montados pelo JavaScript entram pelo `element.style` (nunca pelo atributo `style`). Ao mexer no site, testar com o console aberto: qualquer bloqueio aparece como "Refused to … Content Security Policy".
- **Endereço (#) só com ids conhecidos** (mudança 78): cada parâmetro (`p`, `e`, `a`, `t`, `g`, `r`) é conferido com `hasOwnProperty`, então `#p=constructor` e parecidos abrem o mapa normal em vez de quebrar a página.

## Pontos de eventos e alerta "atacado agora" (mudança 81)

`robo/eventos.py` lê todos os registros do GDELT de cada rodada (imprensa do mundo todo, não só a dos países coletados) e separa as matérias cujo título fala de ataque (míssil, bombardeio, drone, explosão... em inglês, português, espanhol e francês) e cita um lugar com coordenadas (cidade antes de estado; o país sozinho não vale). Matérias do mesmo lugar (grade de meio grau) viram um evento.
- **Ponto vermelho** (lente Conflitos): 3+ veículos de 2+ países nas últimas 12 h; pulsa se a primeira notícia tem menos de 3 h. Clicar abre o país, e o painel lista os ataques noticiados com o link da manchete.
- **Alerta "atacado agora"** (anel vermelho nas duas lentes e "AGORA · em apuração" no Em foco), nas últimas 6 h: AP, Reuters ou AFP mais outro veículo de referência de outro país, ou 4+ veículos de referência de 3+ países. Vale também para ataques dentro de guerras que já estão no mapa (o vigia continua só para mudanças de classificação). Desde as mudanças 92 e 94, o alerta passa de "em apuração" para "confirmado" quando AP, Reuters e AFP noticiaram o lugar, ou quando uma delas noticiou e 2+ veículos locais ou vizinhos (do país atacado ou de país a até 1.500 km) também, mesmo antes da agência, ou ainda (mudança 95), sem agência, quando o alerta está ativo e 3+ veículos locais ou vizinhos de 2+ países noticiaram (nas últimas 24 h); os veículos que vierem depois só somam, e o número aparece no botão. A cor do país continua mudando só na revisão semanal.
- Os registros das últimas 24 h ficam em `.estado-robo/eventos-estado.json` (cache); o site recebe só os pontos (`site/data/eventos.json`, até 60), com a manchete traduzida pelo mesmo NLLB das notícias.

## Linhas de ataque e de apoio, zonas de combate (mudança 82)

Curadas em `ferramentas/gerar_conflitos.py` (listas `LINHAS` e `ZONAS`), que gera `site/geo/linhas_conflito.geojson` e `site/geo/zonas_extra.geojson`. Só na lente Conflitos:
- **Linhas** em arco de círculo máximo: tracejada vermelha para ataque à distância (ex.: Rússia → Ucrânia, houthis → Arábia Saudita, Irã → Kuwait) e pontilhada cinza para apoio militar (ex.: Irã → houthis e Hezbollah, Ruanda → M23, EUA e Europa → Ucrânia, Coreia do Norte → Rússia). Os pontos são aproximados (cidade ou região). Clicar abre o conflito.
- **Zonas de combate** (hachura clara, desenho aproximado à mão): Faixa de Gaza, sul do Líbano, área dos houthis no Iêmen, Darfur, frente de Kordofan e Kivu. Mostram onde é a luta, não uma linha de frente exata; clicar abre o conflito. A Ucrânia continua com o mapa do DeepStateMap.
- Revisar as duas listas na revisão semanal dos conflitos.

## Pontos estratégicos (mudança 83)

Sete passagens marítimas na lente Conflitos (`PONTOS` em `ferramentas/gerar_conflitos.py`, saem em `conflitos.json` → `pontos`): Ormuz, Bab el-Mandeb, Suez, Malaca, Taiwan, Panamá e Bósforo. Cor pela situação: verde aberto, amarelo ameaçado, laranja restrito, vermelho fechado; a dica traz a nota e a data. Em 02/12/2026: Ormuz restrito (o Irã diz que está fechado; tráfego bem abaixo do normal, sem parar), Bab el-Mandeb ameaçado (bloqueio houthi a navios ligados à Arábia Saudita), os outros abertos. Revisar na revisão semanal (UKMTO/JMIC, Lloyd's List).

## Lente Alianças e blocos (mudança 84)

Terceira lente, ao lado de Mundo e Conflitos. Desde a mudança 85, todas as alianças aparecem num mapa só: o país pega a cor do primeiro bloco da lista (OTAN, OTSC, Pacto de Meca, BRICS; membro antes de parceiro ou suspenso) e, se estiver em outro, ganha o contorno da cor dele (ex.: Turquia azul da OTAN com contorno verde do Pacto de Meca). A legenda mostra as cores; o filtro "Aliança…" do topo (como Região, País e Conflitos) abre uma aliança só, com o painel dos membros (endereço `#b=<bloco>`). Blocos: OTAN (32 membros), OTSC (aliança militar liderada pela Rússia; Armênia em cor clara, participação congelada desde 2024), BRICS (10 membros; em cor clara os 10 parceiros e a Arábia Saudita, que não confirmou a entrada) e Pacto de Meca (Arábia Saudita, Turquia e Paquistão, 7/8/2026). O painel de cada país lista os blocos de que ele faz parte. Dados em `site/data/aliancas.json` (editado à mão; revisar quando um país entrar ou sair). No celular estreito, os botões das lentes descem uma linha.

**Em foco · Alianças** (mudança 86): com a lente Alianças, a esteira mostra as 5 histórias mais repercutidas sobre os blocos (no máximo 2 por bloco; com um bloco escolhido no filtro, só ele). Uma matéria é do bloco quando o título cita o nome dele (lista `nomes` em `aliancas.json`, nos três idiomas): força 2 se o assunto é a aliança (palavra de aliança como cúpula, adesão, aliados, gasto de defesa, ou nenhuma palavra de guerra), 1 se é só citada numa notícia de guerra; ou cita um país do bloco com palavra de aliança. A história entra com força média de 0,5 ou mais. O painel do bloco lista as notícias que o citam. O vigia abre um aviso "🤝 Possível entrada ou saída de aliança" quando 3+ veículos de 2+ países, em 12 h, falam de um país entrando ou saindo de um bloco ("joins NATO", "withdraws from the CSTO", "sai da OTAN"; exercícios e reuniões não contam), para atualizar o `aliancas.json`.

## Coleta do GDELT por https (mudança 78)

`data.gdeltproject.org` é um bucket do Google Cloud Storage e só responde por http; o robô lê o mesmo bucket por https em `storage.googleapis.com/data.gdeltproject.org/gdeltv2/`. Se o https falhar, a rodada segue por http e o log mostra "GDELT por https falhou (…)"; a linha "GDELT por https" ou "GDELT por http" de cada rodada diz qual foi usado. Cada zip tem limite de 200 MB baixado e 1 GB descompactado (lido em partes, mesmo que o zip minta o tamanho).

## Jobs do robô e permissões (mudança 71)

O workflow "Atualizar mapa" não dá poder nenhum por padrão (`permissions: {}`); cada job pede só o que precisa:
- **coletar** (só leitura): roda tudo que vem de terceiros (pacotes Python, modelos de tradução, GDELT, DeepStateMap). Não tem token no disco e não escreve em nada; entrega os dados prontos (JSON e os arquivos do histórico) como artefato.
- **gravar** (escrita no repositório e nas issues): parte de um checkout limpo do main, sem instalar nada, confere que os dados são JSON válidos, roda o vigia, grava os dados (o token só existe no passo de gravar) e monta o site.
- **publicar** (Pages): só publica o site montado pelo gravar.
- **banco** (leitura e login no Azure): carga diária do histórico (seção abaixo).
- **revezar** (disparar a próxima rodada e avisar se o robô falhar).

Assim, um pacote comprometido na coleta não consegue alterar o código que grava, publicar JavaScript no site nem chegar ao banco.

## Pacotes do robô e actions (mudanças 72 e 73)

O job coletar instala só o que está em `robo/requirements.txt`, com versão exata e hash de cada arquivo (`pip install --require-hashes --no-deps`); um arquivo diferente do esperado, ou um pacote fora da lista, para a instalação. Para atualizar:
1. editar `robo/requirements.in` (e tirar de `robo/versoes-atuais.txt` o que deve subir de versão);
2. rodar Actions > **Travar dependências** (gera o lock no Python 3.12 do runner, mostra no log e testa a instalação);
3. copiar o lock do log para `robo/requirements.txt`, conferir a diferença e gravar.

As actions dos workflows estão fixadas por commit (SHA, com a versão num comentário); o Dependabot propõe as atualizações num pull request semanal (`.github/dependabot.yml`, mudança 73), conferido antes de entrar.

O modelo NLLB, quando precisa ser convertido de novo, vem de uma revisão fixa do Hugging Face (`NLLB_REVISAO` no workflow). O job banco tem o próprio `robo/requirements-banco.txt`.

## Histórico e banco de dados (mudanças 68 e 69)

O mapa mostra só as últimas 48 h. Desde 02/12/2026, cada dia fica guardado (`robo/historico.py`):
- **Arquivos:** `historico/AAAA/MM/AAAA-MM-DD.json.gz` (dia em UTC), com as notícias que apareceram no mapa (só título, veículo, link e metadados, nunca o texto), as contagens do GDELT por país e a classificação dos conflitos daquele dia. Cada rodada junta as notícias no arquivo do dia; os dias recentes viajam no cache e vão para o repositório no registro diário. São a cópia de segurança: o banco pode ser refeito a partir deles.
- **Banco:** Azure SQL (oferta grátis), esquema `hist` em `sql/esquema.sql` (tabelas `noticia`, `noticia_marca`, `contagem_dia`, `conflito_dia`, `pais_situacao_dia`, `pais`, `regiao`, `carga` e a view `v_noticia`). Carga 1x por dia, na primeira rodada depois das 00:00 UTC (21h de Brasília), porque a cota grátis do Azure acaba se o banco nunca pausa. Uma carga sem confirmação só é pedida de novo 3 h depois.
- **Como a carga roda (mudança 69):** o job `coletar` decide e separa os dias (artefato `historico-para-banco`); o job `banco`, no ambiente `banco` (só o main), carrega. Ele não instala nada do robô de coleta (só o ODBC Driver 18 da Microsoft e o `pyodbc` com hash fixo, `robo/requirements-banco.txt`), entra no Azure sem senha (login do GitHub por OIDC, `robo/azure_oidc.py`) e abre o firewall do servidor só para o IP dele durante a carga.
- **Segredos:** no repositório, `AZURE_SQL_SERVIDOR` e `AZURE_SQL_BANCO`; no ambiente `banco`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` e `AZURE_SUBSCRIPTION_ID`. Nenhuma senha: o servidor só aceita login do Microsoft Entra (desde 02/12/2026) e não deixa entrar quem vem do Azure sem regra de firewall. Sem `AZURE_SQL_SERVIDOR`, só os arquivos são gravados.
- **Carregar à mão:** Actions > Atualizar mapa > Run workflow, campo `carregar_banco`: `sim` (agora) ou `tudo` (todos os dias de novo).
- **Testar mudanças no esquema ou no driver:** Actions > Teste do banco (SQL Server descartável, não toca no Azure).

## Em foco (faixa no topo)

Montado no navegador, sem o Claude, a partir das notícias de nível 1 e 2 do período (12, 24 ou 48 h). Junta as matérias que contam a mesma história e ordena pela repercussão (países e veículos). Muda com o "Cor por" (mudança 54):
- **Países:** as 5 histórias mais repercutidas no mundo, com ao menos uma matéria de nível 1.
- **Conflitos:** as 5 mais repercutidas sobre as guerras e os conflitos armados de `site/data/conflitos.json` (sem as tensões), no máximo 2 por conflito, com o nome do conflito em cada uma. A matéria é do conflito quando o título cita um nome próprio dele (lista `nomes`: Houthi, RSF, M23, Hamas…) ou o país dele junto com uma palavra de guerra (ataque, míssil, drone, tropas, cessar-fogo…). A manchete exibida é a matéria que fala do conflito, e o painel da história leva ao painel do conflito.

## Idiomas do site (mudança 59)

Inglês (padrão), português e espanhol: botões EN | PT | ES no computador e um menu compacto no celular; link com `&l=pt` ou `&l=es`.
Os textos da interface ficam em `site/app.js` (objeto `T`, chaves iguais nos três idiomas). Os dados trazem campos `_pt`, `_en` e `_es`
(países e regiões em `ferramentas/preparar_geo.py`, a partir do Natural Earth; conflitos em `ferramentas/gerar_conflitos.py`;
monumentos em `ferramentas/gerar_monumentos.py`; áreas em disputa direto em `site/data/areas.json`). A função `L(objeto, campo)` escolhe o idioma, com o inglês de reserva.

## Globo

Desde a mudança 53, o globo é o único mapa: `site/index.html` mostra o mundo num globo (MapLibre GL JS 6, em `site/vendor/maplibre/`, com as fontes dos nomes em `site/fonts/`). O mapa plano (Leaflet) saiu, e `site/globo.html` só leva para a página principal, mantendo o link (`#p=BR&l=pt` etc.).
`site/globo.js` é gerado: tudo o que não é mapa vem de `site/app.js` (que nenhuma página carrega mais; é só a fonte) e a parte do mapa vem de `ferramentas/motor_globo.js`.
Depois de mudar qualquer um dos dois, rode `python3 ferramentas/montar_globo.py`.
Sem WebGL (navegador antigo ou placa de vídeo bloqueada), não há globo: aparece um aviso no lugar dele e as notícias continuam pelos menus.
No globo, a seleção sobe em 3D e a câmera inclina; `?3d=0` volta ao destaque plano (sombra, área erguida e contorno). O botão "← Mundo" (mudança 80) tira a seleção sem voltar à posição inicial: o globo fica onde está, só endireita a câmera e, se estiver perto, se afasta até o zoom de região.
Monumentos 3D em estilo maquete (blocos próprios, sem modelos de terceiros): `site/data/monumentos.json` é gerado por `python3 ferramentas/gerar_monumentos.py` (edite o gerador). Desde a mudança 88, só as 7 maravilhas do mundo moderno (Grande Muralha, Petra, Cristo Redentor, Machu Picchu, Chichén Itzá, Coliseu e Taj Mahal; campo `maravilha` no gerador) aparecem sempre; a referência de cada outro país aparece só com o país (ou um estado dele) selecionado, e a de cada estado brasileiro, só com o estado selecionado. Maquetes vizinhas que encavalariam ficam só com a mais conhecida (ou a da seleção). `?monumentos=0` desliga.
Desde a mudança 79, todos os 197 países soberanos têm uma referência (214 maquetes: 197 países e 17 estados). O segundo lote (130 países) sai de moldes simples do gerador (`forte`, `castelo`, `igreja`, `catedral`, `cupulada`, `mesquita`, `mesquita_barro`, `palacio`, `templo`, `arco`, `figura`, `casarao`, `cabana`, `penhasco` e outros), com medidas e cores de cada lugar; o nome do país no lugar ("cidade, país") vem de `site/data/paises.json`. A lista foi validada com o mantenedor; Israel tem Massada (o Muro das Lamentações fica em Jerusalém Oriental, território ocupado), Ruanda o Palácio Real de Nyanza e Jamaica a Devon House.

## Tradução dos títulos

Desde 01/12/2026 (mudança 48), o tradutor principal é o **NLLB-200 distilled 1.3B**, da Meta (licença CC BY-NC 4.0: uso sem fins lucrativos, com crédito no rodapé do site), rodando em CTranslate2 int8 dentro do GitHub Actions (`robo/traducao_nllb.py`). Escolhido depois de três rodadas de teste lado a lado (`ferramentas/teste_traducao/`, workflow "Teste de tradução").

- **Inglês:** direto do título original.
- **Português:** direto do original para línguas próximas (espanhol, francês, italiano, romeno, catalão, galego) e, das outras, a partir do inglês do NLLB (o direto inverteu o sentido no hebraico). Ajustado para o português do Brasil (Irão → Irã, Médio Oriente → Oriente Médio, "está a praticar" → "está praticando"…).
- **Espanhol (mudança 59):** direto do original para português, francês, italiano, romeno, catalão, galego e inglês; das outras línguas, a partir do inglês. Etapa à parte, só pelo NLLB: o que não sair fica para a próxima rodada, e o site mostra o inglês enquanto isso. Títulos em espanhol ficam como estão.
- **Falsos amigos do espanhol (mudança 64):** o NLLB às vezes deixa passar palavras em espanhol no português ("dicta", "presuntos", "activos") e grafia de Portugal ("a sua equipe", "bebé", "Câmara Municipal" para alcaldía). A limpeza corrige a cada rodada, inclusive nas traduções guardadas; os casos que dependem do original ficam em `_DO_ESPANHOL` (e `_DO_ESPANHOL_EN`) em `robo/traducao_nllb.py`.
- **Título dividido** em ":" ou travessão só quando as duas partes têm 3+ palavras (parte curta sozinha vira lixo).
- **Sem reserva desde a mudança 77:** o Argos Translate, que traduzia o que o NLLB não traduzia, saiu (exigia uma versão do Stanza com falha de segurança, CVE-2026-54499, e já não era usado). Se o NLLB faltar, os títulos ficam no idioma original até ele voltar; o código do Argos continua em `coletar.py` e volta a funcionar se o pacote for instalado.
- **China (mudança 49):** as notícias em chinês ficam de fora; entram as edições em inglês, espanhol, russo etc. dos próprios veículos chineses (Xinhua, China Daily, Global Times, CGTN…). Regra em `robo/config.json`, `idiomas_fora_por_pais`.
- **Conferência:** toda tradução passa por `traducao_ruim` (repetição, tamanho absurdo, texto não traduzido…); a ruim é descartada e o site mostra o título original.
- **Cache por título** (`.estado-robo/traducoes.json`, 10 dias): a mesma manchete não é traduzida de novo.
- O modelo fica no cache do Actions (`nllb-1.3b-ct2-int8-v1`); se o cache sumir, o workflow converte de novo (~2 min) a partir do Hugging Face.

Se o projeto passar a ter fins lucrativos, trocar por um tradutor pago (ver `claude/traducao.md` no projeto).

## Avisos do robô (vigia)

A cada rodada, `robo/vigia.py` confere três coisas e, se for o caso, abre uma issue com a etiqueta `aviso-robo`, atribuída ao mantenedor (o GitHub manda e-mail e notificação no app):

1. **Possível ataque ou escalada:** um país hoje sem conflito ou em tensão aparece em notícias de ataque (míssil, bombardeio, invasão...) de 3+ veículos de 2+ países nas últimas 6 h. Títulos que citam uma guerra já marcada no mapa são ignorados. Fica aberta até alguém fechar.
2. **País sem notícias:** país com muita notícia que ficou 8 h zerado, ou qualquer país da fase de testes ~24 h zerado. Fecha sozinha quando as notícias voltam.
3. **Robô falhando:** 3 rodadas seguidas com a coleta falhando. Fecha sozinha quando o robô volta.

Cada assunto tem um aviso só (novidades entram como comentário, no máximo a cada 3 h). Segurança (mudança 74): a issue é travada ao abrir (só quem tem escrita no repositório comenta), o vigia só considera issues e comentários do próprio robô (`github-actions[bot]`) e os títulos de terceiros entram escapados (sem links, imagens ou HTML embutidos, sem @menção e sem referência a issue). Quem lê os avisos considera só o que o robô escreveu. Os avisos não mudam o mapa: a classificação de conflitos continua curada (o Claude lê as issues abertas e propõe). Teste: aba Actions › Atualizar mapa › Run workflow, com `teste_aviso` = `sim`.

## Quase em tempo real

O workflow roda a cada 15 minutos (2 min depois de cada arquivo novo do GDELT, em :02, :17, :32 e :47). Quem mantém o ritmo é o **revezamento** (`robo/revezar.py`, job `revezar`): no fim de cada rodada ele espera o próximo horário e dispara a rodada seguinte. Foi preciso porque o agendador do GitHub (`on: schedule`) não disparou nenhuma vez neste repositório; o `cron` ficou só de reserva, de hora em hora, para religar o revezamento se ele parar. Qualquer push ou rodada manual também religa.

- **Parar:** cancele a rodada em andamento na aba Actions (rodada cancelada não passa o bastão) ou desative o workflow.
- **Nunca dois revezamentos:** antes de disparar, a rodada confere se há outra mais nova na fila ou em andamento; se houver, é ela quem passa o bastão.

Entre as rodadas, o histórico do robô fica no cache do GitHub Actions (`robo/estado.py`); os dados vão para o repositório quando a execução vem de um push ou é manual, e uma vez por dia nas rodadas automáticas (quando o último registro tem 23 h ou mais). A página confere `data/noticias.json` a cada 5 minutos e se atualiza sem recarregar.
