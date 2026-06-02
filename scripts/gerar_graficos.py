from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
DADOS = BASE / "dados" / "resultados_execucoes.json"
FIGURAS = BASE / "figuras"
FIGURAS.mkdir(parents=True, exist_ok=True)


def carregar_resultados():
    with DADOS.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def salvar_barras(rotulos, valores, titulo, eixo_y, nome):
    plt.figure(figsize=(8, 4.8))
    x = range(len(rotulos))
    plt.bar(x, valores)
    plt.xticks(list(x), rotulos)
    plt.title(titulo)
    plt.ylabel(eixo_y)
    plt.tight_layout()
    plt.savefig(FIGURAS / nome, dpi=180)
    plt.close()


def salvar_linhas_por_algoritmo(resultados, campo, titulo, eixo_y, nome):
    por_algoritmo = defaultdict(list)
    for r in resultados:
        por_algoritmo[r["algorithm"]].append(r)

    plt.figure(figsize=(9, 4.8))
    for algoritmo, itens in sorted(por_algoritmo.items()):
        x = [int(r["run_id"]) for r in itens]
        y = [float(r[campo]) for r in itens]
        plt.plot(x, y, marker="o", label=algoritmo)
    plt.title(titulo)
    plt.xlabel("Execução")
    plt.ylabel(eixo_y)
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURAS / nome, dpi=180)
    plt.close()


def salvar_boxplot(resultados, campo, titulo, eixo_y, nome):
    grupos = defaultdict(list)
    for r in resultados:
        grupos[r["algorithm"]].append(float(r[campo]))
    rotulos = sorted(grupos.keys())
    dados = [grupos[r] for r in rotulos]
    plt.figure(figsize=(8, 4.8))
    plt.boxplot(dados, tick_labels=rotulos)
    plt.title(titulo)
    plt.ylabel(eixo_y)
    plt.tight_layout()
    plt.savefig(FIGURAS / nome, dpi=180)
    plt.close()


def salvar_fluxograma(nome, titulo, caixas, setas):
    plt.figure(figsize=(8, 8.8))
    ax = plt.gca()
    ax.axis("off")
    ax.set_title(titulo, fontsize=13, pad=18)

    posicoes = {}
    for ident, x, y, texto in caixas:
        posicoes[ident] = (x, y)
        ax.text(
            x,
            y,
            texto,
            ha="center",
            va="center",
            fontsize=9.5,
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "white", "edgecolor": "black"},
        )

    seta = {"arrowstyle": "->", "lw": 1.2}
    for origem, destino in setas:
        x1, y1 = posicoes[origem]
        x2, y2 = posicoes[destino]
        ax.annotate("", xy=(x2, y2 + 0.045 if y2 < y1 else y2 - 0.045), xytext=(x1, y1 - 0.045 if y2 < y1 else y1 + 0.045), arrowprops=seta)

    plt.tight_layout()
    plt.savefig(FIGURAS / nome, dpi=180)
    plt.close()


def gerar_fluxogramas():
    salvar_fluxograma(
        "fluxograma_geral.png",
        "Fluxograma geral da solução experimental",
        [
            ("inicio", 0.5, 0.92, "Início"),
            ("param", 0.5, 0.80, "Receber parâmetros\nno n8n ou CLI"),
            ("grasp", 0.28, 0.64, "Executar GRASP\n50 vezes"),
            ("ga", 0.72, 0.64, "Executar Algoritmo\nGenético 50 vezes"),
            ("dados", 0.5, 0.48, "Registrar resultados\nem CSV e JSON"),
            ("graficos", 0.5, 0.32, "Gerar gráficos e\nresumo estatístico"),
            ("relatorio", 0.5, 0.16, "Analisar e comparar\nos algoritmos"),
        ],
        [("inicio", "param"), ("param", "grasp"), ("param", "ga"), ("grasp", "dados"), ("ga", "dados"), ("dados", "graficos"), ("graficos", "relatorio")],
    )

    salvar_fluxograma(
        "fluxograma_grasp.png",
        "Fluxograma do GRASP",
        [
            ("inicio", 0.5, 0.94, "Início da execução"),
            ("best", 0.5, 0.82, "best <- vazio"),
            ("construcao", 0.5, 0.68, "Construção semi-gulosa:\navaliar candidatos e formar RCL"),
            ("escolha", 0.5, 0.54, "Escolher aleatoriamente\num item da RCL"),
            ("local", 0.5, 0.40, "Aplicar busca local\npor melhor vizinho"),
            ("atualiza", 0.5, 0.27, "Atualizar best se\nhouver melhoria"),
            ("parada", 0.5, 0.14, "Parar se h=0 ou\natingir max_iter"),
        ],
        [("inicio", "best"), ("best", "construcao"), ("construcao", "escolha"), ("escolha", "local"), ("local", "atualiza"), ("atualiza", "parada")],
    )

    salvar_fluxograma(
        "fluxograma_algoritmo_genetico.png",
        "Fluxograma do Algoritmo Genético",
        [
            ("inicio", 0.5, 0.94, "Início"),
            ("pop", 0.5, 0.82, "Gerar população inicial\n20 indivíduos binários"),
            ("fitness", 0.5, 0.70, "Decodificar cromossomos\ne calcular fitness"),
            ("selecao", 0.5, 0.58, "Selecionar pais\npor roleta"),
            ("crossover", 0.5, 0.46, "Cruzamento por\nponto de corte (80%)"),
            ("mutacao", 0.5, 0.34, "Mutação bit flip\n(3% por bit)"),
            ("sobreviventes", 0.5, 0.22, "Seleção elitista\nde sobreviventes"),
            ("parada", 0.5, 0.10, "Parar em h=0 ou\n1000 gerações"),
        ],
        [("inicio", "pop"), ("pop", "fitness"), ("fitness", "selecao"), ("selecao", "crossover"), ("crossover", "mutacao"), ("mutacao", "sobreviventes"), ("sobreviventes", "parada")],
    )


def main():
    dados = carregar_resultados()
    resultados = dados["results"]
    resumo = dados["summary"]
    algoritmos = sorted(resumo.keys())

    salvar_barras(
        algoritmos,
        [resumo[a]["mean_elapsed_ms"] for a in algoritmos],
        "Tempo médio de execução por algoritmo",
        "Tempo médio (ms)",
        "comparacao_tempo_medio.png",
    )
    salvar_barras(
        algoritmos,
        [resumo[a]["mean_iterations_or_generations"] for a in algoritmos],
        "Média de iterações/gerações até a parada",
        "Iterações ou gerações",
        "comparacao_iteracoes_geracoes.png",
    )
    salvar_barras(
        algoritmos,
        [100 * resumo[a]["success_rate"] for a in algoritmos],
        "Taxa de sucesso por algoritmo",
        "Sucesso (%)",
        "taxa_sucesso.png",
    )
    salvar_linhas_por_algoritmo(resultados, "final_h", "Fitness final por execução", "Conflitos finais h(s)", "fitness_final_por_execucao.png")
    salvar_linhas_por_algoritmo(resultados, "elapsed_ms", "Tempo por execução", "Tempo (ms)", "tempo_por_execucao.png")
    salvar_linhas_por_algoritmo(resultados, "iterations_or_generations", "Iterações/gerações por execução", "Quantidade", "iteracoes_geracoes_por_execucao.png")
    salvar_boxplot(resultados, "elapsed_ms", "Distribuição do tempo de execução", "Tempo (ms)", "boxplot_tempo.png")
    gerar_fluxogramas()


if __name__ == "__main__":
    main()
