"""Acompanhamento de desempenho e frequência dos meus alunos.

Uso local, lendo direto a planilha do Excel ou arquivos CSV.
Nenhum dado sai do computador.

Planilha (.xlsx) com duas abas, "Notas" e "Frequencia", usando os mesmos
cabeçalhos dos CSVs abaixo. A leitura usa só a biblioteca padrão do Python,
sem instalar nada.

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
import re
import unicodedata
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree


def ler_csv(caminho: Path) -> list[dict]:
    with caminho.open(newline="", encoding="utf-8-sig") as arquivo:
        return list(csv.DictReader(arquivo))


def _sem_acento(texto: str) -> str:
    return "".join(
        letra
        for letra in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(letra)
    ).strip().lower()


def _coluna(referencia: str) -> int:
    """Converte a referência da célula, como B12, no índice da coluna."""
    letras = re.match(r"[A-Z]+", referencia).group(0)
    indice = 0
    for letra in letras:
        indice = indice * 26 + (ord(letra) - ord("A") + 1)
    return indice - 1


def ler_planilha(caminho: Path) -> dict[str, list[dict]]:
    """Lê um .xlsx com a biblioteca padrão e devolve as abas como dicionários.

    Um arquivo .xlsx é um zip de XML. Ler na mão evita obrigar professor e
    aluno a instalar biblioteca só para abrir a própria planilha.
    """
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ns_rel = {
        "r": "http://schemas.openxmlformats.org/package/2006/relationships"
    }
    ns_doc_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    with zipfile.ZipFile(caminho) as pacote:
        textos_compartilhados = []
        if "xl/sharedStrings.xml" in pacote.namelist():
            raiz = ElementTree.fromstring(pacote.read("xl/sharedStrings.xml"))
            for item in raiz.findall("m:si", ns):
                textos_compartilhados.append(
                    "".join(no.text or "" for no in item.iterfind(".//m:t", ns))
                )

        relacoes = {}
        raiz_rel = ElementTree.fromstring(
            pacote.read("xl/_rels/workbook.xml.rels")
        )
        for relacao in raiz_rel.findall("r:Relationship", ns_rel):
            relacoes[relacao.get("Id")] = relacao.get("Target")

        pasta = ElementTree.fromstring(pacote.read("xl/workbook.xml"))
        abas = {}
        for aba in pasta.iterfind(".//m:sheet", ns):
            nome = aba.get("name")
            destino = relacoes[aba.get(f"{{{ns_doc_rel}}}id")].lstrip("/")
            if not destino.startswith("xl/"):
                destino = "xl/" + destino
            folha = ElementTree.fromstring(pacote.read(destino))

            linhas_brutas = []
            for linha in folha.iterfind(".//m:sheetData/m:row", ns):
                celulas = {}
                for celula in linha.findall("m:c", ns):
                    tipo = celula.get("t")
                    valor_no = celula.find("m:v", ns)
                    if tipo == "inlineStr":
                        valor = "".join(
                            no.text or ""
                            for no in celula.iterfind(".//m:is/m:t", ns)
                        )
                    elif valor_no is None:
                        valor = ""
                    elif tipo == "s":
                        valor = textos_compartilhados[int(valor_no.text)]
                    else:
                        valor = valor_no.text or ""
                    celulas[_coluna(celula.get("r"))] = valor
                if celulas:
                    largura = max(celulas) + 1
                    linhas_brutas.append(
                        [celulas.get(indice, "") for indice in range(largura)]
                    )

            if not linhas_brutas:
                abas[_sem_acento(nome)] = []
                continue
            cabecalhos = [_sem_acento(cabecalho) for cabecalho in linhas_brutas[0]]
            registros = []
            for valores in linhas_brutas[1:]:
                registro = {}
                for cabecalho, valor in zip(cabecalhos, valores):
                    valor = valor.strip()
                    if cabecalho == "data" and valor.replace(".", "").isdigit():
                        # Data no Excel é número de dias desde 30/12/1899.
                        dia = date(1899, 12, 30) + timedelta(days=int(float(valor)))
                        valor = dia.isoformat()
                    registro[cabecalho] = valor
                if any(registro.values()):
                    registros.append(registro)
            abas[_sem_acento(nome)] = registros
    return abas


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
    return gerar_relatorio_de_linhas(ler_csv(notas_csv), ler_csv(frequencia_csv))


def gerar_relatorio_de_linhas(
    linhas_notas: list[dict], linhas_frequencia: list[dict]
) -> str:
    notas = analisar_notas(linhas_notas)
    alertas = alertas_frequencia(linhas_frequencia)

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
    parser.add_argument(
        "--planilha",
        type=Path,
        help="Planilha .xlsx com abas Notas e Frequencia",
    )
    parser.add_argument("--notas", type=Path, help="CSV de notas")
    parser.add_argument("--frequencia", type=Path, help="CSV de frequência")
    parser.add_argument(
        "--saida", type=Path, default=Path("relatorio.md"), help="Arquivo do relatório"
    )
    argumentos = parser.parse_args()

    if argumentos.planilha:
        abas = ler_planilha(argumentos.planilha)
        faltando = [aba for aba in ("notas", "frequencia") if aba not in abas]
        if faltando:
            parser.error(
                "A planilha precisa das abas Notas e Frequencia. "
                f"Faltando: {', '.join(faltando)}."
            )
        relatorio = gerar_relatorio_de_linhas(abas["notas"], abas["frequencia"])
    elif argumentos.notas and argumentos.frequencia:
        relatorio = gerar_relatorio(argumentos.notas, argumentos.frequencia)
    else:
        parser.error("Informe --planilha ou os dois CSVs, --notas e --frequencia.")
    argumentos.saida.write_text(relatorio, encoding="utf-8")
    print(f"Relatório gerado em {argumentos.saida}")


if __name__ == "__main__":
    main()
