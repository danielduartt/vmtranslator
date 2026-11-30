"""Testes do Parser: leitura, limpeza e navegação pelos comandos."""

from pathlib import Path

import pytest

from vmtranslator.parser import Parser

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