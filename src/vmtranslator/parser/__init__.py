"""Parser: lê um arquivo .vm, remove comentários e entrega um comando por vez.

Não sabe nada de Assembly; só entende a linguagem VM.
"""

from .command_type import CommandType
from .parser import Command, Parser, VMSyntaxError

__all__ = ["Command", "CommandType", "Parser", "VMSyntaxError"]