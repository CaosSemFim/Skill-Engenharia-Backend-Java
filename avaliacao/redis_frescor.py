"""Modelo sequencial do leitor suspenso. Execute com Python 3 na raiz do pacote."""


def scenario(*, late_relative_ttl, invalidate=True, evict=False, delete=False):
    # Tempos em segundos. Fonte primária com observações instantâneas neste modelo.
    source = "v1"
    old_value, read_started = source, 0
    cache = (old_value, read_started + 30)
    source = None if delete else "v2"  # Commit em t=2.
    if invalidate:
        cache = None
    if evict:
        cache = None

    # A primeira leitura é retomada em t=40. Seu prazo original já venceu.
    resumed = 40
    deadline = (resumed if late_relative_ttl else read_started) + 30
    if resumed < deadline:
        cache = (old_value, deadline)
    if cache is not None and 41 < cache[1]:
        return cache[0], "cache"
    return source, "fonte"


def verificar_exclusao():
    # O leitor A já obteve a autorização para v2 quando B aplica a exclusão v3.
    # Cada chamada a aplicar representa UMA operação atômica no destino simulado.
    class Projecao:
        def __init__(self):
            self.versao = 1
            self.valor = "v1"

        def aplicar(self, versao, valor):
            if versao <= self.versao:
                return False
            self.versao, self.valor = versao, valor
            return True

    for escrita_condicionada in (False, True):
        destino = Projecao()
        atrasada = (2, "v2")  # Carga suspensa de A.
        assert atrasada[0] > destino.versao
        assert destino.aplicar(3, None)  # B conclui a exclusão; a marca sobrevive.
        if escrita_condicionada:
            assert not destino.aplicar(*atrasada)
            assert destino.valor is None and destino.versao == 3
        else:
            destino.valor = atrasada[1]  # SET que confia na autorização já obtida por A.
            assert destino.valor == "v2" and destino.versao == 3
    print("OK: SET tardio recriou v2; a escrita condicionada preservou a exclusão v3.")


if __name__ == "__main__":
    for invalidated in (True, False):
        for evicted in (True, False):
            for deleted in (True, False):
                args = dict(invalidate=invalidated, evict=evicted, delete=deleted)
                assert scenario(late_relative_ttl=True, **args) == ("v1", "cache")
                current = None if deleted else "v2"
                assert scenario(late_relative_ttl=False, **args) == (current, "fonte")
    print("OK: 8 combinações. TTL no preenchimento devolveu v1 em t=41; prazo original recorreu à fonte.")
    verificar_exclusao()
