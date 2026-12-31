<!-- versão: 1.9.0 -->
## O que mudou

- **Leitura direta do Word.** O verificador agora lê `.docx`: `python scripts/jusmanizer.py peca.docx`. O arquivo é apenas lido, nunca alterado.
- **Citações à vista.** No Word, a citação é reconhecida pelo estilo, pelo itálico ou pelo recuo e fica fora da análise. O relatório lista esses parágrafos, para você conferir se algum era seu.
- **Avisos claros.** PDF, `.doc` antigo, arquivo com senha e texto fora de UTF-8 são recusados com a explicação do que fazer.

Tabelas, notas de rodapé, caixas de texto e cabeçalhos ficam fora da análise.

## Instalar

Veja o [README](https://github.com/brunoflma/jusmanizer#readme).
