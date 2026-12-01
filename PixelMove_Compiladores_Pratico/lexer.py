"""Analisador léxico da linguagem Pixel Move.

Reconhecimento por estados de autômato finito conforme o artigo teórico:
q0, qID, qNUM, q=, q==, qAR, qREL e qESP.
O lexer não verifica se os comandos obedecem à gramática.
"""

from dataclasses import dataclass
import re

PALAVRAS_RESERVADAS = frozenset({"pixel", "mover", "se", "senao", "enquanto"})
SIMBOLOS_ESPECIAIS = frozenset({";", "(", ")", "{", "}", ","})
ARITMETICOS = frozenset({"+", "-"})
RELACIONAIS = frozenset({"<", ">"})


def eh_letra(caractere: str) -> bool:
    return "A" <= caractere <= "Z" or "a" <= caractere <= "z"


def eh_digito(caractere: str) -> bool:
    return "0" <= caractere <= "9"


@dataclass(frozen=True)
class Token:
    categoria: str
    lexema: str
    padrao: str
    linha: int
    coluna: int
    estado: str

    @property
    def terminal(self) -> str:
        """Símbolo terminal consumido pelo parser: id, num ou literal."""
        return self.categoria


class ErroLexico(Exception):
    def __init__(self, caractere: str, linha: int, coluna: int):
        self.caractere = caractere
        self.linha = linha
        self.coluna = coluna
        super().__init__(
            f"Erro léxico na linha {linha}, coluna {coluna}: "
            f"caractere não reconhecido {caractere!r}."
        )


class AnalisadorLexico:
    def analisar(self, codigo: str) -> list[Token]:
        tokens: list[Token] = []
        i, linha, coluna = 0, 1, 1
        tamanho = len(codigo)

        while i < tamanho:
            atual = codigo[i]
            if atual.isspace():
                if atual == "\n":
                    linha, coluna = linha + 1, 1
                else:
                    coluna += 1
                i += 1
                continue

            inicio = i
            linha_inicio, coluna_inicio = linha, coluna
            estado = "q0"

            if eh_letra(atual):
                estado = "qID"
                i += 1
                while i < tamanho and (
                    eh_letra(codigo[i]) or eh_digito(codigo[i])
                ):
                    i += 1
                lexema = codigo[inicio:i]
                categoria = lexema if lexema in PALAVRAS_RESERVADAS else "id"
                padrao = re.escape(lexema) if lexema in PALAVRAS_RESERVADAS else r"[A-Za-z][A-Za-z0-9]*"

            elif eh_digito(atual):
                estado = "qNUM"
                i += 1
                while i < tamanho and eh_digito(codigo[i]):
                    i += 1
                lexema = codigo[inicio:i]
                categoria = "num"
                padrao = r"[0-9]+"

            elif atual == "=":
                estado = "q="
                i += 1
                if i < tamanho and codigo[i] == "=":
                    i += 1
                    estado = "q=="
                lexema = codigo[inicio:i]
                categoria = lexema
                padrao = re.escape(lexema)

            elif atual in ARITMETICOS:
                estado = "qAR"
                i += 1
                lexema = atual
                categoria = atual
                padrao = re.escape(atual)

            elif atual in RELACIONAIS:
                estado = "qREL"
                i += 1
                lexema = atual
                categoria = atual
                padrao = re.escape(atual)

            elif atual in SIMBOLOS_ESPECIAIS:
                estado = "qESP"
                i += 1
                lexema = atual
                categoria = atual
                padrao = re.escape(atual)

            else:
                raise ErroLexico(atual, linha, coluna)

            tokens.append(
                Token(categoria, lexema, padrao, linha_inicio, coluna_inicio, estado)
            )
            coluna += i - inicio

        return tokens


def gerar_codigo_normalizado(codigo: str, tokens: list[Token]) -> str:
    """Preserva as linhas e separa os terminais para leitura do parser.

    Importante: 'id' e 'num' são marcadores de token (não nomes de
    variáveis). Por isso o analisador sintático lerá os marcadores
    diretamente, sem submeter o arquivo normalizado a um segundo lexer.
    """
    linhas_originais = codigo.splitlines()
    grupos: dict[int, list[Token]] = {}
    for token in tokens:
        grupos.setdefault(token.linha, []).append(token)

    normalizadas: list[str] = []
    for numero_linha, original in enumerate(linhas_originais, 1):
        ocorrencias = grupos.get(numero_linha, [])
        if not ocorrencias:
            normalizadas.append("")
            continue
        # A indentação é apenas visual; os tokens são separados por espaços.
        prefixo = " " * (len(original) - len(original.lstrip(" \t")))
        normalizadas.append(prefixo + " ".join(tok.terminal for tok in ocorrencias))

    resultado = "\n".join(normalizadas)
    if codigo.endswith("\n"):
        resultado += "\n"
    return resultado


def _formatar_tabela(cabecalhos: list[str], linhas: list[list[str]]) -> str:
    larguras = [
        max(len(cabecalhos[j]), *(len(l[j]) for l in linhas)) if linhas else len(cabecalhos[j])
        for j in range(len(cabecalhos))
    ]

    def linha_formatada(colunas: list[str]) -> str:
        return " | ".join(valor.ljust(larguras[i]) for i, valor in enumerate(colunas))

    return "\n".join([
        linha_formatada(cabecalhos),
        "-+-".join("-" * largura for largura in larguras),
        *(linha_formatada(l) for l in linhas),
    ])


def gerar_relatorio_lexico(tokens: list[Token]) -> str:
    ocorrencias = [
        [t.categoria, t.lexema, t.padrao, str(t.linha), str(t.coluna), t.estado]
        for t in tokens
    ]

    # Não inferir declaração/escopo nesta fase: somente registrar lexemas.
    simbolos: dict[tuple[str, str], list[str]] = {}
    for t in tokens:
        if t.categoria in {"id", "num"}:
            simbolos.setdefault((t.categoria, t.lexema), []).append(
                f"{t.linha}:{t.coluna}"
            )

    tabela_simbolos = [
        [lexema, "identificador" if cat == "id" else "constante numérica",
         "inteiro", ", ".join(posicoes)]
        for (cat, lexema), posicoes in simbolos.items()
    ]

    return "\n".join([
        "PIXEL MOVE - RELATÓRIO DO ANALISADOR LÉXICO",
        "=" * 47,
        "A análise léxica reconhece tokens individualmente; NÃO valida a gramática.",
        "",
        "TABELA 1 - TOKENS, LEXEMAS, PADRÕES E POSIÇÕES",
        "(uma linha por ocorrência; a coluna é uma informação adicional)",
        _formatar_tabela(
            ["Token", "Lexema", "Padrão (regex)", "Linha", "Coluna", "Estado AFD"],
            ocorrencias,
        ),
        "",
        "TABELA 2 - SÍMBOLOS DEFINIDOS PELO USUÁRIO E NÚMEROS",
        "(sem inferência de escopo, declaração ou valor atual da variável)",
        _formatar_tabela(
            ["Símbolo", "Categoria", "Tipo", "Ocorrências (linha:coluna)"],
            tabela_simbolos,
        ),
        "",
        f"Total de tokens: {len(tokens)}",
        f"Símbolos distintos: {len(simbolos)}",
        "",
    ])
