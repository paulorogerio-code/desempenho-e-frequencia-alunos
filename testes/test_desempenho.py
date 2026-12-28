import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from desempenho import (
    alertas_frequencia,
    classificar_tendencia,
    gerar_relatorio_de_linhas,
    ler_planilha,
)


class TestDesempenho(unittest.TestCase):
    def test_melhorando(self):
        self.assertEqual(classificar_tendencia([5.0, 6.5, 8.0]), "melhorando")

    def test_caindo(self):
        self.assertEqual(classificar_tendencia([8.0, 6.0, 4.5]), "caindo")

    def test_estavel(self):
        self.assertEqual(classificar_tendencia([7.0, 7.5, 7.0]), "estável")

    def test_alerta_semana_e_mes(self):
        linhas = [
            {"aluno": "Aluno Exemplo", "data": "2027-02-08", "presente": "nao"},
            {"aluno": "Aluno Exemplo", "data": "2027-02-10", "presente": "nao"},
            {"aluno": "Aluno Exemplo", "data": "2027-02-17", "presente": "nao"},
        ]
        alertas = alertas_frequencia(linhas)
        self.assertEqual(len(alertas), 2)

    def test_planilha_exemplo(self):
        caminho = (
            Path(__file__).resolve().parents[1]
            / "exemplos"
            / "planilha-exemplo.xlsx"
        )
        abas = ler_planilha(caminho)
        relatorio = gerar_relatorio_de_linhas(abas["notas"], abas["frequencia"])
        self.assertIn("melhorando", relatorio)
        self.assertIn("caindo", relatorio)
        self.assertIn("3 faltas em 02/2027", relatorio)


if __name__ == "__main__":
    unittest.main()
