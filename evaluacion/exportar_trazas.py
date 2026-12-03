"""
Convierte trazas del agente (datos/trazas/*.jsonl) en un documento legible para la entrega.

Uso:
    python -m evaluacion.exportar_trazas trazas_paso_a.jsonl trazas_paso_b.jsonl \
        --notas evaluacion/trazas/notas.csv --analisis evaluacion/trazas/analisis.md --salida evaluacion/trazas

Escribe:
    <salida>/trazas.jsonl  -> las trazas originales, sin tocar, en el orden recibido
    <salida>/TRAZAS.md     -> tabla resumen + una sección por conversación

notas.csv (opcional) tiene columnas id,veredicto,comentario. "id" es el id de la traza;
"veredicto" es correcta | incorrecta | corregida. Sirve para marcar la decisión mala y su corrección.
analisis.md (opcional) se inserta después del resumen: explicación escrita a mano de la corrección.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def leer_trazas(archivos: list[Path]) -> list[dict]:
    trazas, vistos = [], set()
    for archivo in archivos:
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if not linea.strip():
                continue
            t = json.loads(linea)
            if t.get("id") in vistos:      # la misma traza en dos archivos cuenta una vez
                continue
            vistos.add(t.get("id"))
            trazas.append(t)
    return trazas


def leer_notas(ruta: Path | None) -> dict[str, dict]:
    if not ruta or not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8", newline="") as f:
        return {fila["id"]: fila for fila in csv.DictReader(f)}


def _seg(ms) -> str:
    """12345 -> '12,3 s' (formato colombiano)."""
    if ms is None:
        return "—"
    return f"{ms / 1000:.1f}".replace(".", ",") + " s"


def _ruta(d: dict) -> str:
    tipo = d.get("tipo", "?")
    return f"{tipo} · {d['funcion']}" if tipo == "calculadora" and d.get("funcion") else tipo


def _celda(texto: str) -> str:
    return str(texto).replace("|", "\\|").replace("\n", " ")


def resumen(trazas: list[dict], notas: dict[str, dict]) -> list[str]:
    lineas = ["| # | Pregunta | Decisión | Origen | Confianza | Total | Veredicto |",
              "|---|---|---|---|---|---|---|"]
    for i, t in enumerate(trazas, 1):
        d = t.get("decision", {})
        conf = d.get("confianza")
        conf = "—" if conf is None else f"{conf:.2f}".replace(".", ",")
        veredicto = notas.get(t.get("id"), {}).get("veredicto", "")
        lineas.append(f"| {i} | {_celda(t.get('pregunta', ''))} | {_ruta(d)} | {d.get('origen', '')} | {conf} | "
                      f"{_seg(t.get('tiempos', {}).get('total_ms'))} | {veredicto} |")
    return lineas


def seccion(i: int, t: dict, nota: dict | None) -> list[str]:
    d, tiempos = t.get("decision", {}), t.get("tiempos", {})
    out = [f"### {i}. {t.get('pregunta', '')}", "",
           f"- **Traza:** `{t.get('id')}` · {t.get('fecha', '')} · canal {t.get('canal', '')}",
           f"- **Decisión:** {_ruta(d)} (origen: {d.get('origen', '')}"
           + (f", confianza {d['confianza']:.2f}".replace(".", ",") if d.get("confianza") is not None else "")
           + f") — razón: {d.get('razon', '')}"]
    if d.get("red"):
        datos = [f"red {d['red']}"] + [f"{k} {d[k]}" for k in ("cantidad", "hosts", "nube") if d.get(k)]
        out.append(f"- **Datos extraídos:** {', '.join(str(x) for x in datos)}")
    if d.get("extra"):
        out.append(f"- **Extra:** `{json.dumps(d['extra'], ensure_ascii=False)}`")
    if t.get("herramienta"):
        h = t["herramienta"]
        out.append(f"- **Herramienta:** calculadora `{h.get('funcion')}` → "
                   + ("ok" if h.get("ok") else f"error: {h.get('error', '')}"))
    if t.get("fichas"):
        out.append("- **Fichas recuperadas (k={}):**".format(len(t["fichas"])))
        out += [f"  {j}. {f.get('cita', f.get('id'))} — similitud {f.get('similitud', 0):.3f}"
                for j, f in enumerate(t["fichas"], 1)]
    partes = [f"decisión {_seg(tiempos.get('decision_ms'))}"]
    for clave, nombre in (("busqueda_ms", "búsqueda"), ("lectura_ms", "lectura"), ("escritura_ms", "escritura")):
        if clave in tiempos:
            partes.append(f"{nombre} {_seg(tiempos[clave])}")
    if tiempos.get("tokens_escritura"):
        partes.append(f"{tiempos['tokens_escritura']} tokens escritos")
    out.append(f"- **Tiempos:** {' · '.join(partes)} · **total {_seg(tiempos.get('total_ms'))}**")
    out.append(f"- **Errores:** {'; '.join(t['errores']) if t.get('errores') else 'ninguno'}")
    if nota:
        out.append(f"- **Veredicto:** {nota.get('veredicto', '')} — {nota.get('comentario', '')}")
    out += ["", "**Respuesta enviada:**", ""]
    out += [f"> {l}" if l else ">" for l in (t.get("respuesta") or "(sin respuesta)").splitlines()]
    out.append("")
    return out


def exportar(archivos: list[Path], salida: Path, notas: Path | None = None, analisis: Path | None = None) -> Path:
    trazas = leer_trazas(archivos)
    marcas = leer_notas(notas)
    salida.mkdir(parents=True, exist_ok=True)
    with (salida / "trazas.jsonl").open("w", encoding="utf-8") as f:
        for t in trazas:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    md = ["# Trazas de conversaciones", "",
          f"{len(trazas)} conversaciones reales por Telegram, exportadas desde `datos/trazas/` con "
          "`python -m evaluacion.exportar_trazas`. Las trazas originales están en `trazas.jsonl`.", "",
          "## Resumen", "", *resumen(trazas, marcas), ""]
    if analisis and analisis.exists():
        md += [analisis.read_text(encoding="utf-8").strip(), ""]
    md += ["## Conversaciones", ""]
    for i, t in enumerate(trazas, 1):
        md += seccion(i, t, marcas.get(t.get("id")))
    destino = salida / "TRAZAS.md"
    destino.write_text("\n".join(md), encoding="utf-8")
    return destino


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archivos", nargs="+", type=Path, help="archivos .jsonl de trazas, en orden")
    p.add_argument("--notas", type=Path, default=None)
    p.add_argument("--analisis", type=Path, default=None)
    p.add_argument("--salida", type=Path, default=Path("evaluacion/trazas"))
    a = p.parse_args()
    print(exportar(a.archivos, a.salida, a.notas, a.analisis))


if __name__ == "__main__":
    main()
