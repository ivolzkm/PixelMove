# Demonstração prática — Pixel Move

## Objetivo e escopo
Implementamos **análise léxica** e **análise sintática preditiva LL(1)** conforme a gramática do artigo. Não implementamos avaliação semântica nem movimentação gráfica.

## Roteiro para demonstração (5 a 7 minutos)

### 1. Apresentar a gramática (40 s)
Mostre `parser_ll1.py`, principalmente `GRAMATICA`. Explique: `P` é o símbolo inicial, `L` é uma lista de comandos, `C` escolhe um tipo de comando, `D` declara variáveis, `A` atribui, `M` move, `I` é condicional e `R` é repetição. `ε` encerra listas e continuações opcionais. O `senao` é obrigatório na gramática entregue.

### 2. Executar entrada válida (60 s)
```powershell
python main.py exemplos/exemplo_artigo.txt --saida demonstracao_valida
```
Abra `demonstracao_valida/analise_lexica.txt`: tabela de tokens, lexemas, regex e linhas; depois tabela de símbolos. Explique que o lexer não verifica a sintaxe. Abra `codigo_normalizado.txt` e mostre `id` e `num`. Abra `analise_sintatica.txt` e observe as colunas pilha, fita e produção. Mostre a última linha: **Aceita**.

### 3. Explicar a tabela M (60 s)
Abra `demonstracao_valida/tabela_m.txt`. Ela é calculada dos conjuntos FIRST/FOLLOW. Exemplo: `M[C,pixel] = C → D` e `M[C,mover] = C → M`. Nenhuma célula contém escolhas conflitantes, logo a gramática é LL(1).

### 4. Mostrar independência do parser (40 s)
```powershell
python main.py --sintatico demonstracao_valida/codigo_normalizado.txt --saida demonstracao_parser
```
O parser **lê o Arquivo 2 do disco**; ele não recebe os tokens diretamente do lexer.

### 5. Demonstrar erro sintático (60 s)
```powershell
python main.py exemplos/erro_sintatico.txt --saida demonstracao_erro
```
O lexer aceita `pixel x = ;` porque todos os caracteres/tokens são reconhecíveis. O parser rejeita por faltar um `id` ou `num` na expressão. Mostre o diagnóstico do **primeiro erro**.

### 6. Demonstrar erro léxico (40 s)
```powershell
python main.py exemplos/erro_lexico.txt --saida demonstracao_lexico
```
O lexer interrompe o processamento em um caractere não permitido; o parser não roda.

### 7. Demonstrar a confiabilidade (40 s)
```powershell
python -m unittest discover -s testes -v
```
Explique que os testes cobrem entradas válidas e inválidas, FIRST/FOLLOW, tabela M, rastreamento de pilha, posição de erros e CLI no Windows.

## Perguntas frequentes

**Por que usar LL(1)?** O parser lê da esquerda para a direita, realiza uma derivação mais à esquerda e escolhe uma produção observando um token à frente.

**Como a pilha funciona?** Ela inicia em `$ P`. Quando o topo é não terminal, consulta-se `M[topo, token]`. A produção selecionada é empilhada na ordem inversa. Quando é terminal igual ao token, ambos são consumidos.

**O que é FIRST?** Conjunto dos tokens que podem iniciar uma cadeia derivada de um símbolo/produção. **FOLLOW?** Conjunto dos tokens que podem aparecer imediatamente após um não terminal em alguma derivação.

**Por que `pixel1` é `id`, não `pixel`?** O lexer consome o maior lexema válido e só então compara seu texto integral com a lista de palavras reservadas.

**Por que `x = 1;` sem declaração é aceito?** A sintaxe está válida. Detectar variável não declarada depende de análise semântica, fora do escopo solicitado.

**Por que não há interpretação dos movimentos?** A parte prática solicita analisador léxico e analisador sintático, não execução do programa.

## Checklist de entrega
- [ ] Testes passando em Windows e Linux
- [ ] Exemplo válido gerando os arquivos obrigatórios
- [ ] Erro sintático apresentando apenas a primeira falha
- [ ] Erro léxico interrompendo a execução
- [ ] Tabela M correspondente à gramática do artigo
- [ ] README com comandos claros
- [ ] Demonstração ensaiada e saídas conferidas
