"""El caché de ciudades evita recorrer las tablas completas en cada petición."""
from Perfil import perfil_service as ps


def test_ciudades_se_calculan_una_vez_y_se_pueden_invalidar(monkeypatch):
    ps.invalidar_cache()
    llamadas = []
    monkeypatch.setattr(ps, "_calcular_ciudades_colombia",
                        lambda p: llamadas.append(p) or [{"city": "Bogotá", "count": 3}])
    a = ps._ciudades_colombia("Medicina")
    a[0]["count"] = 99  # quien llama no debe poder alterar lo guardado
    assert ps._ciudades_colombia("Medicina") == [{"city": "Bogotá", "count": 3}]
    assert llamadas == ["Medicina"]
    ps._ciudades_colombia("Derecho")
    assert llamadas == ["Medicina", "Derecho"]
    ps.invalidar_cache()
    ps._ciudades_colombia("Medicina")
    assert llamadas == ["Medicina", "Derecho", "Medicina"]
