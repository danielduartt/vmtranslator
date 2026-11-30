"""Leitura de arquivos .vm: remove comentários e entrega um comando por vez."""


class Parser:
    """Lê um arquivo .vm e permite percorrer seus comandos um a um.

    Uso (igual ao do livro):
        p = Parser("Foo.vm")
        while p.hasMoreCommands():
            p.advance()
            ... p.tokens ...
    """

    def __init__(self, caminho: str):
        self.caminho = caminho
        with open(caminho, encoding="utf-8") as arquivo:
            # lista de (número da linha, tokens)
            self.comandos = list(self._limpar(arquivo))
        self.indice = -1  # nenhum comando corrente até o primeiro advance()

    # ------------------------------------------------------------------ API

    def hasMoreCommands(self) -> bool:
        return self.indice + 1 < len(self.comandos)

    def advance(self) -> None:
        if not self.hasMoreCommands():
            raise IndexError("advance() chamado sem comandos restantes")
        self.indice += 1

    @property
    def tokens(self) -> list[str]:
        """Palavras do comando corrente, ex.: ['push', 'constant', '7']."""
        return self.comandos[self.indice][1]

    @property
    def linha(self) -> int:
        """Número da linha do comando corrente no arquivo original."""
        return self.comandos[self.indice][0]

    # ------------------------------------------------------------- internos

    @staticmethod
    def _limpar(linhas):
        """Gera (número, tokens) para cada linha que tem um comando."""
        for numero, linha in enumerate(linhas, start=1):
            texto = linha.split("//", 1)[0].strip()
            if texto:
                yield numero, texto.split()