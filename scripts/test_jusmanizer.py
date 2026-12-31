#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do jusmanizer.py. Standalone: imprime 'N PASS · M FAIL' e sai com exit code."""
import contextlib
import io
import json
import os
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jusmanizer as jm

falhas, passes = [], 0


def check(rotulo, condicao):
    global passes
    if condicao:
        passes += 1
    else:
        falhas.append(rotulo)
    print(("  ok    " if condicao else "  FALHA ") + rotulo)


def ids(texto):
    """Padrões acusados num parágrafo só, como conjunto de ids."""
    return {o["padrao"] for o in jm.analisar([texto])["ocorrencias"]}


# ── J01 RISCA: todas as formas ─────────────────────────────────────────────────────────
check("J01 travessão U+2014", "J01" in ids("Não há documento novo — os fatos são os da inicial."))
check("J01 meia-risca U+2013", "J01" in ids("O contrato – firmado em 2019 – foi rescindido."))
check("J01 hífen duplo", "J01" in ids("O contrato -- firmado em 2019 -- foi rescindido."))
check("J01 hífen quádruplo", "J01" in ids("Não há documento novo ---- os fatos são os da inicial."))
check("J01 hífen espaçado", "J01" in ids("Não há documento novo - os fatos são os da inicial."))
check("J01 conta ocorrências", len([o for o in jm.analisar(
    ["O contrato — firmado em 2019 — foi rescindido — sem aviso."])["ocorrencias"]
    if o["padrao"] == "J01"]) == 3)

# ── HÍFEN ORTOGRÁFICO NUNCA ENTRA ─────────────────────────────────────────────────────
hifens = ("A decisão-surpresa foi proferida; dar-se-á vista à parte, que comporta-se como ex-sócio "
          "na sub-rogação da conta 7654321-0 dos autos 0000000-00.0000.0.00.0000, em 13-08-2026.")
check("hífen ortográfico e numérico: zero J01", "J01" not in ids(hifens))
check("item de lista '- x' no início não é risca", "J01" not in ids("- primeiro item da lista"))
check("número negativo não é risca", "J01" not in ids("O saldo era de -5 pontos."))

# ── INTERVALO NUMÉRICO ISENTO ─────────────────────────────────────────────────────────
check("intervalo de anos isento", "J01" not in ids("A relação durou de 2019–2021 sem interrupção."))
check("intervalo de artigos isento", "J01" not in ids("Ver arts. 1º–5º da lei."))
check("intervalo de folhas isento", "J01" not in ids("Conforme fls. 12–18 dos autos."))
check("intervalo de valores isento", "J01" not in ids("Entre R$ 1.000,00 – R$ 2.000,00 por mês."))
check("intervalo não absolve risca vizinha", "J01" in ids(
    "Entre 2019–2021 a parte pagou — e pagou mal."))

# ── riscas(): posições e formas ────────────────────────────────────────────────────────
rs = jm.riscas("A — B -- C – D - E")
check("riscas devolve 4 formas", [r["forma"] for r in rs] ==
      ["travessao", "hifen_duplo", "meia_risca", "hifen_espacado"])
check("riscas devolve posições crescentes", all(rs[i]["fim"] <= rs[i + 1]["inicio"]
                                                 for i in range(len(rs) - 1)))

# ── J02 DOIS-PONTOS DE EMENDA ─────────────────────────────────────────────────────────
check("J02 emenda em minúscula é erro", any(
    o["padrao"] == "J02" and o["severidade"] == "erro" for o in
    jm.analisar(["Não há documento novo: os fatos são os da inicial."])["ocorrencias"]))
check("J02 emenda em maiúscula longa é aviso", any(
    o["padrao"] == "J02" and o["severidade"] == "aviso" for o in
    jm.analisar(["Não há desconhecimento possível: A apelada conhecia a conta desde o "
                 "primeiro depósito e nunca a impugnou."])["ocorrencias"]))
check("J02 fim de parágrafo introduz lista: isento", "J02" not in ids("São os seguintes:"))
check("J02 seguido de aspas é citação: isento", "J02" not in ids(
    'O art. 5º dispõe: "todos são iguais perante a lei".'))
check("J02 seguido de aspas curvas: isento de J02", "J02" not in ids(
    "O art. 5º dispõe: “todos são iguais perante a lei”."))
check("J02 'requer:' é fórmula forense", "J02" not in ids(
    "Diante do exposto, requer: a citação do réu e a produção de prova."))
check("J02 'in verbis:' é fórmula forense", "J02" not in ids(
    "Assim decidiu o STJ, in verbis: não cabe a exceção."))
check("J02 'a saber:' é fórmula forense", "J02" not in ids(
    "Três são os requisitos, a saber: perigo, probabilidade e reversibilidade."))
check("J02 'senão vejamos:' é fórmula forense", "J02" not in ids(
    "A lei é clara, senão vejamos: o prazo conta da intimação."))
check("J02 hora não é dois-pontos de frase", "J02" not in ids("A audiência ocorreu às 14:30 na sede."))
check("J02 URL isenta", "J02" not in ids("Disponível em https://www.stj.jus.br/portal desde 2020."))
check("J02 rótulo no início de linha é campo, não emenda", "J02" not in ids("Autor: João da Silva"))
check("J02 enumeração anunciada por numeral é isenta", "J02" not in ids(
    "A apelada foi notificada em três oportunidades: em 14/03, em 20/04 e em 05/05/2026."))
check("J02 enumeração com ponto e vírgula é isenta", "J02" not in ids(
    "São comuns aos instrumentos: a Cláusula Segunda, que fixa o vencimento; a Terceira, que fixa a multa."))
check("J02 emenda continua erro após as isenções", "J02" in ids(
    "A renda locatícia existe: os vinte e oito comprovantes juntados provam o fluxo."))
check("J02 rótulo em negrito markdown não é emenda", "J02" not in ids(
    "**Prazo:** conta-se da intimação, em dias úteis, na forma do art. 219 do CPC."))

# ── GRUPO A restante ──────────────────────────────────────────────────────────────────
check("J03 não apenas X mas Y", "J03" in ids(
    "Não se trata apenas de inadimplemento, mas de má-fé contratual."))
check("J03 não é X, é Y", "J03" in ids("Não é um atraso, é um descumprimento."))
check("J03 negação simples não dispara", "J03" not in ids("O réu não compareceu à audiência."))
check("J05 frase de efeito", "J05" in ids("Em última análise, o que realmente importa é a mora."))
check("J06 preâmbulo isolado é aviso", any(
    o["padrao"] == "J06" and o["severidade"] == "aviso" for o in
    jm.analisar(["Cumpre esclarecer que o prazo já havia decorrido."])["ocorrencias"]))
res6 = jm.analisar(["Cumpre esclarecer que o prazo decorreu.",
                    "Insta salientar que a parte foi intimada.",
                    "Vale dizer que a mora é incontroversa."])
check("J06 em série (3+) vira erro", all(
    o["severidade"] == "erro" for o in res6["ocorrencias"] if o["padrao"] == "J06")
    and res6["por_padrao"].get("J06") == 3)

# ── GRUPO B ───────────────────────────────────────────────────────────────────────────
check("J08 tríade de adjetivos", "J08" in ids("A tutela deve ser célere, eficaz e segura."))
check("J08 três substantivos concretos não disparam", "J08" not in ids(
    "Juntou contrato, recibo e extrato."))
check("J09 três períodos com a mesma abertura", "J09" in ids(
    "A apelada sabia do débito. A apelada recebeu a notificação. A apelada nada fez."))
check("J10 qualificador empilhado", "J10" in ids(
    "Pode-se potencialmente considerar que possivelmente haveria prejuízo."))

# ── GRUPO C ───────────────────────────────────────────────────────────────────────────
res12 = jm.analisar(["Nesse sentido, a mora é clara. Nesse sentido, o dano é certo."])
check("J12 conectivo repetido", res12["por_padrao"].get("J12", 0) >= 1)
check("J12 'robusto' dispara sozinho", "J12" in ids("O acervo probatório é robusto."))
check("J12 conectivo único não dispara", "J12" not in ids("Nesse sentido, a mora é clara."))
check("J13 significado inflado", "J13" in ids(
    "A decisão foi um verdadeiro divisor de águas na matéria."))
check("J15 gerúndio de fechamento", "J15" in ids(
    "O réu não pagou as parcelas, evidenciando o descumprimento."))
check("J15 gerúndio no meio não dispara", "J15" not in ids(
    "Estando o réu em mora, a cláusula penal incide."))
check("J16 doutrina sem fonte", "J16" in ids("A doutrina majoritária entende que o prazo é decadencial."))
check("J16 jurisprudência pacífica sem fonte", "J16" in ids("A jurisprudência é pacífica quanto ao tema."))
check("J16 com fonte na frase não dispara", "J16" not in ids(
    "A jurisprudência é pacífica quanto ao tema (STJ, REsp 1.234.567, Rel. Min. X, 2020)."))
check("J17 evasão de cópula", "J17" in ids("A cláusula se apresenta como abusiva."))
check("J18 conclusão genérica", "J18" in ids("Diante de todo o exposto, resta evidente a procedência."))
check("J18 'Ante o exposto, requer' é fórmula, não dispara", "J18" not in ids(
    "Ante o exposto, requer a procedência."))
check("J18 'resta evidente' no meio do argumento", "J18" in ids(
    "O réu foi notificado e resta evidente a mora."))
check("J18 'resta clara a mora' não dispara (concordância, não fórmula)", "J18" not in ids(
    "Com a notificação, resta clara a mora."))

check("J18 advérbio de certeza", "J18" in ids("O pedido é indubitavelmente procedente."))
check("J18 'é certo que'", "J18" in ids("É certo que a parte responde pelo dano."))
check("J18 'certo' fora da fórmula não dispara", "J18" not in ids("O valor certo é o do Doc. 05."))
check("J16 estado da jurisprudência sem fonte", "J16" in ids(
    "A matéria já se encontra pacificada em todos os tribunais."))
check("J16 estado da jurisprudência com tema na frase não dispara", "J16" not in ids(
    "O entendimento consolidado está no Tema 1.234 do STJ."))
check("J12 'cristalino' repetido", jm.analisar(
    ["O direito é cristalino. A prova é cristalina."])["por_padrao"].get("J12") == 1)
check("J12 'fato incontroverso' não dispara", "J12" not in ids(
    "O fato é incontroverso. O pagamento também é incontroverso."))

# Cada expressão vigiada mora num padrão só: sem contagem dupla entre J06, J12 e J18.
r_um = jm.analisar(["Cabe ressaltar que o prazo decorreu. Cabe ressaltar que houve intimação."])
check("'cabe ressaltar' é J06, não J12", r_um["por_padrao"].get("J06") == 2
      and "J12" not in r_um["por_padrao"])
r_dois = jm.analisar(["Resta evidente a mora. Resta evidente o dano."])
check("'resta evidente' é J18, não J12", r_dois["por_padrao"].get("J18") == 2
      and "J12" not in r_dois["por_padrao"])

# ── GRUPO D e E ───────────────────────────────────────────────────────────────────────
r20 = jm.analisar(["Da Perda Da Qualidade De Segurado"], titulos={0})
check("J20 Title Case em título", "J20" in {o["padrao"] for o in r20["ocorrencias"]})
r20b = jm.analisar(["DOS FATOS"], titulos={0})
check("J20 versal forense não dispara", "J20" not in {o["padrao"] for o in r20b["ocorrencias"]})
check("J20 não mede parágrafo comum", "J20" not in ids("Da Perda Da Qualidade De Segurado"))
r20c = jm.analisar(["I.1 · Do Contrato de Mútuo", "1. Da Mora do Réu"], titulos={0, 1})
check("J20 numeração do título não conta como palavra",
      "J20" not in {o["padrao"] for o in r20c["ocorrencias"]})
r20d = jm.analisar(["I.1 · Da Perda Da Qualidade"], titulos={0})
check("J20 com numeração ainda acusa o Title Case",
      "J20" in {o["padrao"] for o in r20d["ocorrencias"]})
check("J21 aspas curvas", "J21" in ids("Ele disse “o prazo venceu” e saiu."))
r21 = jm.analisar(["Ele disse “o prazo venceu” e saiu."])
check("J21 um par de aspas é uma ocorrência", r21["por_padrao"].get("J21") == 1)
check("J21 aspa solta conta sozinha", jm.analisar(["O réu’ saiu."])["por_padrao"].get("J21") == 1)


def j19(md):
    ps, tit = jm.paragrafos_prosa_markdown(md)
    return [o for o in jm.analisar(ps, titulos=tit)["ocorrencias"] if o["padrao"] == "J19"]


check("J19 parágrafos de corpo numerados",
      len(j19("1. Tempestividade. O recurso é tempestivo.\n\n"
              "2. Preparo. O preparo foi recolhido.")) == 2)
check("J19 numerado depois de prosa, mesmo após uma enumeração",
      len(j19("A autora requer:\n\n1. a citação;\n\n2. a procedência.\n\n"
              "No mérito, a sentença errou.\n\n3. O réu confessou.\n\n4. A prova é documental.")) == 2)
check("J19 enumeração depois de dois-pontos não dispara",
      not j19("A autora requer:\n\n1. a citação do réu;\n\n2. a procedência do pedido."))
check("J19 item de enumeração com linha de continuação não dispara",
      not j19("A autora requer:\n\n1. a citação do réu, para que\nresponda no prazo legal;\n\n"
              "2. a procedência do pedido."))
check("J19 parágrafo numerado isolado não dispara", not j19("O prazo vence hoje.\n\n1. Item único."))
check("J19 título numerado não dispara", not j19("## 1. Da Mora\n\n## 2. Do Dano\n\nTexto."))
check("J19 número no meio do parágrafo não dispara",
      not j19("O art. 1.000 do CPC. 2. O valor é R$ 3.000,00.\n\nOutro 3. parágrafo."))
check("J22 emoji", "J22" in ids("✅ Pedido deferido"))
check("J22 régua horizontal", "J22" in ids("----"))
check("J22 régua não é J01", "J01" not in ids("----"))
check("J23 rastro de chat é erro", any(
    o["padrao"] == "J23" and o["severidade"] == "erro" for o in
    jm.analisar(["Segue abaixo a minuta. Espero ter ajudado!"])["ocorrencias"]))
check("J23 oferta de chatbot com 'me avise se precisar de mais' dispara", "J23" in ids(
    "A minuta está pronta. Me avise se precisar de mais alguma coisa."))
check("J23 'me avise se' simples em recado ao cliente não dispara", "J23" not in ids(
    "A audiência foi marcada para 10/03/2027. Me avise se puder comparecer."))
check("J23 vocabulário de sistema é erro", any(
    o["padrao"] == "J23" and o["severidade"] == "erro" for o in
    jm.analisar(["O julgado ficou como placeholder, conforme o arquivo minuta.md."])["ocorrencias"]))
check("J23 'todo o exposto' não é TODO", "J23" not in ids("Por todo o exposto, requer a procedência."))
check("J23 domínio de fonte oficial não é nome de arquivo", "J23" not in ids(
    "A decisão está publicada em www.stj.jus.br e no DJe."))
r23 = jm.analisar(["[Julgado a inserir sobre a responsabilidade do banco]"])
check("J23 marcação provisória é aviso", r23["por_padrao"] == {"J23": 1}
      and r23["ocorrencias"][0]["severidade"] == "aviso")
check("J23 colchete de transcrição não dispara", "J23" not in ids(
    "O contrato prevê que \"o risco [do sistema] é do banco\"."))
check("J24 isenção de corte", "J24" in ids("Com base nas informações disponíveis, a empresa foi fundada em 1994."))
r25 = jm.analisar(["Da prescrição", "A prescrição é o tema deste capítulo.",
                   "O prazo prescricional é de três anos."], titulos={0})
check("J25 título repetido na primeira frase", "J25" in {o["padrao"] for o in r25["ocorrencias"]})

# ── 1.2.0: clareza e revisão de língua ───────────────────────────────────────────────
check("J05 'busca a tutela do Poder Judiciário'", "J05" in ids(
    "A autora busca a tutela do Poder Judiciário para reaver o valor."))
check("J06 'por fim, e não menos importante'", "J06" in ids(
    "Por fim, e não menos importante, houve cobrança em dobro."))
check("J13 adjetivo genérico", "J13" in ids("Os juros são exorbitantes e a autora virou eterna devedora."))
check("J13 'nítido' sem o substantivo vigiado não dispara", "J13" not in ids(
    "A imagem do documento está nítida."))

longo = ("A parte autora, que contratou o empréstimo em 10/01/2025, o qual previa parcelas "
         "mensais que, segundo a cláusula 7, seriam descontadas em folha de pagamento, teve "
         "descontados valores superiores aos contratados ao longo de todo o ano, sem que o "
         "banco, mesmo notificado em 13/08/2025 por carta com aviso de recebimento, devolvesse "
         "a diferença apurada nos extratos juntados aos autos com a petição inicial.")
check("J34 período acima de 60 palavras", "J34" in ids(longo))
check("J34 pedidos separados por ponto e vírgula não disparam", "J34" not in ids(
    "Requer: " + "; ".join(f"(a{k}) a citação do réu para responder no prazo legal de quinze "
                           f"dias úteis" for k in range(6)) + "."))
check("J34 período curto não dispara", "J34" not in ids("A autora pagou em 10/08/2026."))

r09 = jm.analisar(["Ademais, o réu sabia.", "Ademais, o réu recebeu.", "Ademais, o réu calou."])
check("J09 três parágrafos com a mesma abertura", any(
    o["padrao"] == "J09" and o["indice"] == 0 for o in r09["ocorrencias"]))
check("J09 itens de lista com a mesma abertura não disparam", "J09" not in jm.analisar(
    ["a) a citação do réu;", "b) a citação do corréu;", "c) a citação do terceiro."])["por_padrao"])

check("P01 hífen de quebra de linha", "P01" in ids("O contra- to foi assinado em 2025."))
check("P01 hífen suspenso não dispara", "P01" not in ids("Atende micro- e pequenas empresas."))
check("P01 palavra composta não dispara", "P01" not in ids("Houve decisão-surpresa."))
check("P01 não é risca de J01", "J01" not in ids("O contra- to foi assinado em 2025."))
for frase in ("A partir de agora, e à partir de amanhã.", "Requer à Vossa Excelência a citação.",
              "Entregou o documento à ele.", "Passou à pagar a dívida."):
    check(f"P02 crase indevida: {frase[:28]}", "P02" in ids(frase))
check("P02 crase legítima não dispara", "P02" not in ids(
    "Entregou à autora e à mulher dele; foi à audiência às 14h."))

# ── J04 fecho que repete (pela forma) ────────────────────────────────────────────────
def ids_doc(*paras):
    """Padrões acusados num documento de vários parágrafos."""
    return {o["padrao"] for o in jm.analisar(list(paras))["ocorrencias"]}


base04 = "O réu não pagou nenhuma das parcelas de abril a agosto de 2026 (Doc. 04)."
check("J04 'É o que basta.' em parágrafo próprio é aviso", "J04" in ids_doc(base04, "É o que basta."))
check("J04 'Em suma,' no último período do parágrafo dispara", "J04" in ids_doc(
    "Intro.", "A cláusula é nula. O valor deve ser restituído. Em suma, a cláusula é nula e o "
    "valor deve ser restituído."))
check("J04 'Em suma,' em parágrafo próprio de fecho dispara", "J04" in ids_doc(
    base04, "Em suma, a cobrança é indevida e o banco deve restituir a diferença."))
check("J04 'Em suma,' com abreviatura de artigo no fecho dispara", "J04" in ids_doc(
    base04, "Em suma, o banco deve restituir em dobro (art. 42, parágrafo único, do CDC)."))
check("J04 'Em suma,' no fecho do primeiro parágrafo dispara", "J04" in ids_doc(
    "A cláusula é nula. O valor deve ser restituído. Em suma, a cláusula é nula e o valor "
    "deve ser restituído."))
check("J04 'Em suma,' que abre o documento não dispara", "J04" not in ids_doc(
    "Em suma, o réu deve restituir a diferença."))
cont_md = set()
paras_md, _ = jm.paragrafos_prosa_markdown(
    "Introdução.\n\nEm suma, o contrato previa 48 parcelas.\nO banco descontou mais do que isso.\n",
    continuacoes=cont_md)
check("markdown: quebra simples de linha marca continuação", cont_md == {1} and len(paras_md) == 3)
check("J04 'Em suma' seguido de linha de continuação não dispara",
      "J04" not in {o["padrao"] for o in jm.analisar(paras_md, continua=cont_md)["ocorrencias"]})
cont_2l = set()
paras_2l, _ = jm.paragrafos_prosa_markdown(
    "Introdução.\n\nA cláusula é nula. Em suma, a cobrança\né indevida.\n", continuacoes=cont_2l)
check("J04 'Em suma' partido em duas linhas do markdown dispara",
      "J04" in {o["padrao"] for o in jm.analisar(paras_2l, continua=cont_2l)["ocorrencias"]})
cont_rot = set()
paras_rot, _ = jm.paragrafos_prosa_markdown(
    "Autor: João da Silva  \nRéu: Banco S.A.  \nValor da causa: R$ 10.000,00\n",
    continuacoes=cont_rot)
check("markdown: quebra explícita (dois espaços) não é continuação nem gera J02",
      not cont_rot and "J02" not in ids_doc(*paras_rot))
paras_lista, _ = jm.paragrafos_prosa_markdown("Pedidos:\n- a citação;\n- a condenação.\n")
check("markdown: item de lista continua parágrafo próprio", len(paras_lista) == 3)
check("J09 lista com '•' não dispara (marcador da lista compartilhada)", "J09" not in ids_doc(
    "• Requer a citação.", "• Requer a intimação.", "• Requer a condenação."))
paras_bolinha, _ = jm.paragrafos_prosa_markdown("Pedidos:\n• a citação;\n(a) a condenação.\n")
check("markdown: item com '•' ou '(a)' continua parágrafo próprio", len(paras_bolinha) == 3)
for fonte in ("Texto.\n\n---\nOutro texto.", "Texto.\n***\nOutro texto."):
    paras_regua, _ = jm.paragrafos_prosa_markdown(fonte)
    r_regua = jm.analisar(paras_regua)["por_padrao"]
    check(f"markdown: régua colada ao texto fica separada ({fonte!r})",
          len(paras_regua) == 3 and r_regua.get("J22") == 1 and "J01" not in r_regua)
check("J04 'Em síntese, alega o autor' no relatório não dispara", "J04" not in ids_doc(
    "I. Relatório", "Em síntese, alega o autor que contratou o empréstimo em 10/01/2025."))
check("J04 'Em síntese, o autor alegou' (relato no passado) não dispara", "J04" not in ids_doc(
    "I. Relatório", "Em síntese, o autor alegou que contratou o empréstimo em 10/01/2025."))
check("J04 relato com sujeito longo ('o autor da ação alegou') não dispara", "J04" not in ids_doc(
    "I. Relatório", "Em síntese, o autor da ação alegou que contratou o empréstimo em 10/01/2025."))
check("J04 relato com sujeito muito longo não dispara", "J04" not in ids_doc(
    "I. Relatório", "Em síntese, a parte autora, aposentada e correntista do banco réu desde 2010, "
    "alega que os descontos são indevidos."))
check("J04 'Em síntese, o réu afirmou' não dispara", "J04" not in ids_doc(
    "Da contestação", "Em síntese, o réu afirmou que os descontos são devidos."))
check("J04 'Em síntese, o réu sustenta' não dispara", "J04" not in ids_doc(
    "Da contestação", "Em síntese, o réu sustenta que os descontos são devidos."))
check("J04 'Em suma' no começo de parágrafo longo não dispara", "J04" not in ids_doc(
    "Intro.", "Em suma, o contrato previa 48 parcelas. O banco descontou mais do que isso."))
check("J04 'basta' no meio da frase não dispara", "J04" not in ids_doc(
    base04, "A notificação de 13/08/2026 basta para constituir o réu em mora."))

# ── J04 âncora repetida (escala de documento) ────────────────────────────────────────
seis = [f"A notificação de 13/08/2026 foi recebida, fato {k}." for k in range(6)]
r04 = jm.analisar(seis)
check("J04 data repetida 6 vezes é aviso", r04["por_padrao"].get("J04") == 1
      and any(o["padrao"] == "J04" and "6× 13/08/2026" in o["contexto"] for o in r04["ocorrencias"]))
check("J04 cinco vezes não dispara", "J04" not in jm.analisar(seis[:5])["por_padrao"])
check("J04 ignorar_ancoras tira da conta", "J04" not in jm.analisar(
    seis, ignorar_ancoras=["13/08/2026"])["por_padrao"])
check("J04 art. 1.022 e art. 1.010 são dispositivos distintos", "J04" not in jm.analisar(
    ["art. 1.022 do CPC"] * 3 + ["art. 1.010 do CPC"] * 3)["por_padrao"])
check("J04 número CNJ não é conta", "J04" not in jm.analisar(
    ["Autos nº 0001062-55.2025.5.08.0130."] * 7)["por_padrao"])

# ── VEREDITO ──────────────────────────────────────────────────────────────────────────
check("veredito limpo", jm.analisar(["O réu foi citado em 12/03/2026 e não contestou."])["veredito"] == "limpo")
check("veredito aviso", jm.analisar(["A cláusula se apresenta como abusiva."])["veredito"] == "aviso")
check("veredito erro", jm.analisar(["Não há documento novo — os fatos são os da inicial."])["veredito"] == "erro")
check("excluir J01 deixa passar risca", jm.analisar(
    ["Não há documento novo — os fatos são os da inicial."], excluir={"J01"})["veredito"] == "limpo")
check("palavras contadas", jm.analisar(["um dois três", "quatro"])["palavras"] == 4)

# ── corrigir_seguro ───────────────────────────────────────────────────────────────────
txt, n = jm.corrigir_seguro("Ele disse “o prazo venceu” e ‘saiu’ -- sem aviso --- ontem.")
check("corrigir_seguro: aspas retas", txt.startswith('Ele disse "o prazo venceu" e \'saiu\''))
check("corrigir_seguro: hífen duplo vira UM travessão", txt.count("—") == 2 and "--" not in txt)
check("corrigir_seguro: conta o que fez", n == {"aspas": 4, "hifen_duplo": 2, "ocultos": 0})
check("corrigir_seguro: régua fica", jm.corrigir_seguro("----")[0] == "----")
check("corrigir_seguro: hífen simples fica", jm.corrigir_seguro("decisão-surpresa")[0] == "decisão-surpresa")

# ── paragrafos_prosa_markdown ─────────────────────────────────────────────────────────
md = "\n".join([
    "---", "titulo: Razões — rascunho", "---", "",
    "# DOS FATOS", "",
    "A apelada sabia — e nada fez.", "",
    "> A cláusula diz que o risco — todo ele — é do aderente.", "",
    "::: citacao", "Texto transcrito — com travessão da fonte.", ":::", "",
    "::: {.ementa}", "Ementa com travessão — da fonte.", ":::", "",
    "::: destaque", "Prosa dentro do quadro: é autoral.", ":::", "",
    "```", "codigo — com travessão", "```", "",
    "| coluna — a | coluna b |", "",
    "*Parágrafo inteiro em itálico — transcrição.*", "",
    "Último parágrafo.",
])
paras, tit = jm.paragrafos_prosa_markdown(md)
check("md: frontmatter excluído", not any("rascunho" in p for p in paras))
check("md: título entra e é marcado", "DOS FATOS" in paras and paras.index("DOS FATOS") in tit)
check("md: prosa entra", "A apelada sabia — e nada fez." in paras)
check("md: citação com > é transcrição", not any("aderente" in p for p in paras))
check("md: bloco ::: de citação e de ementa excluídos", not any("fonte" in p for p in paras))
check("md: bloco ::: de outro nome é prosa", "Prosa dentro do quadro: é autoral." in paras)
check("md: bloco de código inteiro excluído", not any("codigo" in p for p in paras))
check("md: tabela excluída", not any("coluna" in p for p in paras))
check("md: itálico integral excluído", not any("itálico" in p for p in paras))
check("md: ordem preservada", paras[-1] == "Último parágrafo.")

# ── J09 EM ESCADA ─────────────────────────────────────────────────────────────────────
escada = jm.analisar(["Primeiramente, o contrato venceu em 13/08/2026.",
                      "Em segundo lugar, não houve notificação.",
                      "Por fim, a multa supera o débito."])
check("J09 escada de três parágrafos dispara", any(
    o["padrao"] == "J09" and o["trecho"] == "Primeiramente" for o in escada["ocorrencias"]))
check("J09 escada de dois parágrafos não dispara", "J09" not in jm.analisar(
    ["Primeiramente, o contrato venceu.", "Por fim, a multa supera o débito."])["por_padrao"])
check("J09 escada em itens de lista não dispara", "J09" not in jm.analisar(
    ["a) primeiramente, a citação;", "b) em segundo lugar, a perícia;",
     "c) por fim, a procedência."])["por_padrao"])
check("J09 'por fim' no meio do parágrafo não conta", "J09" not in jm.analisar(
    ["Primeiramente, o contrato venceu.", "Em segundo lugar, não houve notificação.",
     "A multa, por fim, supera o débito."])["por_padrao"])

# ── J16 ADJETIVO NO LUGAR DA FONTE ────────────────────────────────────────────────────
check("J16 renomado doutrinador sem nome", "J16" in ids(
    "Como ensina renomado doutrinador, o prazo é decadencial."))
check("J16 brilhante decisão sem fonte", "J16" in ids(
    "A brilhante decisão reconheceu o direito do autor."))
check("J16 adjetivo com fonte na frase não dispara", "J16" not in ids(
    "A brilhante decisão do STJ no REsp 1.234.567 reconheceu o direito."))
check("J16 'fórmula consagrada' não dispara", "J16" not in ids(
    "A fórmula consagrada fecha a peça."))

# ── corrigir_seguro SÓ NA PROSA AUTORAL ───────────────────────────────────────
for nome_c, intacto in (
        ("transcrição", "> “lei” -- texto\nque continua -- aqui"),
        ("bloco de ementa", "::: ementa\n“X” -- Y\n:::"),
        ("itálico integral", "*“X” -- Y*"),
        ("itálico em duas linhas", "*“X” -- Y\ne “Z” -- W*"),
        ("tabela", "| A | B |\n|---|---|\n| “x” | -- |"),
        ("tabela sem barra externa", "A | B\n---|---"),
        ("bloco de código", "```\ncmd --json “x”\n```"),
        ("código na linha", "Rode `cmd --json` agora."),
        ("endereço", "Veja https://x.com/a--b agora."),
        ("alvo de link", "Veja [o texto](docs/a--b.md)."),
        ("comentário HTML", "<!-- nota “x” -->"),
        ("comentário HTML em linhas", "<!--\nnota “x” -- y\n-->"),
        ("metadados YAML", "---\ntitle: “X” -- Y\n---\n")):
    check(f"corrigir_seguro: {nome_c} fica", jm.corrigir_seguro(intacto) == (
        intacto, {"aspas": 0, "hifen_duplo": 0, "ocultos": 0}))
check("corrigir_seguro: prosa depois da transcrição muda", jm.corrigir_seguro(
    "> “lei” -- x\n\nO réu “pagou” -- tarde.")[0] == "> “lei” -- x\n\nO réu \"pagou\" — tarde.")
check("corrigir_seguro: hífen duplo entre aspas é da fonte", jm.corrigir_seguro(
    "Diz a cláusula: “prazo -- certo”.")[0] == 'Diz a cláusula: "prazo -- certo".')
check("corrigir_seguro: ênfase no início da linha não trava a correção", jm.corrigir_seguro(
    "*Data venia*, o réu “pagou”.\nE “saiu”.")[0] == '*Data venia*, o réu "pagou".\nE "saiu".')
check("J01 hífen duplo de endereço não dispara", "J01" not in ids("Veja https://x.com/a--b agora."))

# ── GRAVIDADE DO J23 E DO J03 ─────────────────────────────────────────────────
def sev(pid, t):
    return [o["severidade"] for o in jm.analisar([t])["ocorrencias"] if o["padrao"] == pid]
check("J23 conforme solicitado é erro", sev("J23", "Conforme solicitado, segue a minuta.") == ["erro"])
check("J23 conforme solicitado pelo usuário é erro",
      sev("J23", "Conforme solicitado pelo usuário, a minuta foi revista.") == ["erro"])
check("J23 conforme solicitado pelo juízo não dispara",
      sev("J23", "Conforme solicitado pelo juízo, junta-se o documento.") == [])
check("J23 segue abaixo é aviso", sev("J23", "Segue abaixo o quadro de pagamentos.") == ["aviso"])
check("J03 não é X, é Y é aviso", sev("J03", "Não é caso fortuito, é mora.") == ["aviso"])
check("J03 não é só X, é Y é erro", sev("J03", "Não é só um atraso, é fraude.") == ["erro"])

# ── LINHA QUEBRADA E TRANSCRIÇÃO NA ANÁLISE ───────────────────────────────────
def ids_md(fonte):
    cont = set()
    ps, ts = jm.paragrafos_prosa_markdown(fonte, continuacoes=cont)
    return set(jm.analisar(ps, titulos=ts, continua=cont)["por_padrao"])
_35 = " ".join(["palavra"] * 35)
for pid, fonte in (
        ("J03", "Não se trata apenas de atraso,\nmas de má-fé."),
        ("J06", "No mais, cumpre\nesclarecer que pagou."),
        ("J34", f"{_35}\n{_35}."),
        ("P01", "O contra-\nto foi assinado."),
        ("J03", "- Não se trata apenas de atraso,\n  mas de má-fé.")):
    check(f"linha quebrada: {pid} dispara ({fonte[:20]!r})", pid in ids_md(fonte))
check("linha quebrada: linhas com ponto final não se juntam", len(jm.paragrafos_prosa_markdown(
    "O réu pagou em abril.\nO autor recebeu em maio.\n")[0]) == 2)
check("linha quebrada: título sem marcação não se junta", jm.paragrafos_prosa_markdown(
    "DOS FATOS\nO réu foi citado.\nDa Mora\nO réu não pagou.\n")[0] == [
    "DOS FATOS", "O réu foi citado.", "Da Mora", "O réu não pagou."])
check("linha quebrada: rótulos não se juntam", len(jm.paragrafos_prosa_markdown(
    "Autor: João da Silva\nRéu: Banco S.A.\n")[0]) == 2)
check("linha quebrada: linhas vazias separam", len(jm.paragrafos_prosa_markdown(
    "O réu pagou\n\nem abril.\n")[0]) == 2)
for nome_t, fonte in (
        ("aspas retas", 'Decidiu o juízo: "não se trata apenas de atraso, mas de má-fé — robusta".'),
        ("aspas curvas em linhas", "Diz o laudo: “cumpre esclarecer\nque resta evidente — a culpa”."),
        ("itálico em duas linhas", "*Ementa — robusta\nprova — cediça*"),
        ("citação que continua sem >", "> Ementa\nprova — robusta"),
        ("cerca com til", "~~~\na — b\n~~~"),
        ("código na linha", "Rode `a -- b` agora."),
        ("comentário HTML", "<!-- nota — robusta -->"),
        ("comentário HTML em linhas", "<!--\nnota — robusta\n-->"),
        ("régua em bloco de código", "```\n---\n```")):
    check(f"transcrição fora da análise: {nome_t}", not ids_md(fonte) - {"J21"})
check("aspas: ênfase curta continua analisada", "J12" in ids('O réu fala em "prova robusta".'))
check("aspas: a prosa em volta continua analisada", "J01" in ids(
    'O juízo disse "a prova é dos autos" — e errou.'))
check("aspas: prosa entre duas citações continua analisada", "J12" in ids(
    'Diz "a prova é dos autos" e é robusta a tese de que "o réu pagou a dívida".'))
check("aspas: aspa sem par não esconde a prosa", "J12" in ids(
    'O réu disse "pagou. A prova robusta está nos autos.'))
check("aspas: pendência entre colchetes continua visível", "J23" in ids(
    'Decidiu o STJ: "[ementa do julgado a inserir aqui]".'))
check("aspas: J16 vê a fonte dentro da citação", "J16" not in ids(
    'A jurisprudência é pacífica: "a mora é do banco (REsp 1.234, STJ)".'))
check("aspas: palavras da citação entram no total", jm.analisar(
    ['Disse "o réu pagou a dívida".'])["palavras"] == 6)
check("comentário sem fecho não esconde o texto", "J12" in ids_md("<!-- nota\n\nA prova é robusta."))
check("itálico sem fecho não esconde o texto", "J12" in ids_md("*nota\na prova é robusta."))
check("duas ênfases na linha não são transcrição", "J12" in ids_md(
    "*Data venia*, a prova é robusta, e *assim*"))

# ── P03 CARACTERE OCULTO ──────────────────────────────────────────────────────
for nome_o, ch in (("espaço de largura zero", "\u200b"), ("hífen oculto", "\u00ad"),
                   ("marca de direção", "\u202e"), ("etiqueta Unicode", "\U000e0041"),
                   ("juntor solto", "\u200d")):
    sujo = f"A ré pagou a par{ch}cela de abril."
    check(f"P03 {nome_o} dispara", "P03" in ids(sujo))
    check(f"P03 {nome_o} sai na correção segura",
          jm.corrigir_seguro(sujo)[0] == "A ré pagou a parcela de abril.")
check("P03 espaço que não quebra linha não dispara", "P03" not in ids("O art.\u00a05º da CF."))
check("P03 espaço que não quebra linha fica na correção",
      jm.corrigir_seguro("O art.\u00a05º da CF.")[0] == "O art.\u00a05º da CF.")
emoji = "Reunião \U0001f468\u200d\U0001f4bb às 10h."
check("P03 emoji composto não dispara", "P03" not in ids(emoji))
check("P03 emoji composto fica na correção", jm.corrigir_seguro(emoji)[0] == emoji)
partida = "O contra\u00ad to foi assinado."
check("P03 hífen oculto antes de espaço dispara", "P03" in ids(partida))
check("P03 hífen oculto antes de espaço não é apagado", jm.corrigir_seguro(partida)[0] == partida)
check("P03 não esconde expressão vigiada", "J12" in ids("Des\u00adtarte, o réu foi citado."))
check("P03 uma ocorrência por parágrafo, com contagem", [
    o["trecho"] for o in jm.analisar(["a\u200bb\u200bc"])["ocorrencias"]
    if o["padrao"] == "P03"] == ["2× U+200B"])
check("P03 pode ser excluído", "P03" not in jm.analisar(
    ["par\u200bcela"], excluir={"P03"})["por_padrao"])

# ── J03 EM AVISO, J05 E J13 TRADUZIDOS DO INGLÊS ──────────────────────────────
def sev_j03(t):
    return [o["severidade"] for o in jm.analisar([t])["ocorrencias"] if o["padrao"] == "J03"]
for frase in ("Não se trata apenas de cobrança indevida. Trata-se de prática abusiva.",
              "Não é só um atraso. É descumprimento.",
              "Não se trata de mero erro. Trata-se de fraude.",
              "Isso não significa renúncia. Significa tolerância.",
              "Mais do que uma cobrança indevida, é uma prática abusiva."):
    check(f"J03 aviso: {frase[:32]}", sev_j03(frase) == ["aviso"])
for frase in ("O réu não é locatário. É comodatário.",
              "O autor pagou mais do que devia, e é credor da diferença.",
              "Não se trata de matéria de fato. O recurso deve ser conhecido."):
    check(f"J03 não dispara: {frase[:32]}", sev_j03(frase) == [])
check("J05 no coração da controvérsia", "J05" in ids(
    "No coração da controvérsia está a cláusula 5ª."))
check("J05 coração em sentido próprio não dispara", "J05" not in ids(
    "A lesão no coração do paciente consta do laudo. O imóvel fica no coração da cidade."))
check("J13 navegar pelo cenário", "J13" in ids("É preciso navegar pelo cenário normativo."))
check("J13 virada de jogo", "J13" in ids("A decisão foi uma virada de jogo."))
check("J13 navegar em sentido próprio não dispara", "J13" not in ids(
    "A embarcação deixou de navegar pelo rio em 2024."))

# ── V01 VETOS PESSOAIS ────────────────────────────────────────────────────────────────
vetos = ["outrossim", "por conseguinte", "data venia"]
def ids_v(texto):
    return [o for o in jm.analisar([texto], vetos=vetos)["ocorrencias"] if o["padrao"] == "V01"]
check("V01 veto de uma palavra", len(ids_v("Outrossim, o réu foi citado.")) == 1)
check("V01 veto de várias palavras com espaço irregular",
      len(ids_v("Por   conseguinte, a ação procede.")) == 1)
check("V01 veto conta cada ocorrência", len(ids_v(
    "Outrossim, o réu foi citado. Outrossim, não contestou.")) == 2)
check("V01 veto é erro", ids_v("Outrossim, o réu foi citado.")[0]["severidade"] == "erro")
check("V01 não casa dentro de outra palavra", ids_v(
    "Os demais pedidos e a conseguinte perda.") == [] and jm.analisar(
    ["Os demais pedidos seguem."], vetos=["ademais"])["por_padrao"].get("V01") is None)
check("V01 sem vetos não dispara", "V01" not in ids("Outrossim, o réu foi citado."))
check("V01 pode ser excluído", "V01" not in jm.analisar(
    ["Outrossim, o réu foi citado."], vetos=vetos, excluir={"V01"})["por_padrao"])
paras_v, _ = jm.paragrafos_prosa_markdown("> Outrossim, disse o acórdão.\n\nO réu foi citado.\n")
check("V01 transcrição não dispara", "V01" not in jm.analisar(paras_v, vetos=vetos)["por_padrao"])
with tempfile.TemporaryDirectory() as d:
    arq_v = os.path.join(d, "vetos.txt")
    with open(arq_v, "w", encoding="utf-8") as f:
        f.write("# expressões que não uso\noutrossim\n\n  Por conseguinte  \nOUTROSSIM\n")
    check("V01 carregar_vetos ignora comentário, vazio e repetição",
          jm.carregar_vetos(arq_v) == ["outrossim", "Por conseguinte"])

# ── CLI ───────────────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as d:
    arq = os.path.join(d, "peca.md")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("# DOS FATOS\n\nNão há documento novo — os fatos são os da inicial.\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = jm.main([arq])
    check("CLI: exit 1 em erro", rc == 1)
    check("CLI: saída nomeia o padrão", "J01" in buf.getvalue())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = jm.main([arq, "--json"])
    dados = json.loads(buf.getvalue())
    check("CLI --json: estrutura", dados["veredito"] == "erro" and dados["por_padrao"]["J01"] == 1)
    with open(arq, "w", encoding="utf-8") as f:
        f.write("Ele disse “sim”.\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = jm.main([arq, "--corrigir-seguro"])
    with open(arq, encoding="utf-8") as f:
        check("CLI --corrigir-seguro reescreve o arquivo", f.read() == 'Ele disse "sim".\n')
    check("CLI: limpo sai 0", rc == 0)
    vet = os.path.join(d, "vetos.txt")
    with open(vet, "w", encoding="utf-8") as f:
        f.write("outrossim\n")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("Outrossim, o réu foi citado.\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = jm.main([arq, "--vetos", vet])
    check("CLI --vetos acusa V01 e sai 1", rc == 1 and "V01" in buf.getvalue())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = jm.main([arq])
    with open(vet, "w", encoding="utf-8-sig") as f:
        f.write("outrossim\n")
    check("vetos gravados com BOM são lidos", jm.carregar_vetos(vet) == ["outrossim"])
    with open(arq, "w", encoding="utf-8-sig") as f:
        f.write("O réu foi citado.\n")
    with contextlib.redirect_stdout(io.StringIO()):
        check("CLI: BOM no início do arquivo não é P03", jm.main([arq]) == 0)
    check("CLI sem --vetos não acusa V01", rc == 0 and "V01" not in buf.getvalue())

# ── LEITURA DO WORD (.docx) ───────────────────────────────────────────────────
import zipfile

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_ESTILOS = """
<w:docDefaults><w:rPrDefault><w:rPr/></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="T1"><w:name w:val="heading 1"/></w:style>
<w:style w:type="paragraph" w:styleId="S1"><w:name w:val="toc 1"/></w:style>
<w:style w:type="paragraph" w:styleId="Cit"><w:name w:val="Citação Longa"/></w:style>
<w:style w:type="paragraph" w:styleId="Emb"><w:name w:val="Bloco"/><w:basedOn w:val="Cit"/></w:style>
<w:style w:type="paragraph" w:styleId="Rec"><w:name w:val="Recuado"/>
<w:pPr><w:ind w:left="2268"/></w:pPr></w:style>
<w:style w:type="character" w:styleId="Enf"><w:name w:val="Destaque"/><w:rPr><w:i/></w:rPr></w:style>"""


def _p(texto, ppr="", rpr=""):
    return (f'<w:p><w:pPr>{ppr}</w:pPr><w:r><w:rPr>{rpr}</w:rPr>'
            f'<w:t xml:space="preserve">{texto}</w:t></w:r></w:p>')


def _docx(caminho, corpo, estilos=_ESTILOS, antes=""):
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("word/document.xml",
                   f'{antes}<w:document xmlns:w="{_W}"><w:body>{corpo}</w:body></w:document>')
        z.writestr("word/styles.xml", f'<w:styles xmlns:w="{_W}">{estilos}</w:styles>')


def _cli(*args):
    """(código de saída, saída, erro) da linha de comando."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = jm.main(list(args))
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


CORPO = "O réu recebeu a notificação em abril e não pagou a parcela vencida do contrato."
FONTE = "A mora é robusta e resta evidente segundo o acórdão transcrito."
with tempfile.TemporaryDirectory() as d:
    arq = os.path.join(d, "peca.docx")

    def ler(corpo):
        _docx(arq, corpo)
        return jm.paragrafos_docx(arq)
    r = ler(_p("Dos Fatos", '<w:pStyle w:val="T1"/>') + _p(CORPO))
    check("docx: título e corpo", r["paragrafos"] == ["Dos Fatos", CORPO] and r["titulos"] == {0})
    for motivo, par in (
            ("estilo", _p(FONTE, '<w:pStyle w:val="Cit"/>')),
            ("estilo", _p(FONTE, '<w:pStyle w:val="Emb"/>')),
            ("recuo", _p(FONTE, '<w:ind w:left="2268"/>')),
            ("recuo", _p(FONTE, '<w:ind w:start="2268"/>')),
            ("recuo", _p(FONTE, '<w:pStyle w:val="Rec"/>')),
            ("itálico", _p(FONTE, rpr="<w:i/>")),
            ("itálico", _p(FONTE, rpr='<w:rStyle w:val="Enf"/>'))):
        r = ler(_p(CORPO) + par)
        check(f"docx: citação por {motivo} fica fora", r["paragrafos"] == [CORPO]
              and [c["motivo"] for c in r["citacoes"]] == [motivo])
    for nome_d, par in (
            ("recuo só da primeira linha", _p(FONTE, '<w:ind w:firstLine="2268"/>')),
            ("recuo pequeno", _p(FONTE, '<w:ind w:left="567"/>')),
            ("estilo recuado com recuo zerado",
             _p(FONTE, '<w:pStyle w:val="Rec"/><w:ind w:left="0"/>')),
            ("itálico desligado", _p(FONTE, rpr='<w:i w:val="0"/>')),
            ("item digitado com recuo", _p("a) " + FONTE, '<w:ind w:left="2268"/>')),
            ("item de lista do Word com recuo", _p(
                FONTE, '<w:numPr><w:numId w:val="3"/></w:numPr><w:ind w:left="2268"/>'))):
        r = ler(_p(CORPO) + par)
        check(f"docx: {nome_d} não é citação", len(r["paragrafos"]) == 2 and not r["citacoes"])
    r = ler(_p(CORPO, '<w:ind w:left="2268"/>') * 3 + _p(FONTE, '<w:ind w:left="4536"/>'))
    check("docx: corpo todo recuado não vira citação", r["paragrafos"] == [CORPO] * 3
          and [c["motivo"] for c in r["citacoes"]] == ["recuo"])
    r = ler(_p(CORPO) + _p("[ementa do julgado a inserir]", '<w:ind w:left="2268"/>'))
    check("docx: pendência recuada continua visível", len(r["paragrafos"]) == 2)
    r = ler(f"<w:tbl><w:tr><w:tc>{_p(FONTE)}</w:tc></w:tr></w:tbl>" + _p(
        "Sumário 3", '<w:pStyle w:val="S1"/>') + _p("") + f"<w:sdt><w:sdtContent>{_p(CORPO)}"
        "</w:sdtContent></w:sdt>")
    check("docx: tabela, sumário e vazio ficam fora; controle de conteúdo entra",
          r["paragrafos"] == [CORPO] and r["tabelas"] == 1)
    r = ler('<w:p><w:r><w:t>O réu pa</w:t></w:r><w:r><w:t>gou</w:t><w:br/><w:t>a dí</w:t></w:r>'
            '<w:del><w:r><w:delText>apagado</w:delText></w:r></w:del>'
            '<w:ins><w:r><w:t>vida</w:t></w:r></w:ins>'
            '<w:r><w:t>, decisão</w:t><w:noBreakHyphen/><w:t>surpresa.</w:t></w:r></w:p>')
    check("docx: junta trechos, quebra e revisão",
          r["paragrafos"] == ["O réu pagou a dívida, decisão-surpresa."])
    _docx(arq, _p(CORPO) + _p("A prova é robusta, disse “sim” — e errou.") + _p(
        FONTE, '<w:ind w:left="2268"/>'))
    antes = open(arq, "rb").read()
    rc, out, _ = _cli(arq)
    check("docx: CLI acusa, sai 1 e lista a citação", rc == 1 and "J01" in out and "J12" in out
          and "[recuo] A mora é robusta" in out)
    check("docx: aspas curvas do Word não geram J21", "J21" not in out)
    rc, out, _ = _cli(arq, "--json")
    check("docx: --json traz o que ficou fora",
          json.loads(out)["fora_da_analise"]["citacoes"][0]["motivo"] == "recuo")
    rc, _, err = _cli(arq, "--corrigir-seguro")
    check("docx: --corrigir-seguro é recusado", rc == 2 and "não altera .docx" in err)
    check("docx: o arquivo não muda", open(arq, "rb").read() == antes)
    for nome_e, dados, msg in (
            (".doc antigo", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "salve como .docx"),
            ("PDF", b"%PDF-1.7", "não lê PDF"), (".docx vazio", b"", "vazio ou danificado"),
            (".docx truncado", b"PK\x03\x04lixo", "danificado")):
        with open(arq, "wb") as f:
            f.write(dados)
        rc, _, err = _cli(arq)
        check(f"arquivo recusado com aviso claro: {nome_e}", rc == 2 and msg in err)
    _docx(arq, _p(CORPO), antes='<!DOCTYPE x [<!ENTITY a "b">]>')
    rc, _, err = _cli(arq)
    check("docx: declaração de entidade é recusada", rc == 2 and "declaração" in err)
    with zipfile.ZipFile(arq, "w") as z:
        z.writestr("xl/workbook.xml", "<x/>")
    rc, _, err = _cli(arq)
    check("docx: zip que não é Word é recusado", rc == 2 and "não é um documento" in err)
    txt_latin = os.path.join(d, "peca.txt")
    with open(txt_latin, "wb") as f:
        f.write("O réu não pagou.".encode("latin-1"))
    rc, _, err = _cli(txt_latin)
    check("texto fora de UTF-8 é recusado com aviso", rc == 2 and "UTF-8" in err)

print(f"\n{passes} PASS · {len(falhas)} FAIL")
if falhas:
    print("Falharam:\n  - " + "\n  - ".join(falhas))
sys.exit(1 if falhas else 0)
