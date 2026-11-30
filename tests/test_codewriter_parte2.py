"""Testes do CodeWriter para a Parte 2: fluxo, function, call, return e bootstrap.

Dois estilos, de propósito:
  - estruturais: olham o texto gerado (rótulos, escopo, nomes);
  - de comportamento: executam o .asm no simulador (hack_sim) e conferem a RAM.
    São eles que provam, por exemplo, que `return` restaura o frame do chamador.
"""

import pytest
from hack_sim import executar, montar

from vmtranslator.codewriter import CodeWriter
from vmtranslator.main.main import traduzir

# LCL, ARG, THIS e THAT que o "chamador" tinha antes de um call
FRAME_DO_CHAMADOR = {1: 111, 2: 222, 3: 333, 4: 444}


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


def rotulos(asm: str) -> list[str]:
    """Nomes dos rótulos declarados, na ordem: '(X)' vira 'X'."""
    return [i[1:-1] for i in instrucoes(asm) if i.startswith("(")]


def rodar_vm(tmp_path, fonte: str, ram: dict[int, int] | None = None, ciclos: int = 3000):
    """Traduz um programa VM (Parser + CodeWriter + Main) e o executa."""
    vm = tmp_path / "Teste.vm"
    vm.write_text(fonte, encoding="utf-8")
    return executar(traduzir(str(vm)).read_text(encoding="utf-8"), ram=ram, ciclos=ciclos)


# ---------------------------------------------------------------------------
# Rótulos: label, goto e if-goto (estrutura)
# ---------------------------------------------------------------------------


def test_label_goto_e_if_usam_o_escopo_da_funcao(tmp_path):
    def escrever(cw):
        cw.writeFunction("Main.f", 0)
        cw.writeLabel("LOOP")
        cw.writeGoto("LOOP")
        cw.writeIf("LOOP")

    ins = instrucoes(gerar(tmp_path, escrever))
    assert "(Main.f$LOOP)" in ins
    assert ins.count("@Main.f$LOOP") == 2  # um do goto e um do if-goto


def test_mesmo_rotulo_em_funcoes_diferentes_nao_colide(tmp_path):
    def escrever(cw):
        cw.writeFunction("Main.f", 0)
        cw.writeLabel("LOOP")
        cw.writeFunction("Main.g", 0)
        cw.writeLabel("LOOP")

    asm = gerar(tmp_path, escrever)
    assert rotulos(asm) == ["Main.f", "Main.f$LOOP", "Main.g", "Main.g$LOOP"]
    montar(asm)  # o Assembler recusaria um rótulo declarado duas vezes


def test_rotulo_fora_de_funcao_usa_o_nome_do_arquivo(tmp_path):
    asm = gerar(tmp_path, lambda cw: cw.writeLabel("LOOP"))
    assert rotulos(asm) == ["Teste$LOOP"]


def test_novo_arquivo_reinicia_o_escopo(tmp_path):
    def escrever(cw):
        cw.writeFunction("A.f", 0)
        cw.setFileName("B")  # outro .vm: não pode herdar a função do anterior
        cw.writeLabel("X")

    assert rotulos(gerar(tmp_path, escrever)) == ["A.f", "B$X"]


# ---------------------------------------------------------------------------
# Fluxo (comportamento)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "condicao, saltou",
    [
        ("push constant 0", False),
        ("push constant 1", True),
        ("push constant 7", True),
        ("push constant 0\nnot", True),  # -1 é o "verdadeiro" do Hack
    ],
    ids=["zero não salta", "um salta", "qualquer não-zero salta", "-1 salta"],
)
def test_if_goto_salta_se_a_condicao_for_diferente_de_zero(tmp_path, condicao, saltou):
    m = rodar_vm(
        tmp_path,
        f"{condicao}\nif-goto PULA\npush constant 111\nlabel PULA\npush constant 222\n",
        ram={0: 256},
    )
    esperado = [222] if saltou else [111, 222]
    assert m.ram[256 : 256 + len(esperado)] == esperado
    assert m.ram[0] == 256 + len(esperado)  # a condição foi desempilhada


def test_goto_salta_sempre(tmp_path):
    m = rodar_vm(
        tmp_path,
        "goto FIM\npush constant 111\nlabel FIM\npush constant 222\n",
        ram={0: 256},
    )
    assert m.ram[256] == 222
    assert m.ram[0] == 257


# ---------------------------------------------------------------------------
# function
# ---------------------------------------------------------------------------


def test_function_declara_o_rotulo_com_o_nome_da_funcao(tmp_path):
    asm = gerar(tmp_path, lambda cw: cw.writeFunction("Foo.bar", 0))
    assert instrucoes(asm) == ["(Foo.bar)"]  # com 0 locais não empilha nada


def test_function_zera_os_locais_mesmo_com_lixo_na_pilha(tmp_path):
    lixo = {256: 999, 257: 999, 258: 999, 259: 999}
    m = rodar_vm(tmp_path, "function Foo.f 3\n", ram={0: 256, **lixo})
    assert m.ram[256:259] == [0, 0, 0]
    assert m.ram[259] == 999  # não mexe além dos nVars locais
    assert m.ram[0] == 259


def test_function_sem_locais_nao_mexe_na_pilha(tmp_path):
    m = rodar_vm(tmp_path, "function Foo.f 0\n", ram={0: 256, 256: 999})
    assert m.ram[0] == 256
    assert m.ram[256] == 999


# ---------------------------------------------------------------------------
# call
# ---------------------------------------------------------------------------


def test_cada_call_tem_rotulo_de_retorno_proprio(tmp_path):
    def escrever(cw):
        cw.writeFunction("Main.main", 0)
        cw.writeCall("Foo.f", 0)
        cw.writeCall("Foo.f", 1)
        cw.writeCall("Bar.g", 2)
        cw.writeFunction("Main.outra", 0)
        cw.writeCall("Foo.f", 0)

    asm = gerar(tmp_path, escrever)
    retornos = [r for r in rotulos(asm) if "$ret." in r]
    assert len(retornos) == 4
    assert len(set(retornos)) == 4  # nenhum repetido, nem entre funções
    assert retornos[:3] == ["Main.main$ret.0", "Main.main$ret.1", "Main.main$ret.2"]
    assert retornos[3].startswith("Main.outra$ret.")
    montar(asm)


@pytest.mark.parametrize("n_args", [0, 1, 2, 3])
def test_call_monta_o_frame_e_reposiciona_arg_e_lcl(tmp_path, n_args):
    argumentos = "\n".join(f"push constant {10 + i}" for i in range(n_args))
    m = rodar_vm(
        tmp_path,
        f"{argumentos}\ncall Foo.f {n_args}\nfunction Foo.f 0\n",
        ram={0: 256, **FRAME_DO_CHAMADOR},
    )
    topo_antes = 256 + n_args  # onde o frame começa: logo acima dos argumentos
    assert m.ram[topo_antes] == m.simbolos["Teste$ret.0"]  # endereço de retorno
    assert m.ram[topo_antes + 1 : topo_antes + 5] == [111, 222, 333, 444]  # LCL ARG THIS THAT
    assert m.ram[2] == 256  # ARG = SP - 5 - nArgs: aponta para o argument 0
    assert m.ram[1] == topo_antes + 5  # LCL = SP
    assert m.ram[0] == topo_antes + 5


# ---------------------------------------------------------------------------
# return (e call + return juntos)
# ---------------------------------------------------------------------------


def test_return_devolve_o_valor_e_restaura_o_frame(tmp_path):
    m = rodar_vm(
        tmp_path,
        "push constant 3\n"
        "push constant 4\n"
        "call Foo.soma 2\n"
        "label FIM\n"
        "goto FIM\n"
        "function Foo.soma 0\n"
        "push argument 0\n"
        "push argument 1\n"
        "add\n"
        "return\n",
        ram={0: 256, **FRAME_DO_CHAMADOR},
    )
    assert m.ram[256] == 7  # o resultado ocupa o lugar do argument 0
    assert m.ram[0] == 257  # SP = ARG + 1: os argumentos foram descartados
    assert [m.ram[i] for i in (1, 2, 3, 4)] == [111, 222, 333, 444]  # frame restaurado


def test_return_com_zero_argumentos_nao_perde_o_endereco_de_retorno(tmp_path):
    # Com 0 argumentos, *ARG é a mesma posição do endereço de retorno. Se o
    # return gravar o valor antes de salvar o endereço, o salto vai para o lixo.
    m = rodar_vm(
        tmp_path,
        "call Foo.c 0\n"
        "push constant 99\n"
        "label FIM\n"
        "goto FIM\n"
        "function Foo.c 0\n"
        "push constant 42\n"
        "return\n",
        ram={0: 256, **FRAME_DO_CHAMADOR},
    )
    assert m.ram[256:258] == [42, 99]  # 99 só existe se o retorno voltou ao lugar certo
    assert m.ram[0] == 258


def test_return_descarta_os_locais_da_funcao(tmp_path):
    m = rodar_vm(
        tmp_path,
        "push constant 5\n"
        "call Foo.f 1\n"
        "label FIM\n"
        "goto FIM\n"
        "function Foo.f 2\n"
        "push constant 7\n"
        "pop local 0\n"
        "push constant 8\n"
        "pop local 1\n"
        "push local 0\n"
        "push local 1\n"
        "add\n"
        "return\n",
        ram={0: 256, **FRAME_DO_CHAMADOR},
    )
    assert m.ram[256] == 15
    assert m.ram[0] == 257


def test_chamada_aninhada_preserva_os_locais_do_chamador(tmp_path):
    # A.f guarda 5 em local 0, chama B.g e depois ainda precisa do local 0.
    # Só funciona se o return de B.g restaurar o LCL de A.f.
    m = rodar_vm(
        tmp_path,
        "call A.f 0\n"
        "label FIM\n"
        "goto FIM\n"
        "function A.f 1\n"
        "push constant 5\n"
        "pop local 0\n"
        "call B.g 0\n"
        "push local 0\n"
        "add\n"
        "return\n"
        "function B.g 0\n"
        "push constant 10\n"
        "return\n",
        ram={0: 256, **FRAME_DO_CHAMADOR},
    )
    assert m.ram[256] == 15  # 10 (de B.g) + 5 (local 0 de A.f)
    assert m.ram[0] == 257
    assert [m.ram[i] for i in (1, 2, 3, 4)] == [111, 222, 333, 444]


# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------


def test_bootstrap_comeca_com_sp_igual_a_256_e_chama_sys_init(tmp_path):
    ins = instrucoes(gerar(tmp_path, lambda cw: cw.writeInit()))
    assert ins[:4] == ["@256", "D=A", "@SP", "M=D"]
    assert "@Sys.init" in ins


def test_bootstrap_e_um_call_completo_nao_um_simples_goto(tmp_path):
    def escrever(cw):
        cw.writeInit()
        cw.writeFunction("Sys.init", 0)

    m = executar(gerar(tmp_path, escrever), ram={0: 999}, ciclos=500)
    assert m.ram[0] == 261  # SP: 256 + frame de 5 posições
    assert m.ram[1] == 261  # LCL
    assert m.ram[2] == 256  # ARG: Sys.init não tem argumentos
    # o endereço de retorno é o do rótulo que o call declara logo após o salto
    retornos = [ender for nome, ender in m.simbolos.items() if "$ret." in nome]
    assert m.ram[256] in retornos