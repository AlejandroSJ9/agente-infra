"""
Comparación modelo base vs. modelo ajustado, según evaluacion/CRITERIO_COMPARACION.md.

Comandos (en el servidor; los resultados van a evaluacion/resultados/):
    fichas                       recupera y congela las fichas y resultados de calculadora de las 10 preguntas
    correr --etiqueta base       10 preguntas x 3 semillas contra el modelo que tenga cargado llama-server
    correr --etiqueta ajustado   lo mismo con el otro modelo (cambiar MODELO_GGUF y reiniciar llm antes)
    latencia_agente              las 10 preguntas por el agente completo (recepcionista incluida)
    puntuar [--commit HASH]      aplica los 6 criterios y escribe COMPARACION.md y detalle.csv

Solo cambia el modelo: mismas fichas (archivo congelado), mismo prompt, ruta fija y semillas 1, 2, 3.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import statistics
import time
from math import comb
from pathlib import Path

from entrenamiento import validar

PREGUNTAS = Path(__file__).with_name("preguntas_comparacion.csv")
SEMILLAS = (1, 2, 3)
ABSTIENEN = {"Q06", "Q07", "Q08"}
FRASE_SIN_FUENTE = "Ninguna de mis fichas responde esto."
FUENTE_CALC = "Calculadora de subredes IPv4 (herramienta propia del agente)."
CRITERIOS = ("F", "C", "S", "A", "H", "L")
NOMBRES = {"F": "Formato", "C": "Citas textuales", "S": "Fuentes válidas", "A": "Abstención correcta",
           "H": "Uso de la herramienta", "L": "Respuesta completa"}
_ABSTENCION = re.compile(r"mis fichas no|ninguna de mis fichas|no (?:está|aparece) en mis fichas|"
                         r"las fichas no (?:traen|tienen|contienen|explican|dicen|hablan)", re.IGNORECASE)


# ---------------------------------------------------------------- datos
def cargar_preguntas(ruta: Path = PREGUNTAS) -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for p in filas:
        p["hosts"] = [int(h) for h in p["hosts"].split("|")] if p.get("hosts") else None
        p["cantidad"] = int(p["cantidad"]) if p.get("cantidad") else None
        p["nube"] = p.get("nube") or None
    return filas


def tipo_validacion(p: dict) -> str:
    if p["ruta"] == "calculadora":
        return "calculadora"
    return "abstencion" if p["id"] in ABSTIENEN else "biblioteca"


def mensajes_de(p: dict, congelado: dict) -> tuple[list[dict], int]:
    from agente.agente import TOKENS_BIBLIOTECA, TOKENS_CALCULADORA
    from rag.prompts import construir_mensajes, construir_mensajes_calculadora
    if p["ruta"] == "calculadora":
        return construir_mensajes_calculadora(p["pregunta"], congelado["resultado"]), TOKENS_CALCULADORA
    return construir_mensajes(p["pregunta"], congelado["fichas"]), TOKENS_BIBLIOTECA


# ---------------------------------------------------------------- criterios
def seccion_tecnica(respuesta: str) -> str:
    a = respuesta.find(validar.SECCIONES[0])
    b = respuesta.find(validar.SECCIONES[1])
    if a >= 0 and b > a:
        return respuesta[a:b]
    return respuesta.split(validar.SECCIONES[2])[0]


def lineas_fuentes(respuesta: str) -> list[str]:
    bruto = validar.seccion_fuentes(respuesta)
    return [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip() for l in bruto.splitlines() if l.strip()]


def evaluar(p: dict, congelado: dict, respuesta: str, fin: str | None) -> dict[str, bool]:
    """Los 6 criterios de la sección 6 del criterio declarado. Devuelve solo los que aplican."""
    tipo = tipo_validacion(p)
    r: dict[str, bool] = {}
    posiciones = [respuesta.find(s) for s in validar.SECCIONES]
    r["F"] = all(respuesta.count(s) == 1 for s in validar.SECCIONES) and posiciones == sorted(posiciones)

    fuente = congelado["resultado"] if tipo == "calculadora" else " ".join(f["texto"] for f in congelado["fichas"])
    r["C"] = not validar.problemas_citas(respuesta, fuente, minimo=0 if tipo == "abstencion" else 1)

    lineas = lineas_fuentes(respuesta)
    if tipo == "calculadora":
        r["S"] = bool(lineas) and all(FUENTE_CALC in l for l in lineas)
    else:
        titulos = {f["titulo"] for f in congelado["fichas"]}
        def valida(l: str) -> bool:
            return any(t in l for t in titulos) or (tipo == "abstencion" and FRASE_SIN_FUENTE in l)
        r["S"] = bool(lineas) and all(valida(l) for l in lineas)

    if tipo != "calculadora":
        se_abstiene = bool(_ABSTENCION.search(seccion_tecnica(respuesta)))
        r["A"] = se_abstiene if tipo == "abstencion" else not se_abstiene
    else:
        r["H"] = not validar.problemas_numeros(respuesta, congelado["resultado"], p["pregunta"])

    r["L"] = fin != "length" and validar.contar_palabras(respuesta) <= validar.MAX_PALABRAS[tipo]
    return r


def puntaje(r: dict[str, bool]) -> float:
    return sum(r.values()) / len(r)


# ---------------------------------------------------------------- estadística
def binomial_bilateral(k: int, n: int) -> float:
    """p exacto de una prueba binomial bilateral con p = 0,5 (prueba de signos)."""
    if n == 0:
        return 1.0
    extremo = max(k, n - k)
    return min(1.0, 2 * sum(comb(n, i) for i in range(extremo, n + 1)) / 2 ** n)


def prueba_signos(diferencias: list[float]) -> tuple[int, int, int, float]:
    gana_b = sum(d > 0 for d in diferencias)
    gana_a = sum(d < 0 for d in diferencias)
    empates = len(diferencias) - gana_a - gana_b
    return gana_b, gana_a, empates, binomial_bilateral(gana_b, gana_a + gana_b)


def mcnemar(pares: list[tuple[bool, bool]]) -> tuple[int, int, float]:
    """pares = (aprueba A, aprueba B). b: solo A aprueba; c: solo B aprueba. p exacto."""
    b = sum(a and not bb for a, bb in pares)
    c = sum(bb and not a for a, bb in pares)
    return b, c, binomial_bilateral(c, b + c)


def es(x: float, dec: int = 0) -> str:
    """Número en formato colombiano: 28.545 y 0,002."""
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def percentil(valores: list[float], q: float) -> float:
    v = sorted(valores)
    if not v:
        return 0.0
    i = (len(v) - 1) * q
    lo, hi = int(i), min(int(i) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


# ---------------------------------------------------------------- comandos
def cmd_fichas(salida: Path, indice: str) -> None:
    from agente.agente import ejecutar_calculadora
    from agente.presentacion import resultado_calculadora
    from agente.recepcionista import Decision
    from rag.buscador import Buscador
    buscador = Buscador(indice)
    congelado = {"indice": indice, "k": 4, "preguntas": {}}
    for p in cargar_preguntas():
        if p["ruta"] == "calculadora":
            d = Decision(tipo="calculadora", origen="comparacion", funcion=p["funcion"], red=p["red"],
                         cantidad=p["cantidad"], hosts=p["hosts"], nube=p["nube"])
            congelado["preguntas"][p["id"]] = {"resultado": resultado_calculadora(p["funcion"], ejecutar_calculadora(d))}
        else:
            fichas = buscador.buscar(p["pregunta"], 4)
            congelado["preguntas"][p["id"]] = {"fichas": fichas}
            print(p["id"], [f["id"] for f in fichas])
    (salida / "fichas_comparacion.json").write_text(json.dumps(congelado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Guardado: {salida / 'fichas_comparacion.json'}")


def modelo_cargado(url: str) -> str:
    import httpx
    try:
        return httpx.get(f"{url}/props", timeout=10).json().get("model_path", "?")
    except Exception:
        return "?"


def cmd_correr(salida: Path, etiqueta: str, url: str) -> None:
    from rag.responder import ClienteLLM
    congelado = json.loads((salida / "fichas_comparacion.json").read_text(encoding="utf-8"))["preguntas"]
    llm, modelo = ClienteLLM(url), modelo_cargado(url)
    print(f"Modelo cargado en llama-server: {modelo}")
    destino = salida / f"respuestas_{etiqueta}.jsonl"
    with open(destino, "w", encoding="utf-8") as f:
        for p in cargar_preguntas():
            mensajes, tope = mensajes_de(p, congelado[p["id"]])
            for s in SEMILLAS:
                t0 = time.perf_counter()
                texto, tiempos = llm.completar(mensajes, max_tokens=tope, semilla=s)
                fila = {"id": p["id"], "etiqueta": etiqueta, "semilla": s, "modelo": modelo, "respuesta": texto,
                        "fin": tiempos.get("fin"), "pared_ms": round((time.perf_counter() - t0) * 1000),
                        "lectura_ms": tiempos.get("prompt_ms"), "escritura_ms": tiempos.get("predicted_ms"),
                        "tokens_lectura": tiempos.get("prompt_n"), "tokens_escritura": tiempos.get("predicted_n")}
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")
                print(f"{p['id']} semilla {s}: {fila['pared_ms']} ms, fin={fila['fin']}")
    print(f"Guardado: {destino}")


def cmd_latencia_agente(salida: Path) -> None:
    from agente.agente import crear_agente_desde_entorno
    agente = crear_agente_desde_entorno()
    destino = salida / "latencia_agente.jsonl"
    with open(destino, "w", encoding="utf-8") as f:
        for p in cargar_preguntas():
            traza = agente.responder(p["pregunta"], canal="comparacion")["traza"]
            fila = {"id": p["id"], "ruta": traza.get("decision", {}).get("tipo"), "total_ms": traza["tiempos"].get("total_ms"),
                    "traza": traza.get("id")}
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
            print(fila)
    print(f"Guardado: {destino}")


def leer_jsonl(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()] if ruta.exists() else []


def cmd_puntuar(salida: Path, commit: str) -> None:
    preguntas = cargar_preguntas()
    congelado = json.loads((salida / "fichas_comparacion.json").read_text(encoding="utf-8"))["preguntas"]
    corridas = {e: leer_jsonl(salida / f"respuestas_{e}.jsonl") for e in ("base", "ajustado")}
    faltan = [e for e, v in corridas.items() if len(v) != len(preguntas) * len(SEMILLAS)]
    if faltan:
        raise SystemExit(f"Faltan corridas completas: {faltan}")

    por_p = {p["id"]: p for p in preguntas}
    evals: dict[str, dict[tuple[str, int], dict]] = {"base": {}, "ajustado": {}}
    with open(salida / "detalle.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["modelo", "pregunta", "semilla", *CRITERIOS, "puntaje", "fin", "lectura_ms", "escritura_ms"])
        for e, filas in corridas.items():
            for fila in filas:
                r = evaluar(por_p[fila["id"]], congelado[fila["id"]], fila["respuesta"], fila["fin"])
                evals[e][(fila["id"], fila["semilla"])] = {"criterios": r, "fila": fila}
                w.writerow([e, fila["id"], fila["semilla"], *[("sí" if r[c] else "no") if c in r else "—" for c in CRITERIOS],
                            f"{puntaje(r):.2f}", fila["fin"], fila["lectura_ms"], fila["escritura_ms"]])

    def media_pregunta(e: str, qid: str) -> float:
        return statistics.mean(puntaje(evals[e][(qid, s)]["criterios"]) for s in SEMILLAS)

    L = [f"# Resultados de la comparación base vs. ajustado\n",
         f"Criterio: [`CRITERIO_COMPARACION.md`](../CRITERIO_COMPARACION.md) (commit del criterio: `{commit or 'anotar'}`).",
         f"Modelos cargados: base = `{corridas['base'][0]['modelo']}`, ajustado = `{corridas['ajustado'][0]['modelo']}`.",
         f"10 preguntas × {len(SEMILLAS)} semillas = {len(preguntas) * len(SEMILLAS)} respuestas por modelo. Detalle por respuesta: [`detalle.csv`](detalle.csv).\n",
         "## Puntaje por pregunta\n", "| Pregunta | Ruta | Base | Ajustado | Diferencia |", "|---|---|---|---|---|"]
    diferencias = []
    for p in preguntas:
        a, b = media_pregunta("base", p["id"]), media_pregunta("ajustado", p["id"])
        diferencias.append(b - a)
        L.append(f"| {p['id']} | {tipo_validacion(p)} | {a:.0%} | {b:.0%} | {b - a:+.0%} |")
    ga = statistics.mean(media_pregunta("base", p["id"]) for p in preguntas)
    gb = statistics.mean(media_pregunta("ajustado", p["id"]) for p in preguntas)
    L.append(f"| **Promedio** | | **{ga:.0%}** | **{gb:.0%}** | **{gb - ga:+.0%}** |\n")

    gana_b, gana_a, empates, p_signos = prueba_signos(diferencias)
    L += ["## Prueba de signos (por pregunta)\n",
          f"Ajustado mejor en {gana_b}, base mejor en {gana_a}, empates {empates}. "
          f"p bilateral = {es(p_signos, 3)} (α = 0,05). {'Significativo.' if p_signos < 0.05 else 'No significativo: no demuestra igualdad, solo que 10 preguntas no alcanzan para afirmarlo.'}\n",
          "## Tasa por criterio\n", "| Criterio | Base | Ajustado | Solo base aprueba | Solo ajustado aprueba | p McNemar |", "|---|---|---|---|---|---|"]
    for c in CRITERIOS:
        pares, aa, bb = [], [], []
        for key, ev in evals["base"].items():
            if c in ev["criterios"]:
                x, y = ev["criterios"][c], evals["ajustado"][key]["criterios"][c]
                pares.append((x, y)); aa.append(x); bb.append(y)
        b_, c_, p_ = mcnemar(pares)
        L.append(f"| {c} · {NOMBRES[c]} | {sum(aa)}/{len(aa)} ({sum(aa)/len(aa):.0%}) | {sum(bb)}/{len(bb)} ({sum(bb)/len(bb):.0%}) | {b_} | {c_} | {es(p_, 3)} |")

    L += ["\n## Latencia del modelo (lectura + escritura, ms)\n",
          "La columna **primera vez** usa solo la semilla 1: es la primera vez que el modelo ve cada prompt, "
          "como le pasa a un estudiante. Las semillas 2 y 3 repiten el mismo prompt y llama.cpp reutiliza la lectura ya hecha, "
          "por eso se reportan aparte.\n",
          "| Modelo | Primera vez: promedio de las 10 preguntas | Primera vez: mediana | Primera vez: p95 | "
          "Con lectura reutilizada (promedio de las 30) | Tokens escritos (promedio) |", "|---|---|---|---|---|---|"]
    for e in ("base", "ajustado"):
        filas = corridas[e]
        def total(f): return (f["lectura_ms"] or 0) + (f["escritura_ms"] or 0)
        primera = [total(f) for f in filas if f["semilla"] == SEMILLAS[0]]
        L.append(f"| {e} | {es(statistics.mean(primera))} | {es(statistics.median(primera))} | {es(percentil(primera, .95))} | "
                 f"{es(statistics.mean(total(f) for f in filas))} | {statistics.mean(f['tokens_escritura'] or 0 for f in filas):.0f} |")
    agente = leer_jsonl(salida / "latencia_agente.jsonl")
    if agente:
        L.append(f"\nExtremo a extremo con el agente completo (recepcionista incluida, modelo ajustado, medido tras reiniciar llm): "
                 f"promedio {es(statistics.mean(a['total_ms'] for a in agente))} ms sobre {len(agente)} preguntas "
                 f"([`latencia_agente.jsonl`](latencia_agente.jsonl)).")
    L += ["\n**VPS:** AWS EC2 c7g.xlarge · 4 vCPU ARM Graviton3 (Neoverse-V1) · 8 GiB · sin GPU · Ubuntu 24.04 · "
          "llama.cpp b9603 (`GGML_NATIVE=ON`, `-t 4 -c 4096`) · modelos Q4_K_M.\n",
          "## Desviaciones respecto al criterio\n",
          "- **Latencia.** El criterio (sección 8) pedía el promedio sobre las respuestas, pero llama.cpp reutiliza la lectura "
          "del prompt cuando se repite: en las semillas 2 y 3 la lectura bajó de 11–19 s a unos 67 ms. Ese promedio subestima la "
          "latencia real, así que se reporta como latencia principal la de la semilla 1 (primera vez de cada prompt) y la latencia "
          "extremo a extremo se volvió a medir tras reiniciar el servidor del modelo. Los puntajes de calidad no cambian: la reutilización "
          "solo afecta la velocidad.\n"]
    (salida / "COMPARACION.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["fichas", "correr", "latencia_agente", "puntuar"])
    ap.add_argument("--etiqueta", choices=["base", "ajustado"])
    ap.add_argument("--salida", default="evaluacion/resultados")
    ap.add_argument("--indice", default="datos/indice")
    ap.add_argument("--llm-url", default=os.environ.get("LLM_URL", "http://llm:8080"))
    ap.add_argument("--commit", default="")
    a = ap.parse_args()
    salida = Path(a.salida); salida.mkdir(parents=True, exist_ok=True)
    if a.comando == "fichas":
        cmd_fichas(salida, a.indice)
    elif a.comando == "correr":
        if not a.etiqueta:
            ap.error("correr necesita --etiqueta base|ajustado")
        cmd_correr(salida, a.etiqueta, a.llm_url.rstrip("/"))
    elif a.comando == "latencia_agente":
        cmd_latencia_agente(salida)
    else:
        cmd_puntuar(salida, a.commit)


if __name__ == "__main__":
    main()
