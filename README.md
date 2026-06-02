# Trabalho prático - Metaheurísticas no Problema das 8 Rainhas

Projeto desenvolvido para a disciplina de Inteligência Artificial, aplicando **GRASP** e **Algoritmo Genético** ao problema das 8 rainhas.

## Pré-requisitos

- Python 3.10 ou superior;
- `pip`;
- Node.js, npm e npx para executar o n8n;

Para instalar a dependência usada na geração dos gráficos:

```bash
pip install -r requirements.txt
```

## Executando os algoritmos manualmente

Na pasta principal do projeto:

```bash
cd trabalho_metaheuristica_8_rainhas
```

A forma mais simples é executar tudo com um único comando:

```bash
bash scripts/executar_tudo.sh
```

Esse comando executa os algoritmos com os parâmetros padrão do trabalho e também gera os gráficos.

Se quiser executar apenas os algoritmos, sem gerar os gráficos:

```bash
python3 src/metaheuristicas_8_rainhas.py
```

O script gera:

```text
dados/resultados_execucoes.csv
dados/resultados_execucoes.json
```

## Gerando os gráficos separadamente

Depois de gerar o JSON de resultados, execute:

```bash
python3 scripts/gerar_graficos.py
```

As figuras serão salvas em:

```text
figuras/
```

## Executando com n8n

Entre na pasta principal do projeto e inicie o n8n:

```bash
cd trabalho_metaheuristica_8_rainhas
NODES_EXCLUDE="[]" npx n8n
```

Acesse no navegador:

```text
http://localhost:5678
```

No n8n:

1. Crie ou abra um workflow.
2. Importe `n8n/workflow_metaheuristicas_8_rainhas.json`.
3. Execute o workflow usando **Execute workflow**.
4. Confira os arquivos gerados em `dados/` e `figuras/`.

O workflow possui os nós: Disparo Manual, Definir parâmetros, Montar comando, Executar algoritmos e Resumo final.

## Observação sobre o caminho do projeto

O workflow usa a pasta atual como raiz do projeto. Caso o n8n seja iniciado de outra pasta, defina a variável de ambiente `PROJETO_METAHEURISTICA`:

```bash
PROJETO_METAHEURISTICA="/caminho/para/trabalho_metaheuristica_8_rainhas" NODES_EXCLUDE="[]" npx n8n
```

