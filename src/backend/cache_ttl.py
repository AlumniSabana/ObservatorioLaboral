"""
Caché en memoria con caducidad para lecturas completas de tablas de Supabase.

Leer una tabla entera (Google Jobs, LinkedIn…) son varios viajes de ~1 s y se repite
en cada petición de Perfil ocupacional, Empresas, etc. Las tablas solo cambian al
recolectar, así que se guarda el resultado `ttl` segundos. `invalidar_todo()` lo vacía
(la llama `Adzuna.adzuna_service.invalidar_cache_jobs` tras recolectar o borrar).

shortcut: un solo proceso y sin invalidación parcial; la recolección por consola local
(otro proceso) se ve en el servidor tras caducar el TTL. Con varios workers, usar Redis.
"""
from __future__ import annotations

import functools
import time
from typing import Any, Callable

_REGISTRO: list[Callable[[], None]] = []


def con_cache(ttl: int = 600) -> Callable:
    """Decorador para funciones SIN argumentos que devuelven una lista de filas (dict)."""

    def deco(fn: Callable[[], list[dict[str, Any]]]):
        guardado: dict[str, Any] = {}

        @functools.wraps(fn)
        def envoltura() -> list[dict[str, Any]]:
            hit = guardado.get("v")
            if hit and time.time() - hit[0] < ttl:
                return [dict(f) for f in hit[1]]
            filas = fn()
            # Una lista vacía suele ser un error de lectura ya tragado: no se guarda.
            if filas:
                guardado["v"] = (time.time(), filas)
            return [dict(f) for f in filas]

        envoltura.invalidar = guardado.clear  # type: ignore[attr-defined]
        _REGISTRO.append(guardado.clear)
        return envoltura

    return deco


def invalidar_todo() -> None:
    for limpiar in _REGISTRO:
        limpiar()
