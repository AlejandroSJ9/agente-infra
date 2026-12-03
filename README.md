# Agente de IA para Infraestructura de TI

Bot de Telegram que responde preguntas de la materia **Infraestructura de TI (CT07052)** de la Universidad Católica de Colombia. Responde con citas del material del curso, calcula subredes IPv4 con una herramienta propia y dice «no sé» cuando sus fuentes no tienen la respuesta.

Reto Infra, **Ruta 1**: un modelo abierto de 2B parámetros ajustado con LoRA escribe las respuestas finales y corre en un servidor propio, sin GPU.

## Cómo funciona

```mermaid
flowchart LR
    U["Estudiante<br>(Telegram)"] --> B["Bot<br>agente/bot.py"]
    B --> R{"Recepcionista<br>1. reglas<br>2. modelo por API"}
    R -- "saludo" --> D["Respuesta directa"]
    R -- "fuera de tema" --> F["Mensaje fijo"]
    R -- "calcular subredes" --> C["Calculadora IPv4<br>(herramienta propia)"]
    R -- "tema de la materia" --> S["Buscador<br>e5-small, k = 4"]
    S --> I[("Índice v2<br>881 fichas")]
    C --> W["Modelo redactor<br>Qwen3.5-2B ajustado<br>llama.cpp en CPU"]
    S --> W
    D --> W
    F --> B
    W --> B
    B -. "una traza por pregunta" .-> T[("datos/trazas/")]
```

Recorrido de una pregunta:

1. **El recepcionista decide la ruta.** Primero prueba reglas fijas, que deciden en 0 ms los saludos, las redes con prefijo o máscara, «dividir en N subredes» y VLSM. Si ninguna regla aplica, un modelo pequeño por API clasifica la pregunta en JSON estricto. Si la confianza es menor a 0,5 o la API falla, la pregunta va a la biblioteca.
2. **Se busca la evidencia.** En la ruta de biblioteca, el buscador trae las 4 fichas más parecidas a la pregunta. En la de calculadora, la herramienta calcula el resultado exacto.
3. **El modelo redactor escribe.** El modelo ajustado responde en 3 secciones fijas: *La respuesta técnica*, *En lenguaje fácil* y *Fuentes*. Solo cita lo que está en las fichas. En la calculadora, el resultado exacto se anexa debajo, sin pasar por el modelo.
4. **Queda una traza.** Por cada pregunta se guardan la decisión, las fichas, los tiempos y la respuesta en `datos/trazas/AAAA-MM-DD.jsonl`.

## Qué hace cada modelo (separación de funciones)

| Modelo | Dónde corre | Función | Qué **no** hace |
|---|---|---|---|
| Gemini 3.1 Flash Lite (respaldo: gpt-oss-20b), vía OpenRouter | API externa | Clasifica la pregunta (tipo, datos de red, confianza) | No escribe respuestas para el usuario |
| **Qwen3.5-2B ajustado con LoRA** (Q4_K_M) | Servidor propio, llama.cpp | Escribe **todas** las respuestas finales | No decide la ruta ni calcula |
| multilingual-e5-small | Servidor propio | Convierte preguntas y fichas en vectores para buscar | No genera texto |

Los cálculos de subredes los hace código propio (`herramientas/calculadora_subredes.py`), no un modelo.

## Cumplimiento del reto

| Requisito | Dónde está |
|---|---|
| Bot de Telegram con RAG y citas | `agente/bot.py`, `agente/agente.py`, `rag/` |
| Herramienta propia | `herramientas/calculadora_subredes.py` (subredes IPv4, VLSM, modo AWS) |
| Lógica de decisión con trazas | `agente/recepcionista.py`, `datos/trazas/` |
| VPS con Docker Compose | `docker-compose.yml`, `infra/` (Terraform) |
| Dataset ≥ 100 ejemplos sin fuga | `entrenamiento/dataset/` (125 ejemplos) |
| Ajuste fino LoRA de un modelo de 1B–4B | `entrenamiento/entrenar_qwen35_colab.ipynb` |
| Comparación base vs. ajustado, criterio declarado antes | `evaluacion/CRITERIO_COMPARACION.md` → `evaluacion/resultados/COMPARACION.md` |
| Latencia promedio + características del VPS | `evaluacion/resultados/COMPARACION.md`, sección *Latencia* |
| Conjunto de evaluación de 15–20 preguntas con respuesta y fuente | `evaluacion/CONJUNTO_EVALUACION.md` |
| 10 trazas, con una decisión incorrecta y su corrección | `evaluacion/trazas/TRAZAS.md` |
| Evidencias | `evidencias/` |

## Resultados

**Buscador** (20 preguntas B01–B20, k = 4 declarado, índice v2) → [`CONJUNTO_EVALUACION.md`](evaluacion/CONJUNTO_EVALUACION.md)

| hit@1 | hit@4 | MRR@4 |
|---|---|---|
| 75,0 % | 95,0 % | 0,821 |

**Base vs. ajustado** (10 preguntas × 3 semillas; criterio publicado en el commit `30d54be`, antes de correr) → [`COMPARACION.md`](evaluacion/resultados/COMPARACION.md)

| | Base | Ajustado |
|---|---|---|
| Puntaje promedio (6 criterios) | 41 % | **93 %** |
| Preguntas en que gana | 0 | **10** (prueba de signos, p = 0,002) |
| Formato de 3 secciones | 12/30 | 30/30 |
| Citas textuales exactas | 9/30 | 24/30 |
| Abstención correcta | 15/24 | 23/24 |
| Tokens escritos (promedio) | 402 | 222 |

**Latencia**, primera vez que se ve cada pregunta:

| Medición | Promedio |
|---|---|
| Modelo redactor base | 28,9 s |
| Modelo redactor ajustado | 20,4 s |
| **Agente completo** (recepcionista + búsqueda + redacción) | **22,6 s** |

El VPS es AWS EC2 **c7g.xlarge**: 4 vCPU ARM Graviton3, 8 GiB de RAM, sin GPU, Ubuntu 24.04. Corre llama.cpp b9603 compilado con `GGML_NATIVE=ON`.

**Trazas:** 10 conversaciones reales por Telegram → [`TRAZAS.md`](evaluacion/trazas/TRAZAS.md). En la traza 9, una regla mandaba a la calculadora cualquier red con prefijo, aunque la pregunta fuera de diagnóstico («no responde al ping»). Se corrigió en el commit `76301cb`, con pruebas, y la traza 10 muestra la misma pregunta bien respondida desde la guía del laboratorio.

## Despliegue

### Camino A: AWS con Terraform (el despliegue de este proyecto)

Requisitos: Terraform, AWS CLI con credenciales y una llave SSH en `~/.ssh/agente-infra`.

```bash
cd infra
cat > terraform.tfvars <<EOF
correo = "tu@correo.com"
mi_ip  = "$(curl -s https://checkip.amazonaws.com)/32"
EOF
terraform init
terraform plan        # REVISAR: debe decir "0 to destroy"
terraform apply
terraform output conectarse
```

> **Advertencia:** antes de cada `apply`, el plan debe decir `0 to destroy`. Si muestra `-/+`, `must be replaced` o cualquier destroy, **no lo apliques**: borraría el servidor. La instancia tiene `prevent_destroy` y además ignora los cambios de AMI y de `user_data`, precisamente porque un `apply` así ya borró el servidor una vez.

Terraform crea la instancia (con disco de 30 GiB y Docker instalado por `cloud-init.sh`), un Security Group que solo deja entrar SSH desde tu IP y un presupuesto mensual de USD 15 con alerta al correo. Luego sigue el camino B dentro del servidor.

### Camino B: cualquier servidor con Docker

Se necesitan Linux x86 o ARM con al menos 8 GiB de RAM, Docker con Compose, una clave de [OpenRouter](https://openrouter.ai) y un bot creado con @BotFather.

```bash
git clone https://github.com/AlejandroSJ9/agente-infra.git
cd agente-infra
mkdir -p datos modelos                # creadas por tu usuario, no por root
cp .env.example .env                  # llenar OPENROUTER_API_KEY y TELEGRAM_TOKEN
docker compose build

# 1. Modelo ajustado (repositorio público en Hugging Face)
docker compose run --rm agente python scripts/descargar_modelo.py \
    AlejandroSJ9/agente-infra-qwen35-2b-gguf --destino modelos/entrenado

# 2. Biblioteca: corpus -> fichas -> índice
docker compose run --rm agente python -m rag.ingesta --salida datos/fragmentos_v2.jsonl
docker compose run --rm agente python -m rag.indexar --fragmentos datos/fragmentos_v2.jsonl --salida datos/indice_v2

# 3. Pruebas y arranque
docker compose run --rm agente python -m pytest -q
docker compose up -d llm bot
docker compose ps                     # llm debe quedar "healthy"
```

El modelo (`llm`) no publica puertos: solo el agente lo alcanza por la red interna de Docker. El bot no necesita puertos abiertos, porque es él quien le pregunta a Telegram si hay mensajes nuevos.

**Actualizar:** `git pull && docker compose build agente && docker compose up -d --force-recreate bot`. No hagas commits en el servidor: los cambios se hacen en el PC y en el servidor solo se hace `git pull`.

**Ver las trazas:** `tail -n 5 datos/trazas/$(date +%F).jsonl`.

## Dataset y entrenamiento

- **125 ejemplos** escritos con el formato final del bot:

  | biblioteca | abstención | calculadora | directa |
  |---|---|---|---|
  | 63 | 27 | 24 | 11 |

- **División:** 113 de entrenamiento y 12 de validación (`entrenamiento/dataset/`).
- **Formato RAFT:** cada ejemplo de biblioteca trae la ficha correcta mezclada con fichas distractoras. Los de abstención no traen ninguna ficha que responda, para que el modelo aprenda a decir que no sabe.
- **Sin fuga:** las 29 páginas que usan las preguntas de evaluación quedaron reservadas y ningún ejemplo del dataset sale de ellas (`entrenamiento/dataset/reporte.json`).
- **Validación automática** (`entrenamiento/validar.py`): se rechaza todo ejemplo que
  - no respete las 3 secciones,
  - sea demasiado largo,
  - cite una fuente que no estaba en sus fichas,
  - invente un número de la calculadora,
  - o ponga entre «comillas» un texto que no esté exacto en sus fichas.
- **Entrenamiento** (`entrenar_qwen35_colab.ipynb`, Colab T4 con Unsloth): LoRA en 16 bits, r = 16, sobre Qwen3.5-2B (Apache 2.0). Se usó LoRA y no QLoRA porque Unsloth desaconseja QLoRA para Qwen3.5.
- **Exportación** (`exportar_gguf_b9603_colab.ipynb`): se fusiona el LoRA, se convierte a GGUF y se cuantiza a Q4_K_M con la misma versión de llama.cpp que corre el servidor (b9603). Con otra versión el modelo no carga (`missing tensor ssm_beta`).
- **Modelos publicados:**
  - [`AlejandroSJ9/agente-infra-qwen35-2b-gguf`](https://huggingface.co/AlejandroSJ9/agente-infra-qwen35-2b-gguf) (GGUF para servir)
  - [`AlejandroSJ9/agente-infra-qwen35-2b-lora`](https://huggingface.co/AlejandroSJ9/agente-infra-qwen35-2b-lora) (adaptador LoRA)

El ajuste fino le enseña al modelo la **forma** de responder: las 3 secciones, citar solo lo que está en las fichas y abstenerse. El **conocimiento** lo aporta el buscador.

## Limitaciones conocidas

- **Búsqueda entre idiomas.** Si la pregunta está en español y la fuente en inglés (documentos del NIST, Raft, Barroso), la página correcta puede quedar por debajo de fichas en español menos útiles. Ejemplo: traza 4 de `TRAZAS.md`.
- **Citas textuales al 80 %.** En 24 de 30 respuestas todas las citas «…» aparecen idénticas en las fichas; en las otras 6 al menos una cita no coincide exacto.
- **Errores de redacción.** A veces el modelo confunde detalles aunque las fichas sean correctas: en la traza 2 escribe «CP = Consistencia + Disponibilidad». La calculadora siempre anexa su resultado exacto para que se pueda verificar.
- **El humor de la sección «En lenguaje fácil».** El modelo aprendió el tono, pero con 2B parámetros algunas analogías no tienen sentido.
- **Latencia.** Unos 20 s por respuesta en CPU. Una pregunta a la vez (`--parallel 1`); las demás esperan en cola.

## Seguridad

- `.env`, `terraform.tfstate`, `terraform.tfvars`, `.terraform/` y `*.pem` están en `.gitignore`: ninguna clave va al repositorio.
- El Security Group solo abre SSH (puerto 22) desde una IP; no hay puertos web publicados.
- Los contenedores corren con un usuario sin privilegios (UID 1000) y con límite de memoria.
- El servidor clona el repositorio en solo lectura: no puede subir cambios a GitHub.
- Presupuesto de AWS con alerta para evitar cobros inesperados.

## Estructura del repositorio

```
agente/            bot de Telegram, recepcionista (decisión) y agente (orquestación + trazas)
herramientas/      calculadora de subredes IPv4
rag/               ingesta del corpus, índice, buscador y evaluación del buscador
corpus/            documentos de la biblioteca + fuentes.csv (título, autor, año, páginas)
originales/        PDFs originales de los documentos convertidos a Markdown
scripts/           descarga de modelos y conversión de PDF a Markdown
entrenamiento/     ejemplos, validación, dataset y notebooks de Colab
evaluacion/        criterio, preguntas congeladas, conjunto de evaluación, trazas y resultados
infra/             Terraform (EC2, Security Group, presupuesto) y cloud-init
tests/             137 pruebas automáticas
evidencias/        capturas de pantalla (bot, servidor, entrenamiento)
Dockerfile         imagen del agente (Python, CPU)
Dockerfile.llm     llama.cpp b9603 compilado desde el código fuente
docker-compose.yml servicios agente, bot y llm
```

## Fuentes del corpus

| Documento | Autor(es) | Año | Uso |
|---|---|---|---|
| Infraestructura de TI – Paquete didáctico (CT07052) | Universidad Católica de Colombia | 2026 | Material de clase |
| Fundamentos de los sistemas distribuidos – Módulo 1 | Ing. Solangie Garavito | 2026 | Material de clase |
| Teorema CAP, modelo PACELC y arquitecturas (taller) | Solangie Paola Garavito | 2026 | Material de clase |
| Guía AWS – Creación de máquinas virtuales (EC2) | Solangie Garavito | 2026 | Material de clase |
| Infografías 1–3 (arquitecturas, CAP, decisiones CAP) | Solangie Paola Garavito | 2026 | Material de clase |
| Biblioteca de Infraestructura de TI (catálogo bibliográfico) | Solangie Paola Garavito | 2026 | Material de clase |
| The Datacenter as a Computer, 3.ª ed. (págs. 12 y 21–187) | L. A. Barroso, U. Hölzle, P. Ranganathan | 2019 | Acceso abierto (Springer Nature) |
| NIST SP 800-207 – Zero Trust Architecture | S. Rose, O. Borchert, S. Mitchell, S. Connelly | 2020 | Publicación del gobierno de EE. UU. |
| NIST SP 800-145 – The NIST Definition of Cloud Computing | P. Mell, T. Grance | 2011 | Publicación del gobierno de EE. UU. |
| In Search of an Understandable Consensus Algorithm (Raft, extended) | D. Ongaro, J. Ousterhout | 2014 | Artículo de acceso libre |

El material de clase se usa solo con fines académicos dentro de la materia. No se incluyó ningún libro de pago.

## Declaración de uso de IA

Parte del código, la documentación y los ejemplos del dataset se escribieron con asistencia de **Claude (Anthropic)**. Se revisó cada ejemplo antes de entrenar, se tomó las decisiones de diseño y ejecutó el despliegue, el entrenamiento y las mediciones. Los resultados de este README salen de corridas reales, registradas en `evaluacion/resultados/` y `evaluacion/trazas/`.

## Autor

Alejandro Salas Jurado — Infraestructura de TI , Universidad Católica de Colombia, 2026-2. Docente: Ing. Solangie Paola Garavito.
