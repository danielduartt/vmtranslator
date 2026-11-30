"""Tipos de comando e vocabulário da linguagem VM."""

from enum import Enum, auto


class CommandType(Enum):
    """Classificação de cada comando, como o commandType() do livro."""

    C_ARITHMETIC = auto()
    C_PUSH = auto()
    C_POP = auto()
    C_LABEL = auto()
    C_GOTO = auto()
    C_IF = auto()
    C_FUNCTION = auto()
    C_CALL = auto()
    C_RETURN = auto()



# Comandos aritméticos e lógicos (nenhum recebe argumento).
ARITHMETIC_COMMANDS = frozenset({"add", "sub", "neg", "eq", "gt", "lt", "and", "or", "not"})

# Segmentos de memória aceitos por push/pop.
SEGMENTS = frozenset(
    {"constant", "local", "argument", "this", "that", "temp", "pointer", "static"}
)