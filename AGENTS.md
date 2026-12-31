# Guia para agentes

Este arquivo explica como alterar o Jusmanizer sem quebrar o pacote nem o prompt.

## O que o repositório contém

O Jusmanizer é uma skill de agente escrita em Markdown, mais um detector determinístico em
Python puro. Não há etapa de build.

- `SKILL.md` é o produto e o núcleo do prompt, lido inteiro a cada uso. Traz o frontmatter
  portátil, a explicação de por que o texto de IA soa assim, o fluxo de trabalho, a revisão de
  língua e os 34 padrões em oito grupos, ordenados por força, cada um com o que observar e a
  regra.
- `referencias/exemplos.md` traz o antes e depois de cada padrão, pelo mesmo número. É lido sob
  demanda: o fluxo manda ver os exemplos dos padrões marcados.
- `README.md` é para o advogado: o problema, antes e depois, o que a ferramenta nunca faz, uso
  diário, instalação passo a passo, as 34 regras em linguagem forense, licença e
  responsabilidade. Sem jargão técnico no corpo.
- `scripts/jusmanizer.py` é o detector (stdlib pura) e a CLI. `scripts/test_jusmanizer.py`
  são os testes standalone (`N PASS · M FAIL`, exit code).
- `scripts/validate-package.py` confere a paridade do pacote.
- `.claude-plugin/plugin.json` e `marketplace.json` descrevem o plugin do Claude Code;
  `.cursor-plugin/plugin.json`, o do Cursor (sem `skills`, para carregar o SKILL.md da raiz).
- `package.json` faz do repositório um pacote do pi: `pi.skills` aponta para a raiz, e o pi
  carrega o SKILL.md de lá. Ele não leva `version`, porque o pi instala pelo git.
- `agents/openai.yaml` traz nome, descrição curta e prompt padrão para agentes compatíveis
  com OpenAI.

## Regras para mudanças

- **Padrões.** Numerados de J01 em diante sem lacuna. J01 a J26 vão do mais forte ao mais
  fraco; J27 a J32 são as regras próprias do texto jurídico; J33 é o leitor errado; J34 é a clareza para quem lê com pressa. Número
  publicado não muda, porque quem usa o catálogo cita os padrões pelo número; padrão novo
  entra no fim. Um tell novo só ganha padrão quando nenhum existente já
  o implica; prefira dobrar num existente. Cada expressão vigiada mora num padrão só. Se
  acrescentar ou remover, atualize a lista do README, as contagens do README e do site
  (`docs/index.html`, `docs/assets/app.js`, `scripts/build-site.py`), regere a capa do README
  e a imagem de compartilhamento (`python scripts/render-capa.py`, que fotografa
  `docs/capa.html` com o mesmo CSS do site), o `PADROES` do detector (só os "det.") e toda referência `Jnn`. O
  validador deriva a contagem dos títulos e reprova referência a padrão inexistente.
- **Versão.** Igual em quatro lugares: `metadata.version` do SKILL.md, `version` dos dois
  `plugin.json` (`.claude-plugin` e `.cursor-plugin`) e `VERSAO` do `jusmanizer.py`. O README é escrito para o advogado, sem versão nem histórico;
  mudanças de comportamento ficam registradas na mensagem de commit e na tag. Não acrescente `version` de nível superior ao frontmatter.
- **Tag e release.** Não crie tag nem release à mão. Quando a versão nova chega ao `main`, o
  workflow `.github/workflows/tag.yml` roda os testes e o validador, cria a tag `v<versão>` no
  commit do merge e publica o release. O que já existe fica como está. Para refazer, rode o
  workflow pela aba Actions (Run workflow).
- **Notas do release.** Junto com a versão nova, reescreva `.github/release-notes.md` para o
  advogado: "## O que mudou" em itens curtos e "## Instalar". A primeira linha deve ser
  `<!-- versão: X.Y.Z -->` com a versão nova. O validador reprova a versão nova sem notas
  novas.
- **Verificação do PR.** `.github/workflows/check.yml` roda em cada PR os testes do detector, o
  validador, o build do site, os testes do site, `npx skills add . --list` e
  `claude plugin validate .`. O PR só vai para o merge com ela verde. As versões das duas
  ferramentas de npm ficam fixas no `env` do workflow; o Dependabot não as atualiza.
- **Dependabot.** `.github/dependabot.yml` abre um PR por mês quando sai versão nova de uma
  Action dos workflows. As Actions ficam fixadas por SHA, com a versão em comentário.
- **Descrição.** Os manifestos de plugin usam a primeira frase da descrição do SKILL.md.
- **Tamanho.** O SKILL.md é lido inteiro a cada uso. O validador limita a 6.000 palavras e
  `referencias/exemplos.md` a 4.000; mudança que acrescenta palavras precisa merecê-las.
- **Onde cada coisa mora.** Regra, lista do que observar e exceção ficam no SKILL.md. Antes,
  depois e caso que fica vão para `referencias/exemplos.md`, sob `## Jnn Nome` com o mesmo nome
  do padrão. O validador reprova antes e depois no SKILL.md. Arquivo novo de referência entra
  no `PACKAGE_FILES` de `scripts/build-site.py`, para ir no ZIP. O SKILL.md avulso do site é
  gerado pelo build com os exemplos no fim, num arquivo só; não o edite à mão.
- **Exemplos.** O "Depois" de cada exemplo só usa fato, data, documento e dispositivo que já
  estavam no "Antes". Exemplo que inventa ensina o modelo a inventar.
- **Risca na prosa.** O SKILL.md e os exemplos não podem ter travessão nem meia-risca fora de linha de
  exemplo (`>`), de tabela ou de trecho em código. O validador reprova.
- **Revisão de língua.** O detector marca com P (P01, P02, P03) só o erro de língua sem ambiguidade; esses códigos não são padrões do catálogo e não ganham número J. Concordância e regência ficam com o redator.
- **Vetos pessoais.** O detector marca com V01 a expressão que o advogado lista no arquivo passado por `--vetos`. V01 não é padrão do catálogo e não ganha número J. A busca casa a expressão inteira, sem diferenciar maiúscula; a transcrição fica de fora como nos demais padrões.
- **Detector.** Todo padrão detectado tem teste positivo e teste negativo (o caso legítimo que
  NÃO deve disparar). Hífen ortográfico, intervalo numérico, fórmula forense antes de
  dois-pontos e transcrição são os falsos positivos que mais custam em peça; mantenha os
  testes deles.
- **Correção segura.** `--corrigir-seguro` só muda a prosa autoral. Transcrição, tabela, código,
  metadados YAML, comentário HTML e endereço ficam como estão, e cada um tem teste. Na dúvida, a
  linha fica.
- **Mesma regra na análise.** A análise e a correção usam `_linhas_autorais` para separar a prosa
  do advogado. Trecho entre aspas com quatro palavras ou mais é transcrição; até três, é ênfase
  e continua analisado. A linha quebrada no meio do período se junta à de baixo.
- **Leitura do Word.** O detector lê `.docx` com a stdlib e nunca o grava. Citação é o parágrafo
  com estilo de citação, todo em itálico ou com recuo 2 cm maior que o do corpo. O que ficou fora
  aparece no relatório e no JSON (`fora_da_analise`). J21 não vale no `.docx`, porque o Word curva
  as aspas sozinho.
- **Teste cego de alarme falso.** Rode-o ao criar padrão detectado ou ao ampliar uma regex. O
  roteiro está em "Teste cego de alarme falso", abaixo.
- **Independência.** O Jusmanizer é projeto próprio e não cita nem descreve outro produto,
  plugin ou cliente: nem em arquivo, nem em comentário, nem em mensagem de commit, tag ou
  release. Calibração vem descrita pelo número medido, não pela origem do texto.
- **Fonte da adaptação.** A exceção à regra acima é a fonte do catálogo: o humanizer
  (`blader/humanizer`) e o guia "Signs of AI writing" da Wikipedia. Eles devem ficar
  creditados em "Fontes" do SKILL.md, no README e no site. Ao conferir mudanças novas do
  humanizer, atualize o "conferida até" do SKILL.md. Regra herdada que contraria o texto
  jurídico não entra; o exemplo é a 4.0.0, que passou a permitir acrescentar fato, contra o
  J31.
- **Próxima conferência da fonte.** A última foi até o commit `772ddef` do humanizer (5.0.2),
  de 20/12/2026. A 5.0.1 e a 5.0.2 só mudaram prosa e exemplos, sem regra nova para trazer. Clone o repositório e leia o que veio depois, com
  `git log 772ddef..HEAD -- SKILL.md scripts/` e o `CHANGELOG.md`. Para cada mudança,
  diga se já está coberta, se entra adaptada ao texto jurídico ou se não serve. Depois troque
  aqui o commit e a data, e no SKILL.md o "conferida até".
- **Antes de publicar:** `python scripts/test_jusmanizer.py`, `python scripts/validate-package.py`,
  `npx skills add . --list` e `claude plugin validate .`.

## Teste cego de alarme falso

Mede quantas vezes o detector acusa trecho que um advogado manteria. Alarme falso é a marcação
em trecho legítimo. O teste é manual e não entra no CI, porque depende de peças reais.

1. **Separe as peças.** Use peças reais, escritas por pessoa e já protocoladas, de tipos
   diferentes (inicial, contestação, recurso), com 10.000 palavras ou mais no total. Prefira as
   protocoladas antes de 30/11/2022, data em que o ChatGPT foi lançado. Não use peça que serviu
   para escrever ou ajustar a regra.
2. **Proteja o sigilo.** Tire nome, CPF, endereço e número de processo. As peças, os trechos e
   as respostas ficam fora do repositório e nunca entram em commit, issue ou PR.
3. **Prepare o texto.** O `.docx` entra direto. Confira a lista de citações do relatório e a
   transcrição que ficou na análise; se o reconhecimento errar, converta a peça para markdown e
   ponha `>` em toda transcrição. Sem isso, o detector mede a escrita do tribunal, não a do
   advogado.
4. **Rode o detector.** Use `python scripts/jusmanizer.py peca.docx --json` em cada peça, sem
   mudar a regra até o fim do teste. Guarde `ocorrencias` e `palavras`.
5. **Monte a lista cega.** Junte os trechos acusados com igual número de trechos não acusados
   das mesmas peças, cada um com o parágrafo inteiro. Embaralhe e tire o código do padrão, a
   severidade e qualquer sinal de qual trecho foi acusado. Guarde o gabarito à parte.
6. **Peça o julgamento.** Quem julga deve ser advogado e não ter escrito a regra. Para cada
   trecho, a pergunta é uma só: "Você mudaria a redação deste trecho? O quê?".
7. **Abra o gabarito e conte.** É alarme falso o trecho acusado que o advogado manteria, ou em
   que mudaria outra coisa. Anote por padrão: marcações, alarmes falsos e alarmes falsos por mil
   palavras. O trecho não acusado que ele mudaria indica o que o detector deixa passar; anote à
   parte.
8. **Corrija a regra.** Alarme falso que se repete pede regex mais estreita ou exceção. Se a
   forma não distingue o caso legítimo, baixe a severidade de erro para aviso ou tire o padrão do
   detector e deixe-o só no SKILL.md. Cada correção leva um teste negativo com frase inventada,
   nunca com trecho da peça.
9. **Registre o número.** Atualize "CALIBRAÇÃO" no início de `scripts/jusmanizer.py` com a data,
   o total de palavras e a contagem por padrão. Depois de corrigir a regra, meça de novo em
   peças que não entraram neste teste.

Poucas marcações não provam nada: com menos de dez num padrão, registre a contagem e não
calcule porcentagem.

## Estilo de escrita

Linguagem simples em comentário, prompt, documentação, mensagem de validação e relatório.

- Comece pelo ponto principal.
- Palavra comum e voz ativa.
- Frase e parágrafo curtos.
- Um termo para a mesma coisa.
- "Deve" para requisito.
- Nada de travessão; vírgula, ponto, dois-pontos antes de lista.
- Mantenha identificadores exatos, comandos, caminhos, campos, citações, expressões vigiadas
  e exemplos que carregam comportamento.

## Orientação Web consultiva

Ao alterar as superfícies web descritas em [docs/modern-web-guidance.md](docs/modern-web-guidance.md), consulte o guia oficial e use Baseline Widely Available como alvo inicial. A adoção não muda o núcleo do produto, não instala componentes globais, não autoriza publicação nem adiciona scanner obrigatório ao CI. Preserve todas as regras e testes existentes; registre o que foi verificado no navegador e o que ficou pendente.
