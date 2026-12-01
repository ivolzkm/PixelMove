"""Visualizador opcional da Pixel Move (Python + Tkinter, sem dependencias externas).

Executar na raiz do projeto: python visualizador.py exemplos/exemplo_artigo.txt
Nao substitui os analisadores lexicos/sintaticos nem altera a gramatica.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from lexer import AnalisadorLexico, ErroLexico, gerar_codigo_normalizado
from parser_ll1 import AnalisadorSintatico


class ErroExecucao(Exception):
    pass


@dataclass(frozen=True)
class Movimento:
    x: int
    y: int
    linha: int
    descricao: str


COMANDOS = frozenset({"pixel", "id", "mover", "se", "enquanto"})


class Interpretador:
    """Interpreta apenas construcoes permitidas pela GLC ja validada pelo parser."""

    def __init__(self, tokens, max_comandos: int = 10000, max_movimentos: int = 2000):
        self.tokens = tokens
        self.indice = 0
        self.variaveis: dict[str, int] = {}
        self.movimentos: list[Movimento] = []
        self.max_comandos = max_comandos
        self.max_movimentos = max_movimentos
        self.executados = 0

    def atual(self):
        return self.tokens[self.indice] if self.indice < len(self.tokens) else None

    def consumir(self, categoria: str):
        tok = self.atual()
        if tok is None or tok.categoria != categoria:
            raise ErroExecucao(f"Erro interno no interpretador: esperado {categoria}.")
        self.indice += 1
        return tok

    def operando(self):
        tok = self.atual()
        if tok.categoria == "num":
            self.consumir("num")
            return ("numero", int(tok.lexema), tok.linha)
        if tok.categoria == "id":
            self.consumir("id")
            return ("variavel", tok.lexema, tok.linha)
        raise ErroExecucao("Operando inesperado.")

    def expressao(self):
        primeiro = self.operando()
        if self.atual() and self.atual().categoria in {"+", "-"}:
            op = self.atual().categoria
            self.consumir(op)
            return ("expressao", primeiro, op, self.operando())
        return primeiro

    def condicao(self):
        esquerdo = self.operando()
        op = self.atual().categoria
        if op not in {"<", ">", "=="}:
            raise ErroExecucao("Operador relacional inesperado.")
        self.consumir(op)
        return ("condicao", esquerdo, op, self.operando())

    def lista(self, fim: str | None = None):
        comandos = []
        while self.atual() is not None and self.atual().categoria in COMANDOS:
            comandos.append(self.comando())
        if fim is not None:
            self.consumir(fim)
        return comandos

    def comando(self):
        tok = self.atual()
        tipo, linha = tok.categoria, tok.linha
        if tipo in {"pixel", "id"}:
            if tipo == "pixel":
                self.consumir("pixel")
                nome = self.consumir("id").lexema
                declarar = True
            else:
                nome = self.consumir("id").lexema
                declarar = False
            self.consumir("=")
            expr = self.expressao()
            self.consumir(";")
            return ("atribuir", nome, declarar, expr, linha)
        if tipo == "mover":
            self.consumir("mover")
            self.consumir("(")
            x = self.operando()
            self.consumir(",")
            y = self.operando()
            self.consumir(")")
            self.consumir(";")
            return ("mover", x, y, linha)
        if tipo == "se":
            self.consumir("se")
            self.consumir("(")
            cond = self.condicao()
            self.consumir(")")
            self.consumir("{")
            verdadeiro = self.lista("}")
            self.consumir("senao")
            self.consumir("{")
            falso = self.lista("}")
            return ("se", cond, verdadeiro, falso, linha)
        if tipo == "enquanto":
            self.consumir("enquanto")
            self.consumir("(")
            cond = self.condicao()
            self.consumir(")")
            self.consumir("{")
            corpo = self.lista("}")
            return ("enquanto", cond, corpo, linha)
        raise ErroExecucao(f"Comando nao suportado na linha {linha}.")

    def valor(self, expr):
        tipo = expr[0]
        if tipo == "numero":
            return expr[1]
        if tipo == "variavel":
            nome = expr[1]
            if nome not in self.variaveis:
                raise ErroExecucao(f"Linha {expr[2]}: variavel {nome!r} utilizada antes da declaracao.")
            return self.variaveis[nome]
        if tipo == "expressao":
            a, op, b = self.valor(expr[1]), expr[2], self.valor(expr[3])
            return a + b if op == "+" else a - b
        if tipo == "condicao":
            a, op, b = self.valor(expr[1]), expr[2], self.valor(expr[3])
            return {"<": lambda: a < b, ">": lambda: a > b, "==": lambda: a == b}[op]()
        raise ErroExecucao(f"Expressao invalida: {tipo}")

    def executar_lista(self, comandos):
        for cmd in comandos:
            self.executados += 1
            if self.executados > self.max_comandos:
                raise ErroExecucao(
                    "Limite de execucao atingido (possivel laco infinito). "
                    "Revise a condicao do enquanto."
                )
            tipo = cmd[0]
            if tipo == "atribuir":
                _, nome, declarar, expr, linha = cmd
                if declarar and nome in self.variaveis:
                    raise ErroExecucao(f"Linha {linha}: variavel {nome!r} ja declarada.")
                if not declarar and nome not in self.variaveis:
                    raise ErroExecucao(f"Linha {linha}: variavel {nome!r} nao declarada.")
                self.variaveis[nome] = self.valor(expr)
            elif tipo == "mover":
                _, x, y, linha = cmd
                if len(self.movimentos) >= self.max_movimentos:
                    raise ErroExecucao("Limite de movimentos excedido.")
                pos_x, pos_y = self.valor(x), self.valor(y)
                self.movimentos.append(Movimento(pos_x, pos_y, linha, f"mover({pos_x}, {pos_y})"))
            elif tipo == "se":
                _, cond, verdadeiro, falso, _ = cmd
                self.executar_lista(verdadeiro if self.valor(cond) else falso)
            elif tipo == "enquanto":
                _, cond, corpo, _ = cmd
                while self.valor(cond):
                    self.executados += 1  # Contabiliza iteracoes inclusive com corpo vazio.
                    if self.executados > self.max_comandos:
                        raise ErroExecucao("Limite de execucao atingido (possivel laco infinito).")
                    self.executar_lista(corpo)

    def processar(self) -> list[Movimento]:
        comandos = self.lista()
        if self.atual() is not None:
            raise ErroExecucao("Sobrou entrada apos o processamento.")
        self.executar_lista(comandos)
        return self.movimentos


def simular(codigo: str, max_comandos: int = 10000) -> list[Movimento]:
    """Lexer + parser LL(1) obrigatorios; interpretacao apenas depois da validacao."""
    tokens = AnalisadorLexico().analisar(codigo)
    normalizado = gerar_codigo_normalizado(codigo, tokens)
    resultado = AnalisadorSintatico().analisar(normalizado)
    if not resultado.valido:
        raise ErroExecucao(resultado.mensagem)
    return Interpretador(tokens, max_comandos=max_comandos).processar()


class JanelaPixelMove:
    TAMANHO = 580
    MARGEM = 36

    def __init__(self, movimentos: list[Movimento], arquivo: str):
        self.movimentos = movimentos
        self.index = 0
        self.atual_x = 0.0
        self.atual_y = 0.0
        self.alvo_x = 0
        self.alvo_y = 0
        self.origem_x = 0.0
        self.origem_y = 0.0
        self.quadro = 0
        self.quadros_por_movimento = 12
        self.rodando = False
        self.after_id = None

        self.root = tk.Tk()
        # SPRITE_PIXELMOVE_PATO
        caminho_sprite = Path(__file__).resolve().parent / "assets" / "pato.png"
        self.sprite = tk.PhotoImage(file=str(caminho_sprite))
        self.root.title("Pixel Move | Visualizador 2D")
        self.root.resizable(False, False)

        corpo = ttk.Frame(self.root, padding=14)
        corpo.pack(fill="both", expand=True)
        ttk.Label(corpo, text="Pixel Move — execução visual", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(corpo, text=f"Arquivo: {Path(arquivo).name} | {len(movimentos)} movimentos").pack(anchor="w", pady=(0, 10))
        self.canvas = tk.Canvas(corpo, width=self.TAMANHO, height=self.TAMANHO, bg="#0c1624", highlightthickness=0)
        self.canvas.pack()

        botoes = ttk.Frame(corpo)
        botoes.pack(fill="x", pady=(12, 5))
        self.btn_iniciar = ttk.Button(botoes, text="Iniciar / continuar", command=self.iniciar)
        self.btn_iniciar.pack(side="left", padx=(0, 8))
        ttk.Button(botoes, text="Pausar", command=self.pausar).pack(side="left", padx=(0, 8))
        ttk.Button(botoes, text="Reiniciar", command=self.reiniciar).pack(side="left")
        ttk.Label(botoes, text="Velocidade").pack(side="left", padx=(22, 6))
        self.velocidade = tk.DoubleVar(value=5.0)
        ttk.Scale(botoes, from_=1, to=10, variable=self.velocidade, length=120).pack(side="left")
        self.status = tk.StringVar(value="Pronto. Clique em Iniciar / continuar.")
        ttk.Label(corpo, textvariable=self.status, font=("Consolas", 10)).pack(anchor="w", pady=(6, 0))
        self.preparar_grade()
        self.desenhar()
        self.root.protocol("WM_DELETE_WINDOW", self.fechar)

    def preparar_grade(self):
        pontos = [(0, 0)] + [(p.x, p.y) for p in self.movimentos]
        minimo_x = min(p[0] for p in pontos)
        maximo_x = max(p[0] for p in pontos)
        minimo_y = min(p[1] for p in pontos)
        maximo_y = max(p[1] for p in pontos)
        largura = max(maximo_x - minimo_x, 4)
        altura = max(maximo_y - minimo_y, 4)
        self.escala = min((self.TAMANHO - 2 * self.MARGEM) / (largura + 1),
                          (self.TAMANHO - 2 * self.MARGEM) / (altura + 1), 72)
        self.centro_x = (minimo_x + maximo_x) / 2
        self.centro_y = (minimo_y + maximo_y) / 2
        self.passos_grade = max(1, int(max(largura, altura) / 14) + 1)
        self.limites = (minimo_x, maximo_x, minimo_y, maximo_y)

    def ponto(self, x, y):
        return (self.TAMANHO / 2 + (x - self.centro_x) * self.escala,
                self.TAMANHO / 2 - (y - self.centro_y) * self.escala)

    def desenhar(self):
        c = self.canvas
        c.delete("all")
        x0, x1, y0, y1 = self.limites
        for x in range(x0, x1 + 1, self.passos_grade):
            px, _ = self.ponto(x, 0)
            c.create_line(px, 0, px, self.TAMANHO, fill="#263448")
            c.create_text(px + 4, self.TAMANHO - 12, anchor="w", fill="#8798ad", text=str(x), font=("Consolas", 8))
        for y in range(y0, y1 + 1, self.passos_grade):
            _, py = self.ponto(0, y)
            c.create_line(0, py, self.TAMANHO, py, fill="#263448")
            c.create_text(8, py - 5, anchor="w", fill="#8798ad", text=str(y), font=("Consolas", 8))
        percurso = [(0, 0)] + [(p.x, p.y) for p in self.movimentos[:self.index]]
        if len(percurso) > 1:
            coordenadas = [num for p in percurso for num in self.ponto(*p)]
            c.create_line(*coordenadas, fill="#36b5ff", width=2, dash=(4, 4))
        px, py = self.ponto(self.atual_x, self.atual_y)
        c.create_image(px, py, image=self.sprite, anchor="center")
        c.create_text(
            px + 43, py - 31, fill="white", anchor="w",
            text=f"({self.atual_x:.1f}, {self.atual_y:.1f})"
        )

    def iniciar(self):
        if self.rodando:
            return
        if self.index >= len(self.movimentos):
            self.reiniciar()
        self.rodando = True
        self.animar()

    def pausar(self):
        self.rodando = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def reiniciar(self):
        self.pausar()
        self.index = 0
        self.quadro = 0
        self.atual_x = self.atual_y = 0.0
        self.status.set("Pronto. Clique em Iniciar / continuar.")
        self.desenhar()

    def animar(self):
        if not self.rodando:
            return
        if self.index >= len(self.movimentos):
            self.rodando = False
            self.status.set(f"Concluído: {len(self.movimentos)} movimentos.")
            return
        destino = self.movimentos[self.index]
        if self.quadro == 0:
            self.origem_x, self.origem_y = self.atual_x, self.atual_y
        self.quadro += 1
        t = self.quadro / self.quadros_por_movimento
        self.atual_x = self.origem_x + (destino.x - self.origem_x) * t
        self.atual_y = self.origem_y + (destino.y - self.origem_y) * t
        self.status.set(f"Movimento {self.index + 1}/{len(self.movimentos)} | linha {destino.linha}: {destino.descricao}")
        self.desenhar()
        if self.quadro >= self.quadros_por_movimento:
            self.index += 1
            self.quadro = 0
        intervalo = max(18, int(95 / self.velocidade.get()))
        self.after_id = self.root.after(intervalo, self.animar)

    def fechar(self):
        self.pausar()
        self.root.destroy()

    def executar(self):
        self.root.mainloop()


def main() -> int:
    args = argparse.ArgumentParser(description="Visualizador 2D opcional para Pixel Move")
    args.add_argument("arquivo", type=Path, help="Código-fonte Pixel Move (.txt)")
    args.add_argument("--limite", type=int, default=10000, help="Limite de comandos para evitar laços infinitos")
    opcoes = args.parse_args()
    try:
        if opcoes.limite < 1:
            raise ErroExecucao("O limite deve ser positivo.")
        codigo = opcoes.arquivo.read_text(encoding="utf-8-sig")
        movimentos = simular(codigo, max_comandos=opcoes.limite)
        print(f"Código validado. {len(movimentos)} movimentos para visualizar.")
        JanelaPixelMove(movimentos, str(opcoes.arquivo)).executar()
    except (ErroLexico, ErroExecucao, OSError, UnicodeError, tk.TclError) as erro:
        print(f"Não foi possível visualizar: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
