# spgastos

Baixa e exibe a evolução anual dos gastos do **Estado de São Paulo** com **Saúde, Educação e Segurança Pública**.

- **Fonte:** API pública do SICONFI (Tesouro Nacional), RREO Anexo 02 (despesa por função), 6º bimestre = ano fechado.
- **Inflação:** IPCA (Banco Central, série SGS 433) para mostrar valores reais.

## Uso

```bash
python3 scripts/baixar_dados.py --inicio 2015
python3 -m http.server 8000   # abra http://localhost:8000
```

O workflow `.github/workflows/atualizar-dados.yml` roda todo mês e faz commit de `data/gastos.json` quando há dados novos.
Ative o GitHub Pages (branch principal, raiz) para ter o painel online.

## Limitações
- Função orçamentária ≠ mínimo constitucional: o valor de "Educação" aqui não é o mesmo que o índice de 25% (que tem regras próprias de cálculo).
- Os nomes de colunas do RREO mudaram ao longo dos anos; o script casa por texto. Se um ano sair "incompleto" no log, verifique os nomes das colunas daquele exercício.
