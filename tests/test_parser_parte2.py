"""Testes do Parser para a Parte 2: fluxo (label, goto, if-goto) e funções."""

from pathlib import Path

import pytest

from vmtranslator.parser import CommandType, Parser, VMSyntaxError

RAIZ = Path(__file__).resolve().parent.parent
PROJECT_08 = RAIZ / "projects" / "08"


def criar_parser(tmp_path: Path, fonte: str) -> Parser:
    arquivo = tmp_path / "Teste.vm"
    arquivo.write_text(fonte, encoding="utf-8")
    return Parser(str(arquivo))


def primeiro_comando(tmp_path: Path, fonte: str):
    """Devolve (commandType, arg1, arg2) do primeiro comando da fonte."""
    p = criar_parser(tmp_path, fonte)
    p.advance()
    return p.commandType(), p.arg1(), p.arg2()


@pytest.mark.parametrize(
    "fonte, esperado",
    [
        ("label LOOP", (CommandType.C_LABEL, "LOOP", None)),
        ("goto END", (CommandType.C_GOTO, "END", None)),
        ("if-goto LOOP_START", (CommandType.C_IF, "LOOP_START", None)),
        ("function Main.fib 2", (CommandType.C_FUNCTION, "Main.fib", 2)),
        ("function Sys.init 0", (CommandType.C_FUNCTION, "Sys.init", 0)),
        ("call Main.fib 1", (CommandType.C_CALL, "Main.fib", 1)),
        ("call Sys.init 0", (CommandType.C_CALL, "Sys.init", 0)),
        ("return", (CommandType.C_RETURN, None, None)),
    ],
    ids=["label", "goto", "if-goto", "function", "function sem locais",
         "call", "call sem argumentos", "return"],
)
def test_comandos_da_parte_2(tmp_path, fonte, esperado):
    assert primeiro_comando(tmp_path, fonte) == esperado


@pytest.mark.parametrize(
    "nome",
    ["LOOP_START", "Sys.init", "_x", "a.b$c:d", "Main.main$ret.0", "L1"],
)
def test_nomes_validos_de_simbolo(tmp_path, nome):
    # mesmos caracteres que o Assembler do Hack aceita em símbolos
    assert primeiro_comando(tmp_path, f"label {nome}")[1] == nome


def test_comentario_no_fim_da_linha_nao_vira_argumento(tmp_path):
    assert primeiro_comando(tmp_path, "if-goto LOOP   // volta se != 0") == (
        CommandType.C_IF, "LOOP", None,
    )


@pytest.mark.parametrize(
    "fonte, trecho_da_mensagem",
    [
        ("label", "espera 1 argumento"),
        ("goto A B", "espera 1 argumento"),
        ("if-goto", "espera 1 argumento"),
        ("label 1ABC", "símbolo inválido"),
        ("goto A-B", "símbolo inválido"),
        ("if-goto A,B", "símbolo inválido"),
        ("function Main.f", "espera 2 argumento"),
        ("function Main.f 1 2", "espera 2 argumento"),
        ("function Main.f x", "índice inválido"),
        ("function Main.f -1", "índice inválido"),
        ("call Main.f", "espera 2 argumento"),
        ("call Main.f x", "índice inválido"),
        ("call Main.f 32768", "contagem acima"),
        ("return 0", "espera 0 argumento"),
        ("Return", "comando desconhecido"),
        ("If-Goto X", "comando desconhecido"),
    ],
    ids=[
        "label sem rótulo", "goto com argumento sobrando", "if-goto sem rótulo",
        "rótulo começa com dígito", "hífen no rótulo", "vírgula no rótulo",
        "function sem nVars", "function com argumento sobrando", "nVars não numérico",
        "nVars negativo", "call sem nArgs", "nArgs não numérico",
        "nArgs acima do limite", "return com argumento",
        "maiúscula em return", "maiúscula em if-goto",
    ],
)
def test_erros_de_sintaxe_da_parte_2(tmp_path, fonte, trecho_da_mensagem):
    with pytest.raises(VMSyntaxError, match=trecho_da_mensagem):
        criar_parser(tmp_path, fonte)


def test_erro_da_parte_2_informa_a_linha(tmp_path):
    with pytest.raises(VMSyntaxError) as erro:
        criar_parser(tmp_path, "function Main.f 0\n// comentário\n\ngoto 9X\n")
    assert erro.value.linha == 4
    assert str(erro.value).endswith("Teste.vm:4: símbolo inválido: '9X'")


def test_programa_completo_mantem_a_ordem(tmp_path):
    p = criar_parser(
        tmp_path,
        "function Main.fib 0\n"
        "push argument 0\n"
        "if-goto RECURSAO\n"
        "push constant 1\n"
        "return\n"
        "label RECURSAO\n"
        "call Main.fib 1\n"
        "return\n",
    )
    tipos = []
    while p.hasMoreCommands():
        p.advance()
        tipos.append(p.commandType())
    assert tipos == [
        CommandType.C_FUNCTION, CommandType.C_PUSH, CommandType.C_IF,
        CommandType.C_PUSH, CommandType.C_RETURN, CommandType.C_LABEL,
        CommandType.C_CALL, CommandType.C_RETURN,
    ]


# ---------------------------------------------------------------------------
# Arquivos oficiais do Project 08
# ---------------------------------------------------------------------------

ARQUIVOS_08 = sorted(PROJECT_08.rglob("*.vm"))


def test_project_08_tem_os_nove_arquivos():
    # protege contra uma pasta incompleta: sem isto, o teste parametrizado
    # abaixo rodaria menos casos e continuaria "passando"
    assert [a.relative_to(PROJECT_08).as_posix() for a in ARQUIVOS_08] == [
        "FunctionCalls/FibonacciElement/Main.vm",
        "FunctionCalls/FibonacciElement/Sys.vm",
        "FunctionCalls/NestedCall/Sys.vm",
        "FunctionCalls/SimpleFunction/SimpleFunction.vm",
        "FunctionCalls/StaticsTest/Class1.vm",
        "FunctionCalls/StaticsTest/Class2.vm",
        "FunctionCalls/StaticsTest/Sys.vm",
        "ProgramFlow/BasicLoop/BasicLoop.vm",
        "ProgramFlow/FibonacciSeries/FibonacciSeries.vm",
    ]


@pytest.mark.parametrize(
    "arquivo", ARQUIVOS_08, ids=lambda a: f"{a.parent.name}/{a.stem}"
)
def test_arquivos_oficiais_08_sem_erro_de_sintaxe(arquivo):
    p = Parser(str(arquivo))
    assert p.hasMoreCommands()
    while p.hasMoreCommands():
        p.advance()
        assert isinstance(p.commandType(), CommandType)