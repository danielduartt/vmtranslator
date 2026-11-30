"""Parser: lê um arquivo .vm, remove comentários e entrega um comando por vez.

Não sabe nada de Assembly; só entende a linguagem VM.
"""

from .parser import Parser

__all__ = ["Parser"]