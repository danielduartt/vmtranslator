"""Testes do CodeWriter: confere o Assembly gerado para cada comando."""

import pytest

from vmtranslator.codewriter import CodeWriter


def gerar(tmp_path, escrever) -> str:
    """Roda `escrever(cw)` com um CodeWriter novo e devolve o texto do .asm."""
    caminho = tmp_path / "Teste.asm"
    with CodeWriter(str(caminho)) as cw:
        cw.setFileName("Teste")
        escrever(cw)
    return caminho.read_text(encoding="utf-8")


def instrucoes(asm: str) -> list[str]:
    """Só as instruções: sem comentários, sem linhas vazias, sem indentação."""
    return [
        linha.strip()
        for linha in asm.splitlines()
        if linha.strip() and not linha.strip().startswith("//")
    ]


@pytest.mark.parametrize("valor", [0, 7, 32767])
def test_push_constant(tmp_path, valor):
    asm = gerar(tmp_path, lambda cw: cw.writePush("constant", valor))
    assert instrucoes(asm) == [f"@{valor}", "D=A", "@SP", "A=M", "M=D", "@SP", "M=M+1"]


BINARIAS = {"add": "M=D+M", "sub": "M=M-D", "and": "M=D&M", "or": "M=D|M"}
UNARIAS = {"neg": "M=-M", "not": "M=!M"}


@pytest.mark.parametrize("comando, operacao", list(BINARIAS.items()), ids=list(BINARIAS))
def test_operacoes_binarias(tmp_path, comando, operacao):
    asm = gerar(tmp_path, lambda cw: cw.writeArithmetic(comando))
    assert asm.splitlines()[0] == f"// {comando}"
    assert instrucoes(asm) == ["@SP", "AM=M-1", "D=M", "A=A-1", operacao]


@pytest.mark.parametrize("comando, operacao", list(UNARIAS.items()), ids=list(UNARIAS))
def test_operacoes_unarias(tmp_path, comando, operacao):
    asm = gerar(tmp_path, lambda cw: cw.writeArithmetic(comando))
    assert asm.splitlines()[0] == f"// {comando}"
    # não mexem no SP: só olham o topo (SP-1) e trocam o valor ali mesmo
    assert instrucoes(asm) == ["@SP", "A=M-1", operacao]


def test_sub_calcula_x_menos_y():
    # x foi empilhado primeiro; y é o topo. x - y = M - D, nunca D - M.
    assert BINARIAS["sub"] == "M=M-D"


def test_comando_vm_vira_comentario_antes_do_assembly(tmp_path):
    asm = gerar(tmp_path, lambda cw: cw.writePush("constant", 17))
    assert asm.splitlines()[0] == "// push constant 17"


def test_sequencia_mantem_a_ordem(tmp_path):
    def escrever(cw):
        cw.writePush("constant", 7)
        cw.writePush("constant", 8)
        cw.writeArithmetic("add")

    asm = gerar(tmp_path, escrever)
    comentarios = [linha for linha in asm.splitlines() if linha.startswith("//")]
    assert comentarios == ["// push constant 7", "// push constant 8", "// add"]
    assert len(instrucoes(asm)) == 7 + 7 + 5


@pytest.mark.parametrize(
    "chamada",
    [
        lambda cw: cw.writeArithmetic("eq"),
        lambda cw: cw.writeArithmetic("gt"),
        lambda cw: cw.writeArithmetic("lt"),
        lambda cw: cw.writePush("local", 0),
        lambda cw: cw.writePop("local", 0),
    ],
    ids=["eq", "gt", "lt", "push local", "pop local"],
)
def test_comandos_ainda_nao_implementados(tmp_path, chamada):
    # TRANSITÓRIO: apague cada caso desta lista quando implementar o comando.
    with pytest.raises(NotImplementedError):
        gerar(tmp_path, chamada)