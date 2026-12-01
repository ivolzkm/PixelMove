# Pixel Move — Trabalho de Compiladores: parte prática

Implementação **individual, em Python**, da análise léxica e da análise sintática preditiva **LL(1)** da linguagem Pixel Move, de acordo com o artigo teórico *Pixel Move: Proposta de Linguagem e Análises Léxica e Sintática* e com o enunciado da parte prática da disciplina.

**Não é um jogo nem um interpretador:** a entrega implementa as duas etapas solicitadas, produz os arquivos `.txt` obrigatórios e informa se o código é sintaticamente válido. Não executa os comandos de movimentação.

## 1. Requisitos e execução

- **Python 3.10 ou superior**; utiliza somente a biblioteca padrão.
- Arquivo de entrada: texto UTF-8 com código escrito na linguagem Pixel Move.
- Sistema operacional: Windows, Linux ou macOS.

No terminal, dentro da pasta do projeto:

```bash
python main.py exemplos/exemplo_artigo.txt
```

No Windows, dependendo da instalação, use `py main.py exemplos/exemplo_artigo.txt`.

Por padrão, os arquivos são escritos em `saida/`. Para escolher a pasta:

```bash
python main.py exemplos/exemplo_artigo.txt --saida minha_saida
```

Para **executar apenas o analisador sintático**, lendo novamente o Arquivo 2 gerado anteriormente:

```bash
python main.py --sintatico saida/codigo_normalizado.txt --saida saida_parser
```

Para testar um código inválido:

```bash
python main.py exemplos/erro_sintatico.txt --saida saida_erro
```

## 2. Arquivos gerados

| Nome | Exigência do enunciado | Conteúdo |
|---|---|---|
| `analise_lexica.txt` | Arquivo 1 | Tabela de tokens/lexemas/expressões regulares/linha, com coluna e estado do autômato; tabela de símbolos e constantes numéricas. |
| `codigo_normalizado.txt` | Arquivo 2 | O mesmo código com identificadores substituídos por `id` e números por `num`. |
| `analise_sintatica.txt` | Arquivo 3 | Tabela com **passo, pilha, fita de entrada e saída/produção**; aceitação ou primeiro erro sintático. |
| `tabela_m.txt` | **Adicional para conferência** | Produções, FIRST, FOLLOW e tabela M utilizada pelo parser; comprova ausência de conflitos LL(1). |

A execução também apresenta o resultado no **console**.

O arquivo normalizado apresenta os terminais separados por espaços, como `pixel id = num ;`. Isso é proposital: permite ao parser distinguir os marcadores `id` e `num` dos lexemas originais, e preserva a numeração das linhas. **O parser lê o Arquivo 2 de fato**; não recebe uma lista interna de tokens do lexer.

## 3. Regras da linguagem

- Declaração: `pixel x = 10;`
- Atribuição: `x = x + 1;`
- Movimento para coordenadas absolutas: `mover(x, 0);`
- Condicional com `senao` obrigatório: `se (x == 1) { mover(0, 0); } senao { mover(1, 1); }`
- Repetição: `enquanto (x < 3) { x = x + 1; }`
- Operadores aritméticos `+` e `-`; relacionais `<`, `>`, `==`; atribuição `=`.
- Identificador: `[A-Za-z][A-Za-z0-9]*`; inteiro não negativo: `[0-9]+`.
- Uma expressão aritmética admite **no máximo uma operação binária**. Não há operador unário `-`, precedência de expressões compostas, parênteses aritméticos, strings, números decimais, comentários nem funções.
- O parser permite listas vazias de comandos porque a gramática teórica contém `L → ε`.

A gramática implementada **não foi alterada em relação ao artigo**:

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

## 4. Como funcionam os analisadores

**Análise léxica (`lexer.py`):** percorre o texto caractere a caractere. Começa em `q0`; letras levam a `qID` (palavras reservadas são verificadas depois de completar o lexema), dígitos levam a `qNUM`, `=` leva a `q=` ou `q==`, operadores aritméticos a `qAR`, comparações a `qREL` e delimitadores a `qESP`. O reconhecimento de `==` tem prioridade sobre `=`. O analisador lexical **não valida declarações, blocos ou produções sintáticas**. A tabela de símbolos registra identificadores e literais inteiros distintos, suas categorias e ocorrências.

**Análise sintática (`parser_ll1.py`):** calcula os conjuntos FIRST/FOLLOW; constrói a tabela `M[não_terminal, próximo_token]` e verifica conflitos LL(1). Inicia a pilha em `$ P`, com o topo à direita. Se o topo for não terminal, consulta M, desempilha o não terminal e empilha a produção em ordem inversa; se for terminal igual ao próximo token, consome ambos. Aceita quando pilha e entrada chegam juntas a `$`. Em caso de falha, indica **somente o primeiro erro**, com linha, coluna no Arquivo 2, símbolo encontrado e símbolo(s) esperado(s).

**Limites intencionais:** não faz análise semântica, avaliação de expressões nem movimentação real. Por exemplo, `x = 1;` é sintaticamente válido mesmo sem uma declaração anterior de `x`; verificar isso exigiria outra etapa do compilador.

## 5. Estrutura do projeto

```text
PixelMove_Compiladores_Pratico/
├── main.py                  # Interface de linha de comando e escrita dos txt
├── lexer.py                 # AFD, tokens, tabela de símbolos e normalização
├── parser_ll1.py            # GLC, FIRST/FOLLOW, tabela M, pilha e diagnóstico
├── exemplos/
│   ├── exemplo_artigo.txt   # Exemplo integral enviado na parte teórica
│   ├── trecho_artigo_44_passos.txt
│   ├── valido_simples.txt
│   ├── valido_aninhado.txt
│   ├── erro_lexico.txt
│   ├── erro_sintatico.txt
│   └── erro_sem_senao.txt
├── testes/
│   └── test_pixelmove.py
├── saida_exemplo/            # Saídas reais do exemplo do artigo
├── GUIA_APRESENTACAO.md     # Preparação para demonstração e defesa oral
└── README.md
```

## 6. Testes automatizados

Execute:

```bash
python -m unittest discover -s testes -v
```

Os testes verificam reconhecimento léxico; diferenciação de palavra reservada versus identificador; `=` versus `==`; linhas e colunas; caracteres inválidos; separação entre análise léxica e sintática; FIRST/FOLLOW/M sem conflitos; comandos válidos, inválidos e aninhados; primeiro erro sintático; leitura independente do Arquivo 2; e geração dos arquivos.

Como **verificação cruzada com o artigo**, o parser deve aceitar o exemplo integral e reconhecer o trecho `enquanto` da análise teórica em **44 passos**, incluindo o passo `Aceita`.

## 7. Exemplos de erro

**Erro léxico:** `pixel posição = 10;` contém `ç`, não permitido em identificadores pela especificação do artigo. O lexer informa a linha e a coluna, e o processo para sem submeter código inválido ao parser.

**Erro sintático:** `pixel x = ;` contém apenas tokens válidos, mas falta uma expressão após `=`. O lexer aceita os tokens e o parser rejeita a sequência, registrando na tabela de execução qual produção esperava.

**Ausência de `senao`:** a gramática exige o bloco `senao` em toda condicional, portanto `se (1 < 2) { mover(0,0); }` é rejeitado.

## 8. Escopo do enunciado

O requisito da parte prática é **implementar os métodos de análise léxica e sintática**, não a execução da linguagem. Os arquivos `analise_lexica.txt`, `codigo_normalizado.txt` e `analise_sintatica.txt` cobrem as saídas pedidas. `tabela_m.txt`, testes automatizados e documentação são materiais adicionais para auditoria e apresentação.
