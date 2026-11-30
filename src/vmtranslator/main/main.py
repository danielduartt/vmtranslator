"""Ponto de entrada: liga o Parser ao CodeWriter.

    vmtranslator caminho/Xxx.vm  ->  caminho/Xxx.asm
"""

import sys
from pathlib import Path

from vmtranslator.codewriter import CodeWriter
from vmtranslator.parser import CommandType, Parser, VMSyntaxError

USO = "uso: vmtranslator <arquivo.vm>"


class ErroDeEntrada(Exception):
    """A entrada informada pelo usuário não serve (extensão errada, etc.)."""


def traduzir(caminho_vm: str) -> Path:
    """Traduz um arquivo .vm e devolve o caminho do .asm gerado."""
    entrada = Path(caminho_vm)
    if entrada.suffix != ".vm":
        raise ErroDeEntrada(f"esperado um arquivo .vm: {caminho_vm}")
    saida = entrada.with_suffix(".asm")

    parser = Parser(str(entrada))  # valida o .vm inteiro ANTES de criar o .asm
    with CodeWriter(str(saida)) as writer:
        writer.setFileName(entrada.stem)
        while parser.hasMoreCommands():
            parser.advance()
            _escrever_comando(writer, parser)
    return saida


def _escrever_comando(writer: CodeWriter, parser: Parser) -> None:
    """Despacha o comando corrente do parser para o método do CodeWriter."""
    tipo = parser.commandType()
    if tipo is CommandType.C_ARITHMETIC:
        writer.writeArithmetic(parser.arg1())
    elif tipo is CommandType.C_PUSH:
        writer.writePush(parser.arg1(), parser.arg2())
    elif tipo is CommandType.C_POP:
        writer.writePop(parser.arg1(), parser.arg2())
    else:
        raise NotImplementedError(f"tipo de comando não tratado: {tipo}")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(USO, file=sys.stderr)
        return 2
    try:
        saida = traduzir(args[0])
    except (ErroDeEntrada, VMSyntaxError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    print(f"gerado: {saida}")
    return 0