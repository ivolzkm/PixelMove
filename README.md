# 🎮 Pixel Move — Compiladores

> Uma pequena linguagem de programação para movimentar pixels. O desafio? Construir seu próprio compilador!

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white) ![Parser](https://img.shields.io/badge/Parser-LL(1)-orange) ![Dependências](https://img.shields.io/badge/Dependências-Zero-brightgreen)

## 🕹️ Sobre o projeto

Pixel Move é uma linguagem de programação desenvolvida para a disciplina de Autômatos, Computabilidade e Complexidade.

Este projeto implementa duas etapas de um compilador:

- 🔍 **Análise léxica:** identifica os tokens do código.
- 🧠 **Análise sintática:** verifica se o código respeita a gramática LL(1).

O projeto valida o código, mas não executa os comandos de movimentação.

## 🚀 Como executar

Você só precisa do Python 3.10 ou superior. Nenhuma biblioteca externa é necessária!

```bash
python main.py exemplos/exemplo_artigo.txt
```

Para testar um código com erro:

```bash
python main.py exemplos/erro_sintatico.txt
```

Para executar somente o analisador sintático:

```bash
python main.py --sintatico saida/codigo_normalizado.txt
```

Para personalizar a pasta de saída:

```bash
python main.py exemplos/exemplo_artigo.txt --saida minha_saida
```

## 👾 Programando em Pixel Move

```text
pixel x = 0;

enquanto (x < 3) {
    mover(x, 0);
    x = x + 1;
}

se (x == 3) {
    mover(3, 1);
} senao {
    mover(0, 0);
}
```

| Comando | Função |
|---|---|
| `pixel` | Declara uma variável |
| `mover` | Define uma movimentação |
| `se` / `senao` | Estrutura condicional |
| `enquanto` | Estrutura de repetição |
| `=` | Atribuição |
| `+` / `-` | Operações aritméticas |
| `<` / `>` / `==` | Comparações |

## ⚙️ Por trás dos bastidores

```mermaid
flowchart TD
    A[Código-fonte] --> B[Analisador léxico]
    B --> C[Tokens e tabela de símbolos]
    B --> D[Código normalizado]
    D --> E[Parser LL1]
    E --> F{Código válido?}
    F -->|Sim| G[Aceito]
    F -->|Não| H[Erro sintático]
    style G fill:#238636,color:#fff
    style H fill:#da3633,color:#fff
    style B fill:#306998,color:#fff
    style E fill:#8957e5,color:#fff
```

### 🔍 Analisador léxico

Transforma o código-fonte em tokens utilizando um autômato finito determinístico.

```text
pixel jogador = 10;
         ↓
pixel id = num ;
```

Também registra os identificadores, constantes e suas ocorrências.

### 🧠 Analisador sintático

Lê o código normalizado e utiliza:

- Gramática livre de contexto (GLC);
- Conjuntos FIRST e FOLLOW;
- Tabela preditiva M;
- Pilha de análise LL(1).

Caso encontre um erro, informa sua localização e os símbolos esperados.

## 📜 Gramática

A mesma gramática definida na parte teórica do trabalho:

```text
P → L
L → C L | ε
C → D | A | M | I | R
D → pixel id = E ;
A → id = E ;
M → mover ( V , V ) ;
I → se ( Q ) { L } senao { L }
R → enquanto ( Q ) { L }
Q → V O V
O → < | > | ==
E → V T
T → + V | - V | ε
V → id | num
```

## 📂 Arquivos gerados

Todos os resultados são salvos, por padrão, na pasta `saida/`.

| Arquivo | Conteúdo |
|---|---|
| `analise_lexica.txt` | Tokens e tabela de símbolos |
| `codigo_normalizado.txt` | Código com `id` e `num` |
| `analise_sintatica.txt` | Passos da análise preditiva |
| `tabela_m.txt` | FIRST, FOLLOW e tabela M |

Os três primeiros arquivos correspondem às entregas obrigatórias.

## 🐛 Encontrando erros

**Erro léxico ❌**

```text
pixel posição = 10;
```

Caracteres acentuados não são permitidos nos identificadores.

**Erro sintático ❌**

```text
pixel x = ;
```

Está faltando uma expressão após a atribuição.

**Código válido ✅**

```text
pixel x = 10;
x = x + 1;
mover(x, 0);
```

## 📁 Estrutura do projeto

```text
PixelMove/
├── main.py
├── lexer.py
├── parser_ll1.py
├── exemplos/
├── testes/
├── saida_exemplo/
├── GUIA_APRESENTACAO.md
└── README.md
```

## 🧪 Testes automatizados

```bash
python -m unittest discover -s testes -v
```

Os testes verificam o reconhecimento dos tokens, a tabela LL(1), a detecção de erros e a geração dos arquivos.

O trecho de repetição apresentado no artigo deve ser reconhecido em exatamente **44 passos**.

## 🎓 Projeto acadêmico

**Disciplina:** Autômatos, Computabilidade e Complexidade  
**Curso:** Informática Biomédica — UFCSPA  
**Implementação:** Python

---

*Do código-fonte à aceitação, um token de cada vez.* 👾
