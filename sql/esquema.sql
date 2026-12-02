-- Banco do histórico do Mapa Raccoon Mundi (Azure SQL, oferta grátis). Mudança 68, 02/12/2026.
--
-- O robô (robo/historico.py) roda este arquivo antes de cada carga. Ele só cria o que falta e recria as
-- procedures e a view, então pode rodar quantas vezes for preciso. Mudança de estrutura: editar aqui.
-- Os dados vêm dos arquivos historico/AAAA/MM/AAAA-MM-DD.json.gz do repositório; o banco inteiro pode ser
-- refeito a partir deles (rodada manual com carregar_banco = tudo).
--
-- Tabelas (esquema hist):
--   regiao, pais           referência: as 17 macrorregiões e os países, com os nomes em PT, EN e ES
--   noticia                cada notícia que apareceu no mapa (só título, veículo, link e metadados; nunca o texto)
--   noticia_marca          temas e áreas em disputa de cada notícia
--   contagem_dia           por dia e país: matérias candidatas no GDELT e soma do tom (tom médio = soma_tom / materias)
--   conflito_dia           a classificação de cada conflito como estava em cada dia
--   pais_situacao_dia      a situação de cada país na lente Conflitos (guerra, conflito, atingido...) em cada dia
--   carga                  registro de cada carga feita pelo robô
-- View: v_noticia (notícia com os nomes do país e da região, para o Power BI)

IF SCHEMA_ID('hist') IS NULL EXEC('CREATE SCHEMA hist');
GO

IF OBJECT_ID('hist.regiao') IS NULL
CREATE TABLE hist.regiao (
    id        varchar(40)   NOT NULL CONSTRAINT pk_regiao PRIMARY KEY,
    nome_pt   nvarchar(80)  NOT NULL,
    nome_en   nvarchar(80)  NOT NULL,
    nome_es   nvarchar(80)  NULL
);
GO

IF OBJECT_ID('hist.pais') IS NULL
CREATE TABLE hist.pais (
    codigo    varchar(3)    NOT NULL CONSTRAINT pk_pais PRIMARY KEY,
    nome_pt   nvarchar(120) NOT NULL,
    nome_en   nvarchar(120) NOT NULL,
    nome_es   nvarchar(120) NULL,
    regiao_id varchar(40)   NULL
);
GO

IF OBJECT_ID('hist.noticia') IS NULL
BEGIN
    CREATE TABLE hist.noticia (
        id              varchar(32)    NOT NULL CONSTRAINT pk_noticia PRIMARY KEY,
        visto_em        datetime2(0)   NOT NULL,  -- UTC: quando o GDELT publicou o arquivo com a matéria
        pais            varchar(3)     NOT NULL,  -- país do veículo
        estado          varchar(10)    NULL,      -- nível 3 (piloto dos estados do Brasil), ex.: BR-RJ
        nivel           tinyint        NOT NULL,  -- 1 mundo, 2 país, 3 estado
        idioma          nvarchar(40)   NULL,
        lc              varchar(8)     NULL,      -- código do idioma original (en, es, pt...)
        veiculo         varchar(200)   NOT NULL,  -- domínio
        veiculo_nome    nvarchar(200)  NULL,
        midia_estatal   bit            NOT NULL,
        midia_exilio    bit            NOT NULL,
        titulo_original nvarchar(1000) NOT NULL,
        titulo_en       nvarchar(1000) NULL,
        titulo_pt       nvarchar(1000) NULL,
        titulo_es       nvarchar(1000) NULL,
        url             nvarchar(2000) NOT NULL,
        tom             decimal(7,2)   NULL,      -- tom do GDELT (negativo = mais negativo)
        pontos          smallint       NULL,      -- pontuação geopolítica do robô
        ex              tinyint        NULL,      -- 1 = cita outro país (etiqueta 🌐)
        motor           varchar(20)    NULL,      -- tradutor usado (nllb, argos...)
        carregado_em    datetime2(0)   NOT NULL CONSTRAINT df_noticia_carregado DEFAULT sysutcdatetime(),
        atualizado_em   datetime2(0)   NULL       -- quando uma tradução ou o nível mudou depois da 1ª carga
    );
    CREATE INDEX ix_noticia_pais_data ON hist.noticia (pais, visto_em);
    CREATE INDEX ix_noticia_data ON hist.noticia (visto_em) INCLUDE (pais, nivel);
END
GO

IF OBJECT_ID('hist.noticia_marca') IS NULL
CREATE TABLE hist.noticia_marca (
    noticia_id varchar(32) NOT NULL,
    tipo       varchar(10) NOT NULL,  -- tema | area
    valor      varchar(80) NOT NULL,
    CONSTRAINT pk_noticia_marca PRIMARY KEY (noticia_id, tipo, valor)
);
GO

IF OBJECT_ID('hist.contagem_dia') IS NULL
CREATE TABLE hist.contagem_dia (
    data      date       NOT NULL,
    pais      varchar(3) NOT NULL,
    materias  int        NOT NULL,  -- matérias candidatas no GDELT (antes do filtro de veículos)
    soma_tom  float      NOT NULL,
    arquivos  int        NOT NULL,  -- quantos arquivos de 15 min do GDELT entraram na soma
    CONSTRAINT pk_contagem_dia PRIMARY KEY (data, pais)
);
GO

IF OBJECT_ID('hist.conflito_dia') IS NULL
CREATE TABLE hist.conflito_dia (
    data         date           NOT NULL,
    conflito_id  varchar(60)    NOT NULL,
    tipo         varchar(20)    NULL,      -- guerra | conflito | tensao
    nome_pt      nvarchar(200)  NULL,
    nome_en      nvarchar(200)  NULL,
    nome_es      nvarchar(200)  NULL,
    partes_pt    nvarchar(300)  NULL,
    desde        nvarchar(80)   NULL,
    situacao_pt  nvarchar(1000) NULL,
    situacao_en  nvarchar(1000) NULL,
    situacao_es  nvarchar(1000) NULL,
    mortos_2026  int            NULL,
    paises       nvarchar(1000) NULL,      -- JSON: país -> papel no conflito
    area         varchar(60)    NULL,
    CONSTRAINT pk_conflito_dia PRIMARY KEY (data, conflito_id)
);
GO

IF OBJECT_ID('hist.pais_situacao_dia') IS NULL
CREATE TABLE hist.pais_situacao_dia (
    data       date          NOT NULL,
    pais       varchar(3)    NOT NULL,
    situacao   varchar(20)   NOT NULL,
    conflitos  varchar(400)  NULL,         -- ids separados por vírgula
    CONSTRAINT pk_pais_situacao_dia PRIMARY KEY (data, pais)
);
GO

IF OBJECT_ID('hist.carga') IS NULL
CREATE TABLE hist.carga (
    id        int IDENTITY   NOT NULL CONSTRAINT pk_carga PRIMARY KEY,
    quando    datetime2(0)   NOT NULL CONSTRAINT df_carga_quando DEFAULT sysutcdatetime(),
    dias      int            NOT NULL,
    noticias  int            NOT NULL,
    novas     int            NOT NULL,
    segundos  int            NOT NULL,
    origem    varchar(20)    NOT NULL       -- diaria | manual | tudo
);
GO

CREATE OR ALTER PROCEDURE hist.carregar_referencias @regioes nvarchar(max), @paises nvarchar(max)
AS
BEGIN
    SET NOCOUNT ON;
    MERGE hist.regiao AS a
    USING (SELECT * FROM OPENJSON(@regioes) WITH (
              id varchar(40), nome_pt nvarchar(80), nome_en nvarchar(80), nome_es nvarchar(80))) AS n
       ON a.id = n.id
    WHEN MATCHED THEN UPDATE SET nome_pt = n.nome_pt, nome_en = n.nome_en, nome_es = n.nome_es
    WHEN NOT MATCHED THEN INSERT (id, nome_pt, nome_en, nome_es) VALUES (n.id, n.nome_pt, n.nome_en, n.nome_es);

    MERGE hist.pais AS a
    USING (SELECT * FROM OPENJSON(@paises) WITH (
              codigo varchar(3), nome_pt nvarchar(120), nome_en nvarchar(120), nome_es nvarchar(120),
              regiao_id varchar(40))) AS n
       ON a.codigo = n.codigo
    WHEN MATCHED THEN UPDATE SET nome_pt = n.nome_pt, nome_en = n.nome_en, nome_es = n.nome_es, regiao_id = n.regiao_id
    WHEN NOT MATCHED THEN INSERT (codigo, nome_pt, nome_en, nome_es, regiao_id)
                          VALUES (n.codigo, n.nome_pt, n.nome_en, n.nome_es, n.regiao_id);
END
GO

-- Um dia inteiro de uma vez: o robô manda o arquivo do dia como JSON (uma ida ao banco por dia).
-- Notícia que já existe só é atualizada se algo mudou (tradução corrigida, nível revisto).
CREATE OR ALTER PROCEDURE hist.carregar_dia @data date, @dados nvarchar(max)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @fim date = DATEADD(day, 1, @data);
    DECLARE @antes int = (SELECT COUNT(*) FROM hist.noticia WHERE visto_em >= @data AND visto_em < @fim);

    SELECT * INTO #n FROM OPENJSON(@dados, '$.itens') WITH (
        id varchar(32), visto_em datetime2(0), pais varchar(3), estado varchar(10), nivel tinyint,
        idioma nvarchar(40), lc varchar(8), veiculo varchar(200), veiculo_nome nvarchar(200),
        midia_estatal bit, midia_exilio bit, titulo_original nvarchar(1000), titulo_en nvarchar(1000),
        titulo_pt nvarchar(1000), titulo_es nvarchar(1000), url nvarchar(2000), tom decimal(7,2),
        pontos smallint, ex tinyint, motor varchar(20));

    BEGIN TRAN;

    MERGE hist.noticia AS a
    USING #n AS n ON a.id = n.id
    WHEN MATCHED AND EXISTS (
            SELECT a.nivel, a.estado, a.titulo_en, a.titulo_pt, a.titulo_es, a.tom, a.pontos, a.ex, a.motor,
                   a.midia_estatal, a.midia_exilio, a.veiculo_nome
            EXCEPT
            SELECT n.nivel, n.estado, n.titulo_en, n.titulo_pt, n.titulo_es, n.tom, n.pontos, n.ex, n.motor,
                   n.midia_estatal, n.midia_exilio, n.veiculo_nome) THEN
        UPDATE SET nivel = n.nivel, estado = n.estado, titulo_en = n.titulo_en, titulo_pt = n.titulo_pt,
                   titulo_es = n.titulo_es, tom = n.tom, pontos = n.pontos, ex = n.ex, motor = n.motor,
                   midia_estatal = n.midia_estatal, midia_exilio = n.midia_exilio, veiculo_nome = n.veiculo_nome,
                   atualizado_em = sysutcdatetime()
    WHEN NOT MATCHED THEN
        INSERT (id, visto_em, pais, estado, nivel, idioma, lc, veiculo, veiculo_nome, midia_estatal, midia_exilio,
                titulo_original, titulo_en, titulo_pt, titulo_es, url, tom, pontos, ex, motor)
        VALUES (n.id, n.visto_em, n.pais, n.estado, n.nivel, n.idioma, n.lc, n.veiculo, n.veiculo_nome,
                n.midia_estatal, n.midia_exilio, n.titulo_original, n.titulo_en, n.titulo_pt, n.titulo_es,
                n.url, n.tom, n.pontos, n.ex, n.motor);

    DELETE m FROM hist.noticia_marca AS m WHERE EXISTS (SELECT 1 FROM #n WHERE #n.id = m.noticia_id);
    INSERT hist.noticia_marca (noticia_id, tipo, valor)
    SELECT DISTINCT id, tipo, valor
      FROM OPENJSON(@dados, '$.marcas') WITH (id varchar(32), tipo varchar(10), valor varchar(80));

    MERGE hist.contagem_dia AS a
    USING (SELECT * FROM OPENJSON(@dados, '$.contagem') WITH (
              pais varchar(3), materias int, soma_tom float, arquivos int)) AS n
       ON a.data = @data AND a.pais = n.pais
    WHEN MATCHED THEN UPDATE SET materias = n.materias, soma_tom = n.soma_tom, arquivos = n.arquivos
    WHEN NOT MATCHED THEN INSERT (data, pais, materias, soma_tom, arquivos)
                          VALUES (@data, n.pais, n.materias, n.soma_tom, n.arquivos);

    IF EXISTS (SELECT 1 FROM OPENJSON(@dados, '$.conflitos'))
    BEGIN
        DELETE hist.conflito_dia WHERE data = @data;
        INSERT hist.conflito_dia (data, conflito_id, tipo, nome_pt, nome_en, nome_es, partes_pt, desde,
                                  situacao_pt, situacao_en, situacao_es, mortos_2026, paises, area)
        SELECT @data, id, tipo, nome_pt, nome_en, nome_es, partes_pt, desde,
               situacao_pt, situacao_en, situacao_es, mortos_2026, paises, area
          FROM OPENJSON(@dados, '$.conflitos') WITH (
               id varchar(60), tipo varchar(20), nome_pt nvarchar(200), nome_en nvarchar(200),
               nome_es nvarchar(200), partes_pt nvarchar(300), desde nvarchar(80), situacao_pt nvarchar(1000),
               situacao_en nvarchar(1000), situacao_es nvarchar(1000), mortos_2026 int, paises nvarchar(1000),
               area varchar(60));

        DELETE hist.pais_situacao_dia WHERE data = @data;
        INSERT hist.pais_situacao_dia (data, pais, situacao, conflitos)
        SELECT @data, pais, situacao, conflitos
          FROM OPENJSON(@dados, '$.situacao') WITH (pais varchar(3), situacao varchar(20), conflitos varchar(400));
    END

    COMMIT;

    SELECT (SELECT COUNT(*) FROM #n) AS noticias,
           (SELECT COUNT(*) FROM hist.noticia WHERE visto_em >= @data AND visto_em < @fim) - @antes AS novas;
END
GO

CREATE OR ALTER VIEW hist.v_noticia
AS
SELECT n.id, n.visto_em, CAST(n.visto_em AS date) AS data, n.nivel, n.pais, p.nome_pt AS pais_nome,
       p.regiao_id, r.nome_pt AS regiao_nome, n.estado, n.veiculo, n.veiculo_nome, n.idioma,
       n.midia_estatal, n.midia_exilio, n.titulo_original, n.titulo_pt, n.titulo_en, n.titulo_es,
       n.url, n.tom, n.pontos, n.ex
  FROM hist.noticia AS n
  LEFT JOIN hist.pais AS p ON p.codigo = n.pais
  LEFT JOIN hist.regiao AS r ON r.id = p.regiao_id;
GO
