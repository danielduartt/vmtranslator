"""CodeWriter: transforma cada comando VM em instruções Assembly Hack.

A VM é uma máquina de PILHA (SP = RAM[0]); cada comando vira uma
sequência de instruções que manipulam essa pilha na RAM do Hack.
"""

from .codewriter import CodeWriter

__all__ = ["CodeWriter"]