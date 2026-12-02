"""cache_ttl: copias, no guardar vacíos y vaciado global."""
import cache_ttl


def test_cachea_copias_no_guarda_vacios_e_invalida():
    llamadas = []

    @cache_ttl.con_cache(600)
    def leer():
        llamadas.append(1)
        return [{"a": 1}]

    primera = leer()
    primera[0]["a"] = 99                      # no debe contaminar el caché
    assert leer() == [{"a": 1}] and len(llamadas) == 1
    cache_ttl.invalidar_todo()
    leer()
    assert len(llamadas) == 2

    vacias = []

    @cache_ttl.con_cache(600)
    def falla():
        vacias.append(1)
        return []

    falla(); falla()
    assert len(vacias) == 2                   # una lista vacía se reintenta
