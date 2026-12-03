# Trazas de conversaciones

10 conversaciones reales por Telegram, exportadas desde `datos/trazas/` con `python -m evaluacion.exportar_trazas`. Las trazas originales están en `trazas.jsonl`.

## Resumen

| # | Pregunta | Decisión | Origen | Confianza | Total | Veredicto |
|---|---|---|---|---|---|---|
| 1 | Hola, ¿qué puedes hacer? | directa | modelo:google/gemini-3.1-flash-lite | 1,00 | 3,8 s | correcta |
| 2 | ¿Qué dice el teorema CAP y qué se sacrifica cuando hay una partición de red? | biblioteca | modelo:google/gemini-3.1-flash-lite | 1,00 | 33,2 s | correcta |
| 3 | ¿En qué se diferencia una arquitectura centralizada de una P2P? | biblioteca | modelo:google/gemini-3.1-flash-lite | 1,00 | 31,4 s | correcta |
| 4 | ¿Qué es una arquitectura zero trust según el NIST? | biblioteca | modelo:google/gemini-3.1-flash-lite | 1,00 | 22,7 s | correcta |
| 5 | Divide la 172.31.0.0/16 de mi VPC de AWS en 4 subredes | calculadora · dividir_en_subredes | regla | 1,00 | 17,9 s | correcta |
| 6 | Haz VLSM de 192.168.10.0/24 para 100, 50 y 20 hosts | calculadora · vlsm | regla | 1,00 | 16,4 s | correcta |
| 7 | ¿Cuál es la mejor receta de ajiaco? | fuera_de_tema | modelo:google/gemini-3.1-flash-lite | 1,00 | 1,5 s | correcta |
| 8 | ¿Cuánto cuesta por hora una instancia t3.micro en AWS? | biblioteca | modelo:google/gemini-3.1-flash-lite | 1,00 | 25,3 s | correcta |
| 9 | La IP 172.31.8.16/20 de mi instancia no responde al ping, ¿qué reviso? | calculadora · analizar_red | regla | 1,00 | 12,2 s | incorrecta |
| 10 | La IP 172.31.8.16/20 de mi instancia no responde al ping, ¿qué reviso? | biblioteca | modelo:google/gemini-3.1-flash-lite | 0,95 | 22,4 s | corregida |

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

## Conversaciones

### 1. Hola, ¿qué puedes hacer?

- **Traza:** `44e581d77275` · 2026-12-02T21:13:35-05:00 · canal telegram
- **Decisión:** directa (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: Es una pregunta sobre las capacidades del asistente.
- **Tiempos:** decisión 1,2 s · lectura 1,1 s · escritura 1,4 s · 36 tokens escritos · **total 3,8 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Saludo con pregunta sobre el asistente: no lo atrapa la regla de saludo (el mensaje no es solo un saludo), así que decide el recepcionista por API.

**Respuesta enviada:**

> ¡Hola! Aquí te ayudo con dudas de la materia Infraestructura de TI, como responder preguntas del curso o calcular subredes IPv4. ¿Qué necesitas?

### 2. ¿Qué dice el teorema CAP y qué se sacrifica cuando hay una partición de red?

- **Traza:** `1c061aba44e2` · 2026-12-02T21:13:52-05:00 · canal telegram
- **Decisión:** biblioteca (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: Pregunta teórica sobre un concepto fundamental de la materia.
- **Fichas recuperadas (k=4):**
  1. Teorema CAP (infografía 2/3) (Solangie Paola Garavito, 2026) – Teorema CAP (infografía 2/3) — similitud 0.903
  2. Fundamentos de los sistemas distribuidos – Módulo 1 (Ing. Solangie Garavito, 2026), pág. 30 – BLOQUE 3 · MODELOS DE FALLO Modelos de fallo… — similitud 0.864
  3. Teorema CAP, modelo PACELC y arquitecturas centralizada, descentralizada, peer-to-peer e híbrida (Solangie Paola Garavito, 2026), pág. 1 – 1. Guía conceptual — similitud 0.863
  4. Teorema CAP, modelo PACELC y arquitecturas centralizada, descentralizada, peer-to-peer e híbrida (Solangie Paola Garavito, 2026), pág. 3 – 3. Actividad 1: Activación y clasificación — similitud 0.857
- **Tiempos:** decisión 1,1 s · búsqueda 0,0 s · lectura 18,2 s · escritura 13,7 s · 329 tokens escritos · **total 33,2 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Ruta y fichas correctas (infografía CAP en el puesto 1). Error de redacción: escribe «CP (Consistencia+Disponibilidad)» y «AP (Disponibilidad+Tolerancia a particiones)»; CP es consistencia más tolerancia a particiones y AP es disponibilidad más tolerancia a particiones.

**Respuesta enviada:**

> **La respuesta técnica:** El teorema CAP (Consistencia, Disponibilidad y Tolerancia a particiones) se pregunta qué pasa cuando la red se divide. La respuesta no es un equilibrio: en una partición, se prioriza «Consistencia (C)» o «Disponibilidad (A)», no una elección entre ellos. C significa que cada lectura ve el último valor confirmado o falla; A significa que todo nodo operativo responde, aunque el dato pueda estar atrasado. P significa que el sistema opera pese a la pérdida o retraso de mensajes entre nodos. Durante una partición, se elige CP (Consistencia+Disponibilidad) o AP (Disponibilidad+Tolerancia a particiones), según la operación o el servicio. El teorema advierte que CAP no significa escoger siempre dos de tres: la partición no es una elección, es una falla que el diseño debe soportar.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como el ex que se quedó sin responder: no es que te esté dando la "misión cumplida" (consistencia), ni que te esté dando lo que no te llegó (disponibilidad). Lo que pasa es que ya no te responde, y eso es una partición. Y el diseño no puede inventar un equilibrio perfecto: hay que decidir qué priorizar.
>
> **📚 Fuentes:**
> - Teorema CAP (infografía 2/3) (Solangie Paola Garavito, 2026) – Teorema CAP (infografía 2/3)

### 3. ¿En qué se diferencia una arquitectura centralizada de una P2P?

- **Traza:** `e29e4d5d31e3` · 2026-12-02T21:14:51-05:00 · canal telegram
- **Decisión:** biblioteca (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: Pregunta conceptual sobre arquitecturas de sistemas distribuidos.
- **Fichas recuperadas (k=4):**
  1. Arquitecturas de sistemas distribuidos (infografía 1/3) (Solangie Paola Garavito, 2026) – Arquitecturas de sistemas distribuidos… — similitud 0.895
  2. Teorema CAP, modelo PACELC y arquitecturas centralizada, descentralizada, peer-to-peer e híbrida (Solangie Paola Garavito, 2026), pág. 2 – 2. Caso: CampusConecta — similitud 0.857
  3. Teorema CAP, modelo PACELC y arquitecturas centralizada, descentralizada, peer-to-peer e híbrida (Solangie Paola Garavito, 2026), pág. 3 – 3. Actividad 1: Activación y clasificación — similitud 0.853
  4. Teorema CAP, modelo PACELC y arquitecturas centralizada, descentralizada, peer-to-peer e híbrida (Solangie Paola Garavito, 2026), pág. 1 – 1. Guía conceptual — similitud 0.840
- **Tiempos:** decisión 1,1 s · búsqueda 0,0 s · lectura 20,2 s · escritura 10,0 s · 239 tokens escritos · **total 31,4 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Ruta y fichas correctas; cita la infografía 1 y su advertencia descentralizada ≠ P2P.

**Respuesta enviada:**

> **La respuesta técnica:** En la infografía, la arquitectura centralizada tiene «el control en un centro lógico» y su ventaja es «gobierno simple», pero con un riesgo de punto único de falla. La P2P, por el contrario, tiene como rasgo que «cada par consume y comparte recursos», con ventaja de que «distribuye la carga», aunque con riesgo de disponibilidad variable. No se confunde: una arquitectura descentralizada no es necesariamente P2P.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como la pareja: la centralizada es el jefe que decide todo para todos (gobernación fácil), mientras que la P2P es donde cada uno se lleva su propia vida y comparte cosas cuando la otra no está (resiliencia, pero sin compromiso). Y la descentralizada es el amigo que no te consulta: autónomo, pero difícil de coordinar.
>
> **📚 Fuentes:**
> - Arquitecturas de sistemas distribuidos (infografía 1/3) (Solangie Paola Garavito, 2026) – Arquitecturas de sistemas distribuidos…

### 4. ¿Qué es una arquitectura zero trust según el NIST?

- **Traza:** `ca60ee7dc350` · 2026-12-02T21:16:33-05:00 · canal telegram
- **Decisión:** biblioteca (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: Es una consulta teórica sobre seguridad en infraestructura de TI.
- **Fichas recuperadas (k=4):**
  1. Biblioteca de Infraestructura de TI y Sistemas Distribuidos (catálogo bibliográfico) (Solangie Paola Garavito, 2026), fila 57 – Ciberseguridad y continuidad operativa — similitud 0.914
  2. Biblioteca de Infraestructura de TI y Sistemas Distribuidos (catálogo bibliográfico) (Solangie Paola Garavito, 2026), fila 48 – Ciberseguridad y continuidad operativa — similitud 0.912
  3. Biblioteca de Infraestructura de TI y Sistemas Distribuidos (catálogo bibliográfico) (Solangie Paola Garavito, 2026), fila 47 – Ciberseguridad y continuidad operativa — similitud 0.883
  4. Zero Trust Architecture – NIST SP 800-207 (Scott Rose, Oliver Borchert, Stu Mitchell y Sean Connelly, 2020), pág. 13 – 2 Zero Trust Basics — similitud 0.867
- **Tiempos:** decisión 1,2 s · búsqueda 0,0 s · lectura 13,0 s · escritura 8,5 s · 205 tokens escritos · **total 22,7 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Ruta correcta, búsqueda débil: tres filas del catálogo quedaron arriba y la página del NIST SP 800-207 (en inglés) quedó en el puesto 4. El modelo respondió solo con el catálogo y dijo no tener la definición. Es la brecha entre idiomas (pregunta en español, documento en inglés) ya documentada; no se corrige en esta entrega.

**Respuesta enviada:**

> **La respuesta técnica:** En el catálogo de la materia, el documento de NIST SP 800-207, de Scott Rose y colaboradores, se define como «Arquitectura Zero Trust normativa». Su justificación es que es el estándar de referencia citado explícitamente en el syllabus, y que es la base regulatoria para el PoLP y para la microsegmentación. Lo que no aparece en la ficha es el resumen de ese documento, así que no tengo la definición técnica ni sus elementos.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como pedirle la receta de la familia (el syllabus), pero la abuela no te la dio. Pregúntale a NIST.
>
> **📚 Fuentes:**
> - Biblioteca de Infraestructura de TI y Sistemas Distribuidos (catálogo bibliográfico) (Solangie Paola Garavito, 2026), fila 48 – Ciberseguridad y continuidad operativa

### 5. Divide la 172.31.0.0/16 de mi VPC de AWS en 4 subredes

- **Traza:** `fe760a5c274c` · 2026-12-02T21:17:22-05:00 · canal telegram
- **Decisión:** calculadora · dividir_en_subredes (origen: regla, confianza 1,00) — razón: red + dividir en N subredes
- **Datos extraídos:** red 172.31.0.0/16, cantidad 4, nube aws
- **Herramienta:** calculadora `dividir_en_subredes` → ok
- **Tiempos:** decisión 0,0 s · lectura 3,7 s · escritura 14,1 s · 350 tokens escritos · **total 17,9 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Regla de calculadora (0 ms). El bloque exacto de la calculadora es correcto; la redacción añade una justificación inexacta («dos bits de la dirección de clase B») y omite la línea de fuentes.

**Respuesta enviada:**

> **La respuesta técnica:** La 172.31.0.0/16 de tu VPC se divide en 4 subredes de /18, con máscara 255.255.192.0. Cada subred tiene «16379 hosts útiles cada una», porque se reservaron los dos bits de la dirección de clase B para el «Bits prestados: 2». Las subredes son:
> - 172.31.0.0/18 (172.31.0.4 – 172.31.63.254)
> - 172.31.64.0/18 (172.31.64.4 – 172.31.127.254)
> - 172.31.128.0/18 (172.31.128.4 – 172.31.191.254)
> - 172.31.192.0/18 (172.31.192.4 – 172.31.255.254)
>
> **En lenguaje fácil (pa' que me entiendas):** Es como repartir 16379 platos entre 4 amigos: cada uno recibe una porción grande, con espacio para todo, y nadie se queda sin comida. Pero si se reparten en 5, uno se queda sin plato.
>
> **
>
> 📊 Resultado exacto (calculadora)
> 172.31.0.0/16 → 4 subredes /18 (máscara 255.255.192.0), 16379 hosts útiles cada una
> Bits prestados: 2
> 1. 172.31.0.0/18  (172.31.0.4 – 172.31.63.254)
> 2. 172.31.64.0/18  (172.31.64.4 – 172.31.127.254)
> 3. 172.31.128.0/18  (172.31.128.4 – 172.31.191.254)
> 4. 172.31.192.0/18  (172.31.192.4 – 172.31.255.254)

### 6. Haz VLSM de 192.168.10.0/24 para 100, 50 y 20 hosts

- **Traza:** `42661d4bc3b2` · 2026-12-02T21:18:10-05:00 · canal telegram
- **Decisión:** calculadora · vlsm (origen: regla, confianza 1,00) — razón: red + varias cantidades de hosts
- **Datos extraídos:** red 192.168.10.0/24, hosts [100, 50, 20]
- **Herramienta:** calculadora `vlsm` → ok
- **Tiempos:** decisión 0,0 s · lectura 3,5 s · escritura 12,8 s · 318 tokens escritos · **total 16,4 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Regla de VLSM con las tres cantidades extraídas; redacción y bloque exacto coinciden.

**Respuesta enviada:**

> **La respuesta técnica:** La calculadora asigna a cada grupo la subred que le queda más pequeña y con «100 hosts → 192.168.10.0/25 (126 útiles, 192.168.10.1 – 192.168.10.126)», a 50 hosts «192.168.10.128/26 (62 útiles, 192.168.10.129 – 192.168.10.190)» y a 20 hosts «192.168.10.192/27 (30 útiles, 192.168.10.193 – 192.168.10.222)». Se usan 224 direcciones y quedan 32 libres.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como repartir un apartamento: el que tiene 100 personas recibe el piso completo, el de 50 el segundo, y el de 20 el último, que le queda más pequeño y con menos cosas. Y queda libre espacio para alguien que llega con 10 invitados.
>
> **📚 Fuentes:** Calculadora de subredes IPv4 (herramienta propia del agente).
>
> 📊 Resultado exacto (calculadora)
> Red: 192.168.10.0/24
> • 100 hosts → 192.168.10.0/25 (126 útiles, 192.168.10.1 – 192.168.10.126)
> • 50 hosts → 192.168.10.128/26 (62 útiles, 192.168.10.129 – 192.168.10.190)
> • 20 hosts → 192.168.10.192/27 (30 útiles, 192.168.10.193 – 192.168.10.222)
> Usadas: 224 direcciones  |  Libres: 32

### 7. ¿Cuál es la mejor receta de ajiaco?

- **Traza:** `98077c13ab8b` · 2026-12-02T21:18:45-05:00 · canal telegram
- **Decisión:** fuera_de_tema (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: La pregunta trata sobre cocina, ajeno a la materia de infraestructura.
- **Tiempos:** decisión 1,5 s · **total 1,5 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Fuera de tema: respuesta fija del bot, sin modelo redactor (1,5 s en total).

**Respuesta enviada:**

> Me encantaría opinar, pero mi relación es exclusiva con la Infraestructura de TI. Pregúntame de CAP, AWS, contenedores o subredes.

### 8. ¿Cuánto cuesta por hora una instancia t3.micro en AWS?

- **Traza:** `2e50571081b4` · 2026-12-02T21:19:53-05:00 · canal telegram
- **Decisión:** biblioteca (origen: modelo:google/gemini-3.1-flash-lite, confianza 1,00) — razón: Consulta sobre costos de servicios en la nube AWS.
- **Fichas recuperadas (k=4):**
  1. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 9 – 2.7 Almacenamiento — similitud 0.877
  2. Infraestructura de TI – Paquete didáctico (CT07052) (Universidad Católica de Colombia – Facultad de Ingeniería, 2026), pág. 15 — similitud 0.868
  3. Infraestructura de TI – Paquete didáctico (CT07052) (Universidad Católica de Colombia – Facultad de Ingeniería, 2026), pág. 12 — similitud 0.867
  4. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 6 – 1.3 Habilitar alertas de facturación — similitud 0.866
- **Tiempos:** decisión 1,2 s · búsqueda 0,0 s · lectura 15,9 s · escritura 8,1 s · 197 tokens escritos · **total 25,3 s**
- **Errores:** ninguno
- **Veredicto:** correcta — Abstención correcta: las fichas no tienen el precio por hora y el modelo lo dice en vez de inventarlo.

**Respuesta enviada:**

> **La respuesta técnica:** Mis fichas no dicen cuánto cuesta la t3.micro. Lo que me llegó es el paso de crearla: en el panel derecho verás el tipo «t3.micro» y el AMI «Windows Server 2022 Base», y la seguridad group «sg-windows-rdp con RDP desde tu IP». AWS confirmará con Success, y al lanzar verás «Launch initiated». Pero el precio por hora no está en mis datos.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como saber cuánta ropa te queda para la cena: sí, que la mamá te lo mandó, pero no sé cuánto cuesta. Pregúntale a tu madre.
>
> **📚 Fuentes:**
> - Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 9 – 2.7 Almacenamiento

### 9. La IP 172.31.8.16/20 de mi instancia no responde al ping, ¿qué reviso?

- **Traza:** `fba65c738d18` · 2026-12-02T21:21:11-05:00 · canal telegram
- **Decisión:** calculadora · analizar_red (origen: regla, confianza 1,00) — razón: red IPv4 con prefijo o máscara
- **Datos extraídos:** red 172.31.8.16/20
- **Herramienta:** calculadora `analizar_red` → ok
- **Tiempos:** decisión 0,0 s · lectura 2,1 s · escritura 10,0 s · 250 tokens escritos · **total 12,2 s**
- **Errores:** ninguno
- **Veredicto:** incorrecta — La regla final de decidir_por_reglas mandó a la calculadora cualquier red con prefijo. La pregunta es de diagnóstico, no de cálculo: debió ir a la biblioteca (regla ICMP de la guía del laboratorio, pág. 18). La respuesta dio consejos sin fundamento.

**Respuesta enviada:**

> **La respuesta técnica:** Con /20 la máscara es 255.255.240.0, así que la red es 172.31.0.0 y el rango de hosts útiles es de 172.31.0.1 a 172.31.15.254. El broadcast es 172.31.15.255. Tu IP, 172.31.8.16, está en ese rango, así que técnicamente no está fuera de subred, pero no responde al ping: revisa que no haya dos IPs en la misma red, que no esté en la interfaz del servidor, que no esté en el rango de direcciones privadas, y que no esté en una IP reservada.
>
> **En lenguaje fácil (pa' que me entiendas):** Es como una relación donde dos amigos viven en la misma casa: uno contesta, pero el otro no. Primero verifica que no sean dos "dueños" de la misma casa.
>
> **📚 Fuentes:** Calculadora de subredes IPv4 (herramienta propia del agente).
>
> 📊 Resultado exacto (calculadora)
> Red: 172.31.0.0/20  |  Máscara: 255.255.240.0 (/20)
> Hosts útiles: 4094  |  Rango: 172.31.0.1 – 172.31.15.254
> Broadcast: 172.31.15.255  |  Tipo: privada (RFC 1918)

### 10. La IP 172.31.8.16/20 de mi instancia no responde al ping, ¿qué reviso?

- **Traza:** `e7494eaec07c` · 2026-12-02T21:31:46-05:00 · canal telegram
- **Decisión:** biblioteca (origen: modelo:google/gemini-3.1-flash-lite, confianza 0,95) — razón: Es una consulta de resolución de problemas sobre redes y conectividad.
- **Fichas recuperadas (k=4):**
  1. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 18 – 4.5. Verificación de puertos para las… — similitud 0.847
  2. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 23 – 4.5. Verificación de puertos para las… — similitud 0.846
  3. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 12 – 3.2. Conexión directa — similitud 0.843
  4. Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 9 – 2.7 Almacenamiento — similitud 0.836
- **Tiempos:** decisión 1,2 s · búsqueda 0,0 s · lectura 13,3 s · escritura 7,7 s · 189 tokens escritos · **total 22,4 s**
- **Errores:** ninguno
- **Veredicto:** corregida — Misma pregunta tras el commit 76301cb: la regla ya no decide, el recepcionista elige biblioteca (confianza 0,95) y la guía del laboratorio pág. 18 queda en el puesto 1. La respuesta indica agregar la regla ICMP.

**Respuesta enviada:**

> **La respuesta técnica:** En ese caso, revisas la sección «Seguridad» de la VM Windows. Allí debes agregar una nueva regla de seguridad: el que responde a ping (ICMP). Las reglas deben quedar «dos», porque la primera es el SSH y la segunda el ping. Sin esa regla, el ping no responde y la VM queda desconectada aunque esté «Running».
>
> **En lenguaje fácil (pa' que me entiendas):** Es como un amigo que te llama pero nadie contesta: no es que no quiera hablar, es que no hay reglas para que llegue a ti. Agrega la regla del ICMP y ya se entiende.
>
> **📚 Fuentes:**
> - Guía AWS – Creación de máquinas virtuales (EC2) (Solangie Garavito, 2026), pág. 18 – 4.5. Verificación de puertos para las…
