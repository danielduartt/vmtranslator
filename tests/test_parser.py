"""Testes do Parser: leitura, limpeza e navegação pelos comandos."""

from pathlib import Path

import pytest

from vmtranslator.parser import CommandType, Parser, VMSyntaxError

RAIZ = Path(__file__).resolve().parent.parent
PROJECT_07 = RAIZ / "projects" / "07"


def criar_parser(tmp_path: Path, fonte: str) -> Parser:
    """Grava `fonte` num .vm temporário e devolve um Parser para ele."""
    arquivo = tmp_path / "Teste.vm"
    arquivo.write_text(fonte, encoding="utf-8")
    return Parser(str(arquivo))


def todos_os_tokens(p: Parser) -> list[list[str]]:
    """Percorre o Parser do jeito que o Main vai fazer e coleta os tokens."""
    resultado = []
    while p.hasMoreCommands():
        p.advance()
        resultado.append(p.tokens)
    return resultado


@pytest.mark.parametrize(
    "fonte, esperado",
    [
        ("", []),
        ("// comentário de linha inteira\n", []),
        ("\n\n   \n\t\n", []),
        ("push constant 7 // comentário no fim\n", [["push", "constant", "7"]]),
        ("push constant 7//colado\n", [["push", "constant", "7"]]),
        ("   push    constant\t7   \n", [["push", "constant", "7"]]),
        ("push constant 7\r\nadd\r\n", [["push", "constant", "7"], ["add"]]),
        ("add\nsub\nneg", [["add"], ["sub"], ["neg"]]),
    ],
    ids=[
        "arquivo vazio",
        "só comentário",
        "só linhas em branco",
        "comentário no fim da linha",
        "comentário colado no comando",
        "espaços e tabs sobrando",
        "fim de linha do Windows (CRLF)",
        "última linha sem quebra",
    ],
)
def test_limpeza(tmp_path, fonte, esperado):
    assert todos_os_tokens(criar_parser(tmp_path, fonte)) == esperado


def test_guarda_numero_da_linha_original(tmp_path):
    p = criar_parser(tmp_path, "// cabeçalho\n\npush constant 1\n\nadd\n")
    numeros = []
    while p.hasMoreCommands():
        p.advance()
        numeros.append(p.linha)
    assert numeros == [3, 5]


def test_advance_sem_comandos_levanta_erro(tmp_path):
    p = criar_parser(tmp_path, "// nada aqui\n")
    assert not p.hasMoreCommands()
    with pytest.raises(IndexError):
        p.advance()


def test_arquivo_oficial_simple_add():
    p = Parser(str(PROJECT_07 / "StackArithmetic" / "SimpleAdd" / "SimpleAdd.vm"))
    assert todos_os_tokens(p) == [
        ["push", "constant", "7"],
        ["push", "constant", "8"],
        ["add"],
    ]
# ---------------------------------------------------------------------------
# Etapa 2: classificação, argumentos e erros
# ---------------------------------------------------------------------------


def primeiro_comando(tmp_path: Path, fonte: str):
    """Devolve (commandType, arg1, arg2) do primeiro comando da fonte."""
    p = criar_parser(tmp_path, fonte)
    p.advance()
    return p.commandType(), p.arg1(), p.arg2()


ARITMETICOS = ["add", "sub", "neg", "eq", "gt", "lt", "and", "or", "not"]


@pytest.mark.parametrize("comando", ARITMETICOS)
def test_comandos_aritmeticos(tmp_path, comando):
    # no caso aritmético, arg1 é o próprio comando e arg2 não existe
    assert primeiro_comando(tmp_path, comando) == (CommandType.C_ARITHMETIC, comando, None)


@pytest.mark.parametrize(
    "fonte, esperado",
    [
        ("push constant 7", (CommandType.C_PUSH, "constant", 7)),
        ("push local 0", (CommandType.C_PUSH, "local", 0)),
        ("pop argument 2", (CommandType.C_POP, "argument", 2)),
        ("pop this 6", (CommandType.C_POP, "this", 6)),
        ("push that 5", (CommandType.C_PUSH, "that", 5)),
        ("pop temp 7", (CommandType.C_POP, "temp", 7)),
        ("push pointer 1", (CommandType.C_PUSH, "pointer", 1)),
        ("pop static 8", (CommandType.C_POP, "static", 8)),
    ],
    ids=["constant", "local", "argument", "this", "that", "temp", "pointer", "static"],
)
def test_push_e_pop(tmp_path, fonte, esperado):
    assert primeiro_comando(tmp_path, fonte) == esperado


@pytest.mark.parametrize(
    "fonte, trecho_da_mensagem",
    [
        ("jump 3", "comando desconhecido"),
        ("Push constant 1", "comando desconhecido"),
        ("push constant", "espera 2 argumento"),
        ("push constant 1 2", "espera 2 argumento"),
        ("add 1", "espera 0 argumento"),
        ("push local x", "índice inválido"),
        ("push local -1", "índice inválido"),
        ("push heap 0", "segmento desconhecido"),
        ("pop constant 1", "pop constant"),
        ("push constant 32768", "fora do intervalo"),
        ("push temp 8", "temp 8"),
        ("push pointer 2", "pointer 2"),
    ],
    ids=[
        "comando inexistente",
        "maiúscula (VM diferencia)",
        "faltando índice",
        "argumento sobrando",
        "aritmético com argumento",
        "índice não numérico",
        "índice negativo",
        "segmento inexistente",
        "pop constant não existe",
        "constante maior que 32767",
        "temp vai de 0 a 7",
        "pointer só 0 ou 1",
    ],
)
def test_erros_de_sintaxe(tmp_path, fonte, trecho_da_mensagem):
    with pytest.raises(VMSyntaxError, match=trecho_da_mensagem):
        criar_parser(tmp_path, fonte)


def test_erro_informa_arquivo_e_linha(tmp_path):
    with pytest.raises(VMSyntaxError) as erro:
        criar_parser(tmp_path, "// cabeçalho\npush constant 1\n\nfoo\n")
    assert erro.value.linha == 4
    assert str(erro.value).endswith("Teste.vm:4: comando desconhecido: 'foo'")


ARQUIVOS_07 = sorted(PROJECT_07.rglob("*.vm"))


def test_project_07_tem_os_cinco_arquivos():
    # protege contra o problema de pasta que tivemos na Etapa 1
    assert [a.name for a in ARQUIVOS_07] == [
        "BasicTest.vm", "PointerTest.vm", "StaticTest.vm", "SimpleAdd.vm", "StackTest.vm",
    ]


@pytest.mark.parametrize("arquivo", ARQUIVOS_07, ids=lambda a: a.stem)
def test_arquivos_oficiais_sem_erro_de_sintaxe(arquivo):
    p = Parser(str(arquivo))
    while p.hasMoreCommands():
        p.advance()
        assert p.commandType() in (CommandType.C_ARITHMETIC, CommandType.C_PUSH, CommandType.C_POP)