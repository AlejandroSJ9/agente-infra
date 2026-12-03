# Corrida 1 (servidor original, 30 de noviembre de 2026)

Primera ejecución de la comparación, en el servidor que luego se perdió por un reemplazo de Terraform.

- **Puntajes de calidad:** idénticos, pregunta por pregunta, a la corrida final de `../`. Las semillas fijas
  hacen la comparación reproducible.
- **Latencia: NO válida.** Promedia las 3 semillas, y en las semillas 2 y 3 llama.cpp reutiliza la lectura del
  prompt, por lo que subestima el tiempo real. La latencia válida es la de `../COMPARACION.md` (columna
  «primera vez» y extremo a extremo medido tras reiniciar llm).

Se conserva solo como evidencia de reproducibilidad.
