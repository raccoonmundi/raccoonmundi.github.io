#!/usr/bin/env python3
"""Gera site/data/conflitos.json (lente Conflitos): a classificação curada, revista toda semana.

Edite a lista abaixo (proposta pelo Claude a partir de UCDP, ACLED e Crisis Group, aprovada pelo mantenedor)
e rode: python3 ferramentas/gerar_conflitos.py
"""
import json
C = []
def c(id_, tipo, nome_pt, nome_en, partes_pt, partes_en, desde, sit_pt, sit_en, paises, mortos=None):
    d = {"id": id_, "tipo": tipo, "nome_pt": nome_pt, "nome_en": nome_en, "partes_pt": partes_pt, "partes_en": partes_en,
         "desde": desde, "situacao_pt": sit_pt, "situacao_en": sit_en, "paises": paises}
    if mortos: d["mortos_2026"] = mortos
    C.append(d)
# guerras (1.000+ mortes em 2026)
c("russia-ucrania","guerra","Guerra Rússia × Ucrânia","Russia–Ukraine war","Rússia × Ucrânia","Russia vs Ukraine","2022",
  "Combate ativo; as conversas de novembro só chegaram a um acordo de princípio sobre troca de prisioneiros.","Active fighting; November talks only reached agreement in principle on prisoner exchanges.",
  {"UA":"guerra","RU":"fora"}, 70675)
c("ira-eua-israel","guerra","Guerra do Irã","Iran war","Irã × EUA e Israel","Iran vs the US and Israel","2026-02",
  "Começou com ataques dos EUA e de Israel ao Irã; o Irã revidou na região e travou o Estreito de Ormuz. Ataques em terra e a petroleiros voltaram em meados de novembro. Em 28/11 o Irã disse que Ormuz segue fechado e houve novo ataque de drone ao Kuwait; em 30/11 os EUA desencorajaram um novo ataque de Israel ao Irã.",
  "Began with US and Israeli strikes on Iran; Iran retaliated across the region and disrupted the Strait of Hormuz. Strikes on land and on tankers resumed in mid-November. On 28 Nov Iran said Hormuz stays closed and another drone hit Kuwait; on 30 Nov the US discouraged a new Israeli strike on Iran.",
  {"IR":"guerra","US":"fora","IL":"fora","KW":"atingido","BH":"atingido","JO":"atingido"}, 3859)
c("iemen","guerra","Guerra no Iêmen","Yemen war","Houthis × governo do Iêmen e Arábia Saudita","Houthis vs Yemen's government and Saudi Arabia","2014 (retomada em jul/2026)",
  "A luta voltou em julho de 2026; os houthis tomaram a costa do Mar Vermelho e atacam a Arábia Saudita quase todo dia.","Fighting resumed in July 2026; the Houthis took the Red Sea coast and strike Saudi Arabia almost daily.",
  {"YE":"guerra","SA":"fora"}, 6504)
c("sudao","guerra","Guerra civil no Sudão","Sudanese civil war","Exército × RSF","Army vs RSF","2023",
  "O exército retomou terreno em Kordofan; uma missão da ONU viu genocídio nas atrocidades da RSF em El Fasher.","The army regained ground in Kordofan; a UN mission found the RSF's El Fasher atrocities amount to genocide.", {"SD":"guerra"}, 3977)
c("somalia","guerra","Somália × al-Shabaab","Somalia vs al-Shabaab","Governo × al-Shabaab","Government vs al-Shabaab","2006","Insurgência ativa, com crise política.","Active insurgency amid a political crisis.", {"SO":"guerra"}, 3069)
c("paquistao-ttp","guerra","Paquistão × Talibã paquistanês","Pakistan vs Pakistani Taliban","Governo × TTP","Government vs TTP","2007","Insurgência em Khyber Pakhtunkhwa.","Insurgency in Khyber Pakhtunkhwa.", {"PK":"guerra"}, 2357)
c("paquistao-baloch","guerra","Paquistão × separatistas balúchis","Pakistan vs Baloch insurgents","Governo × separatistas balúchis","Government vs Baloch separatists","2004","Violência no Baluchistão subiu muito em 2026.","Violence in Balochistan rose sharply in 2026.", {"PK":"guerra"}, 1572)
c("etiopia-fano","guerra","Etiópia × milícias Fano","Ethiopia vs Fano militias","Governo × Fano (Amhara)","Government vs Fano (Amhara)","2023","Combate ativo em Amhara.","Active fighting in Amhara.", {"ET":"guerra"}, 2116)
c("etiopia-tigre","guerra","Guerra no Tigré","Tigray war","Governo × TPLF e aliados","Government vs TPLF and allies","2020 (retomada em ago/2026)","Retomada em agosto de 2026; o governo tomou Mekelle em outubro.","Resumed in August 2026; government forces took Mekelle in October.", {"ET":"guerra"}, 1040)
c("nigeria-ei","guerra","Nigéria × Estado Islâmico","Nigeria vs Islamic State","Governo × Boko Haram e ISWAP","Government vs Boko Haram and ISWAP","2009","Combate no nordeste.","Fighting in the north-east.", {"NG":"guerra"}, 2033)
c("nigeria-noroeste","guerra","Nigéria: grupos armados no noroeste","Nigeria: armed bands in the north-west","Governo × grupos armados","Government vs armed bands","2011","Sequestros em massa e ataques a vilarejos.","Mass kidnappings and village raids.", {"NG":"guerra"}, 1909)
c("burkina-jnim","guerra","Burkina Faso × JNIM","Burkina Faso vs JNIM","Governo × JNIM e Estado Islâmico","Government vs JNIM and Islamic State","2015","O país mais atingido do Sahel.","The worst-affected Sahel state.", {"BF":"guerra"}, 1810)
c("mali-jnim","guerra","Mali × JNIM","Mali vs JNIM","Governo × JNIM e Frente de Libertação do Azawad","Government vs JNIM and the Azawad Liberation Front","2012","O JNIM declarou bloqueio a Bamako em abril.","JNIM declared a blockade of Bamako in April.", {"ML":"guerra"}, 1007)
c("congo-m23","guerra","Guerra no leste do Congo","Eastern Congo war","Exército e milícias × M23/AFC (apoiado por Ruanda)","Army and militias vs M23/AFC (backed by Rwanda)","2021","Combates continuam no Kivu apesar dos acordos de Doha e Washington.","Fighting continues in Kivu despite the Doha and Washington agreements.", {"CD":"guerra"})
c("mianmar","guerra","Guerra civil em Mianmar","Myanmar civil war","Junta militar × resistência e grupos étnicos armados","Military junta vs resistance and ethnic armed groups","2021","Guerra civil em todo o país desde o golpe.","Nationwide civil war since the coup.", {"MM":"guerra"})
# conflitos armados
c("israel-hezbollah","conflito","Israel × Hezbollah (Líbano)","Israel vs Hezbollah (Lebanon)","Israel × Hezbollah","Israel vs Hezbollah","2023 (retomada em mar/2026)","Foi guerra este ano; trégua no papel desde abril, com ataques israelenses contínuos.","War-level this year; nominal truce since April, with continued Israeli strikes.", {"LB":"conflito","IL":"fora"}, 4597)
c("israel-gaza","conflito","Israel × Hamas (Gaza)","Israel vs Hamas (Gaza)","Israel × Hamas e grupos aliados","Israel vs Hamas and allied groups","2023","Cessar-fogo no papel desde out/2025. Em 18/11 começou a primeira grande ofensiva terrestre israelense no centro de Gaza desde a trégua; em 30/11 o Conselho da Paz avisou na ONU que o cessar-fogo não dura muito mais sem mudança real.","Ceasefire on paper since Oct 2025. On 18 Nov Israel launched its first major ground offensive in central Gaza since the truce; on 30 Nov the Board of Peace told the UN the ceasefire cannot last much longer without real change.", {"PS":"conflito","IL":"fora"}, 1302)
c("siria","conflito","Conflitos na Síria","Conflicts in Syria","Governo de transição × Estado Islâmico, grupos locais; posições israelenses","Transitional government vs Islamic State and local groups; Israeli positions","2011","Vários conflitos menores depois de Assad.","Several smaller conflicts after Assad.", {"SY":"conflito"})
c("iraque","conflito","Iraque","Iraq","Forças iraquianas × forças dos EUA e de Israel (registro preliminar)","Iraqi forces vs US and Israeli forces (provisional coding)","2026","Conflito novo ligado à guerra do Irã.","New conflict linked to the Iran war.", {"IQ":"conflito"})
c("paquistao-afeganistao","conflito","Paquistão × Afeganistão","Pakistan vs Afghanistan","Paquistão × governo talibã","Pakistan vs the Taliban government","2025","Trocas de ataques na fronteira desde fevereiro.","Cross-border strikes since February.", {"AF":"conflito","PK":"guerra"})
c("afeganistao-interno","conflito","Afeganistão interno","Afghanistan (internal)","Talibã × Estado Islâmico-K e Frente de Resistência","Taliban vs Islamic State-K and the Resistance Front","2021","Insurgências de menor escala.","Smaller-scale insurgencies.", {"AF":"conflito"})
c("india","conflito","Índia: maoístas e Caxemira","India: Maoists and Kashmir","Forças indianas × insurgentes maoístas; tensão com o Paquistão na Caxemira","Indian forces vs Maoist insurgents; tension with Pakistan in Kashmir","1967","Insurgência no centro e leste; Caxemira em alerta.","Insurgency in the centre and east; Kashmir on alert.", {"IN":"conflito"})
for id_, pais, npt, nen, ppt, pen, desde in [
    ("sudao-do-sul","SS","Sudão do Sul","South Sudan","Governo × SPLA-IO","Government vs SPLA-IO","2013"),
    ("rca","CF","República Centro-Africana","Central African Republic","Governo e forças russas × rebeldes","Government and Russian forces vs rebels","2012"),
    ("niger","NE","Níger","Niger","Exército × Estado Islâmico Sahel, JNIM e Boko Haram","Army vs Islamic State Sahel, JNIM and Boko Haram","2015"),
    ("camaroes","CM","Camarões (regiões anglófonas)","Cameroon (Anglophone regions)","Exército × separatistas anglófonos","Army vs Anglophone separatists","2017"),
    ("mocambique","MZ","Moçambique (Cabo Delgado)","Mozambique (Cabo Delgado)","Forças de Moçambique e Ruanda × Estado Islâmico","Mozambican and Rwandan forces vs Islamic State","2017"),
    ("tailandia-sul","TH","Tailândia (sul)","Thailand (Deep South)","Forças tailandesas × insurgentes malaio-muçulmanos","Thai forces vs Malay-Muslim insurgents","2004"),
    ("filipinas","PH","Filipinas","Philippines","Forças Armadas × Novo Exército do Povo e grupos islamistas","Armed forces vs New People's Army and Islamist groups","1969"),
    ("papua","ID","Indonésia (Papua)","Indonesia (Papua)","Forças indonésias × Exército de Libertação de Papua Ocidental","Indonesian forces vs West Papua National Liberation Army","1965"),
    ("mexico","MX","México: cartéis","Mexico: cartels","Cartéis entre si e contra as forças de segurança","Cartels against each other and the security forces","2006"),
    ("haiti","HT","Haiti: gangues","Haiti: gangs","Polícia e missão internacional × coalizão de gangues Viv Ansanm","Police and international mission vs the Viv Ansanm gang coalition","2021"),
    ("colombia","CO","Colômbia","Colombia","Forças Armadas × ELN, dissidências das FARC e Clan del Golfo","Armed forces vs ELN, FARC dissidents and Clan del Golfo","1964"),
    ("equador","EC","Equador","Ecuador","Forças Armadas × crime organizado","Armed forces vs organised crime","2024")]:
    c(id_, "conflito", npt, nen, ppt, pen, desde, "Combate armado abaixo do nível de guerra.", "Armed fighting below war level.", {pais: "conflito"})
c("benin-togo","conflito","Benin e Togo (norte)","Benin and Togo (north)","Exércitos × JNIM","Armies vs JNIM","2021","O conflito do Sahel chegando ao litoral.","The Sahel conflict reaching the coast.", {"BJ":"conflito","TG":"conflito"})
c("etiopia-eritreia","conflito","Etiópia × Eritreia","Ethiopia–Eritrea","Etiópia × Eritreia","Ethiopia vs Eritrea","2025 (combates na fronteira desde nov/2026)","Laços rompidos em out/2026. Em 12/11 a ACLED registrou drones etíopes perto de Badme e artilharia eritreia contra posições etíopes; tropas dos dois lados se concentram na fronteira. A Eritreia nega.","Ties cut in Oct 2026. On 12 Nov ACLED recorded Ethiopian drones near Badme and Eritrean artillery fire on Ethiopian positions; both sides are massing troops on the border. Eritrea denies it.", {"ER":"conflito","ET":"conflito"})
# tensões
c("china-taiwan","tensao","China × Taiwan","China–Taiwan","China × Taiwan","China vs Taiwan","2022","Pressão militar sem combate.","Military pressure without fighting.", {"CN":"tensao","TW":"tensao"})
c("russia-otan","tensao","Rússia × OTAN (flanco leste)","Russia–NATO (eastern flank)","Rússia × Polônia e Bálticos","Russia vs Poland and the Baltics","2022","Ameaças e incidentes, sem combate.","Threats and incidents, no fighting.", {"PL":"tensao","LT":"tensao","LV":"tensao","EE":"tensao"})
c("eua-venezuela","tensao","EUA × Venezuela","US–Venezuela","EUA × Venezuela","US vs Venezuela","2026","Operação americana em janeiro, encerrada no dia seguinte.","A US operation in January, over the next day.", {"VE":"tensao"})
c("tailandia-camboja","tensao","Tailândia × Camboja","Thailand–Cambodia","Tailândia × Camboja","Thailand vs Cambodia","2025","Combates na fronteira terminaram com cessar-fogo.","Border fighting ended in a ceasefire.", {"KH":"tensao"})
# palavras (em inglês, como nos títulos traduzidos) que ligam uma notícia ao conflito
NOMES = {
 "russia-ucrania": ["Ukraine", "Ukrainian", "Kyiv", "Kiev", "Donbas", "Donetsk", "Zaporizhzhia", "Kharkiv", "Kherson", "Zelensky", "Zelenskyy"],
 "ira-eua-israel": ["Iran", "Iranian", "Tehran", "Hormuz", "IRGC"],
 "iemen": ["Yemen", "Yemeni", "Houthi", "Houthis", "Aden", "Sanaa", "Mocha"],
 "sudao": ["Sudan", "Sudanese", "RSF", "El Fasher", "Khartoum", "Darfur", "Kordofan"],
 "somalia": ["Somalia", "Somali", "al-Shabaab", "Al-Shabaab", "Mogadishu"],
 "paquistao-ttp": ["TTP", "Pakistani Taliban", "Khyber Pakhtunkhwa"],
 "paquistao-baloch": ["Balochistan", "Baloch"],
 "etiopia-fano": ["Fano", "Amhara"],
 "etiopia-tigre": ["Tigray", "TPLF", "Mekelle"],
 "nigeria-ei": ["Boko Haram", "ISWAP", "Borno"],
 "nigeria-noroeste": ["Zamfara", "Katsina", "Sokoto", "bandits"],
 "burkina-jnim": ["Burkina Faso", "Burkinabe"],
 "mali-jnim": ["Mali", "Malian", "Bamako", "JNIM"],
 "congo-m23": ["M23", "Goma", "Kivu", "Bukavu"],
 "mianmar": ["Myanmar", "Burma", "Burmese"],
 "israel-hezbollah": ["Hezbollah", "Lebanon", "Lebanese", "Beirut"],
 "israel-gaza": ["Gaza", "Hamas", "West Bank", "Palestinian", "Palestinians"],
 "siria": ["Syria", "Syrian", "Damascus", "Suwayda", "Sweida"],
 "iraque": ["Iraq", "Iraqi", "Baghdad"],
 "paquistao-afeganistao": ["Afghanistan", "Afghan", "Torkham", "Kabul"],
 "afeganistao-interno": ["ISIS-K", "ISKP", "Afghanistan"],
 "india": ["Maoist", "Maoists", "Naxal", "Kashmir"],
 "sudao-do-sul": ["South Sudan"],
 "rca": ["Central African Republic"],
 "niger": ["Niger", "Nigerien", "Niamey"],
 "camaroes": ["Cameroon", "Ambazonia"],
 "mocambique": ["Mozambique", "Cabo Delgado"],
 "tailandia-sul": ["Pattani", "Narathiwat"],
 "filipinas": ["Philippines", "Mindanao", "New People's Army"],
 "papua": ["Papua"],
 "mexico": ["cartel", "cartels", "Cartel", "Sinaloa", "Jalisco", "CJNG"],
 "haiti": ["Haiti", "Haitian", "Port-au-Prince"],
 "colombia": ["ELN", "FARC", "Clan del Golfo", "Colombia", "Colombian"],
 "equador": ["Ecuador", "Ecuadorian"],
 "benin-togo": ["Benin", "Togo"],
 "china-taiwan": ["Taiwan", "Taiwanese", "Taipei"],
 "russia-otan": ["NATO", "Baltic", "Baltics", "Poland", "Lithuania", "Latvia", "Estonia"],
 "etiopia-eritreia": ["Eritrea", "Eritrean"],
 "eua-venezuela": ["Venezuela", "Venezuelan", "Maduro"],
 "tailandia-camboja": ["Cambodia", "Cambodian"],
}
# Espanhol (mudança 59): nome, partes e situação de cada conflito. Na revisão semanal, atualizar junto com o português e o inglês.
ES = {
 "russia-ucrania": ("Guerra Rusia–Ucrania", "Rusia × Ucrania", "Combates activos; las conversaciones de noviembre solo llegaron a un acuerdo de principio sobre canje de prisioneros."),
 "ira-eua-israel": ("Guerra de Irán", "Irán × EE. UU. e Israel", "Empezó con ataques de EE. UU. e Israel contra Irán; Irán respondió en la región y bloqueó el estrecho de Ormuz. Los ataques en tierra y contra petroleros volvieron a mediados de noviembre. El 28/11 Irán dijo que Ormuz sigue cerrado y hubo un nuevo ataque con dron contra Kuwait; el 30/11 EE. UU. desaconsejó un nuevo ataque de Israel contra Irán."),
 "iemen": ("Guerra en Yemen", "Hutíes × gobierno de Yemen y Arabia Saudita", "La lucha volvió en julio de 2026; los hutíes tomaron la costa del mar Rojo y atacan Arabia Saudita casi a diario."),
 "sudao": ("Guerra civil en Sudán", "Ejército × RSF", "El ejército recuperó terreno en Kordofán; una misión de la ONU calificó de genocidio las atrocidades de las RSF en El Fasher."),
 "somalia": ("Somalia × al Shabab", "Gobierno × al Shabab", "Insurgencia activa, en medio de una crisis política."),
 "paquistao-ttp": ("Pakistán × talibanes paquistaníes", "Gobierno × TTP", "Insurgencia en Khyber Pakhtunkhwa."),
 "paquistao-baloch": ("Pakistán × separatistas baluchis", "Gobierno × separatistas baluchis", "La violencia en Baluchistán subió mucho en 2026."),
 "etiopia-fano": ("Etiopía × milicias Fano", "Gobierno × Fano (Amhara)", "Combates activos en Amhara."),
 "etiopia-tigre": ("Guerra en Tigray", "Gobierno × TPLF y aliados", "Retomada en agosto de 2026; el gobierno tomó Mekelle en octubre."),
 "nigeria-ei": ("Nigeria × Estado Islámico", "Gobierno × Boko Haram e ISWAP", "Combates en el noreste."),
 "nigeria-noroeste": ("Nigeria: grupos armados en el noroeste", "Gobierno × grupos armados", "Secuestros masivos y ataques a aldeas."),
 "burkina-jnim": ("Burkina Faso × JNIM", "Gobierno × JNIM y Estado Islámico", "El país más golpeado del Sahel."),
 "mali-jnim": ("Malí × JNIM", "Gobierno × JNIM y Frente de Liberación del Azawad", "El JNIM declaró un bloqueo a Bamako en abril."),
 "congo-m23": ("Guerra en el este del Congo", "Ejército y milicias × M23/AFC (apoyado por Ruanda)", "Los combates siguen en Kivu pese a los acuerdos de Doha y Washington."),
 "mianmar": ("Guerra civil en Myanmar", "Junta militar × resistencia y grupos étnicos armados", "Guerra civil en todo el país desde el golpe."),
 "israel-hezbollah": ("Israel × Hezbolá (Líbano)", "Israel × Hezbolá", "Fue guerra este año; tregua en el papel desde abril, con ataques israelíes continuos."),
 "israel-gaza": ("Israel × Hamás (Gaza)", "Israel × Hamás y grupos aliados", "Alto el fuego en el papel desde oct/2025. El 18/11 empezó la primera gran ofensiva terrestre israelí en el centro de Gaza desde la tregua; el 30/11 la Junta de Paz advirtió en la ONU que el alto el fuego no durará mucho más sin un cambio real."),
 "siria": ("Conflictos en Siria", "Gobierno de transición × Estado Islámico, grupos locales; posiciones israelíes", "Varios conflictos menores después de Asad."),
 "iraque": ("Irak", "Fuerzas iraquíes × fuerzas de EE. UU. e Israel (registro preliminar)", "Conflicto nuevo ligado a la guerra de Irán."),
 "paquistao-afeganistao": ("Pakistán × Afganistán", "Pakistán × gobierno talibán", "Intercambio de ataques en la frontera desde febrero."),
 "afeganistao-interno": ("Afganistán interno", "Talibanes × Estado Islámico-K y Frente de Resistencia", "Insurgencias de menor escala."),
 "india": ("India: maoístas y Cachemira", "Fuerzas indias × insurgentes maoístas; tensión con Pakistán en Cachemira", "Insurgencia en el centro y el este; Cachemira en alerta."),
 "sudao-do-sul": ("Sudán del Sur", "Gobierno × SPLA-IO", "Combate armado por debajo del nivel de guerra."),
 "rca": ("República Centroafricana", "Gobierno y fuerzas rusas × rebeldes", "Combate armado por debajo del nivel de guerra."),
 "niger": ("Níger", "Ejército × Estado Islámico Sahel, JNIM y Boko Haram", "Combate armado por debajo del nivel de guerra."),
 "camaroes": ("Camerún (regiones anglófonas)", "Ejército × separatistas anglófonos", "Combate armado por debajo del nivel de guerra."),
 "mocambique": ("Mozambique (Cabo Delgado)", "Fuerzas de Mozambique y Ruanda × Estado Islámico", "Combate armado por debajo del nivel de guerra."),
 "tailandia-sul": ("Tailandia (sur)", "Fuerzas tailandesas × insurgentes malayo-musulmanes", "Combate armado por debajo del nivel de guerra."),
 "filipinas": ("Filipinas", "Fuerzas Armadas × Nuevo Ejército del Pueblo y grupos islamistas", "Combate armado por debajo del nivel de guerra."),
 "papua": ("Indonesia (Papúa)", "Fuerzas indonesias × Ejército de Liberación de Papúa Occidental", "Combate armado por debajo del nivel de guerra."),
 "mexico": ("México: cárteles", "Cárteles entre sí y contra las fuerzas de seguridad", "Combate armado por debajo del nivel de guerra."),
 "haiti": ("Haití: pandillas", "Policía y misión internacional × coalición de pandillas Viv Ansanm", "Combate armado por debajo del nivel de guerra."),
 "colombia": ("Colombia", "Fuerzas Armadas × ELN, disidencias de las FARC y Clan del Golfo", "Combate armado por debajo del nivel de guerra."),
 "equador": ("Ecuador", "Fuerzas Armadas × crimen organizado", "Combate armado por debajo del nivel de guerra."),
 "benin-togo": ("Benín y Togo (norte)", "Ejércitos × JNIM", "El conflicto del Sahel llegando a la costa."),
 "etiopia-eritreia": ("Etiopía × Eritrea", "Etiopía × Eritrea", "Relaciones rotas en oct/2026. El 12/11 la ACLED registró drones etíopes cerca de Badme y artillería eritrea contra posiciones etíopes; tropas de ambos lados se concentran en la frontera. Eritrea lo niega."),
 "china-taiwan": ("China × Taiwán", "China × Taiwán", "Presión militar sin combate."),
 "russia-otan": ("Rusia × OTAN (flanco oriental)", "Rusia × Polonia y los países bálticos", "Amenazas e incidentes, sin combate."),
 "eua-venezuela": ("EE. UU. × Venezuela", "EE. UU. × Venezuela", "Operación estadounidense en enero, terminada al día siguiente."),
 "tailandia-camboja": ("Tailandia × Camboya", "Tailandia × Camboya", "Los combates en la frontera terminaron con un alto el fuego."),
}
# O campo "desde" às vezes traz texto: versões em inglês e espanhol (antes o inglês mostrava o português).
DESDE = {
 "2014 (retomada em jul/2026)": ("2014 (resumed Jul 2026)", "2014 (retomada en jul/2026)"),
 "2020 (retomada em ago/2026)": ("2020 (resumed Aug 2026)", "2020 (retomada en ago/2026)"),
 "2023 (retomada em mar/2026)": ("2023 (resumed Mar 2026)", "2023 (retomada en mar/2026)"),
 "2025 (combates na fronteira desde nov/2026)": ("2025 (border fighting since Nov 2026)", "2025 (combates en la frontera desde nov/2026)"),
}
for x in C:
    assert x["id"] in ES, "falta o espanhol de " + x["id"]
    x["nome_es"], x["partes_es"], x["situacao_es"] = ES[x["id"]]
    if x["desde"] in DESDE:
        x["desde_en"], x["desde_es"] = DESDE[x["desde"]]
AREA = {"russia-ucrania": "ucrania"}  # área hachurada ligada ao conflito (areas.json)
for x in C:
    x["nomes"] = NOMES.get(x["id"], [])
    if x["id"] in AREA: x["area"] = AREA[x["id"]]
ordem = {"guerra":5, "fora":4, "conflito":3, "atingido":2, "tensao":1}
paises = {}
for x in C:
    for k, sit in x["paises"].items():
        p = paises.setdefault(k, {"situacao": sit, "conflitos": []})
        if ordem[sit] > ordem[p["situacao"]]: p["situacao"] = sit
        p["conflitos"].append(x["id"])
saida = {"_comentario": "Classificação de conflitos do Raccoon Mundi (lente Conflitos). Curada: proposta pelo Claude a partir de UCDP, ACLED e Crisis Group e aprovada pelo mantenedor; revista toda semana. Situação do país: guerra (no território, 1.000+ mortes no ano), fora (luta fora do território, mesmo recebendo ataques em casa), conflito (combate abaixo disso ou guerra em cessar-fogo frágil), atingido (terceiro atingido, ex.: bases dos EUA no Golfo), tensao (ameaça militar sem combate). Mortes em 2026: até 31/10, levantamento do Blackwing a partir de UCDP e ACLED.",
         "atualizado": "2026-12-01", "conflitos": C, "paises": dict(sorted(paises.items()))}
json.dump(saida, open("site/data/conflitos.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(C), "conflitos;", Counter(p["situacao"] for p in paises.values()))
