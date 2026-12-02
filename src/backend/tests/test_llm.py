"""llamar_claude: errores traducidos y texto extraído, sin red (SDK simulado)."""
import types

import anthropic
import httpx
import pytest

from Informes import insights_service as svc


class _Bloque:
    def __init__(self, texto, tipo="text"):
        self.type, self.text = tipo, texto


def _cliente_falso(monkeypatch, *, respuesta=None, error=None):
    llamadas = []

    class Falso:
        def __init__(self, **kw):
            llamadas.append(kw)

        class messages:
            @staticmethod
            def create(**kw):
                llamadas.append(kw)
                if error:
                    raise error
                return types.SimpleNamespace(content=respuesta)

    monkeypatch.setattr(svc.anthropic, "Anthropic", Falso)
    monkeypatch.setattr(svc, "ANTHROPIC_API_KEY", "clave-ficticia")
    return llamadas


def _status_error(clase, codigo, cuerpo):
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return clase(cuerpo, response=httpx.Response(codigo, request=req), body=None)


def test_sin_key_falla_claro(monkeypatch):
    monkeypatch.setattr(svc, "ANTHROPIC_API_KEY", None)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        svc.llamar_claude("sys", "hola")


def test_junta_solo_bloques_de_texto(monkeypatch):
    _cliente_falso(monkeypatch, respuesta=[_Bloque("Hola "), _Bloque("x", "tool_use"), _Bloque("mundo")])
    assert svc.llamar_claude("sys", "hola") == "Hola mundo"


def test_respuesta_vacia_es_error(monkeypatch):
    _cliente_falso(monkeypatch, respuesta=[_Bloque("   ")])
    with pytest.raises(RuntimeError, match="vacía"):
        svc.llamar_claude("sys", "hola")


def test_json_mode_pide_solo_json(monkeypatch):
    llamadas = _cliente_falso(monkeypatch, respuesta=[_Bloque("{}")])
    svc.llamar_claude("sys", "hola", json_mode=True)
    assert "JSON válido" in llamadas[-1]["system"]
    assert llamadas[-1]["model"] == svc.MODELO


def test_limite_de_uso_y_saldo(monkeypatch):
    _cliente_falso(monkeypatch, error=_status_error(anthropic.RateLimitError, 429, "rate"))
    with pytest.raises(RuntimeError, match="límite de uso"):
        svc.llamar_claude("sys", "hola")
    _cliente_falso(monkeypatch, error=_status_error(
        anthropic.BadRequestError, 400, "Your credit balance is too low"))
    with pytest.raises(RuntimeError, match="saldo"):
        svc.llamar_claude("sys", "hola")
