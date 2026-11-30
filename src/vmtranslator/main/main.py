import sys

USAGE = "uso: vmtranslator <arquivo.vm>"


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    print(f"(ainda não traduzo nada) recebi: {args[0]}")
    return 0