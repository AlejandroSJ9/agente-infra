# Conjunto de evaluación

- **Preguntas:** 20 (B01–B20). Regla fijada antes de ver resultados: las 20 primeras de `preguntas_busqueda.csv`, que está congelado.
- **k declarado:** 4 (son las fichas que el agente le pasa al modelo redactor).
- **Índice:** `datos/indice_v2` (el que usa el bot). Acierto = al menos una fuente válida entre las k primeras.
- Las respuestas esperadas salen de las páginas fuente y las revisó el estudiante.
- Generado en el servidor el 2026-12-02 con `docker compose run --rm agente python -m evaluacion.conjunto_evaluacion --indice datos/indice_v2`.

## Resultado

| Conjunto | Preguntas | hit@1 | hit@4 | MRR@4 |
|---|---|---|---|---|
| Entrega (B01–B20) | 20 | 75,0% | 95,0% | 0,821 |
| Todas con fuente (referencia) | 24 | 70,8% | 95,8% | 0,809 |

## Preguntas

| Id | Pregunta | Respuesta esperada | Fuente | Puesto | hit@1 | hit@4 |
|---|---|---|---|---|---|---|
| B01 | ¿Por qué no basta con comparar la hora de cada servidor para saber qué pasó primero? | Porque no existe un reloj global: cada nodo tiene su propio reloj, que avanza a velocidad distinta (deriva) y puede marcar otra hora en el mismo instante (desfase). NTP reduce el error pero no lo elimina, así que comparar solo la hora puede dar un orden incorrecto; para ordenar eventos se usan relaciones causa-efecto y relojes lógicos. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 7<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 6<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 5 | 1 | ✓ | ✓ |
| B02 | Un bug deja un saldo mal calculado en memoria y después el cliente ve un cobro equivocado. ¿Cómo se llama cada etapa de ese problema? | Son tres etapas: falta (la causa, el código defectuoso), error (el estado interno alterado, el saldo mal calculado) y fallo (lo que ve el usuario, el cobro equivocado). | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 27 | 1 | ✓ | ✓ |
| B03 | ¿Por qué es mala idea que un microservicio llame a otro usando una IP fija? | Por la falacia 5, «la topología no cambia»: los nodos aparecen, cambian o desaparecen por despliegues, fallos y escalamiento; un pod reprogramado recibe otra IP y la IP fija falla al primer reescalado. Se debe usar descubrimiento de servicios, DNS interno y nombres lógicos. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 18 | 1 | ✓ | ✓ |
| B04 | Si reintento un pago porque se venció el tiempo de espera, ¿qué puede salir mal y cómo lo evito? | Que el primer intento sí se haya ejecutado y el cliente reciba dos cobros: un timeout no confirma que la operación falló. Se evita con operaciones idempotentes (o deduplicación con claves únicas), reintentos espaciados y circuit breaker. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 14<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 31<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 22 | 1 | ✓ | ✓ |
| B05 | ¿Puedo confiar en que la red entregue cada mensaje una sola vez, sin perderlo ni duplicarlo? | No. Los mensajes pueden perderse, retrasarse, duplicarse o llegar desordenados. El efecto «exactamente una vez» no lo da la red: se construye en la aplicación con idempotencia, claves únicas o deduplicación (sobre entrega «al menos una vez»). | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 22 | 1 | ✓ | ✓ |
| B06 | ¿Por qué me puede llegar una factura alta en la nube si copio datos todo el tiempo entre continentes? | Por la falacia 7, «el costo de transporte es cero»: mover datos consume red y en la nube genera cobros de salida (egress) entre zonas y regiones. Hay que medir lo transferido, evitar movimientos innecesarios y ubicar el cómputo cerca de los datos. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 20 | 1 | ✓ | ✓ |
| B07 | ¿Es lo mismo que dos tareas avancen intercaladas en un solo núcleo que ejecutarlas en dos núcleos al mismo tiempo? | No. Intercaladas en un núcleo es concurrencia (varias tareas progresan en el mismo periodo); en dos núcleos al mismo tiempo es paralelismo (ocurren físicamente a la vez). Un programa puede ser concurrente en un solo núcleo. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 8 | 1 | ✓ | ✓ |
| B08 | ¿Qué suposición sobre los tiempos de la red es la más realista para diseñar, y qué pasa con los acuerdos entre nodos? | El modelo parcialmente síncrono: los límites de tiempo existen pero se desconocen o solo se cumplen cuando la red se estabiliza. Se protege primero la corrección (los nodos no deciden valores contradictorios) y el acuerdo progresa cuando la red se estabiliza; sin límites conocidos no se distingue un nodo caído de uno lento. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 29<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 28 | 3 | ✗ | ✓ |
| B09 | ¿Agregar más servidores siempre hace que el sistema esté más disponible? | No siempre. Si todos los nodos son necesarios, agregar dependencias puede reducir la disponibilidad; las réplicas independientes la mejoran cuando basta con que una esté sana y hay un mecanismo que dirige el tráfico a una réplica sana. | unidad1_fundamentos_sistemas_distribuidos.pdf pág. 31<br>unidad1_fundamentos_sistemas_distribuidos.pdf pág. 10 | 3 | ✗ | ✓ |
| B10 | En el caso de la universidad con cuatro sedes, ¿cuánto tiempo quedó aislada la sede Norte y cuántos estudiantes intentaban matricularse? | La sede Norte quedó aislada 18 minutos y 240 estudiantes intentaban reservar asignaturas. | taller_cap_pacelc_arquitecturas.pdf pág. 2 | 1 | ✓ | ✓ |
| B11 | ¿Es correcto decir que en CAP siempre hay que quedarse con dos de las tres propiedades? | No. La partición no se elige: es una falla que el diseño debe soportar. Durante una partición se decide CP o AP por operación o servicio, no una selección permanente de «dos letras» para todo el sistema. | infografia_2_teorema_cap.md<br>taller_cap_pacelc_arquitecturas.pdf pág. 1 | 1 | ✓ | ✓ |
| B12 | Cuando la red funciona bien y no hay ninguna partición, ¿qué compromiso de diseño hay que analizar? | El compromiso entre latencia y consistencia (PACELC: si no hay partición, «else», se elige entre menor latencia, EL, o mayor consistencia, EC), según la distancia y la necesidad de leer el dato actualizado. | taller_cap_pacelc_arquitecturas.pdf pág. 1<br>infografia_3_decisiones_cap.md | — | ✗ | ✗ |
| B13 | Si una operación protege una regla que nunca se puede romper, ¿qué debe hacer el sistema mientras la red está partida? | Elegir CP: proteger la invariante bloqueando, rechazando o poniendo en espera la operación. Ejemplo del curso: matrícula, para evitar asignar el mismo cupo a dos estudiantes. | infografia_3_decisiones_cap.md<br>infografia_2_teorema_cap.md | 1 | ✓ | ✓ |
| B14 | ¿Cómo debería comportarse el servicio de identidad cuando se corta la comunicación entre sedes? | De forma mixta: priorizar que las revocaciones de acceso se apliquen rápido en todas las sedes y limitar la vigencia de los permisos. | infografia_3_decisiones_cap.md<br>taller_cap_pacelc_arquitecturas.pdf pág. 2 | 2 | ✗ | ✓ |
| B15 | ¿Por qué una arquitectura descentralizada no es necesariamente P2P? | Porque descentralizada significa varios centros con autonomía local coordinados (por ejemplo, sedes federadas), mientras que en P2P cada par actúa a la vez como cliente y servidor, consumiendo y compartiendo recursos. | infografia_1_arquitecturas_distribuidas.md<br>taller_cap_pacelc_arquitecturas.pdf pág. 2 | 1 | ✓ | ✓ |
| B16 | ¿Cuál es el principal peligro de concentrar todo en un único servidor central? | Que es un punto único de falla (y cuello de botella): si el centro falla, cae todo el sistema. | infografia_1_arquitecturas_distribuidas.md<br>taller_cap_pacelc_arquitecturas.pdf pág. 2 | 4 | ✗ | ✓ |
| B17 | Me sale 'Connection timed out' al entrar a mi máquina en AWS aunque aparece en Running. ¿Qué puede estar pasando? | Probablemente la regla del Security Group con Source = My IP quedó con una IP pública vieja (cambiaste de red o el ISP la rotó). Consulta tu IP con curl -s https://checkip.amazonaws.com y actualiza la regla. | lab1_guia_aws_ec2.pdf pág. 9 | 1 | ✓ | ✓ |
| B18 | Después del laboratorio, ¿qué recursos de AWS pueden seguir cobrando aunque ya haya terminado las instancias? | Volúmenes EBS huérfanos, snapshots manuales y Elastic IPs no asociadas (≈ USD 3,60 al mes cada una). Se revisan con los comandos del paso 6.3 y se eliminan a mano. | lab1_guia_aws_ec2.pdf pág. 25<br>lab1_guia_aws_ec2.pdf pág. 26 | 1 | ✓ | ✓ |
| B19 | ¿Cuántos créditos tiene la materia y cuántas semanas dura? | 3 créditos y 16 semanas. | presentacion_infraestructura_ti_2026.pdf pág. 1 | 1 | ✓ | ✓ |
| B20 | ¿Qué días y a qué hora son las tutorías de la profesora? | De martes a jueves, de 8:00 p. m. a 10:00 p. m. | presentacion_infraestructura_ti_2026.pdf pág. 17 | 1 | ✓ | ✓ |

**Fallos** (ninguna fuente válida en el top-k):

- B12: el primero fue `infografia_2_teorema_cap.md`

B12 describe PACELC sin nombrarlo; el buscador trae primero la infografía de CAP (tema vecino) y no la página que explica el caso sin partición.
