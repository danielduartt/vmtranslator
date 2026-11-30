"""Geração de Assembly Hack a partir de comandos VM."""


class CodeWriter:
    """Escreve num arquivo .asm o Assembly de cada comando VM recebido.

    Uso (igual ao do livro, mas com `with` para garantir o close):
        with CodeWriter("Foo.asm") as cw:
            cw.setFileName("Foo")
            cw.writePush("constant", 7)
            cw.writeArithmetic("add")
    """

    def __init__(self, caminho: str):
        # O arquivo precisa ficar aberto entre as chamadas write*(): quem o fecha
        # é close() (ou o `with` de quem usa a classe), por isso o noqa.
        # newline="\n": o .asm sai igual no Windows, Linux e macOS.
        self.saida = open(caminho, "w", encoding="utf-8", newline="\n")  # noqa: SIM115
        self.nome_arquivo = ""

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def setFileName(self, nome: str) -> None:
        """Nome do .vm corrente, sem extensão (usado nos símbolos static)."""
        self.nome_arquivo = nome

    # --------------------------------------------------------- aritmética

    def writeArithmetic(self, comando: str) -> None:
        if comando != "add":
            raise NotImplementedError(f"comando aritmético ainda não implementado: {comando}")
        self._comentario(comando)
        # x + y: o resultado substitui x e a pilha encolhe uma posição
        self._emitir(
            "@SP",
            "AM=M-1",  # SP--  e  A = SP   -> A aponta para y (topo)
            "D=M",     # D = y
            "A=A-1",   #       A aponta para x
            "M=D+M",   # x = y + x
        )

    # ------------------------------------------------------------ push/pop

    def writePush(self, segmento: str, indice: int) -> None:
        if segmento != "constant":
            raise NotImplementedError(f"segmento ainda não implementado: {segmento}")
        self._comentario(f"push {segmento} {indice}")
        self._emitir(f"@{indice}", "D=A")  # D = o valor da constante
        self._empilhar_d()

    def writePop(self, segmento: str, indice: int) -> None:
        raise NotImplementedError("pop ainda não implementado")

    def close(self) -> None:
        self.saida.close()

    # ------------------------------------------------------------ internos

    def _comentario(self, texto: str) -> None:
        self.saida.write(f"// {texto}\n")

    def _emitir(self, *linhas: str) -> None:
        for linha in linhas:
            self.saida.write(f"    {linha}\n")

    def _empilhar_d(self) -> None:
        """*SP = D; SP++"""
        self._emitir("@SP", "A=M", "M=D", "@SP", "M=M+1")