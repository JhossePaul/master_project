# 4. Despliegue y operativización

El capítulo 3 respondió qué medir y con qué modelo; este capítulo cuenta cómo esa medición se vuelve un sistema que corre cada día sin intervención. La sección 4.1 describe el camino del origen público de las reseñas a la tabla de reseñas sanitizadas (el TDS). La sección 4.2 describe la operación del modelo: inferencia, monitoreo, ciclo de vida, revisión humana y portal. Todo corre en Google Cloud Platform (GCP), en un ambiente de desarrollo (*dev*), y las cifras de operación son las observadas hasta el 28 de noviembre de 2026.

## 4.1 Sistema de extracción y sanitización

### 4.1.1 Requisitos

La extracción se diseñó antes de que existiera un modelo, con cuatro requisitos que condicionaron las decisiones posteriores.

1. **Reanudable.** Una carga de unos dos millones y medio de reseñas no cabe en una ejecución de un servicio *serverless*, con topes de tiempo, solicitudes y memoria. Cada ejecución debía poder detenerse en cualquier punto y la siguiente continuar donde quedó.
2. **Idempotente.** Repetir una ejecución, recibir dos veces un mensaje o releer una página no debía duplicar filas. En un sistema distribuido los reintentos son la norma, así que la corrección no podía depender de que cada paso ocurriera una sola vez.
3. **De mínimo privilegio.** Las reseñas crudas traen el nombre de usuario, su avatar y, a veces, datos personales en el texto. Cada componente debía tener solo los permisos sobre los recursos que usa, sin invocación pública.
4. **Dentro del *free tier*.** El proyecto es académico y no tiene presupuesto de operación: el diseño debía caber en la capa gratuita de GCP, y lo que la rebasara tenía que estar medido y justificado.

El resultado es una arquitectura de piezas pequeñas: un servicio de ingesta y un *job* de sanitización en Cloud Run, Pub/Sub entre los dos, el estado en Cloud Storage (GCS) y el resultado en BigQuery, todo declarado como código ([programa de infraestructura](../../../infra/__main__.py)). La figura 4.1 muestra cómo se conectan.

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
*Fuente:* [despliegue](../../operations/deployment.md#despliegue-por-fases), [contrato de ingesta](../../contracts/ingestion_v2.md) y [plan de la carga histórica](../../operations/full_backfill.md#idea-del-plan).

### 4.1.2 Ingesta desde Google Play

**El cliente.** Las reseñas se leen con el protocolo interno que usa la tienda en el navegador (*batchexecute*). En lugar de depender de una biblioteca de terceros, se escribió un cliente propio que deja a la vista lo que importa para reanudar, el cursor de paginación y la forma de cada respuesta, con un *parser* posicional validado contra respuestas reales. Cada respuesta se clasifica como página con cursor, página final sin cursor, página vacía con cursor, limitación de ritmo o error de protocolo, y de esa clase depende si se avanza, se reintenta o se detiene el banco ([cliente del protocolo](../../../services/ingestion-worker/src/ingestion_worker/playstore_protocol.py)). Las solicitudes salen de las IP de Cloud Run, sin *proxies*.

El tamaño de página es una política local. Se empezó con 199 reseñas por solicitud y el 15 de octubre de 2026 se pasó a 500, después de validar diez páginas consecutivas de un banco sin duplicados ni solapes en las fronteras y con una latencia mediana de medio segundo. La validación tiene un límite que se declara: cubre el inicio del histórico de un solo banco, no la profundidad ni la escala ([plan de la carga histórica, tamaño de página](../../operations/full_backfill.md#tamaño-de-página-500-adoptado-el-2026-10-15)). Como publicar en Pub/Sub tarda casi lo mismo por página con 199 que con 500 reseñas, el cambio aceleró la ingesta unas 2.4 veces ([plan de la carga histórica, estimación](../../operations/full_backfill.md#estimación-previa-a-la-ingesta-ver-resultados-arriba)).

**El estado por página.** La unidad de trabajo es la página. Antes de publicar un solo mensaje, la ingesta guarda en GCS la captura cruda de la página y un manifiesto pendiente; después publica los sobres, espera la confirmación de cada mensaje y marca la página como publicada. Si algo falla a la mitad, la siguiente ejecución reanuda la página desde su captura en vez de pedirla otra vez al origen. Dos mecanismos protegen ese estado de ejecuciones concurrentes: un *lease* por banco con *fencing* (cada toma incrementa un contador que invalida las escrituras del dueño anterior) y la escritura condicional de GCS (*compare-and-swap*, CAS), que solo sobrescribe un objeto si no cambió desde que se leyó ([contrato de ingesta](../../contracts/ingestion_v2.md)).

La identidad de cada reseña es determinista: un SHA-256 del banco, del identificador de la reseña y de una huella de su contenido, sin la página ni el plan. La misma reseña leída en el histórico, en la diaria o en una reentrega produce el mismo evento; una reseña editada, uno nuevo. El sistema no promete una entrega exactamente única: si falla la publicación, reenvía la página con los mismos identificadores, y la idempotencia la hace el consumidor ([contrato de ingesta, identidad y transporte](../../contracts/ingestion_v2.md#identidad-y-transporte)).

**Los modos.** El modo *incremental* corre a las ocho de la mañana (hora de la Ciudad de México) para los cinco bancos en secuencia. Relee una ventana de tres días para captar las ediciones, y por eso publica unas 1 000 reseñas por banco al día (500 en el Banco Morado) aunque las nuevas sean menos ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)). El modo *histórico* recorre el pasado de un banco con un ancla de tiempo fija, en un Cloud Run Job que lanza la API y que continúa el mismo plan en cada ejecución; el modo completo extiende ese plan hasta agotar el cursor. En el modo gratuito, la programación se reduce a una sola ingesta secuencial en vez de un disparador por banco ([despliegue, revisión del plan](../../operations/deployment.md#revisión-del-plan)). Cada ejecución del histórico tiene presupuestos de tiempo, de solicitudes, de bytes y de páginas; en la práctica mandó el de 100 páginas, con 50 000 reseñas publicadas en once a dieciséis minutos por ejecución ([plan de la carga histórica, qué se sabe y qué no](../../operations/full_backfill.md#qué-se-sabe-y-qué-no)).

**La carga histórica completa.** El 15 de octubre de 2026 los cinco bancos agotaron el cursor, con 2 647 400 reseñas publicadas, un 0.6 % más de las que declaraban los metadatos de la tienda. Cuatro bancos quedaron a menos de un punto de su cifra y el Banco Morado la superó en 19.4 %, lo que mostró que la cifra de la tienda no es un tope ([plan de la carga histórica, resultado de la ingesta](../../operations/full_backfill.md#resultado-de-la-ingesta-2026-10-15)). El fin se infiere de la forma de la respuesta (una página parcial sin cursor) y de que la fecha más antigua de cada banco es plausible; el protocolo no da una señal explícita de fin, así que la exhaustividad del corpus es una inferencia.

Al día siguiente la sanitización cargó 2 649 047 filas únicas, de 2011 al 14 de octubre de 2026 (la tabla 1.1 da el conteo por banco); solo se descartaron 100 filas (0.004 %), todas sin texto ([plan de la carga histórica, resultado de la carga](../../operations/full_backfill.md#resultado-de-la-carga-al-tds-2026-10-16)). En los dos días siguientes las corridas incrementales tardaron segundos y el TDS creció sin duplicados. La reseña más reciente llega siempre con unas 24 horas de retraso, un patrón estable que apunta al origen y cuya causa no se demostró ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)).

### 4.1.3 Sanitización

**Pub/Sub.** Los sobres crudos viajan por Pub/Sub con retención de 7 días y una cola de mensajes fallidos (*dead-letter queue*) tras 5 intentos; la captura cruda en GCS expira en el mismo plazo. Es un compromiso entre privacidad y operación: el dato sin sanitizar no vive más de una semana, y hay una semana para reprocesarlo si algo falla ([Pub/Sub en la infraestructura](../../../infra/modules/pubsub.py); [contrato de ingesta, persistencia](../../contracts/ingestion_v2.md)).

**Qué se sanitiza.** El *job* de sanitización es un *pipeline* de Apache Beam dentro de un Cloud Run Job. Conserva solo el texto: el título y la respuesta del banco se descartan antes, porque la respuesta saludaba al autor de la reseña por su nombre de pila en el 82.5 % de los casos medidos. El nombre de usuario y el avatar no llegan al TDS; queda un hash SHA-256 con una sal secreta, cifrada con Cloud KMS ([README de la sanitización](../../../services/sanitization-pipeline/README.md#política-de-sanitización-decisión-basada-en-datos); [despliegue, sal del hash](../../operations/deployment.md#antes-de-la-fase-2-sal-del-hash-de-usuarios)).

Expresiones regulares locales reemplazan por un marcador del tipo de dato los correos, CLABE, CURP, tarjetas, RFC, teléfonos y números de cuenta; teléfonos y cuentas se distinguen por el contexto ("cel", "cuenta") para no confundirlos con un monto, y los códigos de diagnóstico de las apps se protegen. El 15 de octubre de 2026 se decidió, con una medición, que la regex local fuera el método por defecto en lugar de Cloud DLP, porque no tiene costo por llamada ni depende de un servicio externo que pueda fallar. Las plantillas de Cloud DLP siguen desplegadas, se pueden activar en modo *fail-closed* (si DLP falla, no se escribe nada) y el portal las usa para el texto que escriben los revisores ([README de la sanitización](../../../services/sanitization-pipeline/README.md#política-de-sanitización-decisión-basada-en-datos)). En la carga histórica la regex encontró apenas 16 datos personales y dejó 8 textos vacíos ([plan de la carga histórica, resultado de la carga](../../operations/full_backfill.md#resultado-de-la-carga-al-tds-2026-10-16)).

**Qué no detecta.** Una regex no detecta nombres de personas; solo el reconocimiento de entidades de Cloud DLP lo hacía, y un nombre que el cliente escriba en su reseña queda en el TDS. El riesgo se midió: al anotar el oro, el autor marcó toda reseña con un nombre propio. En las 1 000 reseñas aleatorias no apareció ninguno, lo que deja la tasa poblacional bajo 0.3 % con 95 % de confianza (regla del tres); en las 300 dirigidas tampoco ([informe del oro, sección 5](../../analytics/labeling/gold_v1_report.md)). Acotar no es demostrar la ausencia: el riesgo residual se declara en la [matriz de riesgos éticos](../../governance/ethical_fmea_matrix.md) y condiciona todo envío de texto fuera del TDS.

**La escritura en BigQuery.** Cada lote se carga en una tabla temporal que expira en una hora y se aplica con una fusión (MERGE) determinista por banco e identificador de reseña, sin inserciones en *streaming* y sin revertir una revisión más nueva. La fusión filtra por banco y no por fecha porque una reseña editada llega con fecha nueva y su fila vieja vive en otra partición: filtrar por fecha insertaría un duplicado ([plan de la carga histórica, por qué la fusión filtra por banco](../../operations/full_backfill.md#por-qué-el-merge-filtra-por-banco-y-no-por-fecha)). El mensaje de Pub/Sub solo se confirma después de que la fila está en BigQuery y el recibo en GCS.

**El *ledger* de recibos y el *replay*.** La ruta diaria escribe un recibo por evento y cierra cada página cuando todos sus eventos lo tienen; así se sabe si cada página publicada llegó completa al TDS. Ese *ledger* fue el cuello de botella: la primera medición dio 2.5 mensajes por segundo, un ritmo con el que el histórico habría tardado unos 9 días, más que los 7 de vida del dato crudo ([despliegue, capacidad](../../operations/deployment.md#capacidad-el-cuello-de-botella-es-la-sanitización)). Optimizada, llegó a 16–20 mensajes por segundo, pero el *ledger* seguía siendo el 68 % del tiempo y unos 4 millones de escrituras en GCS para el histórico, el costo que la capa gratuita no cubría ([plan de la carga histórica, idea del plan](../../operations/full_backfill.md#idea-del-plan)).

La solución fue una segunda ruta para el histórico, el *replay* rápido, con el mismo resultado en BigQuery: lee las capturas de GCS en vez de Pub/Sub, escribe un solo cierre por página (el primero gana) y aplica una fusión por cada 10 000 filas, aproximadamente. Las escrituras en GCS bajan de unos 4 millones a unas 4 000, y el ritmo subió a entre 351 y 573 mensajes por segundo en la carga, con lo que el cuello de botella pasó a ser la ingesta ([plan de la carga histórica, qué se sabe y qué no](../../operations/full_backfill.md#qué-se-sabe-y-qué-no)). La ruta diaria conserva el recibo por evento, porque con cientos de reseñas la trazabilidad fina vale más que el ahorro.

### 4.1.4 Infraestructura como código y CI

Toda la infraestructura se declara en Pulumi con Python: APIs, cuentas de servicio y permisos, Cloud KMS, Pub/Sub, el *bucket*, BigQuery, las plantillas de DLP, Cloud Run y Cloud Scheduler. Al cerrar la extracción el stack tenía 54 recursos y su plan no mostraba cambios pendientes ([despliegue, validación de la operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)); el despliegue del modelo y del portal lo amplió después con los recursos que describe la sección 4.2.

Tres decisiones responden a problemas concretos. El estado de Pulumi vive en un *bucket* creado fuera del stack, versionado, con los secretos cifrados por Cloud KMS en vez de una contraseña, porque la configuración se versiona en un repositorio público ([despliegue, backend de estado](../../operations/deployment.md#backend-de-estado)). El despliegue va en dos fases, porque Cloud Run no se crea sin una imagen y el registro de imágenes lo crea el mismo stack: la primera fase, aplicada el 15 de octubre de 2026, crea la base y la segunda los servicios. Y las imágenes se fijan por *digest*, no por una etiqueta mutable, que no cambiaría el plan ni dejaría trazable qué código produjo cada dato ([despliegue por fases](../../operations/deployment.md#despliegue-por-fases)). El mínimo privilegio se aplica por recurso: cada componente tiene su cuenta de servicio, con permisos sobre el *bucket* o el *job* concreto y no sobre el proyecto; la ingesta, por ejemplo, solo puede lanzar el *job* histórico ([contrato de ingesta](../../contracts/ingestion_v2.md)).

La integración continua aplica unas *quality gates* a cada solicitud de integración hacia la rama principal ([flujo de CI](../../../.github/workflows/ci.yaml)): Ruff (estilo y formato), Pyrefly (tipos), Bandit (seguridad), pytest de cada paquete con cobertura mínima de 85 % (80 % en la infraestructura), la construcción y una prueba de humo de cada imagen y, para el portal, sus pruebas y su compilación. Las pruebas de la infraestructura usan *mocks* de Pulumi, que verifican la estructura pero no los permisos efectivos, las cuotas ni el comportamiento del proveedor ([despliegue, verificación local](../../operations/deployment.md#verificación-local)). Las imágenes las construye Cloud Build al integrar en la rama principal, autenticado con Workload Identity Federation (sin llaves JSON) y restringido a esa rama; como no hay disparador en las solicitudes de integración, las credenciales no llegan a código sin revisar ([despliegue, imágenes con Cloud Build](../../operations/deployment.md#imágenes-con-cloud-build)).

### 4.1.5 Lo aprendido en la puesta en marcha

La puesta en marcha dejó cinco incidentes, y cada uno cambió el sistema ([plan de la carga histórica, incidentes](../../operations/full_backfill.md#incidentes-de-la-puesta-en-marcha-resumen)). Dos de ellos tocaron el aislamiento entre bancos y el fin del recorrido. Los identificadores de las apps del Banco Verde y del Banco Gris estaban mal, y sus respuestas se cruzaban con el estado de otro banco; además de corregirlos, se reforzó el aislamiento para que un banco con estado ilegible no frene a los demás. Después, los cinco históricos terminaron con un error de protocolo, porque la última página llega sin bloque de paginación y el *parser* lo exigía; ahora se acepta una página sin cursor, pero solo si trae filas.

El incidente más instructivo vino de esa misma corrección. Se desplegó solo la imagen de la ingesta, y la de la sanitización, que empaqueta el mismo código, no pudo leer las páginas finales y las cerró como expiradas. Quedaron 1 645 filas fuera del TDS y, como el cierre de una página es irreversible por diseño, hubo que borrarlo a mano y repetir el *replay*. La lección es que las imágenes que comparten código se despliegan juntas. Desde entonces una captura ilegible deja la página abierta y el *job* termina con error, y una herramienta fija todas las imágenes con el mismo *commit* y solo aplica el cambio si el plan no borra ni reemplaza recursos ([despliegue, nuevas imágenes](../../operations/deployment.md#desplegar-nuevas-imágenes-de-los-workers)).

Los dos incidentes restantes fueron de configuración. Invocar la ingesta con el token de una persona devolvió un error de autorización cuya causa no se encontró; se resolvió suplantando una cuenta de servicio y se revocaron los permisos temporales al terminar. Y el plan de Pulumi mostraba un cambio perpetuo, por un valor por defecto de la API que no estaba declarado; bastó con declararlo.

Quedaron observaciones que no bloquean la operación: el retraso de unas 24 horas, tres cuentas personales con rol de propietario sin revisar y la sanitización sin paralelismo, hasta probar que dos fusiones simultáneas no chocan ([despliegue, operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18); [plan de la carga histórica](../../operations/full_backfill.md#lo-que-este-plan-no-resuelve)). La extracción se dio por cerrada el 18 de octubre de 2026 y, hasta el 28 de noviembre, la ingesta y la sanitización siguieron corriendo cada día sin intervención.
