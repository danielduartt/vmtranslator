"""Testes do Main para a Parte 2: tradução de diretórios e regra do bootstrap."""

from pathlib import Path

from vmtranslator.main.main import main, traduzir

PROGRAMA_SIMPLES = "function {nome}.f 0\npush constant 1\nreturn\n"


def criar_dir(tmp_path: Path, arquivos: dict[str, str], nome: str = "Prog") -> Path:
    """Cria uma pasta com os arquivos dados ({'Main.vm': 'texto', ...})."""
    pasta = tmp_path / nome
    pasta.mkdir()
    for arquivo, texto in arquivos.items():
        (pasta / arquivo).write_text(texto, encoding="utf-8")
    return pasta


def instrucoes(caminho: Path) -> list[str]:
    return [
        linha.strip()
        for linha in caminho.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.strip().startswith("//")
    ]


def test_diretorio_gera_asm_com_o_nome_da_pasta_dentro_dela(tmp_path):
    pasta = criar_dir(tmp_path, {"Main.vm": PROGRAMA_SIMPLES.format(nome="Main")})
    assert traduzir(str(pasta)) == pasta / "Prog.asm"
    assert (pasta / "Prog.asm").is_file()


def test_diretorio_com_barra_no_final(tmp_path):
    pasta = criar_dir(tmp_path, {"Main.vm": PROGRAMA_SIMPLES.format(nome="Main")})
    assert traduzir(str(pasta) + "/") == pasta / "Prog.asm"


def test_traduz_todos_os_arquivos_em_ordem_alfabetica(tmp_path):
    pasta = criar_dir(
        tmp_path,
        {
            "Zeta.vm": PROGRAMA_SIMPLES.format(nome="Zeta"),
            "Alfa.vm": PROGRAMA_SIMPLES.format(nome="Alfa"),
            "Main.vm": PROGRAMA_SIMPLES.format(nome="Main"),
        },
    )
    ins = instrucoes(traduzir(str(pasta)))
    posicoes = [ins.index(f"({nome}.f)") for nome in ("Alfa", "Main", "Zeta")]
    assert posicoes == sorted(posicoes)


def test_ignora_arquivos_que_nao_sao_vm_e_subpastas(tmp_path):
    pasta = criar_dir(
        tmp_path,
        {"Main.vm": PROGRAMA_SIMPLES.format(nome="Main"), "LEIAME.txt": "function Lixo.f 0"},
    )
    sub = pasta / "sub"
    sub.mkdir()
    (sub / "Outro.vm").write_text("function Outro.f 0\n", encoding="utf-8")
    (pasta / "Antigo.asm").write_text("(Antigo.f)\n", encoding="utf-8")  # saída de uma execução anterior

    asm = "\n".join(instrucoes(traduzir(str(pasta))))
    assert "(Main.f)" in asm
    for intruso in ("Lixo", "Outro", "Antigo"):
        assert intruso not in asm


# ---------------------------------------------------------------------------
# Bootstrap: só para diretório que contém Sys.vm
# ---------------------------------------------------------------------------


def test_bootstrap_e_a_primeira_coisa_quando_ha_sys_vm(tmp_path):
    pasta = criar_dir(
        tmp_path,
        {
            "Main.vm": PROGRAMA_SIMPLES.format(nome="Main"),
            "Sys.vm": "function Sys.init 0\nreturn\n",
        },
    )
    ins = instrucoes(traduzir(str(pasta)))
    assert ins[:4] == ["@256", "D=A", "@SP", "M=D"]
    assert "@Sys.init" in ins


def test_sem_sys_vm_nao_gera_bootstrap(tmp_path):
    # BasicLoop, FibonacciSeries e SimpleFunction falhariam com bootstrap
    pasta = criar_dir(tmp_path, {"Main.vm": PROGRAMA_SIMPLES.format(nome="Main")})
    ins = instrucoes(traduzir(str(pasta)))
    assert "@256" not in ins
    assert "@Sys.init" not in ins


def test_arquivo_sys_vm_sozinho_nao_gera_bootstrap(tmp_path):
    # a regra é para DIRETÓRIO com Sys.vm; entrada de um arquivo nunca tem bootstrap
    pasta = criar_dir(tmp_path, {"Sys.vm": "function Sys.init 0\nreturn\n"})
    ins = instrucoes(traduzir(str(pasta / "Sys.vm")))
    assert "@256" not in ins


def test_bootstrap_vem_antes_do_codigo_dos_arquivos(tmp_path):
    pasta = criar_dir(
        tmp_path,
        {
            "Main.vm": PROGRAMA_SIMPLES.format(nome="Main"),
            "Sys.vm": "function Sys.init 0\nreturn\n",
        },
    )
    ins = instrucoes(traduzir(str(pasta)))
    assert ins.index("@256") < ins.index("(Main.f)") < ins.index("(Sys.init)")


# ---------------------------------------------------------------------------
# static: um espaço de nomes por arquivo
# ---------------------------------------------------------------------------


def test_static_usa_o_nome_de_cada_arquivo(tmp_path):
    pasta = criar_dir(
        tmp_path,
        {
            "Class1.vm": "push constant 1\npop static 0\n",
            "Class2.vm": "push constant 2\npop static 0\n",
        },
    )
    ins = instrucoes(traduzir(str(pasta)))
    assert "@Class1.0" in ins
    assert "@Class2.0" in ins  # mesmo índice 0, variáveis diferentes


def test_label_de_mesmo_nome_em_arquivos_diferentes_nao_colide(tmp_path):
    # fora de função o rótulo ganha o nome do arquivo como prefixo
    pasta = criar_dir(
        tmp_path,
        {"A.vm": "label LOOP\ngoto LOOP\n", "B.vm": "label LOOP\ngoto LOOP\n"},
    )
    ins = instrucoes(traduzir(str(pasta)))
    assert "(A$LOOP)" in ins
    assert "(B$LOOP)" in ins


# ---------------------------------------------------------------------------
# Erros
# ---------------------------------------------------------------------------


def test_diretorio_sem_vm_e_erro_de_entrada(tmp_path, capsys):
    pasta = criar_dir(tmp_path, {"leia-me.txt": "nada aqui"})
    assert main([str(pasta)]) == 1
    assert "sem arquivos .vm" in capsys.readouterr().err


def test_erro_de_sintaxe_em_qualquer_arquivo_nao_deixa_asm(tmp_path, capsys):
    pasta = criar_dir(
        tmp_path,
        {"Class1.vm": "push constant 1\n", "Class2.vm": "push constant 2\nfoo\n"},
    )
    assert main([str(pasta)]) == 1
    assert "Class2.vm:2: comando desconhecido" in capsys.readouterr().err
    assert not (pasta / "Prog.asm").exists()


def test_main_traduz_diretorio_com_sucesso(tmp_path, capsys):
    pasta = criar_dir(tmp_path, {"Main.vm": PROGRAMA_SIMPLES.format(nome="Main")})
    assert main([str(pasta)]) == 0
    assert "gerado:" in capsys.readouterr().out