"""Execução dos analisadores léxico e sintático da Pixel Move.

Exemplos:
    python main.py exemplos/exemplo_artigo.txt
    python main.py exemplos/exemplo_artigo.txt --saida minha_saida
    python main.py --sintatico saida/codigo_normalizado.txt
"""

import argparse
from pathlib import Path
import sys

from lexer import AnalisadorLexico, ErroLexico, gerar_codigo_normalizado, gerar_relatorio_lexico
from parser_ll1 import AnalisadorSintatico, gerar_relatorio_sintatico, gerar_relatorio_compacto


def salvar(caminho: Path, texto: str) -> None:
    caminho.write_text(texto, encoding="utf-8")


def ler(caminho: Path) -> str:
    return caminho.read_text(encoding="utf-8-sig")


def executar() -> int:
    argumentos = argparse.ArgumentParser(
        description="Pixel Move: analisadores léxico e sintático LL(1)."
    )
    argumentos.add_argument(
        "entrada", nargs="?", type=Path,
        help="Arquivo .txt escrito em Pixel Move (modo completo)."
    )
    argumentos.add_argument(
        "--sintatico", type=Path, metavar="ARQUIVO_2",
        help="Executa somente o parser, lendo o arquivo normalizado."
    )
    argumentos.add_argument(
        "--saida", type=Path, default=Path("saida"),
        help="Diretório de resultados (padrão: saida)."
    )
    args = argumentos.parse_args()
    if (args.entrada is None) == (args.sintatico is None):
        argumentos.error("Informe um arquivo-fonte OU --sintatico ARQUIVO_2.")

    args.saida.mkdir(parents=True, exist_ok=True)
    analisador_sintatico = AnalisadorSintatico()
    salvar(args.saida / "tabela_m.txt", analisador_sintatico.relatorio_m())

    if args.sintatico:
        try:
            codigo_normalizado = ler(args.sintatico)
        except (OSError, UnicodeError) as erro:
            print(f"Não foi possível ler o Arquivo 2: {erro}", file=sys.stderr)
            return 1
    else:
        try:
            codigo = ler(args.entrada)
        except (OSError, UnicodeError) as erro:
            print(f"Não foi possível ler o código-fonte: {erro}", file=sys.stderr)
            return 1

        # Evita arquivos de saída antigos aparentando pertencer a uma falha léxica.
        for nome in ("codigo_normalizado.txt", "analise_sintatica.txt"):
            (args.saida / nome).unlink(missing_ok=True)

        try:
            tokens = AnalisadorLexico().analisar(codigo)
        except ErroLexico as erro:
            salvar(args.saida / "analise_lexica.txt", f"PIXEL MOVE - ERRO LÉXICO\n{erro}\n")
            print(erro, file=sys.stderr)
            print("Consulte:", args.saida / "analise_lexica.txt")
            return 1

        salvar(args.saida / "analise_lexica.txt", gerar_relatorio_lexico(tokens))
        codigo_normalizado = gerar_codigo_normalizado(codigo, tokens)
        salvar(args.saida / "codigo_normalizado.txt", codigo_normalizado)
        print(f"[OK] Arquivo 1: {args.saida / 'analise_lexica.txt'}")
        print(f"[OK] Arquivo 2: {args.saida / 'codigo_normalizado.txt'}")

    resultado = analisador_sintatico.analisar(codigo_normalizado)
    salvar(args.saida / "analise_sintatica.txt", gerar_relatorio_sintatico(resultado))
    salvar(args.saida / "rastro_resumido.txt", gerar_relatorio_compacto(resultado))
    print(f"[OK] Arquivo 3: {args.saida / 'analise_sintatica.txt'}")
    print(f"[OK] Tabela M:  {args.saida / 'tabela_m.txt'}")
    print("\n" + resultado.mensagem)
    return 0 if resultado.valido else 2


if __name__ == "__main__":
    sys.exit(executar())
