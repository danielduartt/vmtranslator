"""Testes do Main: liga o Parser ao CodeWriter e trata os erros da CLI."""

import shutil
from pathlib import Path

from vmtranslator.main.main import main, traduzir

RAIZ = Path(__file__).resolve().parent.parent
SIMPLE_ADD = RAIZ / "projects" / "07" / "StackArithmetic" / "SimpleAdd" / "SimpleAdd.vm"


def criar_vm(tmp_path: Path, fonte: str, nome: str = "Teste.vm") -> Path:
    arquivo = tmp_path / nome
    arquivo.write_text(fonte, encoding="utf-8")
    return arquivo


def test_traduzir_gera_asm_ao_lado_do_vm(tmp_path):
    vm = criar_vm(tmp_path, "push constant 7\n")
    saida = traduzir(str(vm))
    assert saida == tmp_path / "Teste.asm"
    assert saida.is_file()


def test_traduzir_simple_add_oficial(tmp_path):
    copia = tmp_path / "SimpleAdd.vm"
    shutil.copy(SIMPLE_ADD, copia)
    asm = traduzir(str(copia)).read_text(encoding="utf-8")
    instrucoes = [
        linha.strip()
        for linha in asm.splitlines()
        if linha.strip() and not linha.startswith("//")
    ]
    assert instrucoes[0] == "@7"
    assert instrucoes[7] == "@8"
    assert instrucoes[-1] == "M=D+M"
    assert len(instrucoes) == 19  # 7 + 7 + 5


def test_main_sem_argumentos_mostra_uso(capsys):
    assert main([]) == 2
    assert "uso:" in capsys.readouterr().err


def test_main_sucesso(tmp_path, capsys):
    vm = criar_vm(tmp_path, "push constant 1\n")
    assert main([str(vm)]) == 0
    assert (tmp_path / "Teste.asm").is_file()
    assert "gerado:" in capsys.readouterr().out


def test_main_erro_de_sintaxe_nao_deixa_asm(tmp_path, capsys):
    vm = criar_vm(tmp_path, "push constant 1\nfoo\n")
    assert main([str(vm)]) == 1
    assert "Teste.vm:2: comando desconhecido" in capsys.readouterr().err
    assert not (tmp_path / "Teste.asm").exists()


def test_main_arquivo_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "NaoExiste.vm")]) == 1
    assert "erro:" in capsys.readouterr().err


def test_main_entrada_que_nao_e_vm(tmp_path, capsys):
    txt = criar_vm(tmp_path, "push constant 1\n", nome="Teste.txt")
    assert main([str(txt)]) == 1
    assert "esperado um arquivo .vm" in capsys.readouterr().err