<!-- versão: 1.5.0 -->
## O que mudou

- **Texto humano fica como está.** Sem marca de texto de IA, a revisão devolve o texto sem mexer. Recado informal do advogado mantém abreviação, frase solta e firmeza.
- **Fecho que repete a conclusão.** O J04 passa a vigiar o "Em suma," e o "Em síntese," que só repetem o que o parágrafo já disse, e o detector acusa esse fecho. Relato da parte contrária e resumo de pedidos ficam.
- **"Me avise" simples sai do J23.** Saudação e "me avise" em recado ao cliente ficam; sai só o "me avise se precisar de mais alguma coisa" de assistente.
- **Exemplos em arquivo próprio.** O antes e depois de cada padrão foi para `referencias/exemplos.md`, lido sob demanda. O núcleo da skill ficou menor e com folga para as próximas versões.
- **Fonte creditada.** O humanizer e o guia "Signs of AI writing" da Wikipedia estão creditados no SKILL.md, no README e no site, e o NOTICE traz o aviso de licença MIT do humanizer. O catálogo está conferido até a 4.0.0 e as mudanças seguintes até 19/11/2026.
- **Download do site.** O ZIP leva a pasta `referencias`. O SKILL.md avulso vem num arquivo só, com os exemplos no fim.
- **Detector mais preciso em markdown.** Parágrafo com quebra simples de linha, listas com "•" e "(a)" e réguas horizontais são lidos sem falso positivo.
- **Manutenção.** A tag da versão passa a ser criada pelo próprio GitHub quando a versão chega ao `main`, e o Dependabot confere as Actions todo mês.

## Instalar

Veja o [README](https://github.com/brunoflma/jusmanizer#readme).
