# VMTranslator — Tradutor VM → Assembly Hack

Tradutor da linguagem **VM** do [Nand2Tetris](https://www.nand2tetris.org/) para **Assembly Hack** (Projects 07 e 08), escrito em **Python** e gerenciado com **uv**, para a disciplina de Compiladores (UFMA).

O desenvolvimento é feito em duas partes: **Parte 1** (`push`/`pop` e aritmética) e **Parte 2** (fluxo, funções, bootstrap e diretórios). A entrega é única, ao final.

## Equipe

- **Daniel Nunes Duarte** — Matrícula: 20250013550
- **João Victor Oliveira Santos** — Matrícula: 20260001375

🎥 **Vídeo de demonstração:** [Link](https://drive.google.com/drive/folders/13mzWJHmPxKNrZ48XU2NOCBOCcbnIdOFS)

## Como executar

Requisito: [uv](https://docs.astral.sh/uv/) (ele baixa o Python correto sozinho). Python 3.12+.

```bash
git clone https://github.com/danielduartt/vmtranslator.git && cd vmtranslator
uv sync                                    # cria a venv e instala tudo (usa o uv.lock)

uv run vmtranslator projects/07/StackArithmetic/SimpleAdd/SimpleAdd.vm
# gera projects/07/StackArithmetic/SimpleAdd/SimpleAdd.asm (na mesma pasta do .vm)
```

Depois, no **CPU Emulator**: *File → Load Script* → `SimpleAdd.tst` → *Run*. O teste passou se aparecer
`End of script - Comparison ended successfully`. O `.asm` fica ao lado do `.tst` porque é de lá que o script o carrega.

Para traduzir um diretório com vários arquivos:

```bash
uv run vmtranslator projects/08/FunctionCalls/FibonacciElement/
# gera projects/08/FunctionCalls/FibonacciElement/FibonacciElement.asm
```

O tradutor percorre os arquivos em ordem alfabética e usa o nome de cada arquivo nos símbolos estáticos. Quando o diretório contém `Sys.vm`, o bootstrap inicializa `SP` em 256 e chama `Sys.init` com zero argumentos. A entrada por arquivo começa diretamente no primeiro comando.

## Testes

```bash
uv run pytest -v        # testes unitários (Parser, CodeWriter e Main)
uv run ruff check       # análise estática (equivalente ao go vet)
```

Os testes oficiais (`.tst`/`.cmp`) ficam em `projects/07` e `projects/08` e são rodados no CPU Emulator.

## Arquitetura

```
 Xxx.vm ──► Parser ──► Main ──► CodeWriter ──► Xxx.asm
            (entende)  (liga)   (escreve)
```

| Módulo | Responsabilidade | Não sabe nada de... |
| --- | --- | --- |
| `parser/` | Lê o `.vm`, remove comentários, classifica cada comando (`CommandType`), valida e informa **arquivo:linha** nos erros | Assembly |
| `codewriter/` | Transforma cada comando em Assembly Hack, com o comando VM como comentário no `.asm` | arquivos `.vm` |
| `main/` | Único que conhece os dois: lê a entrada, despacha cada comando e converte erros em mensagens e código de saída (0, 1 ou 2) | — |

```
src/vmtranslator/
├── parser/      command_type.py (enum + vocabulário) · parser.py
├── codewriter/  codewriter.py
└── main/        main.py
tests/           test_parser.py · test_codewriter.py · test_main.py
projects/        arquivos de teste oficiais (07 e 08)
```

**Decisões de projeto**

- **Parser valida tudo no construtor (*fail fast*):** um erro de sintaxe aparece antes de o `.asm` ser criado, então nunca sobra um `.asm` pela metade.
- **Exceção própria (`VMSyntaxError`):** separa "o `.vm` está errado" de "o tradutor tem um bug", que continua mostrando o *traceback*.
- **CodeWriter orientado a tabelas:** operações e segmentos são dicionários; o esqueleto do Assembly existe uma vez só.
- **Parte 2 estende, não reescreve:** novos tipos entram no enum, novos métodos no CodeWriter, e o Main só ganha ramos.

## Por que Python e uv

- **Python:** o tradutor é processamento de texto (ler `.vm`, gerar `.asm`), onde Python é direto e legível. O código fica próximo do pseudocódigo do livro (`hasMoreCommands`, `writePush`...). Escolha por praticidade; no JackCompiler usamos Go.
- **uv:** uma ferramenta só para versão do Python, venv, dependências e execução. O `uv.lock` trava as versões, então a dupla e o professor têm o mesmo ambiente com `uv sync`. É rápido e dispensa ativar venv (`uv run`).
- **Layout `src/`:** o pacote só é importável depois de instalado, então o teste que passa aqui passa em qualquer máquina.
- **Sem dependências de execução:** só a biblioteca padrão. `pytest` e `ruff` são dependências de **desenvolvimento**.

## Funcionalidades e resultados

O Project 07 cobre os oito segmentos de memória e os nove comandos aritméticos e lógicos. No Project 08, cada função tem seu próprio escopo para `label`, `goto` e `if-goto`. O protocolo de `function`, `call` e `return` suporta chamadas aninhadas e recursão.

Os 11 scripts `.tst` foram executados pelo núcleo do CPU Emulator oficial do Nand2Tetris (Web IDE). A saída de cada script coincidiu com o arquivo `.cmp` correspondente.

| Projeto | Teste | Entrada | Resultado |
| --- | --- | --- | --- |
| 07 | SimpleAdd | Arquivo | Passou |
| 07 | StackTest | Arquivo | Passou |
| 07 | BasicTest | Arquivo | Passou |
| 07 | PointerTest | Arquivo | Passou |
| 07 | StaticTest | Arquivo | Passou |
| 08 | BasicLoop | Arquivo | Passou |
| 08 | FibonacciSeries | Arquivo | Passou |
| 08 | SimpleFunction | Arquivo | Passou |
| 08 | NestedCall | Diretório | Passou |
| 08 | FibonacciElement | Diretório | Passou |
| 08 | StaticsTest | Diretório | Passou |

## Roteiro da demonstração

1. **Organização (2 min).** O primeiro integrante acompanha um comando do Parser ao Main e ao CodeWriter.
2. **Parte 1 (2 min).** No `BasicTest.asm`, mostre como `pop local` guarda o destino em R13. Abra `StackTest.asm`, explique um salto de comparação e rode `StackTest.tst` no CPU Emulator.
3. **Parte 2 (4 min).** O segundo integrante desenha o frame abaixo e acompanha uma chamada recursiva em `FibonacciElement.asm`. Mostre como `return` salva o endereço em R14 antes de gravar em `*ARG`. Execute `FibonacciElement.tst` até o resultado da comparação.
4. **Histórico (1 min).** Mostre `git log --oneline --decorate` e o commit marcado com `parte1`.
5. **Dificuldades (1 min).** A dupla explica um problema que observou e o teste que confirmou a solução.

```text
LCL     → primeira posição livre na entrada da função
LCL - 1   THAT do chamador
LCL - 2   THIS do chamador
LCL - 3   ARG do chamador
LCL - 4   LCL do chamador
LCL - 5   endereço de retorno
ARG     → primeiro argumento (com zero argumentos, coincide com LCL - 5)
```

## Desafios e aprendizados



- **Entry point do uv:** `vmtranslator = "vmtranslator:main"` apontava para o subpacote `main/` em vez da função, causando `'module' object is not callable`. O caminho correto é `vmtranslator.main.main:main`.
- **Pasta de testes incompleta:** o teste que exige os cinco `.vm` do Project 07 pegou uma cópia parcial do Drive.

## Uso de Inteligência Artificial

| Item | Descrição |
| --- | --- |
| Ferramenta | Claude (claude.ai) e Codex |

Claude auxiliou no planejamento inicial e na organização do projeto. Codex completou os segmentos e as comparações pendentes, implementou a parte 2 e verificou os resultados dos programas de teste.
