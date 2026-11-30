"""Os 11 testes oficiais (.tst/.cmp dos Projects 07 e 08) rodando no pytest.

Cada caso traduz a entrada (arquivo ou diretório) com o próprio `traduzir()` e
executa o `.tst` no simulador de `hack_sim`. É uma verificação automática e
rápida; a validação final continua sendo o CPU Emulator oficial.

O teste trabalha numa CÓPIA da pasta, para não deixar .asm dentro de `projects/`.
"""

import shutil
from pathlib import Path

import pytest
from hack_sim import executar_tst

from vmtranslator.main.main import traduzir

PROJECTS = Path(__file__).resolve().parent.parent / "projects"

# (pasta do teste, entrada) -- entrada None significa "o diretório inteiro"
CASOS = [
    ("07/StackArithmetic/SimpleAdd", "SimpleAdd.vm"),
    ("07/StackArithmetic/StackTest", "StackTest.vm"),
    ("07/MemoryAccess/BasicTest", "BasicTest.vm"),
    ("07/MemoryAccess/PointerTest", "PointerTest.vm"),
    ("07/MemoryAccess/StaticTest", "StaticTest.vm"),
    ("08/ProgramFlow/BasicLoop", "BasicLoop.vm"),
    ("08/ProgramFlow/FibonacciSeries", "FibonacciSeries.vm"),
    ("08/FunctionCalls/SimpleFunction", "SimpleFunction.vm"),
    ("08/FunctionCalls/NestedCall", None),
    ("08/FunctionCalls/FibonacciElement", None),
    ("08/FunctionCalls/StaticsTest", None),
]


@pytest.mark.parametrize("pasta, entrada", CASOS, ids=[Path(c[0]).name for c in CASOS])
def test_comparison_ended_successfully(tmp_path, pasta, entrada):
    origem = PROJECTS / pasta
    assert origem.is_dir(), f"pasta de teste ausente: {origem}"

    nome = origem.name
    copia = tmp_path / nome
    shutil.copytree(origem, copia)

    traduzir(str(copia if entrada is None else copia / entrada))

    ok, mensagem = executar_tst(copia / f"{nome}.tst")
    assert ok, mensagem