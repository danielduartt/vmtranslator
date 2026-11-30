"""Simulador mínimo do computador Hack, usado só pelos testes.

Serve para testar o COMPORTAMENTO do Assembly gerado (o que fica na RAM depois
de executar), em vez de comparar o texto linha a linha. Assim os testes não
quebram se o CodeWriter passar a gerar um Assembly diferente porém correto.

Ele NÃO substitui o CPU Emulator oficial: é uma segunda opinião, rápida e
automática, que roda junto com o `pytest`.

Peças:
  - montar():      Assembly -> lista de instruções (resolve rótulos e variáveis)
  - executar():    roda o programa e devolve a máquina (RAM, A, D, PC, símbolos)
  - executar_tst(): interpreta um script .tst do Nand2Tetris e confere o .cmp
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

TAMANHO_RAM = 32768

SIMBOLOS_PREDEFINIDOS = {
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    "SCREEN": 16384, "KBD": 24576,
    **{f"R{i}": i for i in range(16)},
}

# comp -> função(A, D, M) -> valor
COMP = {
    "0": lambda a, d, m: 0, "1": lambda a, d, m: 1, "-1": lambda a, d, m: -1,
    "D": lambda a, d, m: d, "A": lambda a, d, m: a, "M": lambda a, d, m: m,
    "!D": lambda a, d, m: ~d, "!A": lambda a, d, m: ~a, "!M": lambda a, d, m: ~m,
    "-D": lambda a, d, m: -d, "-A": lambda a, d, m: -a, "-M": lambda a, d, m: -m,
    "D+1": lambda a, d, m: d + 1, "A+1": lambda a, d, m: a + 1, "M+1": lambda a, d, m: m + 1,
    "D-1": lambda a, d, m: d - 1, "A-1": lambda a, d, m: a - 1, "M-1": lambda a, d, m: m - 1,
    "D+A": lambda a, d, m: d + a, "D+M": lambda a, d, m: d + m,
    "D-A": lambda a, d, m: d - a, "D-M": lambda a, d, m: d - m,
    "A-D": lambda a, d, m: a - d, "M-D": lambda a, d, m: m - d,
    "D&A": lambda a, d, m: d & a, "D&M": lambda a, d, m: d & m,
    "D|A": lambda a, d, m: d | a, "D|M": lambda a, d, m: d | m,
}
# o Assembler oficial aceita as formas comutativas (A+D, M+D, ...)
for _forma in list(COMP):
    if len(_forma) == 3 and _forma[1] in "+&|":
        COMP[_forma[2] + _forma[1] + _forma[0]] = COMP[_forma]

JUMP = {
    "": lambda v: False, "JGT": lambda v: v > 0, "JEQ": lambda v: v == 0,
    "JGE": lambda v: v >= 0, "JLT": lambda v: v < 0, "JNE": lambda v: v != 0,
    "JLE": lambda v: v <= 0, "JMP": lambda v: True,
}


def _com_sinal(valor: int) -> int:
    """Converte para inteiro de 16 bits com sinal (complemento de dois)."""
    valor &= 0xFFFF
    return valor - 0x10000 if valor & 0x8000 else valor


@dataclass
class Maquina:
    """Estado do computador depois de executar um programa."""

    ram: list[int] = field(default_factory=lambda: [0] * TAMANHO_RAM)
    a: int = 0
    d: int = 0
    pc: int = 0
    simbolos: dict[str, int] = field(default_factory=dict)  # rótulos e variáveis


def montar(asm: str) -> tuple[list[tuple], dict[str, int]]:
    """Duas passadas, como o Assembler: rótulos primeiro, variáveis depois."""
    linhas = []
    for bruta in asm.splitlines():
        texto = bruta.split("//")[0].replace(" ", "").strip()
        if texto:
            linhas.append(texto)

    simbolos = dict(SIMBOLOS_PREDEFINIDOS)
    endereco = 0
    for texto in linhas:  # passada 1: (ROTULO) vale o endereço da próxima instrução
        if texto.startswith("("):
            rotulo = texto[1:-1]
            if rotulo in simbolos:
                raise ValueError(f"rótulo declarado duas vezes: {rotulo}")
            simbolos[rotulo] = endereco
        else:
            endereco += 1

    programa = []
    proxima_variavel = 16
    for texto in linhas:  # passada 2: gera as instruções
        if texto.startswith("("):
            continue
        if texto.startswith("@"):
            valor = texto[1:]
            if not valor.isdigit():
                if valor not in simbolos:
                    simbolos[valor] = proxima_variavel
                    proxima_variavel += 1
                valor = simbolos[valor]
            programa.append(("A", int(valor)))
        else:
            destino, resto = texto.split("=", 1) if "=" in texto else ("", texto)
            comp, salto = resto.split(";", 1) if ";" in resto else (resto, "")
            if comp not in COMP or salto not in JUMP or not set(destino) <= set("AMD"):
                raise ValueError(f"instrução inválida: {texto}")
            programa.append(("C", destino, COMP[comp], JUMP[salto]))
    return programa, simbolos


def executar(asm: str, ram: dict[int, int] | None = None, ciclos: int = 2000) -> Maquina:
    """Roda `ciclos` instruções (ou até acabar o programa) e devolve a máquina.

    `ram` define valores iniciais, como o `set RAM[x] y` do .tst. Programas que
    terminam em laço infinito (como o bootstrap) simplesmente gastam os ciclos.
    """
    programa, simbolos = montar(asm)
    maquina = Maquina(simbolos=simbolos)
    for endereco, valor in (ram or {}).items():
        maquina.ram[endereco] = valor
    _rodar(maquina, programa, ciclos)
    return maquina


def _rodar(maquina: Maquina, programa: list[tuple], ciclos: int) -> None:
    a, d, pc, memoria = maquina.a, maquina.d, maquina.pc, maquina.ram
    for _ in range(ciclos):
        if pc >= len(programa):
            break  # acabou o programa: o emulador também ficaria parado
        instrucao = programa[pc]
        if instrucao[0] == "A":
            a, pc = instrucao[1], pc + 1
            continue
        _, destino, comp, salto = instrucao
        endereco = a & 0x7FFF  # o M da instrução usa o A ANTES de ela alterá-lo
        valor = _com_sinal(comp(a, d, memoria[endereco]))
        if "M" in destino:
            memoria[endereco] = valor
        if "D" in destino:
            d = valor
        if "A" in destino:
            a = valor & 0xFFFF
        pc = (a & 0xFFFF) if salto(valor) else pc + 1
    maquina.a, maquina.d, maquina.pc = a, d, pc


def executar_tst(caminho_tst: Path) -> tuple[bool, str]:
    """Interpreta um .tst do Nand2Tetris e compara a saída com o .cmp.

    Suporta só o que os testes dos Projects 07 e 08 usam: load, compare-to,
    output-list, set RAM[x] y, repeat N { ticktock; } e output.
    """
    pasta = caminho_tst.parent
    texto = re.sub(r"//[^\n]*", "", caminho_tst.read_text(encoding="utf-8"))
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.DOTALL)

    maquina = Maquina()
    programa: list[tuple] = []
    arquivo_cmp = None
    colunas: list[int] = []
    saidas: list[list[int]] = []

    for comando in re.split(r"[,;]", texto):
        comando = comando.strip().lstrip("}").strip()
        if comando.startswith("load"):
            asm = (pasta / comando.split()[1]).read_text(encoding="utf-8")
            programa, maquina.simbolos = montar(asm)
        elif comando.startswith("compare-to"):
            arquivo_cmp = pasta / comando.split()[1]
        elif comando.startswith("output-list"):
            colunas = [int(x) for x in re.findall(r"RAM\[(\d+)\]", comando)]
        elif comando.startswith("set"):
            m = re.match(r"set\s+RAM\[(\d+)\]\s+(-?\d+)", comando)
            maquina.ram[int(m.group(1))] = int(m.group(2))
        elif comando.startswith("repeat"):
            _rodar(maquina, programa, int(re.match(r"repeat\s+(\d+)", comando).group(1)))
        elif comando == "output":
            saidas.append([maquina.ram[c] for c in colunas])

    # linhas de dados do .cmp: as que não têm letras (o cabeçalho tem "RAM[...]")
    esperado = [
        [int(x) for x in linha.strip().strip("|").split("|")]
        for linha in arquivo_cmp.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not re.search(r"[A-Za-z]", linha)
    ]
    if saidas != esperado:
        return False, f"esperado {esperado}, obtido {saidas}"
    return True, "Comparison ended successfully"