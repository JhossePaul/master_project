# 4.1 Sistema de extracción y sanitización

El capítulo 3 respondió qué medir y con qué modelo; el capítulo 4 cuenta cómo esa medición se vuelve un sistema que corre cada día sin intervención. Esta sección describe el camino del origen público de las reseñas a la tabla de reseñas sanitizadas (el TDS). La sección 4.2 describe la operación del modelo: inferencia, monitoreo, ciclo de vida, revisión humana y portal. Todo corre en Google Cloud Platform (GCP), en un ambiente de desarrollo (*dev*), y las cifras de operación son las observadas hasta el 28 de noviembre de 2026, la fecha de corte del reporte, salvo la actualización señalada en la sección 4.2.4. Las incidencias de la puesta en marcha y lo que cambiaron en el diseño se cuentan en el [apéndice A](../apendices/a_lecciones_operacion.md); el código y la configuración de cada componente se listan en el [apéndice B](../apendices/b_reproducibilidad.md).

## 4.1.1 Requisitos

El corpus de la sección 3.1.2 tenía que estar completo por banco, sin duplicados, sin datos personales detectables y al día, porque las series mensuales de la deriva (sección 3.1.10) y los temas por día (sección 3.1.11) se leen sobre el mismo TDS. La extracción se diseñó antes de que existiera un modelo, con cuatro requisitos que se derivan de esa exigencia y que condicionaron las decisiones posteriores.

1. **Reanudable.** Una carga de unos dos millones y medio de reseñas no cabe en una ejecución de un servicio *serverless*, con topes de tiempo, solicitudes y memoria. Cada ejecución debía poder detenerse en cualquier punto y la siguiente continuar donde quedó.
2. **Idempotente.** Repetir una ejecución, recibir dos veces un mensaje o releer una página no debía duplicar filas. En un sistema distribuido los reintentos son la norma, así que la corrección no podía depender de que cada paso ocurriera una sola vez.
3. **De mínimo privilegio.** Las reseñas crudas incluyen el nombre de usuario, su avatar y, a veces, datos personales en el texto. Cada componente debía tener solo los permisos sobre los recursos que usa, sin invocación pública.
4. **Dentro del *free tier*.** El proyecto es académico y no tiene presupuesto de operación. El diseño debía caber en la capa gratuita de GCP, y lo que la rebasara tenía que estar medido y justificado.

El resultado es una arquitectura de piezas pequeñas, declarada como código: un servicio de ingesta y un *job* de sanitización en Cloud Run, Pub/Sub entre los dos, el estado en Cloud Storage (GCS) y el resultado en BigQuery ([despliegue por fases](../../operations/deployment.md#despliegue-por-fases)). La figura 4.1 muestra cómo se conectan.

<!-- figura: fig4_01_extraccion -->
**Figura 4.1.** Extracción y sanitización: de Google Play a la tabla de reseñas sanitizadas.

```mermaid
flowchart LR
  GP["Google Play<br/>protocolo batchexecute"]
  SCH1["Cloud Scheduler<br/>ingesta diaria 08:00"]
  ING["Cloud Run<br/>servicio de ingesta"]
  HIST["Cloud Run Job<br/>ingesta histórica"]
  STATE[("GCS state/<br/>marcas de agua, manifiestos,<br/>ledgers y recibos")]
  RAW[("GCS raw_staging/<br/>capturas crudas, TTL 7 días")]
  PS["Pub/Sub<br/>reseñas crudas"]
  DLQ["Pub/Sub<br/>cola de mensajes fallidos"]
  SCH2["Cloud Scheduler<br/>sanitización diaria 08:30"]
  SAN["Cloud Run Job<br/>sanitización<br/>Beam y regex local"]
  TDS[("BigQuery<br/>reseñas sanitizadas (TDS)")]
  AUD[("BigQuery<br/>auditoría de corridas")]

  SCH1 --> ING
  ING -->|"lanza con argumentos"| HIST
  ING -->|"páginas de 500"| GP
  HIST --> GP
  ING -->|"lease y CAS"| STATE
  ING -->|"captura por página"| RAW
  ING -->|"sobres crudos"| PS
  ING -->|"auditoría"| AUD
  PS -->|"5 intentos fallidos"| DLQ
  SCH2 --> SAN
  PS -->|"pull diario"| SAN
  RAW -->|"replay rápido del histórico"| SAN
  SAN -->|"tabla temporal y MERGE"| TDS
  SAN -->|"recibos y cierres de página"| STATE
```

*Cómo leerla:* la ingesta deja cada página en tres lugares (la captura en GCS, los mensajes en Pub/Sub y su estado) antes de avanzar; la sanitización lee de Pub/Sub cada día, o de las capturas en el histórico, y es la única que escribe en el TDS.
*Fuente:* [despliegue, despliegue por fases](../../operations/deployment.md#despliegue-por-fases), [contrato de ingesta](../../contracts/ingestion_v2.md) y [plan de la carga histórica, idea del plan](../../operations/full_backfill.md#idea-del-plan); artefactos en el [apéndice B](../apendices/b_reproducibilidad.md).

## 4.1.2 Ingesta desde Google Play

La sección 3.1.2 da por hecho que cada banco se recorrió hasta agotar el cursor de la tienda, y la sección 3.1.10 necesita meses completos por banco. La ingesta resuelve esas dos exigencias: un recorrido exhaustivo del pasado y una lectura diaria que no deja huecos.

Las reseñas se leen con el protocolo interno que usa la tienda en el navegador (*batchexecute*). En lugar de depender de una biblioteca de terceros, se escribió un cliente propio que deja a la vista lo que importa para reanudar, el cursor de paginación y la forma de cada respuesta, con un *parser* posicional validado contra respuestas reales. Cada respuesta se clasifica como página con cursor, página final sin cursor, página vacía con cursor, limitación de ritmo o error de protocolo, y de esa clase depende si se avanza, se reintenta o se detiene el banco (cliente en el [apéndice B](../apendices/b_reproducibilidad.md)). Las solicitudes salen de las IP de Cloud Run, sin *proxies*.

El tamaño de página es una política local. Se empezó con 199 reseñas por solicitud y el 15 de octubre de 2026 se pasó a 500, después de validar diez páginas consecutivas de un banco sin duplicados ni solapes en las fronteras y con una latencia mediana de medio segundo. La validación tiene un límite que se declara: cubre el inicio del histórico de un solo banco, no la profundidad ni la escala ([plan de la carga histórica, tamaño de página](../../operations/full_backfill.md#tamaño-de-página-500-adoptado-el-2026-10-15)). Como publicar en Pub/Sub tarda casi lo mismo por página con 199 que con 500 reseñas, el cambio aceleró la ingesta unas 2.4 veces ([plan de la carga histórica, estimación](../../operations/full_backfill.md#estimación-previa-a-la-ingesta-ver-resultados-arriba)).

La unidad de trabajo es la página, y en ella descansa la reanudación. Antes de publicar un solo mensaje, la ingesta guarda en GCS la captura cruda de la página y un manifiesto pendiente; después publica los sobres, espera la confirmación de cada mensaje y marca la página como publicada. Si algo falla a la mitad, la siguiente ejecución reanuda la página desde su captura en vez de pedirla otra vez al origen. Dos mecanismos protegen ese estado de ejecuciones concurrentes: un *lease* por banco con *fencing*, en el que cada toma incrementa un contador que invalida las escrituras del dueño anterior, y la escritura condicional de GCS (*compare-and-swap*, CAS), que solo sobrescribe un objeto si no cambió desde que se leyó ([contrato de ingesta](../../contracts/ingestion_v2.md)).

La idempotencia descansa en la identidad de cada reseña, que es determinista: un SHA-256 del banco, del identificador de la reseña y de una huella de su contenido, sin la página ni el plan. La misma reseña leída en el histórico, en la diaria o en una reentrega produce el mismo evento; una reseña editada, uno nuevo. El sistema no promete una entrega exactamente única. Si falla la publicación, reenvía la página con los mismos identificadores, y la idempotencia la garantiza el consumidor ([contrato de ingesta, identidad y transporte](../../contracts/ingestion_v2.md#identidad-y-transporte)).

La ingesta tiene dos modos. El *incremental* es un servicio de Cloud Run que Cloud Scheduler invoca a las ocho de la mañana (hora de la Ciudad de México) para los cinco bancos en secuencia. Relee una ventana de tres días para captar las ediciones, y por eso publica unas 1 000 reseñas por banco al día (500 en el Banco Morado) aunque las nuevas sean menos ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)). El *histórico* recorre el pasado de un banco con un ancla de tiempo fija, en un Cloud Run Job que lanza el servicio de ingesta y que continúa el mismo plan en cada ejecución; el modo completo extiende ese plan hasta agotar el cursor. En el modo gratuito, la programación se reduce a una sola ingesta secuencial en vez de un disparador por banco ([despliegue, revisión del plan](../../operations/deployment.md#revisión-del-plan)). Cada ejecución del histórico tiene presupuestos de tiempo, de solicitudes, de bytes y de páginas. En la práctica, el límite efectivo fue el de 100 páginas, con 50 000 reseñas publicadas en once a dieciséis minutos por ejecución ([plan de la carga histórica, qué se sabe y qué no](../../operations/full_backfill.md#qué-se-sabe-y-qué-no)).

El 15 de octubre de 2026 los cinco bancos agotaron el cursor, con 2 647 400 reseñas publicadas, un 0.6 % más de las que declaraban los metadatos de la tienda. Cuatro bancos quedaron a menos de un punto de su cifra y el Banco Morado la superó en 19.4 %, lo que mostró que la cifra de la tienda no es un tope ([plan de la carga histórica, resultado de la ingesta](../../operations/full_backfill.md#resultado-de-la-ingesta-2026-10-15)). El fin se infiere de la forma de la respuesta (una página parcial sin cursor) y de que la fecha más antigua de cada banco es plausible. El protocolo no da una señal explícita de fin, así que la exhaustividad del corpus es una inferencia.

Al día siguiente la sanitización cargó 2 649 047 filas únicas, de 2011 al 14 de octubre de 2026 (la tabla 1.1 da el conteo por banco); solo se descartaron 100 filas (0.004 %), todas sin texto ([plan de la carga histórica, resultado de la carga](../../operations/full_backfill.md#resultado-de-la-carga-al-tds-2026-10-16)). En los dos días siguientes las corridas incrementales tardaron segundos y el TDS creció sin duplicados. La reseña más reciente llega siempre con unas 24 horas de retraso, un patrón estable que apunta al origen y cuya causa no se demostró ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)).

## 4.1.3 Sanitización

Según la sección 3.1.2, los modelos, Gemini y el anotador leen solo el texto sanitizado, y la sección 3.1.5 envía ese texto a Gemini para construir la plata. La sanitización tenía que quitar los datos personales detectables antes de que cualquier componente leyera una reseña, y declarar lo que no puede detectar.

Los sobres crudos viajan por Pub/Sub con retención de 7 días y una cola de mensajes fallidos (*dead-letter queue*) tras 5 intentos; la captura cruda en GCS expira en el mismo plazo. Es un compromiso entre privacidad y operación: el dato sin sanitizar no se conserva más de una semana, y hay una semana para reprocesarlo si algo falla ([contrato de ingesta](../../contracts/ingestion_v2.md)).

El *job* de sanitización es un *pipeline* de Apache Beam dentro de un Cloud Run Job. Conserva solo el texto: el título y la respuesta del banco se descartan antes, porque la respuesta saludaba al autor de la reseña por su nombre de pila en el 82.5 % de los casos medidos (medición en el [apéndice B](../apendices/b_reproducibilidad.md); [EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)). El nombre de usuario y el avatar no llegan al TDS; queda un hash SHA-256 con una sal secreta, cifrada con Cloud KMS ([despliegue, sal del hash](../../operations/deployment.md#antes-de-la-fase-2-sal-del-hash-de-usuarios)).

Expresiones regulares locales reemplazan por un marcador del tipo de dato los correos, CLABE, CURP, tarjetas, RFC, teléfonos y números de cuenta. Teléfonos y cuentas se distinguen por el contexto ("cel", "cuenta") para no confundirlos con un monto, y los códigos de diagnóstico de las apps se protegen. El 15 de octubre de 2026 se decidió, con una medición, que la regex local fuera el método por defecto en lugar de Cloud DLP, porque no tiene costo por llamada ni depende de un servicio externo que pueda fallar. Las plantillas de Cloud DLP siguen desplegadas y se pueden activar en modo *fail-closed* (si DLP falla, no se escribe nada); el portal las usa para el texto que escriben los revisores ([Data Card, sección 4](../../governance/data_card.md); política de sanitización en el [apéndice B](../apendices/b_reproducibilidad.md)). En la carga histórica la regex encontró apenas 16 datos personales, en 15 reseñas, y dejó 8 textos vacíos ([plan de la carga histórica, resultado de la carga](../../operations/full_backfill.md#resultado-de-la-carga-al-tds-2026-10-16); [EDA, sección 1](../../analytics/eda/eda_report.md#1-hallazgos-principales)).

Una regex no detecta nombres de personas. Solo el reconocimiento de entidades de Cloud DLP lo hacía, y un nombre que el cliente escriba en su reseña queda en el TDS. El riesgo se midió al anotar el oro, en el que el autor marcó toda reseña con un nombre propio. En las 1 000 reseñas aleatorias no apareció ninguno, lo que deja la tasa poblacional bajo 0.3 % con 95 % de confianza (regla del tres); en las 300 dirigidas tampoco ([informe del oro, sección 5](../../analytics/labeling/gold_v1_report.md)). Una cota superior deja abierta la posibilidad de un nombre aislado, así que el riesgo residual se declara en la [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md) y condiciona todo envío de texto fuera del TDS.

Cada lote se carga en BigQuery en una tabla temporal que expira en una hora y se aplica con una fusión (MERGE) determinista por banco e identificador de reseña, sin inserciones en *streaming* y sin revertir una revisión más nueva. La fusión filtra por banco y no por fecha porque una reseña editada llega con una fecha nueva, mientras que su versión anterior está guardada en otra partición de la tabla; un filtro por fecha no la encontraría e insertaría un duplicado ([plan de la carga histórica, por qué la fusión filtra por banco](../../operations/full_backfill.md#por-qué-el-merge-filtra-por-banco-y-no-por-fecha)). El mensaje de Pub/Sub solo se confirma después de que la fila está en BigQuery y el recibo en GCS.

Para saber si cada página publicada llegó completa al TDS, la ruta diaria escribe un recibo por evento en un *ledger* y cierra cada página cuando todos sus eventos lo tienen. Ese *ledger* fue el cuello de botella. La primera medición dio 2.5 mensajes por segundo, un ritmo con el que el histórico habría tardado unos 9 días, más que los 7 de vida del dato crudo ([despliegue, capacidad](../../operations/deployment.md#capacidad-el-cuello-de-botella-es-la-sanitización)). Optimizada, la ruta llegó a 16–20 mensajes por segundo, pero el *ledger* seguía siendo el 68 % del tiempo y unos 4 millones de escrituras en GCS para el histórico, un costo que la capa gratuita no cubría ([plan de la carga histórica, idea del plan](../../operations/full_backfill.md#idea-del-plan)).

La solución fue una segunda ruta para el histórico, el *replay* rápido, con el mismo resultado en BigQuery. Lee las capturas de GCS en vez de Pub/Sub, escribe un solo cierre por página (el primero gana) y aplica una fusión por cada 10 000 filas, aproximadamente. Las escrituras en GCS bajan de unos 4 millones a unas 4 000, y el ritmo subió a entre 351 y 573 mensajes por segundo en la carga, con lo que el cuello de botella pasó a ser la ingesta ([plan de la carga histórica, qué se sabe y qué no](../../operations/full_backfill.md#qué-se-sabe-y-qué-no)). La ruta diaria conserva el recibo por evento, porque con cientos de reseñas la trazabilidad fina vale más que el ahorro.

## 4.1.4 Infraestructura como código y CI

Las cifras del capítulo 3 se calcularon sobre una copia fija del TDS, y cada una tiene que poder rastrearse hasta el código que produjo sus datos. Ese requisito de reproducibilidad pide que la infraestructura esté declarada, versionada y desplegada sin pasos manuales.

Toda la infraestructura se declara en Pulumi con Python: APIs, cuentas de servicio y permisos, Cloud KMS, Pub/Sub, el *bucket*, BigQuery, las plantillas de DLP, Cloud Run y Cloud Scheduler. Al cerrar la extracción, el 18 de octubre de 2026, el stack tenía 54 recursos y su plan no mostraba cambios pendientes ([despliegue, validación de la operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)); el despliegue del modelo y del portal lo amplió después con los recursos que describe la sección 4.2.

Tres decisiones responden a problemas concretos. El estado de Pulumi se guarda en un *bucket* creado fuera del stack, versionado, con los secretos cifrados por Cloud KMS en vez de una contraseña, porque la configuración se versiona en un repositorio público ([despliegue, backend de estado](../../operations/deployment.md#backend-de-estado)). El despliegue va en dos fases, porque Cloud Run no se crea sin una imagen y el registro de imágenes lo crea el mismo stack; la primera fase, aplicada el 15 de octubre de 2026, crea la base y la segunda los servicios. Por último, las imágenes se fijan por *digest* y no por una etiqueta mutable, que no cambiaría el plan ni dejaría trazable qué código produjo cada dato ([despliegue por fases](../../operations/deployment.md#despliegue-por-fases)). El mínimo privilegio se aplica por recurso. Cada componente tiene su cuenta de servicio, con permisos sobre el *bucket* o el *job* concreto y no sobre el proyecto; la ingesta, por ejemplo, solo puede lanzar el *job* histórico ([contrato de ingesta](../../contracts/ingestion_v2.md)).

La integración continua aplica unas *quality gates* a cada solicitud de integración hacia la rama principal: Ruff (estilo y formato), Pyrefly (tipos), Bandit (seguridad), pytest de cada paquete con cobertura mínima de 85 % (80 % en la infraestructura), la construcción y una prueba de humo de cada imagen y, para el portal, sus pruebas y su compilación ([despliegue, verificación local](../../operations/deployment.md#verificación-local)). Las pruebas de la infraestructura usan *mocks* de Pulumi, que verifican la estructura pero no los permisos efectivos, las cuotas ni el comportamiento del proveedor. Las imágenes las construye Cloud Build al integrar en la rama principal, autenticado con Workload Identity Federation (sin llaves JSON) y restringido a esa rama. Como no hay disparador en las solicitudes de integración, las credenciales no llegan a código sin revisar ([despliegue, imágenes con Cloud Build](../../operations/deployment.md#imágenes-con-cloud-build)).

## 4.1.5 Lo aprendido en la puesta en marcha

Los requisitos de la sección 4.1.1 se pusieron a prueba en la carga histórica, entre el 15 y el 16 de octubre de 2026, que dejó cinco incidentes ([plan de la carga histórica, incidentes](../../operations/full_backfill.md#incidentes-de-la-puesta-en-marcha-resumen)). El [apéndice A](../apendices/a_lecciones_operacion.md) cuenta cada uno con su fecha; aquí queda lo que cambió en el diseño.

* Dos identificadores de app equivocados mostraron que el estado de un banco podía frenar a los demás, y desde entonces el aislamiento entre bancos es explícito ([lección A.1](../apendices/a_lecciones_operacion.md#a1-identificadores-de-app-y-aislamiento-entre-bancos)).
* El fin del recorrido se reconoce por una página sin cursor que contiene filas, porque el protocolo no marca el final ([lección A.2](../apendices/a_lecciones_operacion.md#a2-la-última-página-sin-cursor)).
* Las imágenes que comparten código se despliegan juntas, con el mismo *commit*, y una captura ilegible deja la página abierta en lugar de cerrarla ([lección A.3](../apendices/a_lecciones_operacion.md#a3-imágenes-que-comparten-código)).
* Las invocaciones manuales se hacen suplantando una cuenta de servicio, con permisos temporales que se revocan al terminar ([lección A.4](../apendices/a_lecciones_operacion.md#a4-invocación-manual-con-una-cuenta-de-servicio)).
* Todo valor por defecto que el proveedor fija por su cuenta se declara en el código, para que el plan quede limpio ([lección A.5](../apendices/a_lecciones_operacion.md#a5-un-plan-de-pulumi-que-nunca-quedaba-limpio)).

Tres observaciones no bloqueaban la operación y siguieron abiertas al corte del reporte: el retraso de unas 24 horas, tres cuentas personales con rol de propietario sin revisar y la sanitización sin paralelismo, que espera una prueba de que dos fusiones simultáneas no chocan ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18); [plan de la carga histórica, lo que no resuelve](../../operations/full_backfill.md#lo-que-este-plan-no-resuelve)). La extracción se dio por cerrada el 18 de octubre de 2026 y, hasta el 28 de noviembre, la ingesta y la sanitización corrieron cada día sin intervención.
