# Guia de demonstração — Pixel Move

## Roteiro sugerido (3–5 minutos)

1. **Contexto (20–30 s):** "Na parte teórica, definimos a linguagem Pixel Move e formalizamos sua gramática. Nesta parte prática, implementei os analisadores léxico e sintático, sem alterar a gramática do artigo."
2. **Lexer (45 s):** abra `lexer.py`. Explique que ele parte de `q0`, forma lexemas e classifica os resultados em terminais (`pixel`, `id`, `num`, `=`, etc.). O reconhecimento usa estados do autômato; `pixel` é palavra reservada, `pixel1` é identificador.
3. **Execute o exemplo (40 s):** `python main.py exemplos/exemplo_artigo.txt`. Abra `saida/analise_lexica.txt` e mostre os tokens com expressões regulares/linhas e a tabela de símbolos (`x`, `y`, `limite`, `0`, `1`, `3`).
4. **Código normalizado (30 s):** abra `saida/codigo_normalizado.txt`. Mostre `pixel id = num ;` e explique que o parser lê **este arquivo**, e não a string original.
5. **Parser (60 s):** abra `parser_ll1.py` e `saida/tabela_m.txt`. Explique FIRST/FOLLOW, tabela M sem conflitos, pilha inicial `$ P` (topo à direita) e as ações de expandir, consumir e aceitar. Abra `saida/analise_sintatica.txt` e aponte as três colunas exigidas.
6. **Validação negativa (40 s):** execute `python main.py exemplos/erro_sintatico.txt --saida saida_erro`. Explique que `;` é um token reconhecível, mas não é uma expressão; por isso o erro é **sintático**, não léxico.
7. **Fechamento (20 s):** "A implementação reproduz o trabalho teórico e gera os relatórios exigidos. Uma etapa futura seria a análise semântica e a interpretação dos comandos de movimentação."

## Perguntas prováveis

**O que são lexema e token?** Lexema é o trecho concreto do código (`limite`); token é a categoria reconhecida (`id`).

**O lexer valida sintaxe?** Não. Ele reconhece caracteres e lexemas separadamente. `pixel x = ;` é aceitável lexicalmente, mas inválido sintaticamente.

**Como diferencia `pixel` e `pixel1`?** Ambos percorrem `qID`. Depois de formar o lexema completo, apenas uma correspondência exata com a lista de palavras reservadas recebe token de palavra reservada.

**Como diferencia `=` e `==`?** Após ler `=`, examina o próximo caractere. Dois sinais consecutivos produzem `==`, que representa comparação; um sinal produz `=`, que representa atribuição.

**Por que LL(1)?** O parser lê a entrada da esquerda para a direita, constrói derivação mais à esquerda e utiliza um token de antecipação. A tabela M não tem células conflitantes.

**O que são FIRST e FOLLOW?** FIRST reúne os terminais que podem iniciar cadeias derivadas de um símbolo; FOLLOW reúne os terminais que podem aparecer imediatamente após um não terminal em uma derivação. Ambos orientam o preenchimento da tabela M.

**Qual a função da tabela M?** Selecionar a produção com base no não terminal no topo da pilha e no token atual da fita de entrada.

**O que significa ε?** Cadeia vazia. `T → ε` permite expressões sem operação adicional; `L → ε` permite encerrar uma lista de comandos.

**Por que o parser aceita variável não declarada?** Porque essa verificação é semântica. A parte prática exige somente análise léxica e sintática.

**O personagem se move?** Não. A execução de `mover` seria responsabilidade de um interpretador, fora do escopo desta entrega.

**O parser analisa o exemplo completo?** Sim. A demonstração de 44 passos do artigo trata de um trecho; a implementação percorre o programa completo e gera seu próprio rastro integral.

**Como um erro é identificado?** Se não existe entrada `M[topo, token]` ou se um terminal no topo não coincide com o token lido, o parser interrompe na primeira inconsistência e informa os símbolos esperados.
