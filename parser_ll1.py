"""Analisador sintático preditivo LL(1) da linguagem Pixel Move.

A gramática é idêntica à do artigo teórico; a tabela M é derivada
automaticamente de FIRST e FOLLOW e efetivamente consultada pelo parser.
"""

from collections import OrderedDict
from dataclasses import dataclass
import re

EPSILON = "ε"
FIM = "$"

# G = (N, Sigma, Rg, P), símbolo inicial P.
# Tupla vazia representa uma produção epsilon.
GRAMATICA: OrderedDict[str, list[tuple[str, ...]]] = OrderedDict([
    ("P", [("L",)]),
    ("L", [("C", "L"), ()]),
    ("C", [("D",), ("A",), ("M",), ("I",), ("R",)]),
    ("D", [("pixel", "id", "=", "E", ";")]),
    ("A", [("id", "=", "E", ";")]),
    ("M", [("mover", "(", "V", ",", "V", ")", ";")]),
    ("I", [("se", "(", "Q", ")", "{", "L", "}", "senao", "{", "L", "}")]),
    ("R", [("enquanto", "(", "Q", ")", "{", "L", "}")]),
    ("Q", [("V", "O", "V")]),
    ("O", [("<",), (">",), ("==",)]),
    ("E", [("V", "T")]),
    ("T", [("+", "V"), ("-", "V"), ()]),
    ("V", [("id",), ("num",)]),
])

NAO_TERMINAIS = frozenset(GRAMATICA)
TERMINAIS = frozenset(
    simbolo
    for alternativas in GRAMATICA.values()
    for producao in alternativas
    for simbolo in producao
    if simbolo not in NAO_TERMINAIS
)


def texto_producao(nao_terminal: str, lado_direito: tuple[str, ...]) -> str:
    return f"{nao_terminal} → {' '.join(lado_direito) if lado_direito else EPSILON}"


def primeiro_sequencia(
    sequencia: tuple[str, ...], primeiros: dict[str, set[str]]
) -> set[str]:
    if not sequencia:
        return {EPSILON}
    resultado: set[str] = set()
    for simbolo in sequencia:
        if simbolo in NAO_TERMINAIS:
            resultado |= primeiros[simbolo] - {EPSILON}
            if EPSILON not in primeiros[simbolo]:
                return resultado
        else:
            resultado.add(simbolo)
            return resultado
    resultado.add(EPSILON)
    return resultado


def calcular_first() -> dict[str, set[str]]:
    primeiros = {nt: set() for nt in GRAMATICA}
    mudou = True
    while mudou:
        mudou = False
        for nt, alternativas in GRAMATICA.items():
            for producao in alternativas:
                novos = primeiro_sequencia(producao, primeiros)
                if novos - primeiros[nt]:
                    primeiros[nt].update(novos)
                    mudou = True
    return primeiros


def calcular_follow(primeiros: dict[str, set[str]]) -> dict[str, set[str]]:
    seguintes = {nt: set() for nt in GRAMATICA}
    seguintes["P"].add(FIM)
    mudou = True
    while mudou:
        mudou = False
        for esquerda, alternativas in GRAMATICA.items():
            for producao in alternativas:
                for posicao, simbolo in enumerate(producao):
                    if simbolo not in NAO_TERMINAIS:
                        continue
                    cauda = producao[posicao + 1:]
                    first_cauda = primeiro_sequencia(cauda, primeiros)
                    novos = first_cauda - {EPSILON}
                    if EPSILON in first_cauda:
                        novos |= seguintes[esquerda]
                    if novos - seguintes[simbolo]:
                        seguintes[simbolo].update(novos)
                        mudou = True
    return seguintes


class ConflitoLL1(Exception):
    pass


def construir_tabela_m(
    primeiros: dict[str, set[str]], seguintes: dict[str, set[str]]
) -> dict[tuple[str, str], tuple[str, ...]]:
    tabela = {}
    for nt, alternativas in GRAMATICA.items():
        for producao in alternativas:
            first_prod = primeiro_sequencia(producao, primeiros)
            seletores = first_prod - {EPSILON}
            if EPSILON in first_prod:
                seletores |= seguintes[nt]
            for terminal in seletores:
                chave = (nt, terminal)
                if chave in tabela and tabela[chave] != producao:
                    raise ConflitoLL1(
                        f"M[{nt}, {terminal}] tem conflito entre "
                        f"{texto_producao(nt, tabela[chave])} e "
                        f"{texto_producao(nt, producao)}"
                    )
                tabela[chave] = producao
    return tabela


@dataclass(frozen=True)
class EntradaNormalizada:
    terminal: str
    linha: int
    coluna: int


@dataclass(frozen=True)
class Passo:
    numero: int
    pilha: str
    fita_entrada: str
    saida_producao: str


@dataclass(frozen=True)
class ResultadoSintatico:
    valido: bool
    passos: list[Passo]
    mensagem: str


def ler_codigo_normalizado(codigo: str) -> list[EntradaNormalizada]:
    """Lê os terminais do Arquivo 2, já convertidos em id/num pelo lexer.

    O espaço separa cada terminal. Como o lexer gera esta representação,
    'id' e 'num' são etiquetas de token e não são analisados como lexemas.
    """
    entradas = []
    for numero_linha, linha in enumerate(codigo.splitlines(), 1):
        for ocorrencia in re.finditer(r"\S+", linha):
            entradas.append(EntradaNormalizada(
                ocorrencia.group(), numero_linha, ocorrencia.start() + 1
            ))
    return entradas


class AnalisadorSintatico:
    def __init__(self):
        self.first = calcular_first()
        self.follow = calcular_follow(self.first)
        self.tabela_m = construir_tabela_m(self.first, self.follow)

    def analisar(self, codigo_normalizado: str) -> ResultadoSintatico:
        entrada = ler_codigo_normalizado(codigo_normalizado)
        linha_fim = entrada[-1].linha if entrada else 1
        coluna_fim = entrada[-1].coluna + len(entrada[-1].terminal) if entrada else 1
        entrada.append(EntradaNormalizada(FIM, linha_fim, coluna_fim))

        pilha = [FIM, "P"]  # Topo da pilha na direita, como no artigo.
        indice = 0
        passos: list[Passo] = []
        limite = 50 * len(entrada) + 100  # Proteção contra regressões da gramática.

        for numero in range(1, limite + 1):
            topo = pilha[-1]
            atual = entrada[indice]
            pilha_texto = " ".join(pilha)
            fita_texto = " ".join(t.terminal for t in entrada[indice:])

            if topo == FIM and atual.terminal == FIM:
                passos.append(Passo(numero, pilha_texto, fita_texto, "Aceita"))
                return ResultadoSintatico(
                    True, passos,
                    "Código sintaticamente CORRETO segundo a gramática Pixel Move (LL(1)).",
                )

            if topo in NAO_TERMINAIS:
                producao = self.tabela_m.get((topo, atual.terminal))
                if producao is None:
                    esperados = sorted(
                        terminal for nt, terminal in self.tabela_m if nt == topo
                    )
                    mensagem = (
                        f"Erro sintático na linha {atual.linha}, coluna {atual.coluna}: "
                        f"encontrado {atual.terminal!r} com {topo!r} no topo da pilha. "
                        f"Esperado um de: {', '.join(repr(x) for x in esperados)}."
                    )
                    passos.append(Passo(numero, pilha_texto, fita_texto, f"ERRO: {mensagem}"))
                    return ResultadoSintatico(False, passos, mensagem)

                passos.append(Passo(numero, pilha_texto, fita_texto, texto_producao(topo, producao)))
                pilha.pop()
                pilha.extend(reversed(producao))
                continue

            if topo == atual.terminal:
                passos.append(Passo(numero, pilha_texto, fita_texto, f"Consome {atual.terminal!r}"))
                pilha.pop()
                indice += 1
                continue

            mensagem = (
                f"Erro sintático na linha {atual.linha}, coluna {atual.coluna}: "
                f"encontrado {atual.terminal!r}; esperado {topo!r}."
            )
            passos.append(Passo(numero, pilha_texto, fita_texto, f"ERRO: {mensagem}"))
            return ResultadoSintatico(False, passos, mensagem)

        raise RuntimeError("Número máximo de passos excedido; verifique a gramática.")

    def relatorio_m(self) -> str:
        def formatar_conjunto(conjunto: set[str]) -> str:
            return "{ " + ", ".join(repr(s) for s in sorted(conjunto)) + " }"

        resultado = [
            "PIXEL MOVE - GRAMÁTICA E TABELA PREDITIVA M",
            "=" * 49,
            "A tabela abaixo foi construída automaticamente usando FIRST e FOLLOW.",
            "Nenhum conflito LL(1) foi encontrado.",
            "",
            "GRAMÁTICA (idêntica à do artigo)",
        ]
        for nt, alternativas in GRAMATICA.items():
            for producao in alternativas:
                resultado.append("  " + texto_producao(nt, producao))
        resultado.extend(["", "CONJUNTOS FIRST E FOLLOW"])
        for nt in GRAMATICA:
            resultado.append(
                f"  {nt:2s}: FIRST = {formatar_conjunto(self.first[nt])} | "
                f"FOLLOW = {formatar_conjunto(self.follow[nt])}"
            )
        resultado.extend(["", "TABELA M (SOMENTE CÉLULAS NÃO VAZIAS)"])
        resultado.append("  Não terminal | Próximo token | Produção")
        resultado.append("  -------------+---------------+----------------------------")
        for (nt, terminal), producao in sorted(self.tabela_m.items()):
            resultado.append(f"  {nt:12s} | {terminal:13s} | {texto_producao(nt, producao)}")
        resultado.extend(["", "As demais células da tabela M correspondem a erro.", ""])
        return "\n".join(resultado)


def gerar_relatorio_sintatico(resultado: ResultadoSintatico) -> str:
    linhas = [
        "PIXEL MOVE - ANÁLISE SINTÁTICA PREDITIVA LL(1)",
        "=" * 52,
        "A pilha possui topo à DIREITA. $ representa fim da entrada.",
        "Cada linha registra o estado ANTES de executar a ação indicada.",
        "",
    ]
    cabecalhos = ("Passo", "Pilha", "Fita de entrada", "Saída/produção")
    dados = [
        (str(p.numero), p.pilha, p.fita_entrada, p.saida_producao)
        for p in resultado.passos
    ]
    largura = [max(len(h), *(len(l[i]) for l in dados)) for i, h in enumerate(cabecalhos)]
    linhas.append(" | ".join(h.ljust(largura[i]) for i, h in enumerate(cabecalhos)))
    linhas.append("-+-".join("-" * n for n in largura))
    linhas.extend(
        " | ".join(valor.ljust(largura[i]) for i, valor in enumerate(linha))
        for linha in dados
    )
    linhas.extend(["", "RESULTADO", resultado.mensagem, "", f"Total de passos: {len(dados)}", ""])
    return "\n".join(linhas)


"""Saida opcional legivel do rastro LL(1), sem alterar a fita integral obrigatoria."""


def gerar_relatorio_compacto(resultado: ResultadoSintatico, max_tokens: int = 14) -> str:
    """Resume visualmente a fita, preservando o registro completo no relatorio principal."""
    cabecalho = [
        "PIXEL MOVE - RASTRO SINTATICO COMPACTO",
        "Esta visualizacao abrevia a fita; consulte analise_sintatica.txt para a fita integral.",
        "",
        "Passo | Pilha | Fita de entrada (inicio) | Saida/producao",
        "------+-------+--------------------------+---------------",
    ]
    for passo in resultado.passos:
        tokens = passo.fita_entrada.split()
        inicio = " ".join(tokens[:max_tokens])
        if len(tokens) > max_tokens:
            inicio += f" ... (+{len(tokens) - max_tokens} tokens)"
        cabecalho.append(
            f"{passo.numero:>5} | {passo.pilha} | {inicio} | {passo.saida_producao}"
        )
    cabecalho.extend(["", "RESULTADO", resultado.mensagem, ""])
    return "\n".join(cabecalho)
