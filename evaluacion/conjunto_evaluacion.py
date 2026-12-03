"""
Conjunto de evaluación de la entrega: 20 preguntas con respuesta esperada y documento fuente,
más la tabla de aciertos del buscador (hit@1 y hit@k, k declarado = 4).

Regla de selección (fijada antes de ver resultados): las 20 primeras preguntas congeladas
de evaluacion/preguntas_busqueda.csv (B01–B20). Como referencia se reportan también las 31.

Uso (en el servidor, con el índice que usa el bot):
    docker compose run --rm agente python -m evaluacion.conjunto_evaluacion --indice datos/indice_v2
Escribe datos/evaluacion/CONJUNTO_EVALUACION.md (y lo imprime).
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from rag.evaluar_busqueda import cargar_preguntas, evaluar, metricas_recuperacion

K = 4


def _pct(x: float) -> str:
    return f"{x:.1%}".replace(".", ",")


def _celda(texto: str) -> str:
    return str(texto).replace("|", "\\|").replace("\n", " ")


def _fuentes(s: str) -> str:
    partes = []
    for x in s.split("|"):
        doc, _, pag = x.partition("#")
        partes.append(f"{doc} pág. {pag}" if pag else doc)
    return "<br>".join(partes)


def documento(conjunto: list[dict], filas: list[dict], filas_todas: list[dict], k: int, indice: str) -> str:
    por_id = {f["id"]: f for f in filas}
    m, mt = metricas_recuperacion(filas, k), metricas_recuperacion(filas_todas, k)
    md = ["# Conjunto de evaluación", "",
          f"- **Preguntas:** {len(conjunto)} (B01–B20). Regla fijada antes de ver resultados: las 20 primeras de "
          "`preguntas_busqueda.csv`, que está congelado.",
          f"- **k declarado:** {k} (son las fichas que el agente le pasa al modelo redactor).",
          f"- **Índice:** `{indice}` (el que usa el bot). Acierto = al menos una fuente válida entre las k primeras.",
          "- Las respuestas esperadas salen de las páginas fuente y las revisó el estudiante.", "",
          "## Resultado", "",
          f"| Conjunto | Preguntas | hit@1 | hit@{k} | MRR@{k} |", "|---|---|---|---|---|",
          f"| Entrega (B01–B20) | {m['n']} | {_pct(m['hit@1'])} | {_pct(m[f'hit@{k}'])} | "
          f"{m[f'mrr@{k}']:.3f}".replace(".", ",") + " |",
          f"| Todas con fuente (referencia) | {mt['n']} | {_pct(mt['hit@1'])} | {_pct(mt[f'hit@{k}'])} | "
          f"{mt[f'mrr@{k}']:.3f}".replace(".", ",") + " |", "",
          "## Preguntas", "",
          f"| Id | Pregunta | Respuesta esperada | Fuente | Puesto | hit@1 | hit@{k} |",
          "|---|---|---|---|---|---|---|"]
    for p in conjunto:
        f = por_id[p["id"]]
        r = f["rango"]
        md.append(f"| {p['id']} | {_celda(p['pregunta'])} | {_celda(p['respuesta_esperada'])} | "
                  f"{_fuentes(p['fuentes_validas'])} | {r or '—'} | {'✓' if r == 1 else '✗'} | "
                  f"{'✓' if r else '✗'} |")
    fallos = [f for f in filas if f["rango"] is None]
    if fallos:
        md += ["", "**Fallos** (ninguna fuente válida en el top-k):", ""]
        md += [f"- {f['id']}: el primero fue `{f['top1']}`" for f in fallos]
    return "\n".join(md) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--indice", default="datos/indice_v2")
    p.add_argument("-k", type=int, default=K)
    p.add_argument("--conjunto", type=Path, default=Path("evaluacion/conjunto_evaluacion.csv"))
    p.add_argument("--todas", type=Path, default=Path("evaluacion/preguntas_busqueda.csv"))
    p.add_argument("--salida", type=Path, default=Path("datos/evaluacion/CONJUNTO_EVALUACION.md"))
    a = p.parse_args()

    from rag.buscador import Buscador          # carga el modelo de embeddings: solo al ejecutar
    buscador = Buscador(a.indice)
    with a.conjunto.open(encoding="utf-8") as f:
        conjunto = list(csv.DictReader(f))
    filas = evaluar(buscador, cargar_preguntas(a.conjunto), a.k)
    filas_todas = evaluar(buscador, cargar_preguntas(a.todas), a.k)
    texto = documento(conjunto, filas, filas_todas, a.k, a.indice)
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    a.salida.write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
