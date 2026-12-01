
"""Testes automatizados: python -m unittest discover -s testes -v"""

import unittest
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from lexer import (
    AnalisadorLexico,
    ErroLexico,
    gerar_codigo_normalizado,
    gerar_relatorio_lexico,
)
from parser_ll1 import (
    AnalisadorSintatico,
    GRAMATICA,
    TERMINAIS,
    gerar_relatorio_sintatico,
)

ROOT = Path(__file__).resolve().parents[1]


class TestesLexicos(unittest.TestCase):
    def setUp(self):
        self.lexer = AnalisadorLexico()

    def test_identificador_diferente_de_palavra_reservada(self):
        t = self.lexer.analisar("pixel pixel1 = 10;")
        self.assertEqual(
            [x.categoria for x in t],
            ["pixel", "id", "=", "num", ";"],
        )
        self.assertEqual(t[1].lexema, "pixel1")
        self.assertEqual(t[1].estado, "qID")

    def test_igualdade_e_atribuicao(self):
        t = self.lexer.analisar("x == 10; x = 1;")
        self.assertEqual(
            [x.categoria for x in t],
            ["id", "==", "num", ";", "id", "=", "num", ";"],
        )
        self.assertEqual(t[1].estado, "q==")
        self.assertEqual(t[5].estado, "q=")

    def test_linha_e_coluna(self):
        t = self.lexer.analisar(
            "pixel x = 10;\n   mover(x, 0);"
        )
        mover = next(x for x in t if x.lexema == "mover")
        self.assertEqual(
            (mover.linha, mover.coluna),
            (2, 4),
        )

    def test_rejeita_identificadores_fora_do_alfabeto(self):
        for codigo in [
            "pixel x_y = 1;",
            "pixel posição = 1;",
            "pixel x = 3.14;",
        ]:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErroLexico):
                    self.lexer.analisar(codigo)

    def test_lexer_nao_valida_sintaxe(self):
        t = self.lexer.analisar("pixel x = ;")
        self.assertEqual(
            [x.terminal for x in t],
            ["pixel", "id", "=", ";"],
        )

    def test_normalizado_preserva_linhas_e_separa_terminais(self):
        codigo = "pixel x=10;\n\npixel y = 2;\n"
        tokens = self.lexer.analisar(codigo)
        normalizado = gerar_codigo_normalizado(codigo, tokens)

        self.assertEqual(
            normalizado,
            "pixel id = num ;\n\npixel id = num ;\n",
        )

    def test_tabela_de_simbolos_nao_inclui_palavras_reservadas(self):
        tokens = self.lexer.analisar(
            "pixel x = 1; mover(x, 1);"
        )
        relatorio = gerar_relatorio_lexico(tokens)
        simb = relatorio.split("TABELA 2")[1]

        self.assertIn("x", simb)
        self.assertIn("1", simb)
        self.assertNotIn("pixel |", simb)
        self.assertNotIn("mover |", simb)


class TestesSintaticos(unittest.TestCase):
    def setUp(self):
        self.parser = AnalisadorSintatico()
        self.lexer = AnalisadorLexico()

    def analisar(self, codigo):
        tokens = self.lexer.analisar(codigo)
        normalizado = gerar_codigo_normalizado(codigo, tokens)
        return self.parser.analisar(normalizado)

    def test_tabela_m_sem_conflitos(self):
        self.assertEqual(
            self.parser.tabela_m[("C", "pixel")],
            ("D",),
        )
        self.assertEqual(
            self.parser.tabela_m[("C", "id")],
            ("A",),
        )
        self.assertEqual(
            self.parser.tabela_m[("C", "mover")],
            ("M",),
        )
        self.assertEqual(
            self.parser.tabela_m[("L", "}")],
            (),
        )
        self.assertEqual(
            self.parser.tabela_m[("L", "$")],
            (),
        )
        self.assertEqual(
            self.parser.tabela_m[("T", ";")],
            (),
        )
        self.assertEqual(
            self.parser.follow["T"],
            {";"},
        )
        self.assertEqual(
            self.parser.follow["L"],
            {"}", "$"},
        )

    def test_arquivo_do_artigo(self):
        codigo = (
            ROOT / "exemplos" / "exemplo_artigo.txt"
        ).read_text(encoding="utf-8")

        resultado = self.analisar(codigo)

        self.assertTrue(resultado.valido, resultado.mensagem)
        self.assertEqual(
            resultado.passos[-1].saida_producao,
            "Aceita",
        )

    def test_trecho_do_artigo_tem_44_passos(self):
        codigo = (
            ROOT / "exemplos" / "trecho_artigo_44_passos.txt"
        ).read_text(encoding="utf-8")

        resultado = self.analisar(codigo)

        self.assertTrue(resultado.valido)
        self.assertEqual(len(resultado.passos), 44)

    def test_validos(self):
        codigos = [
            "",
            "pixel x = 0;",
            "pixel x = 1 + 2;",
            "x = x - 3;",
            "mover(0,0);",
            "se (1 == 1) { } senao { }",
            "enquanto (x > 0) { mover(0, 0); }",
            (
                ROOT / "exemplos" / "valido_aninhado.txt"
            ).read_text(encoding="utf-8"),
        ]

        for codigo in codigos:
            with self.subTest(codigo=codigo):
                self.assertTrue(self.analisar(codigo).valido)

    def test_invalidos(self):
        codigos = [
            "pixel x = ;",
            "pixel x = 1 + 2 + 3;",
            "pixel x = 1",
            "mover(1, 2, 3);",
            "se (1 == 1) {}",
            "enquanto (x < 2) mover(0,0);",
            "pixel x = -1;",
            "mover(x + 1, y);",
            "pixel x = 1; }",
        ]

        for codigo in codigos:
            with self.subTest(codigo=codigo):
                resultado = self.analisar(codigo)

                self.assertFalse(resultado.valido)
                self.assertIn(
                    "Erro sintático",
                    resultado.mensagem,
                )
                self.assertIn(
                    "ERRO",
                    resultado.passos[-1].saida_producao,
                )

    def test_erro_indica_primeira_ocorrencia(self):
        resultado = self.analisar(
            "pixel x = 1;\npixel y = ;\npixel z = ;"
        )

        self.assertFalse(resultado.valido)
        self.assertIn("linha 2", resultado.mensagem)
        self.assertNotIn("linha 3", resultado.mensagem)

    def test_sintatico_nao_valida_semantica(self):
        self.assertTrue(
            self.analisar("naoDeclarada = 10;").valido
        )

    def test_colunas_do_rastro_e_tabela_m(self):
        resultado = self.analisar("mover(0, 0);")
        relatorio = gerar_relatorio_sintatico(resultado)

        self.assertIn("Pilha", relatorio)
        self.assertIn("Fita de entrada", relatorio)
        self.assertIn("Saída/produção", relatorio)
        self.assertIn("Aceita", relatorio)
        self.assertIn("TABELA M", self.parser.relatorio_m())

    def test_gramatica_compativel_com_artigo(self):
        self.assertEqual(
            GRAMATICA["I"][0],
            (
                "se", "(", "Q", ")", "{", "L", "}",
                "senao", "{", "L", "}",
            ),
        )
        self.assertIn("==", TERMINAIS)


class TesteIntegracaoCLI(unittest.TestCase):
    def test_arquivos_gerados_e_releitura_independente(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "saida"

            comando = [
                sys.executable,
                str(ROOT / "main.py"),
                str(ROOT / "exemplos" / "exemplo_artigo.txt"),
                "--saida",
                str(saida),
            ]

            resultado = subprocess.run(
                comando,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                cwd=ROOT,
            )

            self.assertEqual(
                resultado.returncode,
                0,
                resultado.stderr,
            )

            for nome in [
                "analise_lexica.txt",
                "codigo_normalizado.txt",
                "analise_sintatica.txt",
                "tabela_m.txt",
            ]:
                self.assertTrue(
                    (saida / nome).exists(),
                    nome,
                )

            comando2 = [
                sys.executable,
                str(ROOT / "main.py"),
                "--sintatico",
                str(saida / "codigo_normalizado.txt"),
                "--saida",
                str(saida / "reprocessado"),
            ]

            resultado2 = subprocess.run(
                comando2,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                cwd=ROOT,
            )

            self.assertEqual(
                resultado2.returncode,
                0,
                resultado2.stderr,
            )
            self.assertIn("CORRETO", resultado2.stdout)

    def test_erro_sintatico_e_saida_codigo_2(self):
        with tempfile.TemporaryDirectory() as pasta:
            comando = [
                sys.executable,
                str(ROOT / "main.py"),
                str(ROOT / "exemplos" / "erro_sintatico.txt"),
                "--saida",
                pasta,
            ]

            resultado = subprocess.run(
                comando,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                cwd=ROOT,
            )

            self.assertEqual(resultado.returncode, 2)
            self.assertIn("Erro sintático", resultado.stdout)

            relatorio = (
                Path(pasta) / "analise_sintatica.txt"
            ).read_text(encoding="utf-8")

            self.assertIn("ERRO", relatorio)

    def test_erro_lexico_e_saida_codigo_1(self):
        with tempfile.TemporaryDirectory() as pasta:
            comando = [
                sys.executable,
                str(ROOT / "main.py"),
                str(ROOT / "exemplos" / "erro_lexico.txt"),
                "--saida",
                pasta,
            ]

            resultado = subprocess.run(
                comando,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                cwd=ROOT,
            )

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("Erro léxico", resultado.stderr)
            self.assertFalse(
                (Path(pasta) / "codigo_normalizado.txt").exists()
            )



class TestesFronteira(unittest.TestCase):
    def setUp(self):
        self.lexer = AnalisadorLexico()
        self.parser = AnalisadorSintatico()

    def analisar(self, codigo):
        tokens = self.lexer.analisar(codigo)
        return self.parser.analisar(gerar_codigo_normalizado(codigo, tokens))

    def test_codigo_apenas_espacos_e_linhas_vazias(self):
        self.assertTrue(self.analisar("  \n\n  \t").valido)

    def test_quebra_de_linha_windows_crlf(self):
        codigo = "pixel x = 1;\r\npixel y = 2;\r\n"
        self.assertTrue(self.analisar(codigo).valido)
        tokens = self.lexer.analisar(codigo)
        self.assertEqual(next(t.linha for t in tokens if t.lexema == "y"), 2)

    def test_aninhamento_de_blocos(self):
        codigo = "mover(0,0);"
        for _ in range(20):
            codigo = f"enquanto (1 < 2) {{ {codigo} }}"
        self.assertTrue(self.analisar(codigo).valido)

    def test_primeiro_erro_em_programa_com_multiplas_falhas(self):
        resultado = self.analisar("pixel x = 1;\npixel y = ;\npixel z = ;")
        self.assertFalse(resultado.valido)
        self.assertIn("linha 2", resultado.mensagem)
        self.assertNotIn("linha 3", resultado.mensagem)

    def test_arquivo_normalizado_adulterado_e_rejeitado(self):
        resultado = self.parser.analisar("pixel id = palavraDesconhecida ;")
        self.assertFalse(resultado.valido)
        self.assertIn("Erro sintático", resultado.mensagem)

    def test_identificador_muito_longo(self):
        identificador = "variavel" + "a" * 2000
        self.assertTrue(self.analisar(f"pixel {identificador} = 1;").valido)

if __name__ == "__main__":
    unittest.main()
