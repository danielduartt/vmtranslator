"""Ponto de entrada: liga o Parser ao CodeWriter.

    vmtranslator caminho/Xxx.vm  ->  caminho/Xxx.asm
"""

import sys
from pathlib import Path

from vmtranslator.codewriter import CodeWriter
from vmtranslator.parser import CommandType, Parser, VMSyntaxError

USO = "uso: vmtranslator <arquivo.vm ou diretório>"


class ErroDeEntrada(Exception):
    """A entrada informada pelo usuário não serve (extensão errada, etc.)."""


def traduzir(caminho_vm: str) -> Path:
    """Traduz um arquivo .vm ou diretório e devolve o caminho do .asm gerado."""
    entrada = Path(caminho_vm)
    if entrada.is_dir():
        arquivos = sorted(p for p in entrada.iterdir() if p.is_file() and p.suffix == ".vm")
        if not arquivos:
            raise ErroDeEntrada(f"diretório sem arquivos .vm: {entrada}")
        saida = entrada / (entrada.resolve().name + ".asm")
    elif entrada.suffix == ".vm":
        arquivos = [entrada]
        saida = entrada.with_suffix(".asm")
    else:
        raise ErroDeEntrada(f"esperado um arquivo .vm ou diretório: {caminho_vm}")

    entradas = [(p.stem, Parser(str(p))) for p in arquivos]
    with CodeWriter(str(saida)) as writer:
        if entrada.is_dir() and any(p.name == "Sys.vm" for p in arquivos):
            writer.writeInit()
        for nome, parser in entradas:
            writer.setFileName(nome)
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
    elif tipo is CommandType.C_LABEL:
        writer.writeLabel(parser.arg1())
    elif tipo is CommandType.C_GOTO:
        writer.writeGoto(parser.arg1())
    elif tipo is CommandType.C_IF:
        writer.writeIf(parser.arg1())
    elif tipo is CommandType.C_FUNCTION:
        writer.writeFunction(parser.arg1(), parser.arg2())
    elif tipo is CommandType.C_CALL:
        writer.writeCall(parser.arg1(), parser.arg2())
    elif tipo is CommandType.C_RETURN:
        writer.writeReturn()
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