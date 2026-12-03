## Decisión incorrecta y corrección

**Qué pasó (traza 9, `fba65c738d18`).** La pregunta *«La IP 172.31.8.16/20 de mi instancia no responde al ping, ¿qué reviso?»* trae una red con prefijo. La última regla de `decidir_por_reglas` (`agente/recepcionista.py`) mandaba **cualquier** red con prefijo o máscara a la calculadora (`analizar_red`), así que el recepcionista por API nunca la vio. La calculadora respondió bien lo que no se preguntó (rango, broadcast) y el modelo redactor improvisó consejos sin fuente («que no esté en el rango de direcciones privadas»).

**Causa.** La regla suponía que una red con prefijo siempre pide un cálculo. Las preguntas de diagnóstico de los laboratorios también traen IPs.

**Corrección (commit `76301cb`).** Antes de esa última regla se agregan dos patrones. Si la pregunta habla de un problema (`no responde`, `ping`, `icmp`, `ssh`, `timeout`, `reviso`, `falla`, `grupo de seguridad`…) y no pide un cálculo (`calcula`, `hosts`, `máscara`, `broadcast`, `rango`, `subred`…), la regla no decide y pasa al recepcionista por API. Pruebas nuevas en `tests/test_recepcionista.py`:

- la pregunta de la traza 9 y una de SSH ya no las decide la regla;
- una pregunta de diagnóstico que sí pide el rango sigue yendo a la calculadora.

Se verificó que las 155 preguntas existentes (evaluación del recepcionista y dataset) conservan la misma ruta.

**Resultado (traza 10, `e7494eaec07c`).**

| | Antes (traza 9) | Después (traza 10) |
|---|---|---|
| Decisión | calculadora · analizar_red (regla) | biblioteca (recepcionista por API, confianza 0,95) |
| Fuente usada | Calculadora | Guía AWS EC2, pág. 18 (puesto 1) |
| Respuesta | Rango y broadcast + consejos sin fuente | Agregar la regla de entrada ICMP en el Security Group |
| Tiempo total | 12,2 s | 22,4 s |

La respuesta correcta tarda más porque lee 4 fichas en vez del resultado corto de la calculadora.
