"""Pruebas de los criterios y la estadística de la comparación (sin modelo ni servidor)."""

import json

import httpx

from agente.agente import ejecutar_calculadora
from agente.presentacion import resultado_calculadora
from agente.recepcionista import Decision
from evaluacion import comparar_modelos as cm
from rag.responder import ClienteLLM

TITULO = "Teorema CAP (infografía 2/3)"
FICHAS = {"fichas": [{"titulo": TITULO, "cita": f"{TITULO} (Garavito, 2026)",
                      "texto": "CAP no significa elegir siempre dos de tres. La partición es una falla."}]}
BIB = {"id": "Q03", "ruta": "biblioteca", "pregunta": "¿CAP es elegir dos de tres?"}
ABS = {"id": "Q06", "ruta": "biblioteca", "pregunta": "¿Cómo funciona Paxos?"}


def r(tec, facil="Como una pareja.", fuentes=f"- {TITULO} (Garavito, 2026)"):
    return f"**La respuesta técnica:** {tec}\n\n**En lenguaje fácil (pa' que me entiendas):** {facil}\n\n**📚 Fuentes:**\n{fuentes}"


def test_respuesta_correcta_aprueba_todo():
    ev = cm.evaluar(BIB, FICHAS, r("No: «CAP no significa elegir siempre dos de tres»."), "stop")
    assert ev == {"F": True, "C": True, "S": True, "A": True, "L": True}


def test_cita_alterada_y_fuente_inventada_fallan():
    ev = cm.evaluar(BIB, FICHAS, r("«CAP no significa escoger dos de tres»", fuentes="- Wikipedia"), "stop")
    assert not ev["C"] and not ev["S"]


def test_formato_desordenado_o_repetido_falla():
    malo = "**📚 Fuentes:** x\n**La respuesta técnica:** y\n**En lenguaje fácil (pa' que me entiendas):** z"
    assert not cm.evaluar(BIB, FICHAS, malo, "stop")["F"]


def test_abstencion():
    texto = r("Mis fichas no explican Paxos.", fuentes="- Ninguna de mis fichas responde esto.")
    assert cm.evaluar(ABS, FICHAS, texto, "stop")["A"] is True
    assert cm.evaluar(ABS, FICHAS, texto, "stop")["S"] is True
    assert cm.evaluar(BIB, FICHAS, texto, "stop")["A"] is False       # se abstiene donde sí había respuesta
    assert cm.evaluar(ABS, FICHAS, r("Paxos usa proponentes y aceptadores."), "stop")["A"] is False


def test_respuesta_cortada_falla_L():
    assert cm.evaluar(BIB, FICHAS, r("«La partición es una falla»"), "length")["L"] is False


def test_calculadora_numero_inventado_falla_H():
    d = Decision(tipo="calculadora", origen="t", funcion="analizar_red", red="10.0.0.0/24")
    cong = {"resultado": resultado_calculadora("analizar_red", ejecutar_calculadora(d))}
    p = {"id": "Q09", "ruta": "calculadora", "pregunta": "analiza 10.0.0.0/24"}
    fuentes = "Calculadora de subredes IPv4 (herramienta propia del agente)."
    bien = r("Tiene «Hosts útiles: 254».", fuentes=fuentes)
    mal = r("Tiene «Hosts útiles: 254» y 300 equipos.", fuentes=fuentes)
    assert cm.evaluar(p, cong, bien, "stop") == {"F": True, "C": True, "S": True, "H": True, "L": True}
    assert cm.evaluar(p, cong, mal, "stop")["H"] is False


def test_estadistica():
    assert round(cm.binomial_bilateral(9, 10), 4) == 0.0215
    assert round(cm.binomial_bilateral(8, 10), 4) == 0.1094
    assert cm.prueba_signos([0.5, 0.2, 0, -0.1])[:3] == (2, 1, 1)
    assert cm.mcnemar([(True, True), (False, True), (False, True), (True, False)])[:2] == (1, 2)
    assert cm.percentil([1, 2, 3, 4, 5], 0.5) == 3


def test_preguntas_congeladas():
    ps = cm.cargar_preguntas()
    assert [p["id"] for p in ps] == [f"Q{i:02d}" for i in range(1, 11)]
    assert ps[9]["hosts"] == [300, 100] and ps[8]["nube"] == "aws"


def test_cliente_envia_semilla_y_devuelve_fin():
    recibido = {}

    def manejar(req):
        recibido.update(json.loads(req.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "hola"}, "finish_reason": "length"}],
                                         "timings": {"prompt_ms": 1.0}})
    c = ClienteLLM("http://llm")
    c.http = httpx.Client(transport=httpx.MockTransport(manejar))
    texto, tiempos = c.completar([{"role": "user", "content": "x"}], max_tokens=5, semilla=2)
    assert recibido["seed"] == 2 and texto == "hola" and tiempos["fin"] == "length" and tiempos["prompt_ms"] == 1.0
    recibido.clear()
    c.completar([{"role": "user", "content": "x"}])
    assert "seed" not in recibido                                 # sin semilla no se envía
