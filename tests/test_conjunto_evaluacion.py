"""Pruebas del conjunto de evaluación (sin modelo de embeddings)."""

import csv
from pathlib import Path

from evaluacion.conjunto_evaluacion import documento

CONJUNTO = Path("evaluacion/conjunto_evaluacion.csv")


def test_conjunto_tiene_20_preguntas_completas_y_coincide_con_las_congeladas():
    with CONJUNTO.open(encoding="utf-8") as f:
        conjunto = list(csv.DictReader(f))
    with Path("evaluacion/preguntas_busqueda.csv").open(encoding="utf-8") as f:
        congeladas = {p["id"]: p for p in csv.DictReader(f)}
    assert [p["id"] for p in conjunto] == [f"B{i:02d}" for i in range(1, 21)]
    for p in conjunto:
        assert p["respuesta_esperada"].strip() and p["fuentes_validas"].strip()
        assert p["pregunta"] == congeladas[p["id"]]["pregunta"]
        assert p["fuentes_validas"] == congeladas[p["id"]]["fuentes_validas"]


def test_documento_cuenta_aciertos():
    conjunto = [{"id": "B01", "pregunta": "¿a?", "respuesta_esperada": "x", "fuentes_validas": "doc.pdf#7|n.md"},
                {"id": "B02", "pregunta": "¿b?", "respuesta_esperada": "y", "fuentes_validas": "doc.pdf#2"}]
    filas = [{"id": "B01", "tipo": "t", "positiva": True, "rango": 1, "top1": "doc.pdf#7"},
             {"id": "B02", "tipo": "t", "positiva": True, "rango": None, "top1": "otro.pdf#1"}]
    md = documento(conjunto, filas, filas, 4, "datos/indice_v2")
    assert "| Entrega (B01–B20) | 2 | 50,0% | 50,0% | 0,500 |" in md
    assert "| B01 | ¿a? | x | doc.pdf pág. 7<br>n.md | 1 | ✓ | ✓ |" in md
    assert "| B02 | ¿b? | y | doc.pdf pág. 2 | — | ✗ | ✗ |" in md
    assert "- B02: el primero fue `otro.pdf#1`" in md
