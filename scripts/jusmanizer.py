#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jusmanizer.py: detector determinístico de traços de escrita de IA em texto jurídico pt-BR.

Fonte canônica: https://github.com/brunoflma/jusmanizer (scripts/jusmanizer.py). Licença MIT.

O que este módulo FAZ: lista, ocorrência a ocorrência, os padrões do catálogo Jusmanizer que
uma expressão regular consegue apontar sem ler o mérito. O que ele NÃO faz: reescrever. Trocar
um travessão por vírgula ou por ponto muda o sentido do período, e isso é decisão de quem
redige. O módulo devolve a lista; a skill `jusmanizer` (SKILL.md) e o redator fazem o resto.

Regras que valem para tudo aqui:
  · O hífen `-` (U+002D) dentro de palavra ou número NUNCA é acusado. `decisão-surpresa`,
    `dar-se-á`, `7654321-0`, `0000000-00.0000.0.00.0000` são ortografia.
  · Intervalo numérico (`2019–2021`, `arts. 1º–5º`, `fls. 12–18`) é isento de risca.
  · O chamador é quem exclui transcrição literal. Este módulo mede o que recebe.

Uso como CLI:
  python jusmanizer.py peca.md                # relatório legível, exit 1 se houver erro
  python jusmanizer.py peca.docx              # lê o Word sem alterá-lo
  python jusmanizer.py peca.md --json         # a mesma análise em JSON
  python jusmanizer.py peca.md --corrigir-seguro   # aspas retas, `--` normalizado e sem caractere oculto
  python jusmanizer.py peca.md --vetos vetos.txt   # também as expressões que o advogado veta

CALIBRAÇÃO (medida em 07/09/2026)
---------------------------------
Uma peça real de 10.517 palavras de corpo autoral, fora de quadro e de transcrição, guardada
fora do repositório.
  · J01 risca: 48 (22 de emenda, 26 de aposto), 4.56 por mil.
  · J02 dois-pontos de emenda: 73 de erro (minúscula depois) e 0 de aviso, já com
    as isenções de enumeração (fim de parágrafo, ponto e vírgula, numeral antes), citação,
    fórmula forense, hora, URL e rótulo. É quase o dobro das riscas: o dois-pontos era o remédio
    que o estilo recomendava para o travessão, e virou a forma dominante da mesma emenda.
  · Outros padrões acusados no mesmo texto: J03, J06, J09, J12, J17.
A medida é do detector daquela data; J19, J34, P01, P02 e P03 vieram depois e não entraram nela, nem
a junção das linhas do parágrafo e a isenção do trecho entre aspas (1.8.2), nem
as formas do J03 em dois períodos e "Mais do que X, é Y", que por isso saem como aviso.
Quem recalibrar, recalibre sobre texto real do mesmo tamanho, nunca sobre exemplo fabricado.

Stdlib pura.
"""
from __future__ import annotations

import re
from collections import Counter

VERSAO = "1.9.0"

# ── RISCA (J01) ───────────────────────────────────────────────────────────────────────
# Quatro formas do mesmo tique. Ordem das alternativas importa: a classe Unicode primeiro, o
# hífen duplo depois, o hífen espaçado por último. `-{2,}` só casa DOIS ou mais hífens, então
# `decisão-surpresa` (um hífen) nunca casa. O hífen espaçado exige não-espaço dos dois lados,
# o que deixa de fora o item de lista `- x` no começo da linha e o número negativo ` -5`.
RX_RISCA = re.compile(r"[‒–—―]|-{2,}|(?<=\S) - (?=\S)")

_FORMA = {
    "—": "travessao", "–": "meia_risca", "‒": "meia_risca", "―": "travessao",
}

# Intervalo: dígito (ou ordinal) antes, dígito (ou `R$ ` + dígito) depois, com a risca no meio,
# espaçada ou não. Só é intervalo o que liga dois números; `2021 — e pagou mal` não é.
RX_INTERVALO = re.compile(r"(?<=[\dºª])\s?(?:[‒-―]|-{1,2})\s?(?=(?:R\$\s?)?\d)")

# Régua horizontal: linha só de hífens, asteriscos, sublinhados ou iguais. É formatação (J22),
# não pontuação de frase, e por isso não entra em J01 nem é tocada por corrigir_seguro.
RX_REGUA = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,}|={3,})\s*$")


def riscas(texto):
    """Toda risca do texto, fora de intervalo numérico: [{inicio, fim, forma}]."""
    texto = texto or ""
    isentos = [(m.start(), m.end()) for m in RX_INTERVALO.finditer(texto)]
    saida = []
    for m in RX_RISCA.finditer(texto):
        if any(a <= m.start() and m.end() <= b for a, b in isentos):
            continue
        g = m.group(0)
        if g.strip() == "-":
            forma = "hifen_espacado"
        elif g.startswith("-"):
            if any(u.start() <= m.start() < u.end() for u in RX_URL.finditer(texto)):
                continue                   # hífen duplo de endereço não é pontuação
            forma = "hifen_duplo"
        else:
            forma = _FORMA.get(g, "travessao")
        saida.append({"inicio": m.start(), "fim": m.end(), "forma": forma})
    return saida


# ── DOIS-PONTOS DE EMENDA (J02) ───────────────────────────────────────────────────────
# O mesmo tique da risca com outro caractere: `X: Y.` ligando duas orações completas. O que
# ABSOLVE os dois-pontos: fim de parágrafo (anuncia lista), aspas logo depois (anuncia
# citação), fórmula forense antes (`requer:`, `in verbis:`), hora, URL, rótulo de campo no
# início da linha (`Autor:`) e rótulo em negrito markdown (`**Prazo:**`, que é J19, não J02).
_FORMULAS_ANTES = (
    "requer", "requer-se", "requerendo", "requeiro", "requerem", "pede", "pedidos", "pedido",
    "verbis", "in verbis", "litteris", "ipsis litteris", "a saber", "quais sejam", "qual seja",
    "seguinte", "seguintes", "abaixo", "vejamos", "senão vejamos", "confira-se", "veja-se",
    "dispõe", "dispôs", "estabelece", "prevê", "determina", "reza", "assevera", "ensina",
    "leciona", "decidiu", "assim", "ou seja", "isto é", "termos em que", "tais como",
    "como segue", "transcreve-se", "destaca-se", "é o seguinte", "foi o seguinte", "consta",
    "afirmou", "registrou", "consignou", "anotou", "sintetizou", "concluiu", "in casu",
)
RX_DOIS_PONTOS = re.compile(r":(?=\s|$)")
# Numeral logo antes do dois-pontos anuncia enumeração ("em três oportunidades:", "dois
# requisitos:", "os 4 contratos:"), mesmo quando os itens vêm na mesma linha.
_RX_NUMERAL_ANTES = re.compile(
    r"\b(?:dois|duas|três|tres|quatro|cinco|seis|sete|oito|nove|dez|\d+)\s+[\wÀ-ÿ-]+$", re.I | re.U)
RX_URL = re.compile(r"https?://\S+|www\.\S+")
RX_HORA = re.compile(r"\b\d{1,2}:\d{2}\b")
# Rótulo de campo: até TRÊS palavras antes do dois-pontos (`Autor:`, `Valor da causa:`,
# `**Prazo:**`). Quatro ou mais palavras já é oração, e `Não há documento novo:` tem de cair
# na regra, não na isenção.
RX_ROTULO_INICIO = re.compile(
    r"^\s*(?:\*\*)?(?:[\wÀ-ÿ][\wÀ-ÿ./]*\s?){1,3}(?:\*\*)?:\s*(?:\*\*)?\s*", re.U)
_ABRE_CITACAO = ('"', "“", "«", "'", "‘", "*", "(", "[")
_RX_PALAVRA = re.compile(r"\S+")


def dois_pontos_de_emenda(texto):
    """[{inicio, fim, severidade}] de cada dois-pontos que liga duas orações completas."""
    texto = texto or ""
    fora = [(m.start(), m.end()) for m in RX_URL.finditer(texto)]
    fora += [(m.start(), m.end()) for m in RX_HORA.finditer(texto)]
    m_rot = RX_ROTULO_INICIO.match(texto)
    if m_rot:
        fora.append((0, m_rot.end()))
    saida = []
    for m in RX_DOIS_PONTOS.finditer(texto):
        pos = m.start()
        if any(a <= pos < b for a, b in fora):
            continue
        depois = texto[pos + 1:].lstrip()
        if not depois:
            continue                                   # anuncia lista: fim de parágrafo
        if depois[0] in _ABRE_CITACAO:
            continue                                   # anuncia citação
        antes = re.sub(r"[\s,;]+$", "", texto[:pos].lower())
        if any(antes.endswith(f) for f in _FORMULAS_ANTES):
            continue                                   # fórmula forense
        if ";" in depois:
            continue                                   # enumeração inline com ponto e vírgula
        if _RX_NUMERAL_ANTES.search(antes):
            continue                                   # "em três oportunidades:", "dois requisitos:"
        palavras_depois = _RX_PALAVRA.findall(depois)
        if depois[0].islower():
            saida.append({"inicio": pos, "fim": pos + 1, "severidade": "erro"})
        elif len(palavras_depois) >= 6:
            saida.append({"inicio": pos, "fim": pos + 1, "severidade": "aviso"})
    return saida


# ── CATÁLOGO ──────────────────────────────────────────────────────────────────────────
# Só os padrões que o detector cobre. A numeração é a do catálogo completo (SKILL.md); os que
# faltam aqui (J07, J11, J14, J19, J26, J27, J28,
# J29..J33) são do redator ou de outro gate, não de regex. De J04 o detector mede o fecho
# que se reconhece pela forma ("É o que basta."; "Em suma," que fecha o parágrafo) e a escala
# de documento: a âncora (valor, data, dispositivo, ID) repetida à exaustão. `severidade` é a padrão; J06 sobe
# para erro em série (ver _padroes_regex).
PADROES = {
    "J01": {"nome": "risca como conector universal", "grupo": "A", "severidade": "erro",
            "remedio": "trocar por vírgula, ponto final, conjunção ou parênteses; zero risca "
                       "no corpo autoral (transcrição e intervalo numérico são isentos)"},
    "J02": {"nome": "dois-pontos de emenda", "grupo": "A", "severidade": "erro",
            "remedio": "dois-pontos só antes de enumeração, de citação ou de fórmula forense "
                       "(requer:, in verbis:, a saber:); ligando duas orações, use ponto final, "
                       "vírgula ou conjunção (porque, pois)"},
    "J03": {"nome": "não X, mas Y", "grupo": "A", "severidade": "erro",
            "remedio": "afirmar Y sem a negação; o contraste só fica quando X é alegação da "
                       "parte contrária ou da decisão recorrida"},
    "J04": {"nome": "fecho que repete e âncora repetida", "grupo": "A", "severidade": "aviso",
            "remedio": "cortar o fecho que só repete o parágrafo; depois da primeira menção o "
                       "nome basta ('a notificação'), e o dado volta só onde o leitor precisa "
                       "dele para conferir"},
    "J05": {"nome": "frase de efeito", "grupo": "A", "severidade": "erro",
            "remedio": "dizer o ponto concreto, com fato e dispositivo, sem a fórmula"},
    "J06": {"nome": "preâmbulo encenado", "grupo": "A", "severidade": "aviso",
            "remedio": "tirar o anúncio e deixar a afirmação; uma fórmula isolada se tolera, "
                       "três ou mais no texto são erro"},
    "J08": {"nome": "tríade forçada", "grupo": "B", "severidade": "aviso",
            "remedio": "tantos itens quantos o fato tiver; três só quando o direito enumera "
                       "três"},
    "J09": {"nome": "aberturas repetidas", "grupo": "B", "severidade": "aviso",
            "remedio": "juntar os períodos, mudar o sujeito ou começar pelo verbo"},
    "J10": {"nome": "qualificador empilhado", "grupo": "B", "severidade": "aviso",
            "remedio": "uma ressalva só, direta, quando o direito a exige"},
    "J12": {"nome": "vocabulário de IA no jargão forense", "grupo": "C", "severidade": "aviso",
            "remedio": "um conectivo por parágrafo, e a ligação implícita vale mais; "
                       "'robusto', 'fulcral', 'destarte' e 'diapasão' saem sempre"},
    "J13": {"nome": "significado inflado", "grupo": "C", "severidade": "aviso",
            "remedio": "tirar o adjetivo de virada e deixar o fato e o dispositivo"},
    "J15": {"nome": "gerúndio de fechamento", "grupo": "C", "severidade": "aviso",
            "remedio": "cortar o gerúndio ou convertê-lo em afirmação com fundamento próprio"},
    "J16": {"nome": "atribuição vaga", "grupo": "C", "severidade": "aviso",
            "remedio": "autor, obra e página; tribunal, número e data conferidos. Sem fonte "
                       "confirmada, a afirmação não entra"},
    "J17": {"nome": "evasão de cópula", "grupo": "C", "severidade": "aviso",
            "remedio": "usar 'é', 'são', 'tem'"},
    "J18": {"nome": "conclusão genérica", "grupo": "C", "severidade": "aviso",
            "remedio": "a conclusão nomeia a consequência jurídica específica"},
    "J19": {"nome": "parágrafo numerado", "grupo": "D", "severidade": "aviso",
            "remedio": "tirar o número do início do parágrafo; a seção vai em título, e só a "
                       "enumeração curta depois de dois-pontos leva número"},
    "J20": {"nome": "Title Case em título", "grupo": "D", "severidade": "aviso",
            "remedio": "preposição e artigo em minúscula no meio do título (Da Perda da "
                       "Qualidade de Segurado); rótulo forense em versal (DOS FATOS) fica"},
    "J21": {"nome": "aspas curvas", "grupo": "D", "severidade": "aviso",
            "remedio": "aspas retas; corrigível com corrigir_seguro()"},
    "J22": {"nome": "emoji, seta ou régua decorativa", "grupo": "D", "severidade": "aviso",
            "remedio": "tirar a decoração; texto profissional não a leva"},
    "J23": {"nome": "rastro de chat", "grupo": "E", "severidade": "erro",
            "remedio": "cortar o invólucro de conversa e o vocabulário de sistema; pendência "
                       "real se escreve em português de advogado e se resolve antes da entrega"},
    "J24": {"nome": "isenção de corte de conhecimento ou palpite", "grupo": "E",
            "severidade": "aviso",
            "remedio": "dizer o que a fonte mostra, ou cortar; palpite não vira fato"},
    "J25": {"nome": "título repetido na primeira frase", "grupo": "E", "severidade": "aviso",
            "remedio": "cortar a frase que repete o título; o argumento começa na seguinte"},
    "J34": {"nome": "período encaixado", "grupo": "H", "severidade": "aviso",
            "remedio": "dividir em períodos com sujeito e verbo próximos, um fato por período, "
                       "sem perder a relação lógica (porque, por isso, desde que)"},
    # Revisão de língua: só o que não tem ambiguidade. Não são padrões do catálogo, por isso
    # o prefixo P; o resto da revisão (concordância, regência) é do redator.
    "P01": {"nome": "hífen de quebra de linha", "grupo": "língua", "severidade": "erro",
            "remedio": "juntar a palavra partida na quebra de linha (contra- to vira contrato)"},
    "P02": {"nome": "crase indevida", "grupo": "língua", "severidade": "erro",
            "remedio": "sem crase antes de verbo, de pronome pessoal ou demonstrativo, de "
                       "'partir' e de pronome de tratamento (a Vossa Excelência)"},
    "P03": {"nome": "caractere oculto", "grupo": "língua", "severidade": "erro",
            "remedio": "tirar o caractere que não aparece na tela e quebra a busca por palavra; "
                       "corrigível com corrigir_seguro(), salvo o hífen oculto antes de espaço, "
                       "que pode marcar palavra partida"},
    # Veto pessoal: expressão que o próprio advogado nunca usa, lida do arquivo de vetos dele.
    # Não é padrão do catálogo, por isso o prefixo V.
    "V01": {"nome": "veto pessoal", "grupo": "voz", "severidade": "erro",
            "remedio": "o advogado não usa esta expressão; reescrever na voz dele"},
}

_I = re.I | re.U
_RX = {
    "J03": re.compile(
        r"\bnão\s+(?:se\s+trata\s+)?(?:apenas|somente|só|meramente|tão\s+somente)\b[^.;:]{0,120}?"
        r",?\s+(?:mas|senão|e\s+sim)\b|\bnão\s+é\s+(?:apenas|somente|só|meramente|simplesmente)\s+"
        r"[^.;,]{1,60},\s*é\b", _I),
    "J05": re.compile(
        r"\b(?:em\s+última\s+análise|a\s+questão\s+de\s+fundo|no\s+cerne\s+da\s+controvérsia|"
        r"o\s+cerne\s+da\s+questão|o\s+que\s+realmente\s+importa|a\s+verdadeira\s+questão|"
        r"no\s+coração\s+d[aeo]s?\s+(?:controvérsia|questão|lide|debate|discussão|litígio|"
        r"demanda|disputa|caso|problema)|"
        r"em\s+essência|no\s+fundo,|busca\s+a\s+tutela\s+do\s+(?:poder\s+)?judiciário|"
        r"todos\s+os\s+fatos\s+(?:aqui\s+)?narrados)", _I),
    "J06": re.compile(
        r"\b(?:cumpre\s+(?:esclarecer|destacar|ressaltar|salientar|registrar|consignar)|"
        r"cabe\s+(?:ressaltar|salientar|destacar)|(?:é\s+)?importante\s+(?:ressaltar|salientar|"
        r"destacar)|é\s+de\s+se\s+(?:ver|notar|registrar|destacar)|insta\s+(?:salientar|destacar|"
        r"consignar|registrar)|vale\s+(?:dizer|ressaltar|destacar|lembrar)|importa\s+"
        r"(?:consignar|destacar|registrar)|não\s+se\s+pode\s+(?:olvidar|perder\s+de\s+vista)|"
        r"impende\s+destacar|urge\s+destacar|mister\s+se\s+faz|forçoso\s+reconhecer|"
        r"passa-se\s+a\s+demonstrar|como\s+se\s+(?:verá|demonstrará)|conforme\s+se\s+verá|"
        r"por\s+fim,?\s+e\s+não\s+menos\s+importante)", _I),
    "J10": re.compile(
        r"\b(?:pode-se|poder-se-ia|potencialmente|possivelmente|eventualmente|talvez|em\s+tese|"
        r"aparentemente|presumivelmente|arguivelmente)\b", _I),
    "J13": re.compile(
        r"\b(?:marco\s+crucial|papel\s+(?:fundamental|central)|divisor\s+de\s+águas|"
        r"constante\s+evolução|prova\s+inequívoca\s+do\s+compromisso|de\s+suma\s+importância|"
        r"virada\s+de\s+jogo|naveg(?:ar|a|am|ando|ou)\s+(?:pel[oa]s?|n[oa]s?)\s+"
        r"(?:cenário|labirinto|meandros|complexidades?)|"
        r"extrema\s+relevância|marca\s+indelével|verdadeiro\s+marco|exorbitantes?\b|"
        r"eterna\s+devedora|ciclo\s+vicioso|nítida\s+má-fé|nítido\s+abuso)", _I),
    # P01: palavra partida na quebra de linha e colada com espaço ("contra- to"). Minúscula dos
    # dois lados; se a segunda parte é conjunção ou artigo, é hífen suspenso e fica
    # ("micro- e pequenas empresas", "pré- ou pós-operatório").
    "P01": re.compile(
        r"\b[a-zà-ÿ]{2,}- (?!(?:e|ou|a|o|as|os|de|da|do|em|no|na|um|uma)\b)[a-zà-ÿ]{2,}\b"),
    # P02: crase onde não há artigo feminino. Lista fechada de verbos, para não confundir
    # "à mulher" (substantivo em -er) com infinitivo.
    "P02": re.compile(
        r"\bà\s+(?:partir\b|el[ea]s?\b|v(?:ossa|\.)\s*(?:excelência|exa\.?|senhoria)|"
        r"(?:este|esse|esta|essa|isto|isso)\b|"
        r"(?:pagar|ser|fazer|ter|dar|receber|cumprir|contar|dizer|ver|haver|apresentar|"
        r"requerer|julgar|proceder|declarar|condenar|restituir|devolver|indenizar)\b)", _I),
    "J15": re.compile(
        r",\s+(?:demonstrando|evidenciando|garantindo|configurando|restando|revelando|"
        r"comprovando|reforçando|corroborando|ressaltando|destacando|refletindo|contribuindo|"
        r"assegurando|caracterizando|ensejando|confirmando|atestando)\b[^.;]*(?:[.;]|$)", _I),
    "J16": re.compile(
        r"\b(?:a\s+(?:melhor\s+)?doutrina(?:\s+(?:majoritária|dominante|pátria))?\s+"
        r"(?:entende|ensina|aponta|é\s+uníssona|é\s+pacífica|é\s+unânime)|"
        r"a\s+jurisprudência(?:\s+(?:pátria|dominante|majoritária))?\s+(?:é\s+pacífica|é\s+uníssona|"
        r"é\s+firme|tem\s+decidido|vem\s+decidindo|se\s+consolidou|consolidou)|"
        r"os\s+tribunais\s+(?:têm|vêm)\s+(?:decidido|entendido|reconhecido)|é\s+cediço|"
        r"é\s+consabido|é\s+de\s+conhecimento\s+geral|segundo\s+os\s+especialistas|"
        # Estado da jurisprudência: fato que o juiz confere em um clique, não tom.
        r"é\s+pacífic[oa]\b|jurisprudência\s+(?:é\s+)?(?:uníssona|consolidada|assente|"
        r"uniforme|tranquila)|entendimento\s+(?:é\s+)?(?:pacífico|consolidado|assente)|"
        r"(?:matéria|tese|questão)\s+(?:já\s+)?(?:se\s+encontra\s+)?pacificada|"
        r"não\s+há\s+divergência|orientação\s+(?:jurisprudencial\s+)?uniforme|"
        r"todos\s+os\s+tribunais|"
        # Adjetivo que faz as vezes da fonte: a autoridade é elogiada em vez de nomeada.
        r"(?:renomad|festejad|abalizad|consagrad)[oa]s?\s+(?:doutrinador|jurista|autor|doutrina)|"
        r"brilhantes?\s+(?:decisão|decisões|acórdãos?|votos?|julgados?|lição|lições))", _I),
    "J17": re.compile(
        r"\b(?:serve\s+como|atua\s+como|(?:se\s+)?apresenta(?:-se)?\s+como|configura-se\s+como|"
        r"consubstancia(?:-se)?|funciona\s+como|(?:se\s+)?revela(?:-se)?\s+como|"
        r"constitui-se\s+como)\b", _I),
    "J18": re.compile(
        r"\b(?:(?:diante|ante)\s+(?:de\s+)?todo\s+o\s+exposto,\s+resta|por\s+todo\s+o\s+exposto,\s+"
        r"resta|resta\s+(?:evidente|claro|patente|cristalino)\b|não\s+(?:há|restam?)\s+"
        r"dúvidas?\s+de\s+que|é\s+cert[oa]\s+que|é\s+inegáve(?:l|is)\b|indubitavelmente|"
        r"inquestionavelmente|obviamente|evidentemente|[aà]\s+toda\s+evidência|"
        r"sem\s+(?:sombra\s+de\s+)?(?:a\s+menor\s+)?dúvida)", _I),
    # Um par de aspas é UMA ocorrência; aspa solta conta sozinha.
    "J21": re.compile(r"“[^”\n]{0,400}”|‘[^’\n]{0,400}’|[“”‘’]"),
    "J22": re.compile(r"[←-⇿☀-➿\U0001F300-\U0001FAFF]"),
    "J23": re.compile(
        r"\b(?:espero\s+ter\s+ajudado|ótima\s+pergunta|você\s+está\s+"
        r"absolutamente\s+certo|me\s+avise\s+se\s+(?:precisar\s+de\s+mais|quiser\s+que\s+eu)|gostaria\s+que\s+eu|posso\s+ajudar\s+em)\b|"
        r"\b(?:claro|com\s+certeza)!|"
        # Vocabulário de sistema que vaza para o documento do escritório.
        r"\b(?:placeholders?|(?-i:TODO|FIXME|TBD)|lorem\s+ipsum|nesta\s+sessão)\b|"
        # "Conforme solicitado pelo juízo" diz quem pediu e é legítimo; pelo usuário, não.
        r"\bconforme\s+solicitado\b(?!\s+(?:pel[oa]s?|por)\s+(?!usuári|você))|"
        r"\b[\w-]+\.(?:py|json|ya?ml|md|ipynb)\b", _I),
    "J24": re.compile(
        r"\b(?:até\s+a\s+data\s+de\s+corte|com\s+base\s+nas\s+informações\s+disponíveis|"
        r"segundo\s+minha\s+última|até\s+onde\s+se\s+sabe|acredita-se\s+que|"
        r"não\s+foi\s+possível\s+confirmar)", _I),
}

# J03 em aviso: o contraste partido em dois períodos ("Não se trata apenas de X. Trata-se de
# Y."), "Mais do que X, é Y" na abertura do período e "Não é X, é Y" sem "apenas", que tanto
# encena quanto responde à parte contrária. Em dois períodos, "Não é X. É Y."
# sem "apenas" fica fora, porque costuma ser correção real ("O réu não é locatário. É comodatário.").
_SO = r"(?:apenas|somente|só|meramente|simplesmente)"
_RX_J03_AVISO = re.compile(
    r"\bnão\s+(?:se\s+trata|é|são)\s+" + _SO + r"\b[^.;:!?]{1,120}[.;]\s+(?:trata-se|é|são)\b|"
    r"\bnão\s+é\s+(?!" + _SO + r"\b)[^.;,]{1,60},\s*é\b|"
    r"\bnão\s+se\s+trata\s+de\b[^.;:!?]{1,120}[.;]\s+trata-se\b|"
    r"\bnão\s+significa\b[^.;:!?]{1,120}[.;]\s+significa\b|"
    r"(?:^|(?<=[.!?]\s))mais\s+do\s+que\s+[^.;:!?,]{2,80},\s+(?:é|são|trata-se)\b", _I)

# J12: a ÚNICA lista de vocabulário do detector. Conectivo dispara a partir da 2ª ocorrência
# no texto; a palavra marcada com True dispara sozinha. Cada expressão vigiada mora num padrão
# só: "cabe ressaltar" e parentes são J06; "resta evidente" e parentes são J18.
_VOCAB_IA = {
    "nesse sentido": False, "nesse contexto": False, "neste contexto": False,
    "no que tange": False, "sob essa ótica": False, "à luz de": False, "com efeito": False,
    "outrossim": False, "ademais": False, "além disso": False, "por conseguinte": False,
    "resta demonstrado": False, "inequívoc": False, "cristalin": False, "indiscutíve": False,
    "irrefutáve": False, "insofismáve": False, "incontestáve": False,
    "fundamental": False, "crucial": False,
    "essencial": False, "robust": True, "fulcral": True, "destarte": True, "diapasão": True,
}
_RX_VOCAB = {k: re.compile(r"\b" + re.escape(k), _I) for k in _VOCAB_IA}

# J08: três termos com terminação de adjetivo ligados por ", X e Y". Heurística; por isso aviso.
_RX_TRIADE = re.compile(
    r"\b([\wÀ-ÿ]{4,14}),\s+([\wÀ-ÿ]{4,14})\s+e\s+([\wÀ-ÿ]{4,14})\b", _I)
_RX_SUFIXO_ADJ = re.compile(r"(?:al|el|ar|ere|az|ez|iz|nte|vel|ur[ao]s?|iv[ao]s?|os[ao]s?|"
                            r"ic[ao]s?|ór[ia][ao]s?|ári[ao]s?|ad[ao]s?|id[ao]s?|ent[ea]s?)$", _I)
_RX_FRASES = re.compile(r"(?<=[.!?])\s+")

# J23 aviso: "segue abaixo" fecha resposta de chat, mas também apresenta quadro em peça.
_RX_J23_AVISO = re.compile(r"\bseguem?\s+abaixo\b", _I)

# J23 aviso: marcação provisória entre colchetes. A pendência é legítima e impede a entrega;
# o aviso lembra de resolvê-la. O vocabulário de sistema dentro dela é erro, pela _RX["J23"].
_RX_PENDENCIA = re.compile(
    r"\[[^\]]{0,80}\b(?:a\s+inserir|inserir|preencher|completar|pendente)\b[^\]]*\]", _I)

# J04 em escala de documento: âncora repetida. Patamar medido na peça da calibração: 6 acusou
# 13 âncoras e pegou as sete que o advogado listou à mão; 4 acusava 26 e afogava o sinal.
LIMITE_ANCORA = 6
_ANCORAS = (
    ("valor", re.compile(r"R\$\s?\d{1,3}(?:\.\d{3})*,\d{2}")),
    ("data", re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b")),
    ("ID dos autos", re.compile(r"\bID\s?\d{6,}\b")),
    ("conta", re.compile(r"\b\d{4,10}-\d\b")),
    # `(?:\.\d{3})*` evita que art. 1.022 e art. 1.010 virem o mesmo "art. 1".
    ("dispositivo", re.compile(
        r"\bart(?:igo)?\.?\s?\d+(?:\.\d{3})*[ºo]?(?:\s?,\s?§\s?\d+[ºo]?)?"
        r"(?:\s?,\s?(?:inciso\s+)?[IVXLC]{1,6}\b)?", re.I)),
)


def ancoras_repetidas(paragrafos, limite=LIMITE_ANCORA, ignorar=()):
    """[{classe, valor, ocorrencias, indice}] das âncoras repetidas `limite` vezes ou mais.

    `ignorar`: literais fora da conta, como o número do próprio processo e a data da peça.
    `indice` é o parágrafo da primeira ocorrência.
    """
    fora = {str(x).strip() for x in ignorar if str(x).strip()}
    saida = []
    for classe, rx in _ANCORAS:
        contagem, primeiro = Counter(), {}
        for i, txt in enumerate(paragrafos):
            for m in rx.finditer(txt):
                v = m.group(0).strip()
                contagem[v] += 1
                primeiro.setdefault(v, (i, m.start(), m.end()))
        for valor, n in contagem.items():
            if n >= limite and valor not in fora:
                saida.append({"classe": classe, "valor": valor, "ocorrencias": n,
                              "indice": primeiro[valor][0], "pos": primeiro[valor][1:]})
    saida.sort(key=lambda d: (-d["ocorrencias"], d["classe"], d["valor"]))
    return saida


# J34: período acima de 60 palavras. Corta em ponto, interrogação, exclamação e ponto e
# vírgula, para que enumeração de pedidos não conte como um período só. Abreviatura (art.,
# fls.) corta cedo e subconta: o erro é a favor de não acusar.
LIMITE_PERIODO = 60
_RX_PERIODO = re.compile(r"(?<=[.!?;])\s+")
_RX_ITEM_LISTA = re.compile(r"^\s*(?:[a-zA-Z]\)|\(?[a-zA-Z0-9]{1,3}\)|\d+[.)]|[-*•])\s")

# J09 em escada: três parágrafos seguidos abertos por marcador de ordem ("Primeiramente",
# "Em segundo lugar", "Por fim"). Dois não bastam; item de lista fica fora.
_RX_ESCADA = re.compile(
    r"^(?:primeiramente|inicialmente|em\s+(?:primeiro|segundo|terceiro|quarto|quinto|"
    r"último)\s+lugar|por\s+(?:fim|último)|finalmente)\b", _I)

# J16 só dispara quando a frase NÃO traz fonte identificável.
_RX_FONTE = re.compile(
    r"\b(?:STJ|STF|TST|TSE|TNU|TJ[A-Z]{2}|TRF\d?|TRT\d{0,2}|REsp|AREsp|AgInt|AgRg|EDcl|HC|RE|ARE|"
    r"ADI|ADC|ADPF|Tema|Súmula|Rel\.|Min\.|Des\.|apud|op\.\s?cit|fls?\.|p\.\s?\d|Ed\.)\b")


def _tem_fonte(txt):
    return bool(_RX_FONTE.search(txt))


def _e_adjetivo(palavra):
    return bool(_RX_SUFIXO_ADJ.search(palavra)) and not palavra.isupper()


# J20 em título forense. A convenção do escritório capitaliza os substantivos do título ("Da
# Perda da Qualidade de Segurado", "Do Dano Moral"), então contar maiúscula em substantivo
# acusaria o título certo. O tell do Title Case importado do inglês é a PREPOSIÇÃO ou o ARTIGO
# em maiúscula no meio do título: "Da Perda Da Qualidade De Segurado". Versal integral (DOS
# FATOS) é rótulo forense e não se mede.
_FUNCAO = {"da", "de", "do", "das", "dos", "e", "em", "no", "na", "nos", "nas", "a", "o",
           "as", "os", "para", "com", "por", "sem", "sob", "ao", "aos", "à", "às", "ou"}


# Numeração de título ("I.1 · ", "1. ", "II – ") não é palavra do título. Sem tirá-la, o
# "Do" de "I.1 · Do Contrato" contaria como meio de título.
_RX_NUMERACAO = re.compile(r"^\s*[IVXLCDM\d]+(?:\.[IVXLCDM\d]+)*\.?\s*[·|)\-–—.]?\s+")


def _titulo_em_title_case(txt):
    s = _RX_NUMERACAO.sub("", txt.strip(), count=1)
    if s.isupper():
        return False
    palavras = re.findall(r"[\wÀ-ÿ]+", s)
    if len(palavras) < 3:
        return False
    meio = palavras[1:]
    funcao_capitalizada = [w for w in meio if w.lower() in _FUNCAO and w[0].isupper()]
    return len(funcao_capitalizada) >= 1


# J19 parágrafo numerado: o corpo abre parágrafos com "1.", "2.", "3.1", copiando a numeração
# do roteiro. Fica fora a enumeração legítima, isto é, itens curtos logo depois de um parágrafo
# que termina em dois-pontos (com as linhas de continuação de cada item), e o parágrafo numerado
# isolado: só se acusa a partir de dois.
_RX_PARAGRAFO_NUMERADO = re.compile(
    r"^\(?(?:\d{1,3}[.)]|\d{1,3}(?:\.\d{1,2})+[.)]?)\s+(?=[\"«(A-Za-zÀ-ÖØ-öø-ÿ])")
LIMITE_ITEM_ENUMERACAO = 200


def paragrafos_numerados(paras, titulos=frozenset()):
    """Índices dos parágrafos de corpo abertos por número que não são enumeração."""
    achados, em_enumeracao, anterior = [], False, ""
    for i, txt in enumerate(paras):
        t = " ".join(re.sub(r"\*\*|\*", "", txt).split())
        if i in titulos:
            em_enumeracao, anterior = False, ""
            continue
        if _RX_PARAGRAFO_NUMERADO.match(t):
            if anterior.endswith(":"):
                em_enumeracao = True
            if not (em_enumeracao and len(t) <= LIMITE_ITEM_ENUMERACAO):
                em_enumeracao = False
                achados.append(i)
        elif not anterior.endswith(":") and anterior[-1:] in (".", ";", "!", "?", ""):
            em_enumeracao = False
        anterior = t.rstrip()
    return achados if len(achados) >= 2 else []


def _contexto(texto, ini, fim, raio=60):
    return texto[max(0, ini - raio):fim + raio].strip().replace("\n", " ")


def _ocorrencia(padrao, indice, texto, ini, fim, severidade=None):
    p = PADROES[padrao]
    return {"padrao": padrao, "nome": p["nome"], "grupo": p["grupo"],
            "severidade": severidade or p["severidade"], "indice": indice,
            "trecho": texto[ini:fim], "contexto": _contexto(texto, ini, fim),
            "remedio": p["remedio"]}


# J04 pela forma: o fecho de uma linha que só pede pausa, e o "Em suma," que abre o último
# período do parágrafo. "Em síntese, alega o autor" abre o resumo das alegações e fica.
_RX_FECHO_SOLTO = re.compile(
    r"^(?:é\s+o\s+que\s+basta|nada\s+mais\s+(?:é\s+preciso|precisa\s+ser)\s+dito|"
    r"nada\s+mais\s+é\s+preciso\s+dizer|essa\s+distinção\s+é\s+decisiva)[.!]?$", _I)
_RX_EM_SUMA_PERIODO = re.compile(
    r"(?:^|(?<=[.!?])\s+)(?P<fecho>(?:em\s+suma|em\s+síntese|em\s+resumo),\s+)", _I)
_RX_PERIODO_NOVO = re.compile(r"[.!?]\s+[A-ZÀ-Ý]")
_RX_RELATO = re.compile(
    r"\b(?:alega(?:m|va|vam|ram)?|alegou|sustenta(?:m|va|vam|ram)?|sustentou|"
    r"afirma(?:m|va|vam|ram)?|afirmou|aduz(?:em|ia|iam|iu|iram)?|narra(?:m|va|vam|ram)?|"
    r"narrou|requer(?:em|ia|iam|eu|eram)?|pede(?:m)?|pedia(?:m)?|pediu|pediram|"
    r"pretend(?:e|em|ia|iam|eu|eram)|argumenta(?:m|va|vam|ram)?|argumentou|"
    r"defend(?:e|em|ia|iam|eu|eram)|postula(?:m|va|vam|ram)?|postulou|"
    r"insurg(?:e|em|iu|iram)-se)\b", _I)


def _oracao_de_abertura(periodo):
    """O trecho do período até o primeiro "que" (onde o relato introduz a alegação), ou as 15
    primeiras palavras. O verbo de relato fica aí, qualquer que seja o tamanho do sujeito."""
    palavras = periodo.split()[:15]
    for k, palavra in enumerate(palavras):
        if palavra.lower().strip(",;") == "que":
            return " ".join(palavras[:k])
    return " ".join(palavras)


def _fecho_que_repete(i, txt, titulos):
    """(início, fim) do fecho J04 reconhecível pela forma, ou None."""
    if i in titulos:
        return None
    limpo = txt.strip()
    if i > 0 and _RX_FECHO_SOLTO.match(limpo):
        ini = txt.find(limpo)
        return ini, ini + len(limpo)
    # O último "Em suma," que abre período, sem período novo depois dele. Abreviatura
    # ("art. 42", "Doc. 05") não abre período: depois dela não vem maiúscula de frase nova.
    inicios = list(_RX_EM_SUMA_PERIODO.finditer(txt))
    if not inicios:
        return None
    ini = inicios[-1].start("fecho")
    if i == 0 and ini == 0:
        return None                        # abertura do documento, não fecho
    resto = txt[ini:]
    if _RX_PERIODO_NOVO.search(resto) or _RX_RELATO.search(_oracao_de_abertura(resto)):
        return None
    return ini, len(txt.rstrip())


def _padroes_regex(paras, titulos, excluir, continua=frozenset(), originais=None):
    originais = originais or paras          # a fonte do J16 pode estar dentro das aspas
    ocs = []
    contagem_vocab = Counter()
    for i, txt in enumerate(paras):
        if RX_REGUA.match(txt):
            if "J22" not in excluir:
                ocs.append(_ocorrencia("J22", i, txt, 0, len(txt)))
            continue
        for pid in ("J03", "J05", "J06", "J13", "J15", "J16", "J17", "J18", "J21", "J22",
                    "J23", "J24", "P01", "P02"):
            if pid in excluir:
                continue
            for m in _RX[pid].finditer(txt):
                if pid == "J16" and _tem_fonte(originais[i]):
                    continue
                if pid == "J15" and m.start() > 0 and txt[:m.start()].rstrip().endswith(":"):
                    continue
                ocs.append(_ocorrencia(pid, i, txt, m.start(), m.end()))
        if "J03" not in excluir:
            for m in _RX_J03_AVISO.finditer(txt):
                ocs.append(_ocorrencia("J03", i, txt, m.start(), m.end(), "aviso"))
        if "J23" not in excluir:
            for m in _RX_J23_AVISO.finditer(txt):
                ocs.append(_ocorrencia("J23", i, txt, m.start(), m.end(), "aviso"))
            for m in _RX_PENDENCIA.finditer(txt):
                ocs.append(_ocorrencia("J23", i, txt, m.start(), m.end(), "aviso"))
        if "J10" not in excluir:
            for frase in _RX_FRASES.split(txt):
                hits = list(_RX["J10"].finditer(frase))
                if len(hits) >= 2:
                    base = txt.find(frase)
                    ocs.append(_ocorrencia("J10", i, txt, base + hits[0].start(),
                                           base + hits[-1].end()))
        if "J08" not in excluir:
            for m in _RX_TRIADE.finditer(txt):
                if all(_e_adjetivo(m.group(k)) for k in (1, 2, 3)):
                    ocs.append(_ocorrencia("J08", i, txt, m.start(), m.end()))
        if "J09" not in excluir:
            frases = [f for f in _RX_FRASES.split(txt) if f.strip()]
            aberturas = [re.findall(r"[\wÀ-ÿ]+", f)[:2] for f in frases]
            for k in range(len(aberturas) - 2):
                trio = [" ".join(a).lower() for a in aberturas[k:k + 3]]
                if trio[0] and trio[0] == trio[1] == trio[2]:
                    ini = txt.find(frases[k])
                    ocs.append(_ocorrencia("J09", i, txt, ini, ini + len(frases[k])))
                    break
        if "J34" not in excluir and i not in titulos:
            for frase in _RX_PERIODO.split(txt):
                if len(_RX_PALAVRA.findall(frase)) > LIMITE_PERIODO:
                    ini = txt.find(frase)
                    ocs.append(_ocorrencia("J34", i, txt, ini, ini + len(frase)))
        if "J12" not in excluir:
            for k, rx in _RX_VOCAB.items():
                for m in rx.finditer(txt):
                    contagem_vocab[k] += 1
                    if _VOCAB_IA[k] or contagem_vocab[k] >= 2:
                        ocs.append(_ocorrencia("J12", i, txt, m.start(), m.end()))
        if i in titulos and "J20" not in excluir and _titulo_em_title_case(txt):
            ocs.append(_ocorrencia("J20", i, txt, 0, len(txt)))
        if i in titulos and "J25" not in excluir and i + 1 < len(paras):
            prox = paras[i + 1]
            primeira = _RX_FRASES.split(prox)[0]
            pt = {w.lower() for w in re.findall(r"[\wÀ-ÿ]{3,}", txt)}
            pf = {w.lower() for w in re.findall(r"[\wÀ-ÿ]{3,}", primeira)}
            if pt and len(pf) <= 12 and len(pt & pf) >= 0.6 * len(pt):
                ocs.append(_ocorrencia("J25", i + 1, prox, 0, len(primeira)))
    # J04 pela forma, sobre o parágrafo inteiro do markdown: as linhas ligadas por quebra
    # simples (`continua`) se juntam, para que o fecho partido entre linhas também conte.
    if "J04" not in excluir:
        k = 0
        while k < len(paras):
            fim = k
            while fim in continua and fim + 1 < len(paras):
                fim += 1
            inteiro = " ".join(paras[k:fim + 1])
            pos = _fecho_que_repete(k, inteiro, titulos)
            if pos:
                ocs.append(_ocorrencia("J04", k, inteiro, *pos))
            k = fim + 1
    # J09 em escala de parágrafo: três parágrafos seguidos com a mesma abertura de duas
    # palavras. Título e item de lista ("a)", "1.", "-") ficam fora: lista se abre igual.
    if "J09" not in excluir:
        def abertura(k):
            if k in titulos or _RX_ITEM_LISTA.match(paras[k]):
                return ""
            return " ".join(re.findall(r"[\wÀ-ÿ]+", paras[k])[:2]).lower()
        k = 0
        while k + 2 < len(paras):
            a = abertura(k)
            if a and a == abertura(k + 1) == abertura(k + 2):
                ocs.append(_ocorrencia("J09", k, paras[k], 0, len(a)))
                k += 3
            else:
                k += 1
        k = 0
        while k + 2 < len(paras):
            trio = [paras[j] for j in range(k, k + 3)]
            if all(j not in titulos and not _RX_ITEM_LISTA.match(paras[j])
                   and _RX_ESCADA.match(paras[j]) for j in range(k, k + 3)):
                m = _RX_ESCADA.match(trio[0])
                ocs.append(_ocorrencia("J09", k, trio[0], 0, m.end()))
                k += 3
            else:
                k += 1
    if "J19" not in excluir:
        for k in paragrafos_numerados(paras, titulos):
            m = _RX_PARAGRAFO_NUMERADO.match(paras[k].lstrip("*"))
            ocs.append(_ocorrencia("J19", k, paras[k], 0, m.end() if m else 0))
    # J06 em série: 3 ou mais no texto inteiro sobem para erro.
    if sum(1 for o in ocs if o["padrao"] == "J06") >= 3:
        for o in ocs:
            if o["padrao"] == "J06":
                o["severidade"] = "erro"
    return ocs


# ── CARACTERE OCULTO (P03) ────────────────────────────────────────────────────────────
# Caractere que não aparece na tela e entra ao colar de PDF, de site ou de chat: hífen oculto,
# espaço de largura zero, marca de direção do texto e etiqueta Unicode. Quebra a busca por
# palavra e esconde a expressão vigiada. O espaço que não quebra linha ("art. 5º") é legítimo
# e não entra. O juntor U+200D dentro de emoji composto também fica; o emoji é caso do J22.
RX_OCULTO = re.compile(
    r"[\u00AD\u180E\u200B\u200C\u200E\u200F\u202A-\u202E\u2060-\u2064\u2066-\u2069\uFEFF"
    r"\U000E0000-\U000E007F]|(?<![\u2600-\u27BF\uFE0F\U0001F000-\U0001FAFF])\u200D")
# O hífen oculto antes de espaço ou no fim da linha pode ser palavra partida ("contra" + "to"):
# apagá-lo esconderia o erro. Fica no texto, e o redator decide.
_RX_OCULTO_SEGURO = re.compile(r"(?!\u00AD(?:\s|$))(?:" + RX_OCULTO.pattern + r")", re.M)


def ocultos(paras):
    """Uma ocorrência P03 por parágrafo, com o código e a contagem de cada caractere."""
    ocs = []
    for i, txt in enumerate(paras):
        achados = list(RX_OCULTO.finditer(txt))
        if not achados:
            continue
        conta = Counter(f"U+{ord(m.group(0)):04X}" for m in achados)
        o = _ocorrencia("P03", i, txt, achados[0].start(), achados[0].end())
        o["trecho"] = ", ".join(f"{n}× {cod}" for cod, n in conta.items())
        visivel = RX_OCULTO.sub(lambda m: f"[U+{ord(m.group(0)):04X}]", o["contexto"])
        o["contexto"] = f"{o['trecho']}: {visivel}"
        ocs.append(o)
    return ocs


# ── TRANSCRIÇÃO ENTRE ASPAS ───────────────────────────────────────────────────────────
# O trecho entre aspas com quatro palavras ou mais é da fonte (J27) e vira "[…]" antes da
# análise. Até três palavras costuma ser ênfase do redator e continua analisado. A aspa reta só
# conta quando abre depois de espaço e fecha antes de espaço ou pontuação, em número par; aspa
# sem par não esconde nada. A pendência entre colchetes ("[julgado a inserir]") fica visível.
LIMITE_ENFASE = 3
_RX_CITACAO_CURVA = re.compile(r"(“)([^“”]+)(”)|(«)([^«»]+)(»)")
_RX_CITACAO_RETA = re.compile(r"(?<![^\s(\[*_])(\")(?=\S)([^\"]+)(?<=\S)(\")(?!\w)")


def _sem_transcricao_entre_aspas(txt):
    def troca(m):
        abre, miolo, fecha = [g for g in m.groups() if g is not None]
        if len(_RX_PALAVRA.findall(miolo)) <= LIMITE_ENFASE or _RX_PENDENCIA.search(miolo):
            return m.group(0)
        return f"{abre}[…]{fecha}"
    txt = _RX_CITACAO_CURVA.sub(troca, txt)
    return _RX_CITACAO_RETA.sub(troca, txt) if txt.count('"') % 2 == 0 else txt


# ── VETOS PESSOAIS (V01) ──────────────────────────────────────────────────────────────
# Arquivo de texto do advogado: uma expressão por linha; linha vazia e linha que começa por
# `#` ficam de fora. A busca ignora maiúscula e aceita qualquer espaço entre as palavras, mas
# só casa a expressão inteira: o veto "ademais" não acusa "demais".
def carregar_vetos(caminho):
    """Lista de expressões vetadas, na ordem do arquivo, sem repetição."""
    with open(caminho, encoding="utf-8-sig") as f:
        linhas = [ln.strip() for ln in f]
    vistos, vetos = set(), []
    for ln in linhas:
        if ln and not ln.startswith("#") and ln.lower() not in vistos:
            vistos.add(ln.lower())
            vetos.append(ln)
    return vetos


def _rx_vetos(vetos):
    partes = [r"\s+".join(re.escape(w) for w in v.split()) for v in vetos if v.split()]
    if not partes:
        return None
    partes.sort(key=len, reverse=True)       # a expressão mais longa ganha da que ela contém
    return re.compile(r"(?<!\w)(?:" + "|".join(partes) + r")(?!\w)", _I)


def analisar(paragrafos, *, titulos=frozenset(), excluir=frozenset(), ignorar_ancoras=(),
             continua=frozenset(), vetos=()):
    """Analisa uma lista de parágrafos de PROSA AUTORAL (o chamador já tirou a transcrição).

    `titulos`: índices que são título (só o markdown sabe disso; o .docx não passa nenhum).
    `excluir`: ids de padrão a não medir (quem já mede a risca ou a âncora repetida por
    conta própria exclui J01 ou J04).
    `ignorar_ancoras`: literais que não contam como âncora repetida (número dos autos).
    `continua`: índices cuja linha seguinte continua o mesmo parágrafo (markdown com quebra
    simples); o fecho do J04 só vale no fim do parágrafo.
    `vetos`: expressões que o advogado nunca usa (ver carregar_vetos); cada ocorrência é V01.
    Devolve {"ocorrencias": [...], "por_padrao": {id: n}, "palavras": n,
             "veredito": "limpo"|"aviso"|"erro"}.
    """
    paras = [str(p or "") for p in paragrafos]
    titulos = set(titulos)
    excluir = set(excluir)
    ocs = [] if "P03" in excluir else ocultos(paras)
    # Os demais padrões leem o texto como ele aparece na tela.
    originais = [_RX_OCULTO_SEGURO.sub("", p) for p in paras]
    paras = [_sem_transcricao_entre_aspas(p) for p in originais]
    for i, txt in enumerate(paras):
        if RX_REGUA.match(txt):
            continue                       # régua é J22, tratada em _padroes_regex
        if "J01" not in excluir:
            for r in riscas(txt):
                ocs.append(_ocorrencia("J01", i, txt, r["inicio"], r["fim"]))
        if "J02" not in excluir:
            for d in dois_pontos_de_emenda(txt):
                ocs.append(_ocorrencia("J02", i, txt, d["inicio"], d["fim"], d["severidade"]))
    ocs.extend(_padroes_regex(paras, titulos, excluir, set(continua), originais))
    rx_vetos = None if "V01" in excluir else _rx_vetos(vetos)
    if rx_vetos:
        for i, txt in enumerate(paras):
            for m in rx_vetos.finditer(txt):
                ocs.append(_ocorrencia("V01", i, txt, m.start(), m.end()))
    if "J04" not in excluir:
        for a in ancoras_repetidas(paras, ignorar=ignorar_ancoras):
            o = _ocorrencia("J04", a["indice"], paras[a["indice"]], *a["pos"])
            o["contexto"] = f"{a['ocorrencias']}× {a['valor']} ({a['classe']})"
            ocs.append(o)
    ocs.sort(key=lambda o: (o["indice"], 0 if o["severidade"] == "erro" else 1, o["padrao"]))
    por_padrao = Counter(o["padrao"] for o in ocs)
    if any(o["severidade"] == "erro" for o in ocs):
        veredito = "erro"
    elif ocs:
        veredito = "aviso"
    else:
        veredito = "limpo"
    return {"ocorrencias": ocs, "por_padrao": dict(por_padrao),
            "palavras": sum(len(_RX_PALAVRA.findall(t)) for t in originais), "veredito": veredito}


# ── CORREÇÃO SEGURA ───────────────────────────────────────────────────────────────────
# Só o que não muda sentido. Aspas curvas viram retas. Dois ou mais hífens viram UM travessão,
# para que a regra J01 acuse a risca e o redator decida a pontuação. Régua horizontal (linha
# só de hífens) fica: é formatação (J22), não pontuação. Caractere oculto sai (P03).
# Só a prosa autoral muda. Transcrição (J27), tabela, código, metadados YAML, comentário HTML e
# endereço ficam como estão. Na dúvida, a linha fica.
_ASPAS = {"“": '"', "”": '"', "‘": "'", "’": "'"}
_RX_ASPAS = re.compile("[" + "".join(_ASPAS) + "]")
_RX_HIFEN_DUPLO = re.compile(r"(?<!-)-{2,}(?!-)")
_RX_SEPARADOR_TABELA = re.compile(r"^\s*:?-{2,}:?(?:\s*\|\s*:?-{2,}:?)+\s*$")
# Trecho intocável dentro da linha: código, comentário HTML, alvo de link e endereço.
_RX_INTOCAVEL = re.compile(r"(`+).+?\1|<!--.*?-->|(?<=\])\([^)\s]*[^)]*\)|" + RX_URL.pattern)
# O texto entre aspas é da fonte: o hífen duplo de dentro fica.
_RX_ENTRE_ASPAS = re.compile(r"“[^”]*”|\"[^\"]*\"")


def _italico_fecha(linhas, k):
    """O itálico aberto na linha anterior fecha no fim de uma linha do mesmo parágrafo?"""
    for linha in linhas[k:]:
        s = linha.strip()
        if not s:
            return False
        if "*" in s:
            return s.endswith("*") and "*" not in s[:-1]
    return False


def _linhas_autorais(linhas):
    """Um booleano por linha: verdadeiro se a linha é prosa do redator. Serve à correção e à
    análise, para que as duas preservem o mesmo texto. Régua sai como falso."""
    saida, bloco, cerca = [], None, None
    citacao = italico = comentario = False
    fim_yaml = -1
    if linhas and linhas[0].strip() == "---":
        fim_yaml = next((k for k in range(1, len(linhas)) if linhas[k].strip() == "---"), -1)
    for k, linha in enumerate(linhas):
        s = linha.strip()
        if k <= fim_yaml:
            saida.append(False)
            continue
        if cerca:
            if s.startswith(cerca):
                cerca = None
            saida.append(False)
            continue
        if s.startswith(("```", "~~~")):
            cerca = s[:3]
            saida.append(False)
            continue
        if comentario:
            comentario = "-->" not in s
            saida.append(False)
            continue
        if ("<!--" in s and "-->" not in s[s.rindex("<!--"):]
                and any("-->" in x for x in linhas[k + 1:])):
            comentario = True
            saida.append(False)
            continue
        if s.startswith(":::"):
            tipo = s[3:].strip().strip("{}. ").lower()
            bloco = tipo if bloco is None and tipo else None
            citacao = italico = False
            saida.append(False)
            continue
        if not s:
            citacao = italico = False
            saida.append(True)
            continue
        if s.startswith(">"):
            citacao = True                 # a linha seguinte, sem ">", ainda é a citação
        if not italico and re.match(r"\*(?![*\s])", s):
            if s.endswith("*") and len(s) > 1 and "*" not in s[1:-1].replace("**", ""):
                saida.append(False)
                continue
            italico = "*" not in s[1:] and _italico_fecha(linhas, k + 1)
        transcrita = bool(bloco) and any(bloco.startswith(t) for t in _BLOCOS_EXCLUIDOS)
        saida.append(not (transcrita or citacao or italico or s.startswith("|")
                          or RX_REGUA.match(linha) or _RX_SEPARADOR_TABELA.match(linha)))
        if italico and s.endswith("*"):
            italico = False
    return saida


def _corrigir_trecho(trecho, n):
    trecho, k = _RX_OCULTO_SEGURO.subn("", trecho)
    n["ocultos"] += k
    aspas = [(m.start(), m.end()) for m in _RX_ENTRE_ASPAS.finditer(trecho)]

    def travessao(m):
        if any(a < m.start() < b for a, b in aspas):
            return m.group(0)
        n["hifen_duplo"] += 1
        return "—"
    trecho = _RX_HIFEN_DUPLO.sub(travessao, trecho)
    trecho, k = _RX_ASPAS.subn(lambda m: _ASPAS[m.group(0)], trecho)
    n["aspas"] += k
    return trecho


def corrigir_seguro(texto):
    """(texto_corrigido, {"aspas": n, "hifen_duplo": n, "ocultos": n})."""
    texto = texto or ""
    n = {"aspas": 0, "hifen_duplo": 0, "ocultos": 0}
    linhas = texto.split("\n")
    for i, autoral in enumerate(_linhas_autorais(linhas)):
        if not autoral:
            continue
        linha, partes, pos = linhas[i], [], 0
        for m in _RX_INTOCAVEL.finditer(linha):
            partes += [_corrigir_trecho(linha[pos:m.start()], n), m.group(0)]
            pos = m.end()
        linhas[i] = "".join(partes) + _corrigir_trecho(linha[pos:], n)
    return "\n".join(linhas), n


# ── PROSA AUTORAL DO MARKDOWN ─────────────────────────────────────────────────────────
# O que é transcrição ou estrutura sai; o resto é prosa do redator.
#   · citação em markdown (`> …`): transcrição, a pontuação é da fonte (J27);
#   · bloco cercado `::: nome` … `:::` (divisão do Pandoc) cujo nome indica transcrição:
#     cita, citacao, quote, transcricao, ementa, juris, jurisprudencia, tabela;
#   · bloco de código (```), tabela (`|`) e frontmatter YAML no início;
#   · parágrafo inteiro em itálico (`*…*`, não `**…**`), outra forma comum de transcrição,
#     também em mais de uma linha;
#   · comentário HTML. Quem decide é `_linhas_autorais`, a mesma regra da correção segura.
# Título (`#`) entra e é marcado, porque J20 e J25 só existem para título.
_BLOCOS_EXCLUIDOS = ("cita", "quote", "transcri", "ementa", "juris", "tabela")
# A linha que termina sem pontuação continua na de baixo; código e comentário na linha saem.
_RX_FIM_DE_PERIODO = re.compile(r"[.!?:;][\"”»')\]*_]*$")
_RX_COMENTARIO = re.compile(r"<!--.*?-->")
_RX_CODIGO_NA_LINHA = re.compile(r"(`+)(.+?)\1")
_RX_PONTUACAO_CODIGO = re.compile(r"[‒–—―“”‘’:]|-{2,}")
LIMITE_LINHA_CURTA = 50


def _continua_na_linha(anterior, s):
    """A linha `s` continua o período da `anterior`? Linha curta seguida de maiúscula é título
    ou rótulo sem marcação ("DOS FATOS", "Autor: João"), e não se junta."""
    if _RX_FIM_DE_PERIODO.search(anterior) or anterior.isupper():
        return False
    if _RX_PARAGRAFO_NUMERADO.match(s):
        return False
    return not (len(anterior) < LIMITE_LINHA_CURTA and s[:1].isupper())


def paragrafos_prosa_markdown(src, continuacoes=None):
    """(paragrafos, indices_de_titulo) da prosa autoral de um markdown.

    A linha quebrada no meio do período se junta à de baixo, com espaço, para que a expressão
    partida na quebra também conte. A que termina em pontuação fica sozinha, porque em texto
    puro cada linha costuma ser um parágrafo. Quem passa um set em `continuacoes` recebe nele
    os índices cuja linha seguinte continua o mesmo parágrafo do markdown (quebra simples, sem
    linha vazia, sem os dois espaços ou a barra da quebra explícita). O J04 usa isso para não
    tomar por último período o que ainda continua na linha de baixo.
    """
    paras, titulos = [], set()
    ultima = ""                            # a linha anterior, sem as que já se juntaram nela
    prosa_aberta = False                   # a linha anterior foi prosa sem quebra explícita
    linhas = (src or "").splitlines()
    fim_yaml = -1
    if linhas and linhas[0].strip() == "---":
        fim_yaml = next((k for k in range(1, len(linhas)) if linhas[k].strip() == "---"), -1)
    autorais = _linhas_autorais(linhas)
    dentro_de_cerca = _dentro_de_cerca(linhas)
    for k, bruto in enumerate(linhas):
        regua = bool(RX_REGUA.match(bruto)) and k > fim_yaml and not dentro_de_cerca[k]
        s = bruto.strip()
        if autorais[k]:
            s = _RX_COMENTARIO.sub("", s)
            s = _RX_CODIGO_NA_LINHA.sub(lambda m: _RX_PONTUACAO_CODIGO.sub(" ", m.group(0)), s)
            s = s.strip()
        if not s or not (autorais[k] or regua):
            prosa_aberta = False
            continue
        e_prosa = not (s.startswith("#") or regua or _RX_ITEM_LISTA.match(s))
        quebra_explicita = bruto.endswith("  ") or bruto.rstrip().endswith("\\")
        if prosa_aberta and e_prosa and paras:
            if _continua_na_linha(ultima, s):
                paras[-1] += " " + s
                prosa_aberta, ultima = not quebra_explicita, s
                continue
            if continuacoes is not None:
                continuacoes.add(len(paras) - 1)
        if s.startswith("#"):
            titulos.add(len(paras))
            paras.append(s.lstrip("#").strip())
        else:
            paras.append(s)
        prosa_aberta = not s.startswith("#") and not regua and not quebra_explicita
        ultima = s
    return paras, titulos


def _dentro_de_cerca(linhas):
    """Um booleano por linha: verdadeiro em bloco de código ou bloco `:::` de transcrição."""
    saida, cerca, bloco = [], None, None
    for linha in linhas:
        s = linha.strip()
        if cerca:
            cerca = None if s.startswith(cerca) else cerca
            saida.append(True)
            continue
        if s.startswith(("```", "~~~")):
            cerca = s[:3]
        elif s.startswith(":::"):
            tipo = s[3:].strip().strip("{}. ").lower()
            bloco = tipo if bloco is None and tipo else None
        saida.append(bool(cerca or bloco and bloco.startswith(_BLOCOS_EXCLUIDOS)))
    return saida


# ── LEITURA DO WORD (.docx) ───────────────────────────────────────────────────────────
# O .docx é um zip com XML. O arquivo só é lido, nunca gravado. Saem da análise a tabela, a
# caixa de texto, o sumário, a nota de rodapé, o cabeçalho e o texto excluído em revisão. O
# parágrafo é citação (J27) quando o estilo diz isso, quando está todo em itálico ou quando o
# recuo à esquerda passa do recuo do corpo em 2 cm ou mais (a ABNT pede 4 cm). As citações
# reconhecidas voltam na lista `citacoes`, para o advogado conferir.
RECUO_CITACAO = 1134                       # 2 cm em vigésimos de ponto
LIMITE_DOCX = 100 * 1024 * 1024            # tamanho máximo de cada parte, já descompactada
_ESTILOS_CITACAO = ("quot", "citac", "cita ", "transcri", "ementa", "jurisprud")
_RX_ESTILO_SUMARIO = re.compile(r"^(?:toc|sumario)\b")
_RX_ESTILO_TITULO = re.compile(r"^(?:heading|titulo|title|subtitle|subtitulo)\b")
_FORA_DO_CORPO = {"tbl", "txbxContent", "del", "moveFrom", "Fallback", "pict", "drawing",
                  "object"}


class ErroDeLeitura(ValueError):
    """O arquivo não pode ser lido; a mensagem é para o advogado."""


def _nome(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def _filho(el, *caminho):
    for nome in caminho:
        el = next((f for f in el if _nome(f) == nome), None) if el is not None else None
    return el


def _atributo(el, *nomes):
    if el is None:
        return None
    for chave, valor in el.attrib.items():
        if chave.rsplit("}", 1)[-1] in nomes:
            return valor
    return None


def _inteiro(valor):
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return None


def _ligado(pr, nome):
    """Verdadeiro, falso ou None (não diz) para a marca `nome`, como o itálico."""
    el = _filho(pr, nome) if pr is not None else None
    return None if el is None else _atributo(el, "val") not in ("0", "false", "off")


def _formato(ppr, rpr):
    """O que o bloco de propriedades diz: recuo, nível de título, lista e itálico."""
    f = {}
    if ppr is not None:
        f["recuo"] = _inteiro(_atributo(_filho(ppr, "ind"), "left", "start"))
        f["nivel"] = _inteiro(_atributo(_filho(ppr, "outlineLvl"), "val"))
        f["lista"] = _inteiro(_atributo(_filho(ppr, "numPr", "numId"), "val"))
    f["italico"] = _ligado(rpr, "i")
    return {k: v for k, v in f.items() if v is not None}


def _sem_acento(texto):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto or "")
                   if not unicodedata.combining(c)).lower()


def _estilos(raiz):
    """({id: formato com herança e nomes}, id do estilo padrão de parágrafo)."""
    brutos, padrao, base = {}, None, {}
    if raiz is None:
        return {}, None, base
    dd = _filho(raiz, "docDefaults")
    if dd is not None:
        base = _formato(_filho(dd, "pPrDefault", "pPr"), _filho(dd, "rPrDefault", "rPr"))
    for el in raiz:
        if _nome(el) != "style":
            continue
        sid = _atributo(el, "styleId")
        brutos[sid] = (_atributo(_filho(el, "basedOn"), "val"),
                       _sem_acento(_atributo(_filho(el, "name"), "val")),
                       _formato(_filho(el, "pPr"), _filho(el, "rPr")))
        if _atributo(el, "type") == "paragraph" and _atributo(el, "default") in ("1", "true"):
            padrao = sid
    prontos = {}
    for sid in brutos:
        cadeia, atual = [], sid
        while atual in brutos and atual not in cadeia:
            cadeia.append(atual)
            atual = brutos[atual][0]
        f = {}
        for x in reversed(cadeia):
            f.update(brutos[x][2])
        f["nomes"] = [brutos[x][1] for x in cadeia]
        prontos[sid] = f
    return prontos, padrao, base


def _trechos(p, estilos, italico_do_paragrafo):
    """[(texto, itálico)] do parágrafo, sem o que foi excluído em revisão nem as caixas."""
    saida = []

    def anda(el):
        for f in el:
            nome = _nome(f)
            if nome in _FORA_DO_CORPO:
                continue
            if nome != "r":
                anda(f)
                continue
            rpr = _filho(f, "rPr")
            italico = _ligado(rpr, "i")
            if italico is None:
                estilo = _atributo(_filho(rpr, "rStyle"), "val") if rpr is not None else None
                italico = estilos.get(estilo, {}).get("italico", italico_do_paragrafo)
            texto = ""
            for x in f:
                nx = _nome(x)
                if nx == "t":
                    texto += x.text or ""
                elif nx in ("tab", "br", "cr"):
                    texto += " "
                elif nx == "noBreakHyphen":
                    texto += "-"
            if texto:
                saida.append((texto, bool(italico)))
    anda(p)
    return saida


def _parte_xml(pacote, nome, obrigatoria=False):
    import xml.etree.ElementTree as ET
    try:
        info = pacote.getinfo(nome)
    except KeyError:
        if obrigatoria:
            raise ErroDeLeitura("o arquivo não é um documento do Word (.docx)") from None
        return None
    if info.file_size > LIMITE_DOCX:
        raise ErroDeLeitura("o documento é grande demais para o verificador")
    dados = pacote.read(info)
    if b"<!DOCTYPE" in dados or b"<!ENTITY" in dados:
        raise ErroDeLeitura("o documento traz uma declaração que o Word não usa")
    try:
        return ET.fromstring(dados)
    except ET.ParseError:
        raise ErroDeLeitura("o documento está danificado") from None


def paragrafos_docx(caminho):
    """Lê o .docx sem alterá-lo: {"paragrafos", "titulos", "citacoes", "tabelas"}.

    `citacoes`: [{"motivo": "estilo"|"itálico"|"recuo", "inicio": primeiras palavras}].
    """
    import zipfile
    import zlib
    try:
        with zipfile.ZipFile(caminho) as pacote:
            principal = "word/document.xml"
            rels = _parte_xml(pacote, "_rels/.rels")
            for r in rels if rels is not None else ():
                if (_atributo(r, "Type") or "").endswith("/officeDocument"):
                    principal = (_atributo(r, "Target") or principal).lstrip("/")
            raiz = _parte_xml(pacote, principal, obrigatoria=True)
            pasta = principal.rsplit("/", 1)[0] + "/" if "/" in principal else ""
            estilos, padrao, base = _estilos(_parte_xml(pacote, pasta + "styles.xml"))
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError):
        raise ErroDeLeitura("o arquivo .docx está danificado ou protegido por senha") from None
    corpo = _filho(raiz, "body")
    if corpo is None:
        raise ErroDeLeitura("o arquivo não é um documento do Word (.docx)")
    blocos, tabelas = [], 0

    def anda(el):
        nonlocal tabelas
        for f in el:
            nome = _nome(f)
            if nome == "tbl":
                tabelas += 1
            elif nome == "p":
                blocos.append(f)
            elif nome not in _FORA_DO_CORPO:
                anda(f)
    anda(corpo)

    lidos = []
    for p in blocos:
        ppr = _filho(p, "pPr")
        sid = _atributo(_filho(ppr, "pStyle"), "val") if ppr is not None else None
        f = {**base, **estilos.get(sid if sid in estilos else padrao, {}), **_formato(ppr, None)}
        trechos = _trechos(p, estilos, f.get("italico", False))
        texto = " ".join("".join(t for t, _ in trechos).replace("\n", " ").split(" ")).strip()
        nomes = f.get("nomes", [])
        if not texto or any(_RX_ESTILO_SUMARIO.match(n) for n in nomes):
            continue
        titulo = 0 <= f.get("nivel", 9) < 9 or any(_RX_ESTILO_TITULO.match(n) for n in nomes)
        lidos.append({
            "texto": re.sub(r"[ \t]+", " ", texto), "titulo": titulo,
            "lista": not titulo and f.get("lista", 0) > 0, "recuo": f.get("recuo", 0),
            "estilo": any(n.startswith(e) or f" {e}" in n for n in nomes
                          for e in _ESTILOS_CITACAO),
            "italico": all(i for t, i in trechos if re.search(r"\w", t))})
    # Recuo do corpo: o que cobre mais palavras. Há banca que recua o texto inteiro.
    peso = Counter()
    for d in lidos:
        if not d["titulo"] and not d["lista"]:
            peso[d["recuo"]] += len(_RX_PALAVRA.findall(d["texto"]))
    recuo_corpo = peso.most_common(1)[0][0] if peso else 0

    paras, titulos, citacoes = [], set(), []
    for d in lidos:
        texto = d["texto"]
        motivo = None
        if not d["titulo"]:
            longa = len(_RX_PALAVRA.findall(texto)) > LIMITE_ENFASE
            item = d["lista"] or _RX_ITEM_LISTA.match(texto)
            if d["estilo"]:
                motivo = "estilo"
            elif longa and d["italico"]:
                motivo = "itálico"
            elif longa and not item and d["recuo"] - recuo_corpo >= RECUO_CITACAO:
                motivo = "recuo"
        if motivo and not _RX_PENDENCIA.search(texto):
            palavras = texto.split()
            citacoes.append({"motivo": motivo, "inicio": " ".join(palavras[:12])
                             + (" […]" if len(palavras) > 12 else "")})
            continue
        if d["titulo"]:
            titulos.add(len(paras))
        paras.append(("- " if d["lista"] else "") + texto)
    return {"paragrafos": paras, "titulos": titulos, "citacoes": citacoes, "tabelas": tabelas}


def _tipo_de_arquivo(caminho):
    """"docx" ou "texto". Formato que o verificador não lê vira ErroDeLeitura."""
    with open(caminho, "rb") as f:
        inicio = f.read(8)
    if inicio.startswith(b"PK\x03\x04"):
        return "docx"
    if inicio.startswith(b"\xd0\xcf\x11\xe0"):
        raise ErroDeLeitura("arquivo .doc antigo ou protegido por senha: abra no Word, tire a "
                            "senha se houver e salve como .docx")
    if inicio.startswith(b"%PDF"):
        raise ErroDeLeitura("o verificador não lê PDF: use o .docx da peça ou o texto dela")
    if str(caminho).lower().endswith(".docx"):
        raise ErroDeLeitura("o arquivo .docx está vazio ou danificado")
    return "texto"


# ── CLI ───────────────────────────────────────────────────────────────────────────────
def _relatorio(res, maximo=40):
    linhas = [f"== {res['veredito'].upper()} == {len(res['ocorrencias'])} ocorrência(s) em "
              f"{res['palavras']} palavras"]
    for pid, n in sorted(res["por_padrao"].items()):
        linhas.append(f"  {pid} {PADROES[pid]['nome']}: {n}")
    for o in res["ocorrencias"][:maximo]:
        linhas.append(f"{o['severidade'].upper():5} {o['padrao']} §{o['indice'] + 1} "
                      f"«{o['contexto']}»")
    if len(res["ocorrencias"]) > maximo:
        linhas.append(f"… e mais {len(res['ocorrencias']) - maximo}")
    if res["ocorrencias"]:
        linhas.append("Remédios: " + " · ".join(
            f"{pid}: {PADROES[pid]['remedio']}" for pid in sorted(res["por_padrao"])))
    return "\n".join(linhas)


def _analisar_docx(a, excluir, vetos):
    """Analisa o .docx e mostra o que ficou fora, para o advogado conferir."""
    import json
    lido = paragrafos_docx(a.arquivo)
    # O Word curva as aspas sozinho: no .docx, J21 mediria o editor, não quem escreve.
    res = analisar(lido["paragrafos"], titulos=lido["titulos"], excluir=excluir | {"J21"},
                   ignorar_ancoras=a.ignorar_ancora, vetos=vetos)
    res["fora_da_analise"] = {"citacoes": lido["citacoes"], "tabelas": lido["tabelas"]}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(_relatorio(res))
        cit = lido["citacoes"]
        print(f"Fora da análise: {len(cit)} parágrafo(s) de citação e {lido['tabelas']} "
              "tabela(s); também notas de rodapé, caixas de texto e cabeçalho.")
        if cit:
            print("Confira se estes parágrafos são mesmo citação:")
        for c in cit:
            print(f"  [{c['motivo']}] {c['inicio']}")
        if not lido["paragrafos"]:
            print("Nenhum texto do advogado foi encontrado no documento.")
    return 1 if res["veredito"] == "erro" else 0


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(
        prog="jusmanizer", description="Lista traços de escrita de IA em texto jurídico pt-BR.")
    ap.add_argument("arquivo", help="documento do Word (.docx, só leitura), markdown ou texto puro (UTF-8)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    ap.add_argument("--corrigir-seguro", action="store_true",
                    help="reescreve o arquivo com aspas retas, hífen duplo normalizado "
                         "e sem caractere oculto, depois analisa")
    ap.add_argument("--excluir", default="", help="ids de padrão a ignorar, separados por vírgula")
    ap.add_argument("--ignorar-ancora", action="append", default=[],
                    help="literal que não conta como âncora repetida (ex.: número dos autos); "
                         "pode repetir")
    ap.add_argument("--vetos", metavar="ARQUIVO",
                    help="arquivo com as expressões que o advogado nunca usa, uma por linha")
    a = ap.parse_args(argv)
    vetos = []
    if a.vetos:
        try:
            vetos = carregar_vetos(a.vetos)
        except OSError as e:
            ap.error(f"não foi possível ler o arquivo de vetos: {e}")
    excluir = {x.strip().upper() for x in a.excluir.split(",") if x.strip()}
    try:
        if _tipo_de_arquivo(a.arquivo) == "docx":
            if a.corrigir_seguro:
                ap.error("--corrigir-seguro não altera .docx; faça a correção no Word")
            return _analisar_docx(a, excluir, vetos)
        with open(a.arquivo, encoding="utf-8-sig") as f:
            src = f.read()
    except ErroDeLeitura as e:
        ap.error(str(e))
    except UnicodeDecodeError:
        ap.error("o texto não está em UTF-8: salve o arquivo com essa codificação")
    except OSError as e:
        ap.error(f"não foi possível ler o arquivo: {e}")
    if a.corrigir_seguro:
        src, n = corrigir_seguro(src)
        with open(a.arquivo, "w", encoding="utf-8") as f:
            f.write(src)
        if not a.json:
            print(f"corrigido: {n['aspas']} aspas, {n['hifen_duplo']} hífen(s) duplo(s), "
                  f"{n['ocultos']} caractere(s) oculto(s)")
    continua = set()
    paras, titulos = paragrafos_prosa_markdown(src, continuacoes=continua)
    res = analisar(paras, titulos=titulos, excluir=excluir, ignorar_ancoras=a.ignorar_ancora,
                   continua=continua, vetos=vetos)
    print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else _relatorio(res))
    return 1 if res["veredito"] == "erro" else 0


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
