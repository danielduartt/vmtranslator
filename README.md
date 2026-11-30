# VMTranslator — Tradutor VM → Assembly Hack

Tradutor da linguagem **VM** do [Nand2Tetris](https://www.nand2tetris.org/) para **Assembly Hack** (Projects 07 e 08), escrito em **Python** e gerenciado com **uv**, para a disciplina de Compiladores (UFMA).

O desenvolvimento é feito em duas partes: **Parte 1** (`push`/`pop` e aritmética) e **Parte 2** (fluxo, funções, bootstrap e diretórios). A entrega é única, ao final.

## Equipe

- **Daniel Nunes Duarte** — Matrícula: 20250013550
- **_Nome da dupla_** — Matrícula: _000000000_

🎥 **Vídeo de demonstração:** _link a ser adicionado_

## Como executar

Requisito: [uv](https://docs.astral.sh/uv/) (ele baixa o Python correto sozinho). Python 3.12+.

```bash
git clone <url-do-repositorio> && cd vmtranslator
uv sync                                    # cria a venv e instala tudo (usa o uv.lock)

uv run vmtranslator projects/07/StackArithmetic/SimpleAdd/SimpleAdd.vm
# gera projects/07/StackArithmetic/SimpleAdd/SimpleAdd.asm (na mesma pasta do .vm)
```

Depois, no **CPU Emulator**: *File → Load Script* → `SimpleAdd.tst` → *Run*. O teste passou se aparecer
`End of script - Comparison ended successfully`. O `.asm` fica ao lado do `.tst` porque é de lá que o script o carrega.

> Tradução de **diretórios** (`vmtranslator pasta/`) e bootstrap entram na Parte 2.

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

## Status

### Parte 1 — Project 07

- [x] Ambiente com uv e estrutura de pacotes
- [x] Parser: limpeza (comentários, linhas vazias, CRLF)
- [x] Parser: `commandType`, `arg1`, `arg2` e erros com número da linha
- [x] CodeWriter + Main: `push constant` e `add` (**SimpleAdd**)
- [x] `sub`, `neg`, `and`, `or`, `not`
- [ ] `eq`, `gt`, `lt` com rótulos únicos (**StackTest**)
- [ ] `local`, `argument`, `this`, `that`, `temp` (**BasicTest**)
- [ ] `pointer` e `static` (**PointerTest**, **StaticTest**)
- [ ] Tag `parte1`

### Parte 2 — Project 08

- [ ] `label`, `goto`, `if-goto` (**BasicLoop**, **FibonacciSeries**)
- [ ] `function` e `return` (**SimpleFunction**)
- [ ] `call` e bootstrap (**NestedCall**, **FibonacciElement**)
- [ ] Tradução de diretórios e `static` por arquivo (**StaticsTest**)

### Resultado dos testes oficiais

| Projeto | Teste | Resultado |
| --- | --- | --- |
| 07 | `StackArithmetic/SimpleAdd` | ⏳ gera o `.asm`; falta confirmar no CPU Emulator |
| 07 | `StackArithmetic/StackTest` | ⬜ não implementado |
| 07 | `MemoryAccess/BasicTest` | ⬜ não implementado |
| 07 | `MemoryAccess/PointerTest` | ⬜ não implementado |
| 07 | `MemoryAccess/StaticTest` | ⬜ não implementado |
| 08 | `ProgramFlow/BasicLoop` | ⬜ não implementado |
| 08 | `ProgramFlow/FibonacciSeries` | ⬜ não implementado |
| 08 | `FunctionCalls/SimpleFunction` | ⬜ não implementado |
| 08 | `FunctionCalls/NestedCall` | ⬜ não implementado |
| 08 | `FunctionCalls/FibonacciElement` | ⬜ não implementado |
| 08 | `FunctionCalls/StaticsTest` | ⬜ não implementado |

Legenda: ✅ passou · ⏳ falta confirmar no emulador · ⬜ não implementado

### Para concluir a entrega

- [ ] Os 11 testes passando no CPU Emulator
- [ ] Mínimo de 8 commits significativos, distribuídos entre as duas partes
- [ ] Vídeo (~10 min, os dois integrantes) e link neste README
- [ ] Preencher a equipe, "Desafios e aprendizados" e revisar "Uso de IA"

## Desafios e aprendizados

<!-- TODO (dupla): completar ao longo do desenvolvimento. -->

- **Entry point do uv:** `vmtranslator = "vmtranslator:main"` apontava para o subpacote `main/` em vez da função, causando `'module' object is not callable`. O caminho correto é `vmtranslator.main.main:main`.
- **Pasta de testes incompleta:** o teste que exige os cinco `.vm` do Project 07 pegou uma cópia parcial do Drive.

## Uso de Inteligência Artificial

| Item | Descrição |
| --- | --- |
| Ferramenta | Claude (claude.ai) |

**Finalidade:** orientar a organização do projeto e a configuração do uv, explicar a teoria da VM/pilha e propor o plano em etapas; a dupla escreve e revisa o código. <!-- TODO (dupla): ajustar conforme o uso real. -->

**Como foi validado:** testes unitários (`pytest`), `ruff` e os testes oficiais no CPU Emulator.