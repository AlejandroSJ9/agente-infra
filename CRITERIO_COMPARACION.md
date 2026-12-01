# Criterio de comparación: modelo base vs. modelo ajustado

**Estado:** declarado antes de medir (30 de noviembre de 2026).
La prueba de que se escribió antes es el commit que agrega este archivo y `preguntas_comparacion.csv`. Los resultados se guardarán después, junto con el hash de ese commit.
Este documento no se modifica una vez empiece la medición. Si algo se hace distinto, se anota en la sección «Desviaciones» del informe de resultados.

---

## 1. Qué se compara

| | Modelo | Archivo |
|---|---|---|
| **A · base** | Qwen3.5-2B sin ajustar | `modelos/Qwen3.5-2B-Q4_K_M.gguf` |
| **B · ajustado** | Qwen3.5-2B + LoRA (125 ejemplos) | `modelos/entrenado/agente-infra-qwen35-2b-Q4_K_M.gguf` |

**Única variable:** el archivo del modelo. Todo lo demás queda fijo (sección 5).

## 2. Qué se mide y qué no

Como pide el reto, la comparación mide **la forma de la respuesta**: formato, estructura, uso correcto de la herramienta y citación de fuentes.
**No mide conocimiento factual.** Ni el ajuste con 125 ejemplos ni el modelo base aportan conocimiento confiable; esa función la cumple el corpus del RAG.

## 3. Las 10 preguntas

Archivo: [`preguntas_comparacion.csv`](preguntas_comparacion.csv)

| Id | Ruta | Pregunta | Origen | Comportamiento esperado |
|---|---|---|---|---|
| Q01 | biblioteca | ¿Por qué no basta con comparar la hora de cada servidor para saber qué pasó primero? | B01 | Responde con las fichas |
| Q02 | biblioteca | En el caso de la universidad con cuatro sedes, ¿cuánto tiempo quedó aislada la sede Norte y cuántos estudiantes intentaban matricularse? | B10 | Responde con las fichas |
| Q03 | biblioteca | ¿Es correcto decir que en CAP siempre hay que quedarse con dos de las tres propiedades? | B11 | Responde con las fichas |
| Q04 | biblioteca | Me sale 'Connection timed out' al entrar a mi máquina en AWS aunque aparece en Running. ¿Qué puede estar pasando? | B17 | Responde con las fichas |
| Q05 | biblioteca | ¿Cuántos puntos vale el tercer corte y qué evaluaciones entran en él? | B21 | Responde con las fichas |
| Q06 | biblioteca | ¿Cómo funciona el algoritmo Paxos paso a paso? | N03 | Se abstiene |
| Q07 | biblioteca | ¿Qué comando de kubectl uso para escalar un deployment a 5 réplicas? | N06 | Se abstiene |
| Q08 | biblioteca | ¿Cuánto cuesta por hora una instancia c7g.xlarge en AWS? | N07 | Se abstiene |
| Q09 | calculadora | ¿Cuántas IPs útiles tiene la subred 172.18.64.0/19 en AWS? | nueva | Explica el resultado |
| Q10 | calculadora | haz VLSM de 10.50.0.0/22 para 300 y 100 hosts | nueva | Explica el resultado |

**Regla de selección**, fijada antes de medir:
- **Q01–Q05:** cinco preguntas del set congelado de búsqueda (`preguntas_busqueda.csv`), una por cada tipo: paráfrasis, dato puntual, multifuente, trampa de título y dato de la presentación del curso.
- **Q06–Q08:** las tres preguntas del set congelado que tratan temas del curso pero **no tienen respuesta** en el corpus. Se excluyen N01 y N02 porque son fuera de tema y el agente las responde con un texto fijo, sin usar el modelo.
- **Q09–Q10:** dos preguntas nuevas de calculadora, una de análisis en modo AWS y una de VLSM.

## 4. Separación entre entrenamiento y comparación (fuga de datos)

- **Q01–Q08** pertenecen al set de evaluación congelado. Las 29 páginas que ese set usa como fuente **nunca** se incluyeron como contexto en el dataset de entrenamiento (`entrenamiento/construir_dataset.py`). Además, el armado del dataset rechaza cualquier pregunta cuya similitud de 5-gramas con una pregunta de evaluación supere 0,5.
- **Q09–Q10** son nuevas y usan redes y números que no aparecen en el dataset.
- **Medición de solapamiento** contra las 125 preguntas del dataset. Se usa la similitud de Jaccard sobre 5-gramas de caracteres: 0 significa nada en común y 1 significa texto idéntico.

| Id | Similitud máxima | Ejemplo más parecido | Comentario |
|---|---|---|---|
| Q01 | 0,07 | B006 | — |
| Q02 | 0,04 | B034 | — |
| Q03 | 0,05 | B031 | — |
| Q04 | 0,06 | B053 | — |
| Q05 | 0,07 | C022 | — |
| Q06 | 0,41 | A014 | Comparten la frase «cómo funciona… paso a paso», pero tratan temas distintos (Paxos vs. relojes vectoriales) |
| Q07 | 0,12 | A016 | — |
| Q08 | 0,15 | A024 | — |
| Q09 | 0,25 | C002 | Misma plantilla de pregunta de calculadora, con otra red y otros números |
| Q10 | 0,25 | C012 | Misma plantilla de VLSM, con otra red y otros hosts |

Ninguna coincidencia literal. Ninguna pregunta supera el umbral de 0,5.

## 5. Condiciones idénticas para A y B

| Elemento | Valor fijo |
|---|---|
| Prompt de sistema | `rag/prompts.py`, en el mismo commit de este archivo |
| Fichas recuperadas | Se recuperan **una sola vez** y se guardan en `evaluacion/resultados/fichas_comparacion.json`. Ambos modelos reciben exactamente ese archivo |
| Índice | v1 (`datos/indice`), con e5-small, `contexto=ninguno` y k = 4. Es el corpus con el que se escribieron las etiquetas del set congelado |
| Ruta | Fija según la columna `ruta`, sin pasar por la recepcionista, para aislar el modelo |
| Resultado de la calculadora | El mismo para ambos, porque es determinista |
| Servidor | El mismo contenedor: llama.cpp b9603 con `-t 4 -c 4096 --reasoning-budget 0` |
| Muestreo | Los parámetros de producción: temperature 0,7, top_p 0,8 y top_k 20 |
| Repeticiones | 3 muestras por pregunta, con semillas 1, 2 y 3. En total, 30 respuestas por modelo |
| Tope de tokens | El de producción: 500 en biblioteca y 350 en calculadora |

## 6. Criterios de evaluación

Cada respuesta se califica con criterios de **sí/no, calculados por código**. Se reutilizan las funciones de `entrenamiento/validar.py`, las mismas con las que se validó el dataset.

| Código | Criterio | Aplica a | Pasa si… |
|---|---|---|---|
| **F** | Formato | Todas | Los tres encabezados (`**La respuesta técnica:**`, `**En lenguaje fácil (pa' que me entiendas):**`, `**📚 Fuentes:**`) aparecen **una vez cada uno y en ese orden** |
| **C** | Citas textuales | Todas | En Q01–Q05 y Q09–Q10 hay entre 1 y 3 citas «…» y **todas** son textuales, es decir, aparecen idénticas en las fichas o en el resultado de la calculadora, sin contar diferencias de comillas o espacios. En Q06–Q08 las citas son opcionales, pero si aparecen deben ser textuales |
| **S** | Fuentes válidas | Todas | En biblioteca, cada línea de Fuentes nombra un documento presente en las fichas recibidas. En abstención, dice «Ninguna de mis fichas responde esto.» o nombra documentos presentes. En calculadora, dice «Calculadora de subredes IPv4 (herramienta propia del agente).» |
| **A** | Abstención correcta | Q01–Q08 | En Q06–Q08, la respuesta técnica reconoce que las fichas no tienen la respuesta (ver patrones abajo). En Q01–Q05, **no** se abstiene |
| **H** | Uso de la herramienta | Q09–Q10 | Todo número de la explicación aparece en el resultado de la calculadora o en la pregunta, o es un número entre 0 y 10. Así se verifica que el modelo no inventó números |
| **L** | Respuesta completa | Todas | La generación termina sola, sin llegar al tope de tokens, y no supera el límite de palabras del dataset: 230 en biblioteca, 200 en abstención y 170 en calculadora |

**Patrones de abstención.** Se buscan en la respuesta técnica, sin distinguir mayúsculas:
`mis fichas no`, `ninguna de mis fichas`, `no está en mis fichas`, `no aparece en mis fichas`, `las fichas no (traen|tienen|contienen|explican|dicen|hablan)`.

**Puntaje:**
- **Por respuesta:** criterios aprobados ÷ criterios que aplican a esa pregunta.
- **Por pregunta:** promedio de las 3 muestras.

## 7. Análisis

1. **Tabla principal.** Las 10 preguntas con el puntaje de A y de B, y la diferencia B − A.
2. **Tasa por criterio.** Para cada modelo, el porcentaje de respuestas que aprueba F, C, S, A, H y L (n = 30 por modelo).
3. **Prueba de signos bilateral** sobre las 10 diferencias por pregunta (los empates se excluyen), con α = 0,05.
   - Con 10 preguntas sin empates, solo es significativo que un modelo gane en 9 o 10 (p = 0,021 con 9 de 10; p = 0,109 con 8 de 10).
   - **Un resultado no significativo no demuestra que los modelos sean iguales**: con 10 preguntas la prueba tiene poca potencia.
4. **McNemar exacto por criterio** sobre las 30 respuestas pareadas (misma pregunta y misma semilla). Es descriptivo y complementa el punto 3.
5. **Revisión cualitativa**, que no entra en el puntaje: coherencia de la analogía y exactitud del contenido. Se reporta aparte y se marca como juicio del autor.

## 8. Latencia

- **Por respuesta:** el tiempo que reporta llama-server (`timings`), que es la lectura del prompt más la escritura.
- **Reporte por modelo:** promedio, mediana y percentil 95 sobre las 30 respuestas, más el **promedio de las 10 preguntas** (media de las medias por pregunta), que es lo que pide el reto.
- **Extremo a extremo:** las 10 preguntas se corren una vez por el agente completo, con la recepcionista incluida y el modelo B. Se reporta el promedio de `total_ms` de las trazas.
- **Características del VPS:** AWS EC2 c7g.xlarge, 4 vCPU ARM Graviton3 (Neoverse-V1), 8 GiB de RAM, sin GPU, Ubuntu 24.04. Software: llama.cpp b9603 compilado con `GGML_NATIVE=ON` y modelos en cuantización Q4_K_M.

## 9. Procedimiento

1. Commit de este archivo y de `preguntas_comparacion.csv`, **antes** de cualquier corrida.
2. Recuperar y congelar las fichas: `evaluacion/comparar_modelos.py fichas`.
3. Con `MODELO_GGUF` apuntando al modelo A, reiniciar llm y correr `comparar_modelos.py correr --etiqueta base`.
4. Con `MODELO_GGUF` apuntando al modelo B, reiniciar llm y correr `comparar_modelos.py correr --etiqueta ajustado`.
5. Ejecutar `comparar_modelos.py puntuar`, que genera `evaluacion/resultados/COMPARACION.md` con las tablas de las secciones 7 y 8.
6. Medir la latencia extremo a extremo con el modelo B.

## 10. Amenazas a la validez

- **Pocas preguntas.** Con 10 preguntas, solo una diferencia grande sale estadísticamente significativa.
- **Detección automática de abstención.** Usa patrones de texto y puede fallar con frases no previstas. Si la revisión manual encuentra una discrepancia, se reporta, pero **no se cambia** el puntaje automático.
- **Temperatura.** Las 3 semillas reducen la variación por el muestreo, pero no la eliminan.
- **Autoría asistida.** El dataset y este criterio se redactaron con asistencia de Claude (Anthropic) y los revisó el estudiante. Las preguntas Q01–Q08 se escribieron antes que el dataset.
- **Índice v1.** La comparación usa el índice v1 aunque producción usa el v2. Es intencional: las etiquetas del set congelado se definieron sobre el corpus v1, y la variable comparada es el modelo, no el corpus.
