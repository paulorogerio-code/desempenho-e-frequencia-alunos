"""Acompanhamento de desempenho e frequência dos meus alunos.

Uso local, com arquivos CSV. Nenhum dado sai do computador.

Notas (notas.csv):
    aluno_id,aluno,disciplina,data,avaliacao,nota
    A001,Aluno Exemplo,Lógica,2027-02-10,Prova 1,7.5

Frequência (frequencia.csv):
    aluno_id,aluno,disciplina,data,presente
    A001,Aluno Exemplo,Lógica,2027-02-10,sim

O relatório aponta, por aluno e disciplina, se as notas estão melhorando,
estáveis ou caindo, e gera alerta quando o aluno falta mais de uma vez na
mesma semana ou mais de duas vezes no mesmo mês.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean


def ler_csv(caminho: Path) -> list[dict]:
    with caminho.open(newline="", encoding="utf-8-sig") as arquivo:
        return list(csv.DictReader(arquivo))


def inclinacao(valores: list[float]) -> float:
    """Inclinação da reta de tendência, em pontos por avaliação."""
    n = len(valores)
    if n < 2:
        return 0.0
    xs = list(range(n))
    media_x = mean(xs)
    media_y = mean(valores)
    denominador = sum((x - media_x) ** 2 for x in xs)
    if denominador == 0:
        return 0.0
    return sum((x - media_x) * (y - media_y) for x, y in zip(xs, valores)) / denominador


def classificar_tendencia(notas: list[float]) -> str:
    if len(notas) < 3:
        return "dados insuficientes"
    metade = len(notas) // 2
    primeira = mean(notas[:metade])
    segunda = mean(notas[metade:])
    diferenca = segunda - primeira
    if diferenca >= 0.5:
        return "melhorando"
    if diferenca <= -0.5:
        return "caindo"
    return "estável"


def analisar_notas(linhas: list[dict]) -> dict[tuple[str, str], dict]:
    grupos: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for linha in linhas:
        grupos[(linha["aluno"], linha["disciplina"])].append(linha)

    resultado = {}
    for chave, itens in grupos.items():
        itens_ordenados = sorted(itens, key=lambda item: item["data"])
        notas = [float(item["nota"].replace(",", ".")) for item in itens_ordenados]
        resultado[chave] = {
            "avaliacoes": len(notas),
            "media": mean(notas),
            "ultima": notas[-1],
            "tendencia": classificar_tendencia(notas),
            "inclinacao": inclinacao(notas),
        }
    return resultado


def alertas_frequencia(linhas: list[dict]) -> list[str]:
    faltas = [
        linha
        for linha in linhas
        if linha["presente"].strip().lower() in {"nao", "não", "n", "0", "falta"}
    ]

    por_semana: dict[tuple[str, int, int], int] = defaultdict(int)
    por_mes: dict[tuple[str, int, int], int] = defaultdict(int)
    for falta in faltas:
        dia = date.fromisoformat(falta["data"])
        ano_iso, semana_iso, _ = dia.isocalendar()
        por_semana[(falta["aluno"], ano_iso, semana_iso)] += 1
        por_mes[(falta["aluno"], dia.year, dia.month)] += 1

    alertas = []
    for (aluno, ano, semana), total in sorted(por_semana.items()):
        if total > 1:
            alertas.append(
                f"{aluno}: {total} faltas na semana {semana} de {ano} "
                "(limite: mais de 1 por semana)."
            )
    for (aluno, ano, mes), total in sorted(por_mes.items()):
        if total > 2:
            alertas.append(
                f"{aluno}: {total} faltas em {mes:02d}/{ano} "
                "(limite: mais de 2 por mês)."
            )
    return alertas


def gerar_relatorio(notas_csv: Path, frequencia_csv: Path) -> str:
    notas = analisar_notas(ler_csv(notas_csv))
    alertas = alertas_frequencia(ler_csv(frequencia_csv))

    linhas = [
        "# Relatório de desempenho e frequência",
        "",
        "Gerado localmente. Não publicar com dados reais de alunos.",
        "",
        "## Notas por aluno e disciplina",
        "",
        "| Aluno | Disciplina | Avaliações | Média | Última nota | Tendência |",
        "|---|---|---:|---:|---:|---|",
    ]
    for (aluno, disciplina), dados in sorted(notas.items()):
        linhas.append(
            f"| {aluno} | {disciplina} | {dados['avaliacoes']} | "
            f"{dados['media']:.1f} | {dados['ultima']:.1f} | {dados['tendencia']} |"
        )

    linhas += ["", "## Alertas de frequência", ""]
    if alertas:
        linhas += [f"- {alerta}" for alerta in alertas]
    else:
        linhas.append("Nenhum alerta de frequência no período.")

    linhas += ["", "## Quem precisa de atenção", ""]
    atencao = [
        f"{aluno} em {disciplina}: média {dados['media']:.1f}, tendência {dados['tendencia']}."
        for (aluno, disciplina), dados in sorted(notas.items())
        if dados["media"] < 6 or dados["tendencia"] == "caindo"
    ]
    if atencao:
        linhas += [f"- {item}" for item in atencao]
    else:
        linhas.append("Nenhum aluno abaixo da média 6 ou em queda no período.")

    return "\n".join(linhas) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notas", type=Path, required=True, help="CSV de notas")
    parser.add_argument(
        "--frequencia", type=Path, required=True, help="CSV de frequência"
    )
    parser.add_argument(
        "--saida", type=Path, default=Path("relatorio.md"), help="Arquivo do relatório"
    )
    argumentos = parser.parse_args()

    relatorio = gerar_relatorio(argumentos.notas, argumentos.frequencia)
    argumentos.saida.write_text(relatorio, encoding="utf-8")
    print(f"Relatório gerado em {argumentos.saida}")


if __name__ == "__main__":
    main()
