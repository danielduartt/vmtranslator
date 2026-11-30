"""Geração de Assembly Hack a partir de comandos VM."""

OPERACOES_BINARIAS = {"add": "D+M", "sub": "M-D", "and": "D&M", "or": "D|M"}

OPERACOES_UNARIAS = {"neg": "-M", "not": "!M"}

BASES = {"local": "LCL", "argument": "ARG", "this": "THIS", "that": "THAT"}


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
        self.comparacoes = 0
        self.funcao = "Bootstrap"
        self.chamadas = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def setFileName(self, nome: str) -> None:
        """Nome do .vm corrente, sem extensão (usado nos símbolos static)."""
        self.nome_arquivo = nome
        self.funcao = nome

    # --------------------------------------------------------- aritmética

    def writeArithmetic(self, comando: str) -> None:
        if comando in OPERACOES_BINARIAS:
            self._comentario(comando)
            # x op y: o resultado substitui x e a pilha encolhe uma posição
            self._emitir(
                "@SP",
                "AM=M-1",  # SP--  e  A = SP   -> A aponta para y (topo)
                "D=M",     # D = y
                "A=A-1",   #       A aponta para x
                f"M={OPERACOES_BINARIAS[comando]}",
            )
        elif comando in OPERACOES_UNARIAS:
            self._comentario(comando)
            # op y: troca o topo pelo resultado, sem mexer no SP
            self._emitir("@SP", "A=M-1", f"M={OPERACOES_UNARIAS[comando]}")
        elif comando in ("eq", "lt", "gt"):
            self._comentario(comando)
            self._comparar(comando)
        else:
            raise NotImplementedError(f"comando aritmético ainda não implementado: {comando}")
    # ------------------------------------------------------------ push/pop

    def writePush(self, segmento: str, indice: int) -> None:
        self._comentario(f"push {segmento} {indice}")
        if segmento == "constant":
            self._emitir(f"@{indice}", "D=A")
        elif segmento in BASES:
            self._emitir(f"@{indice}", "D=A", f"@{BASES[segmento]}", "A=D+M", "D=M")
        else:
            self._emitir(f"@{self._simbolo(segmento, indice)}", "D=M")
        self._empilhar_d()

    def writePop(self, segmento: str, indice: int) -> None:
        self._comentario(f"pop {segmento} {indice}")
        if segmento in BASES:
            self._emitir(f"@{indice}", "D=A", f"@{BASES[segmento]}", "D=D+M", "@R13", "M=D")
            self._desempilhar_d()
            self._emitir("@R13", "A=M", "M=D")
        else:
            destino = self._simbolo(segmento, indice)
            self._desempilhar_d()
            self._emitir(f"@{destino}", "M=D")

    def _simbolo(self, segmento: str, indice: int) -> str:
        if segmento == "temp":
            return f"R{5 + indice}"
        if segmento == "pointer":
            return ("THIS", "THAT")[indice]
        if segmento == "static":
            return f"{self.nome_arquivo}.{indice}"
        raise ValueError(f"segmento inválido: {segmento}")

    def _desempilhar_d(self):
        self._emitir("@SP", "AM=M-1", "D=M")

    def _comparar(self, comando):
        prefixo = f":cmp.{self.comparacoes}"
        self.comparacoes += 1
        self._desempilhar_d()
        if comando != "eq":
            # Sinais diferentes decidem a ordem sem risco de overflow em x-y.
            positivo, negativo = ("sim", "nao") if comando == "gt" else ("nao", "sim")
            self._emitir("@R13", "M=D", "@SP", "A=M-1", "D=M",
                         f"@{prefixo}.neg", "D;JLT", "@R13", "D=M",
                         f"@{prefixo}.{positivo}", "D;JLT", f"@{prefixo}.sub", "0;JMP",
                         f"({prefixo}.neg)", "@R13", "D=M", f"@{prefixo}.{negativo}", "D;JGE",
                         f"({prefixo}.sub)")
        self._emitir("@SP", "A=M-1", "D=M-D", f"@{prefixo}.sim", f"D;J{comando.upper()}",
                     f"({prefixo}.nao)", "D=0", f"@{prefixo}.fim", "0;JMP",
                     f"({prefixo}.sim)", "D=-1", f"({prefixo}.fim)", "@SP", "A=M-1", "M=D")

    def writeLabel(self, nome: str):
        self._comentario(f"label {nome}")
        self._emitir(f"({self.funcao}${nome})")

    def writeGoto(self, nome: str):
        self._comentario(f"goto {nome}")
        self._emitir(f"@{self.funcao}${nome}", "0;JMP")

    def writeIf(self, nome: str):
        self._comentario(f"if-goto {nome}")
        self._desempilhar_d()
        self._emitir(f"@{self.funcao}${nome}", "D;JNE")

    def writeFunction(self, nome: str, locais: int):
        self.funcao = nome
        self._comentario(f"function {nome} {locais}")
        self._emitir(f"({nome})")
        for _ in range(locais):
            self._emitir("@SP", "A=M", "M=0", "@SP", "M=M+1")

    def writeCall(self, nome: str, argumentos: int):
        self._comentario(f"call {nome} {argumentos}")
        retorno = f"{self.funcao}$ret.{self.chamadas}"
        self.chamadas += 1
        self._emitir(f"@{retorno}", "D=A")
        self._empilhar_d()
        for segmento in ("LCL", "ARG", "THIS", "THAT"):
            self._emitir(f"@{segmento}", "D=M")
            self._empilhar_d()
        self._emitir("@SP", "D=M", "@5", "D=D-A", f"@{argumentos}", "D=D-A", "@ARG", "M=D",
                     "@SP", "D=M", "@LCL", "M=D", f"@{nome}", "0;JMP", f"({retorno})")

    def writeReturn(self):
        self._comentario("return")
        # Com zero argumentos, *ARG ocupa o endereço de retorno. Salve-o primeiro.
        self._emitir("@LCL", "D=M", "@R13", "M=D", "@5", "A=D-A", "D=M", "@R14", "M=D")
        self._desempilhar_d()
        self._emitir("@ARG", "A=M", "M=D", "D=A+1", "@SP", "M=D")
        for segmento in ("THAT", "THIS", "ARG", "LCL"):
            self._emitir("@R13", "AM=M-1", "D=M", f"@{segmento}", "M=D")
        self._emitir("@R14", "A=M", "0;JMP")

    def writeInit(self):
        self._comentario("bootstrap")
        self._emitir("@256", "D=A", "@SP", "M=D")
        self.writeCall("Sys.init", 0)
        self._emitir("(:bootstrap.fim)", "@:bootstrap.fim", "0;JMP")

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