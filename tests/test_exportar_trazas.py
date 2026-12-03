"""Pruebas del exportador de trazas."""

import json

from evaluacion.exportar_trazas import exportar, leer_trazas

TRAZA_CALC = {"id": "a1", "fecha": "2026-12-02T21:00:00-05:00", "canal": "telegram", "pregunta": "Divide 10.0.0.0/24 en 2",
              "decision": {"tipo": "calculadora", "origen": "regla", "funcion": "dividir_en_subredes",
                           "red": "10.0.0.0/24", "cantidad": 2, "razon": "red + dividir en N subredes"},
              "herramienta": {"funcion": "dividir_en_subredes", "ok": True},
              "tiempos": {"decision_ms": 1, "lectura_ms": 900, "escritura_ms": 12000, "total_ms": 13050},
              "errores": [], "respuesta": "**La respuesta técnica:** dos /25.\n\nlínea 2"}
TRAZA_BIB = {"id": "b2", "pregunta": "¿Qué es CAP? | x", "decision": {"tipo": "biblioteca", "origen": "modelo",
                                                                      "confianza": 0.9, "razon": "tema"},
             "fichas": [{"id": "f1", "cita": "Unidad 1, pág. 3", "similitud": 0.8812}],
             "tiempos": {"total_ms": 20000}, "errores": ["algo"], "respuesta": "ok"}


def _escribir(ruta, trazas):
    ruta.write_text("\n".join(json.dumps(t, ensure_ascii=False) for t in trazas) + "\n", encoding="utf-8")
    return ruta


def test_leer_trazas_sin_duplicados(tmp_path):
    a = _escribir(tmp_path / "a.jsonl", [TRAZA_CALC, TRAZA_BIB])
    b = _escribir(tmp_path / "b.jsonl", [TRAZA_BIB])
    assert [t["id"] for t in leer_trazas([a, b])] == ["a1", "b2"]


def test_exportar_md_y_jsonl(tmp_path):
    a = _escribir(tmp_path / "a.jsonl", [TRAZA_CALC, TRAZA_BIB])
    notas = tmp_path / "notas.csv"
    notas.write_text("id,veredicto,comentario\na1,incorrecta,debió ir a biblioteca\n", encoding="utf-8")
    analisis = tmp_path / "analisis.md"
    analisis.write_text("## Decisión incorrecta y corrección\n\ntexto", encoding="utf-8")
    md = exportar([a], tmp_path / "salida", notas, analisis).read_text(encoding="utf-8")
    assert md.index("## Decisión incorrecta") < md.index("## Conversaciones") < md.index("### 1. Divide")
    assert "| 1 | Divide 10.0.0.0/24 en 2 | calculadora · dividir_en_subredes | regla | — | 13,1 s | incorrecta |" in md
    assert "¿Qué es CAP? \\| x" in md                       # el | no rompe la tabla
    assert "Unidad 1, pág. 3 — similitud 0.881" in md
    assert "**Veredicto:** incorrecta — debió ir a biblioteca" in md
    assert "> **La respuesta técnica:** dos /25.\n>\n> línea 2" in md
    assert "**Errores:** algo" in md
    assert len((tmp_path / "salida" / "trazas.jsonl").read_text(encoding="utf-8").splitlines()) == 2
