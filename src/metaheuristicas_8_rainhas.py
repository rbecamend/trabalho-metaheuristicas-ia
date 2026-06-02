from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import time
from functools import lru_cache
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

N = 8
BITS_POR_GENE = 3
TAMANHO_CROMOSSOMO = N * BITS_POR_GENE
MAX_CONFLITOS = N * (N - 1) // 2

CAMPOS_CSV = [
    "run_id",
    "algorithm",
    "initial_state",
    "initial_state_1_indexed",
    "final_state",
    "final_state_1_indexed",
    "initial_h",
    "final_h",
    "fitness",
    "iterations_or_generations",
    "local_moves",
    "elapsed_ms",
    "success",
    "stop_reason",
    "parameters",
]


def estado_aleatorio() -> list[int]:
    return [random.randrange(N) for _ in range(N)]


def conflitos(estado: Sequence[int]) -> int:
    "conta conflitos em linhas e diagonais entre pares de rainhas."
    total = 0
    for c1 in range(N):
        for c2 in range(c1 + 1, N):
            mesma_linha = estado[c1] == estado[c2]
            mesma_diagonal = abs(estado[c1] - estado[c2]) == abs(c1 - c2)
            if mesma_linha or mesma_diagonal:
                total += 1
    return total


def fitness_por_conflitos(valor_h: int) -> float:
    "fitness usado para seleção por roleta no AG. quanto menor h, maior o fitness. foi adotado o inverso simples para manter todos os indivíduos com probabilidadepositiva de seleção e favorecer configurações com poucos conflitos."
    return 1.0 / (1 + valor_h)

def vizinhos(estado: Sequence[int]) -> Iterable[list[int]]:
    for coluna in range(N):
        for linha in range(N):
            if linha != estado[coluna]:
                novo = list(estado)
                novo[coluna] = linha
                yield novo


def busca_local_melhor_vizinho(estado_inicial: Sequence[int], max_iteracoes: int) -> tuple[list[int], int, int, str]:
    "busca local por melhor vizinho, movendo uma rainha na própria coluna."
    estado = list(estado_inicial)
    valor_atual = conflitos(estado)

    for iteracao in range(1, max_iteracoes + 1):
        if valor_atual == 0:
            return estado, valor_atual, iteracao - 1, "solucao_encontrada"

        melhor_valor = valor_atual
        melhores: list[list[int]] = []
        for vizinho in vizinhos(estado):
            valor = conflitos(vizinho)
            if valor < melhor_valor:
                melhor_valor = valor
                melhores = [vizinho]
            elif valor == melhor_valor and valor < valor_atual:
                melhores.append(vizinho)

        if not melhores:
            return estado, valor_atual, iteracao - 1, "otimo_local_ou_plato"

        estado = random.choice(melhores)
        valor_atual = melhor_valor

    return estado, valor_atual, max_iteracoes, "limite_busca_local"


#grasp


def custo_incremental(solucao_parcial: Sequence[int], coluna: int, linha: int) -> int:
    custo = 0
    for c_anterior, linha_anterior in enumerate(solucao_parcial):
        mesma_linha = linha_anterior == linha
        mesma_diagonal = abs(linha_anterior - linha) == abs(c_anterior - coluna)
        if mesma_linha or mesma_diagonal:
            custo += 1
    return custo


def construir_solucao_grasp(alpha: float) -> list[int]:
    #fase semi-gulosa randomizada do GRASP. para cada coluna, todos os valores de linha são avaliados pelo custo incremental.a  RCL recebe os candidatos com custo <= min + alpha * (max - min), e um deles éescolhido aleatoriamente
    solucao: list[int] = []
    for coluna in range(N):
        avaliados = [(linha, custo_incremental(solucao, coluna, linha)) for linha in range(N)]
        custos = [c for _, c in avaliados]
        menor, maior = min(custos), max(custos)
        limite = menor + alpha * (maior - menor)
        rcl = [linha for linha, custo in avaliados if custo <= limite]
        solucao.append(random.choice(rcl))
    return solucao


def executar_grasp(run_id: int, max_iteracoes: int, alpha: float, max_local: int) -> dict:
    inicio = time.perf_counter()
    primeira_solucao = None
    h_primeira = None
    melhor_estado: list[int] | None = None
    melhor_h = MAX_CONFLITOS + 1
    movimentos_locais_total = 0
    motivo = "limite_iteracoes_grasp"
    iteracoes_usadas = 0

    for iteracao in range(1, max_iteracoes + 1):
        construcao = construir_solucao_grasp(alpha)
        if primeira_solucao is None:
            primeira_solucao = construcao.copy()
            h_primeira = conflitos(primeira_solucao)

        melhorado, h_final, movimentos, motivo_local = busca_local_melhor_vizinho(construcao, max_local)
        movimentos_locais_total += movimentos
        iteracoes_usadas = iteracao

        if h_final < melhor_h:
            melhor_estado = melhorado
            melhor_h = h_final
            motivo = motivo_local

        if h_final == 0:
            melhor_estado = melhorado
            melhor_h = 0
            motivo = "solucao_encontrada"
            break

    assert primeira_solucao is not None and h_primeira is not None and melhor_estado is not None
    return {
        "run_id": run_id,
        "algorithm": "GRASP",
        "initial_state": primeira_solucao,
        "initial_state_1_indexed": [x + 1 for x in primeira_solucao],
        "final_state": melhor_estado,
        "final_state_1_indexed": [x + 1 for x in melhor_estado],
        "initial_h": h_primeira,
        "final_h": melhor_h,
        "fitness": round(fitness_por_conflitos(melhor_h), 6),
        "iterations_or_generations": iteracoes_usadas,
        "local_moves": movimentos_locais_total,
        "elapsed_ms": round((time.perf_counter() - inicio) * 1000, 3),
        "success": melhor_h == 0,
        "stop_reason": motivo,
        "parameters": {"alpha": alpha, "max_iteracoes": max_iteracoes, "max_busca_local": max_local},
    }


#alg genetico


def cromossomo_aleatorio() -> list[int]:
    return [random.randrange(2) for _ in range(TAMANHO_CROMOSSOMO)]


def codificar_estado(estado: Sequence[int]) -> list[int]:
    bits: list[int] = []
    for linha in estado:
        valor = int(linha)
        bits.extend([(valor >> 2) & 1, (valor >> 1) & 1, valor & 1])
    return bits


def decodificar_cromossomo(cromossomo: Sequence[int]) -> list[int]:
    estado: list[int] = []
    for i in range(0, TAMANHO_CROMOSSOMO, BITS_POR_GENE):
        valor = (cromossomo[i] << 2) | (cromossomo[i + 1] << 1) | cromossomo[i + 2]
        estado.append(valor)
    return estado


@lru_cache(maxsize=200000)
def _h_cromossomo_cache(chave: tuple[int, ...]) -> int:
    return conflitos(decodificar_cromossomo(chave))


def h_cromossomo(cromossomo: Sequence[int]) -> int:
    return _h_cromossomo_cache(tuple(cromossomo))


def selecao_roleta(populacao: list[list[int]]) -> list[int]:
    pesos = [fitness_por_conflitos(h_cromossomo(ind)) for ind in populacao]
    total = sum(pesos)
    alvo = random.random() * total
    acumulado = 0.0
    for individuo, peso in zip(populacao, pesos):
        acumulado += peso
        if acumulado >= alvo:
            return individuo.copy()
    return populacao[-1].copy()


def cruzamento_ponto_corte(pai1: Sequence[int], pai2: Sequence[int], taxa: float) -> tuple[list[int], list[int]]:
    if random.random() > taxa:
        return list(pai1), list(pai2)
    corte = random.randint(1, TAMANHO_CROMOSSOMO - 1)
    filho1 = list(pai1[:corte]) + list(pai2[corte:])
    filho2 = list(pai2[:corte]) + list(pai1[corte:])
    return filho1, filho2


def mutacao_bit_flip(cromossomo: list[int], taxa: float) -> list[int]:
    return [1 - bit if random.random() < taxa else bit for bit in cromossomo]


def ordenar_por_qualidade(populacao: list[list[int]]) -> list[list[int]]:
    return sorted(populacao, key=lambda ind: (h_cromossomo(ind), ind))


def melhor_individuo(populacao: list[list[int]]) -> list[int]:
    return ordenar_por_qualidade(populacao)[0].copy()


def executar_algoritmo_genetico(
    run_id: int,
    tamanho_populacao: int,
    max_geracoes: int,
    taxa_cruzamento: float,
    taxa_mutacao: float,
) -> dict:
    inicio = time.perf_counter()
    populacao = [cromossomo_aleatorio() for _ in range(tamanho_populacao)]
    inicial = melhor_individuo(populacao)
    estado_inicial = decodificar_cromossomo(inicial)
    h_inicial = conflitos(estado_inicial)

    melhor = melhor_individuo(populacao)
    melhor_h = h_cromossomo(melhor)
    geracoes_usadas = 0
    motivo = "limite_geracoes"

    if melhor_h == 0:
        motivo = "solucao_encontrada_populacao_inicial"
    else:
        for geracao in range(1, max_geracoes + 1):
            filhos: list[list[int]] = []
            while len(filhos) < tamanho_populacao:
                pai1 = selecao_roleta(populacao)
                pai2 = selecao_roleta(populacao)
                filho1, filho2 = cruzamento_ponto_corte(pai1, pai2, taxa_cruzamento)
                filhos.append(mutacao_bit_flip(filho1, taxa_mutacao))
                if len(filhos) < tamanho_populacao:
                    filhos.append(mutacao_bit_flip(filho2, taxa_mutacao))

            # seleção elitista de sobreviventes: preserva os melhores indivíduos da
            # população atual e completa a próxima geração com os melhores descendentes.
            # isso mantém elitismo sem eliminar totalmente a diversidade gerada pelo AG.
            elite_qtd = 1
            imigrantes_qtd = max(1, tamanho_populacao // 10)
            elite = ordenar_por_qualidade(populacao)[:elite_qtd]
            descendentes = ordenar_por_qualidade(filhos)[:tamanho_populacao - elite_qtd - imigrantes_qtd]
            imigrantes = [cromossomo_aleatorio() for _ in range(imigrantes_qtd)]
            populacao = elite + descendentes + imigrantes
            melhor = melhor_individuo(populacao)
            melhor_h = h_cromossomo(melhor)
            geracoes_usadas = geracao
            if melhor_h == 0:
                motivo = "solucao_encontrada"
                break

    estado_final = decodificar_cromossomo(melhor)
    return {
        "run_id": run_id,
        "algorithm": "Algoritmo Genético",
        "initial_state": estado_inicial,
        "initial_state_1_indexed": [x + 1 for x in estado_inicial],
        "final_state": estado_final,
        "final_state_1_indexed": [x + 1 for x in estado_final],
        "initial_h": h_inicial,
        "final_h": melhor_h,
        "fitness": round(fitness_por_conflitos(melhor_h), 6),
        "iterations_or_generations": geracoes_usadas,
        "local_moves": 0,
        "elapsed_ms": round((time.perf_counter() - inicio) * 1000, 3),
        "success": melhor_h == 0,
        "stop_reason": motivo,
        "parameters": {
            "tamanho_populacao": tamanho_populacao,
            "max_geracoes": max_geracoes,
            "taxa_cruzamento": taxa_cruzamento,
            "taxa_mutacao": taxa_mutacao,
            "codificacao": "24 bits, 3 bits por coluna/rainha",
        },
    }


#saia e estatistica


def desvio_padrao(valores: Sequence[float]) -> float:
    return statistics.stdev(valores) if len(valores) > 1 else 0.0


def resumo_por_algoritmo(resultados: list[dict]) -> dict:
    resumo: dict[str, dict] = {}
    for algoritmo in sorted({r["algorithm"] for r in resultados}):
        grupo = [r for r in resultados if r["algorithm"] == algoritmo]
        tempos = [float(r["elapsed_ms"]) for r in grupo]
        iters = [int(r["iterations_or_generations"]) for r in grupo]
        finais = [int(r["final_h"]) for r in grupo]
        sucessos = [bool(r["success"]) for r in grupo]
        ordenados = sorted(grupo, key=lambda r: (r["final_h"], r["iterations_or_generations"], r["elapsed_ms"]))
        melhores = []
        vistos = set()
        for item in ordenados:
            chave = tuple(item["final_state"])
            if chave not in vistos:
                vistos.add(chave)
                melhores.append({
                    "state_0_indexed": item["final_state"],
                    "state_1_indexed": item["final_state_1_indexed"],
                    "h": item["final_h"],
                    "fitness": item["fitness"],
                    "iterations_or_generations": item["iterations_or_generations"],
                    "elapsed_ms": item["elapsed_ms"],
                    "success": item["success"],
                })
            if len(melhores) == 5:
                break

        resumo[algoritmo] = {
            "runs": len(grupo),
            "success_count": sum(sucessos),
            "success_rate": round(sum(sucessos) / len(grupo), 4),
            "mean_elapsed_ms": round(statistics.mean(tempos), 3),
            "stdev_elapsed_ms": round(desvio_padrao(tempos), 3),
            "mean_iterations_or_generations": round(statistics.mean(iters), 3),
            "stdev_iterations_or_generations": round(desvio_padrao(iters), 3),
            "mean_final_h": round(statistics.mean(finais), 3),
            "stdev_final_h": round(desvio_padrao(finais), 3),
            "best_final_h": min(finais),
            "worst_final_h": max(finais),
            "best_solutions": melhores,
        }
    return resumo


def salvar_csv(resultados: list[dict], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS_CSV)
        escritor.writeheader()
        for r in resultados:
            linha = r.copy()
            linha["parameters"] = json.dumps(linha["parameters"], ensure_ascii=False)
            escritor.writerow({campo: linha[campo] for campo in CAMPOS_CSV})


def salvar_json(resultados: list[dict], caminho: Path, args: argparse.Namespace) -> dict:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    resumo = resumo_por_algoritmo(resultados)
    dados = {
        "metadata": {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "n": N,
            "objective": "minimizar o número de conflitos entre pares de rainhas",
            "parameters": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        },
        "summary": resumo,
        "results": resultados,
    }
    with caminho.open("w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    return dados


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="GRASP e Algoritmo Genético para 8 rainhas")
    parser.add_argument("--runs", type=int, default=50, help="Número de execuções por algoritmo")
    parser.add_argument("--algorithms", choices=["both", "grasp", "ga"], default="both")
    parser.add_argument("--seed", type=int, default=4, help="Semente aleatória; por padrão usa 4 para reproduzir os resultados do relatório")
    parser.add_argument("--grasp-iterations", type=int, default=100)
    parser.add_argument("--rcl-alpha", type=float, default=0.30)
    parser.add_argument("--max-local-iterations", type=int, default=200)
    parser.add_argument("--ga-population", type=int, default=20)
    parser.add_argument("--ga-generations", type=int, default=1000)
    parser.add_argument("--crossover-rate", type=float, default=0.80)
    parser.add_argument("--mutation-rate", type=float, default=0.03)
    parser.add_argument("--output", type=Path, default=Path("dados/resultados_execucoes.csv"))
    parser.add_argument("--json-output", type=Path, default=Path("dados/resultados_execucoes.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)

    resultados: list[dict] = []
    algoritmos = []
    if args.algorithms in ("both", "grasp"):
        algoritmos.append("grasp")
    if args.algorithms in ("both", "ga"):
        algoritmos.append("ga")

    for algoritmo in algoritmos:
        for run_id in range(1, args.runs + 1):
            if algoritmo == "grasp":
                resultados.append(executar_grasp(run_id, args.grasp_iterations, args.rcl_alpha, args.max_local_iterations))
            else:
                resultados.append(executar_algoritmo_genetico(
                    run_id,
                    args.ga_population,
                    args.ga_generations,
                    args.crossover_rate,
                    args.mutation_rate,
                ))

    salvar_csv(resultados, args.output)
    dados = salvar_json(resultados, args.json_output, args)
    print(json.dumps({"summary": dados["summary"], "csv": str(args.output), "json": str(args.json_output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
