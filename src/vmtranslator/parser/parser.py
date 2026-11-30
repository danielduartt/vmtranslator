"""Parser da linguagem VM: lê um .vm, remove comentários e classifica cada comando."""

import re
from dataclasses import dataclass

from .command_type import ARITHMETIC_COMMANDS, SEGMENTS, CommandType

MAIOR_CONSTANTE = 32767  # maior inteiro positivo do Hack (15 bits)
TAMANHO_TEMP = 8         # temp 0..7  ->  RAM[5..12]


class VMSyntaxError(Exception):  # 🆕
    """Erro de sintaxe num arquivo .vm, com o caminho e a linha do problema."""

    def __init__(self, caminho: str, linha: int, mensagem: str):
        self.caminho = caminho
        self.linha = linha
        self.mensagem = mensagem
        super().__init__(f"{caminho}:{linha}: {mensagem}")


@dataclass(frozen=True)
class Command:  # 🆕
    """Um comando VM já classificado e validado."""

    tipo: CommandType
    arg1: str | None
    arg2: int | None
    tokens: list[str]
    linha: int


class Parser:
    """Lê um arquivo .vm e permite percorrer seus comandos um a um."""

    def __init__(self, caminho: str):
        self.caminho = caminho
        with open(caminho, encoding="utf-8") as arquivo:
            # 🆕 limpa E classifica tudo já na leitura
            self.comandos = [
                self._classificar(tokens, numero)
                for numero, tokens in self._limpar(arquivo)
            ]
        self.indice = -1

    # ------------------------------------------------------------------ API

    def hasMoreCommands(self) -> bool:
        return self.indice + 1 < len(self.comandos)

    def advance(self) -> None:
        if not self.hasMoreCommands():
            raise IndexError("advance() chamado sem comandos restantes")
        self.indice += 1

    @property
    def atual(self) -> Command:  # 🆕
        if self.indice < 0:
            raise IndexError("advance() ainda não foi chamado")
        return self.comandos[self.indice]

    def commandType(self) -> CommandType:  # 🆕
        return self.atual.tipo

    def arg1(self) -> str | None:  # 🆕
        """Segmento (push/pop) ou o próprio comando (aritmético)."""
        return self.atual.arg1

    def arg2(self) -> int | None:  # 🆕
        """Índice de push/pop; None nos aritméticos."""
        return self.atual.arg2

    @property
    def tokens(self) -> list[str]:
        return self.atual.tokens

    @property
    def linha(self) -> int:
        return self.atual.linha

    # ------------------------------------------------------------- internos

    @staticmethod
    def _limpar(linhas):
        """Gera (número, tokens) para cada linha que tem um comando."""
        for numero, linha in enumerate(linhas, start=1):
            texto = linha.split("//", 1)[0].strip()
            if texto:
                yield numero, texto.split()

    def _classificar(self, tokens: list[str], linha: int) -> Command:  # 🆕
        nome = tokens[0]

        if nome in ARITHMETIC_COMMANDS:
            self._exigir_argumentos(tokens, 0, linha)
            return Command(CommandType.C_ARITHMETIC, nome, None, tokens, linha)

        if nome in ("push", "pop"):
            self._exigir_argumentos(tokens, 2, linha)
            segmento = tokens[1]
            indice = self._ler_indice(tokens[2], linha)
            self._validar_segmento(nome, segmento, indice, linha)
            tipo = CommandType.C_PUSH if nome == "push" else CommandType.C_POP
            return Command(tipo, segmento, indice, tokens, linha)

        if nome == "return":
            self._exigir_argumentos(tokens, 0, linha)
            return Command(CommandType.C_RETURN, None, None, tokens, linha)

        comandos = {
            "label": CommandType.C_LABEL, "goto": CommandType.C_GOTO,
            "if-goto": CommandType.C_IF, "function": CommandType.C_FUNCTION,
            "call": CommandType.C_CALL,
        }
        if nome in comandos:
            tem_contagem = nome in ("function", "call")
            self._exigir_argumentos(tokens, 2 if tem_contagem else 1, linha)
            simbolo = tokens[1]
            if not re.fullmatch(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*", simbolo):
                raise self._erro(linha, f"símbolo inválido: '{simbolo}'")
            contagem = self._ler_indice(tokens[2], linha) if tem_contagem else None
            if contagem is not None and contagem > MAIOR_CONSTANTE:
                raise self._erro(linha, "contagem acima de 32767")
            return Command(comandos[nome], simbolo, contagem, tokens, linha)

        raise self._erro(linha, f"comando desconhecido: '{nome}'")

    def _exigir_argumentos(self, tokens: list[str], quantidade: int, linha: int) -> None:
        recebidos = len(tokens) - 1
        if recebidos != quantidade:
            raise self._erro(
                linha,
                f"'{tokens[0]}' espera {quantidade} argumento(s), mas recebeu {recebidos}",
            )

    def _ler_indice(self, token: str, linha: int) -> int:
        if not (token.isascii() and token.isdigit()):
            raise self._erro(linha, f"índice inválido '{token}': esperado um inteiro >= 0")
        return int(token)

    def _validar_segmento(self, comando: str, segmento: str, indice: int, linha: int) -> None:
        if segmento not in SEGMENTS:
            raise self._erro(linha, f"segmento desconhecido: '{segmento}'")
        if comando == "pop" and segmento == "constant":
            raise self._erro(linha, "não existe 'pop constant' (constant é só leitura)")
        if segmento == "constant" and indice > MAIOR_CONSTANTE:
            raise self._erro(linha, f"constante {indice} fora do intervalo 0..{MAIOR_CONSTANTE}")
        if segmento == "temp" and indice >= TAMANHO_TEMP:
            raise self._erro(linha, f"temp {indice} fora do intervalo 0..{TAMANHO_TEMP - 1}")
        if segmento == "pointer" and indice > 1:
            raise self._erro(linha, f"pointer {indice} inválido: use 0 (THIS) ou 1 (THAT)")

    def _erro(self, linha: int, mensagem: str) -> VMSyntaxError:
        return VMSyntaxError(self.caminho, linha, mensagem)