# Apéndice A. Lecciones de la operación

Este apéndice reúne los incidentes de la puesta en marcha del sistema descrito en el capítulo 4: la carga histórica de reseñas (sección 4.1.5), el primer *delta* diario (sección 4.2.2) y el primer ciclo de reentrenamiento (sección 4.2.3). Se separan del capítulo porque su valor es operativo y no metodológico. Ninguno cambió una cifra del capítulo 3, pero cada uno cambió el diseño, y juntos muestran qué no detectan las pruebas locales. Para cada lección se cuenta qué pasó y cuándo, qué se aprendió y qué cambió en el sistema. Las fechas son de 2026 y las observaciones, del ambiente de desarrollo (*dev*).

## A.1 Identificadores de app y aislamiento entre bancos

El 15 de octubre, en la carga histórica, las respuestas de dos bancos, el Banco Verde y el Banco Gris, no coincidían con la app esperada y se cruzaban con el estado de otro banco. La causa eran sus identificadores de app, que estaban mal escritos en la configuración ([despliegue, capacidad](../../operations/deployment.md#capacidad-el-cuello-de-botella-es-la-sanitización)).

La lección fue que un error de configuración en un banco no debe propagarse a los demás. Además de corregir los identificadores, se reforzó el aislamiento por banco, de modo que un banco con estado ilegible se detiene solo y los demás siguen. Antes de cada ingesta se verifica también que los identificadores existan en la tienda ([plan de la carga histórica, incidentes](../../operations/full_backfill.md#incidentes-de-la-puesta-en-marcha-resumen)).

## A.2 La última página sin cursor

Ese mismo día, los históricos de los cinco bancos terminaron con un error de protocolo. La última página de cada recorrido llega sin bloque de paginación, y el *parser* exigía ese bloque en toda respuesta.

Se aprendió que el protocolo no tiene una señal explícita de fin y que el final solo se reconoce por la forma de la respuesta. El *parser* acepta ahora una página sin cursor, pero solo si contiene filas; una página vacía y sin cursor sigue tratándose como evidencia ambigua. Por eso la exhaustividad del corpus se declara como una inferencia (sección 4.1.2).

## A.3 Imágenes que comparten código

El 16 de octubre, para aplicar la corrección anterior, se desplegó solo la imagen de la ingesta. La de la sanitización empaqueta el mismo código de lectura de páginas y seguía con el *parser* anterior, así que no pudo leer las páginas finales y las cerró como expiradas. Quedaron 1 645 filas fuera del TDS. Como el cierre de una página es irreversible por diseño (el primero gana), hubo que borrar a mano los cinco cierres, desplegar la imagen nueva y repetir el *replay*, que recuperó las 1 645 filas ([plan de la carga histórica, resultado de la carga](../../operations/full_backfill.md#resultado-de-la-carga-al-tds-2026-10-16)).

Fue el incidente más instructivo, porque una corrección correcta produjo una pérdida de datos por desplegarse a medias. La lección es que las imágenes que comparten código se despliegan juntas. Desde entonces una herramienta fija todas las imágenes con el mismo *commit* y solo aplica el cambio si el plan no borra ni reemplaza recursos, y una captura que existe pero no se puede interpretar deja la página abierta y hace terminar el *job* con error, en lugar de cerrarla ([despliegue, nuevas imágenes](../../operations/deployment.md#desplegar-nuevas-imágenes-de-los-workers)).

## A.4 Invocación manual con una cuenta de servicio

Durante la carga histórica, entre el 15 y el 16 de octubre, invocar el servicio de ingesta con el token de una persona devolvió un error de autorización cuya causa no se encontró.

En vez de seguir buscando la causa, se cambió la forma de invocar. Las invocaciones manuales se hacen suplantando la cuenta de servicio que usa el programador de tareas, con permisos temporales que se revocan al terminar la carga. El resultado es más coherente con el mínimo privilegio, porque las personas no necesitan un permiso permanente para invocar el servicio ([plan de la carga histórica, incidentes](../../operations/full_backfill.md#incidentes-de-la-puesta-en-marcha-resumen)).

## A.5 Un plan de Pulumi que nunca quedaba limpio

En los mismos días, el plan de Pulumi mostraba siempre un cambio pendiente, aunque nada había cambiado. La causa era un valor por defecto que la API de Cloud Run fija por su cuenta y que el código no declaraba.

Un plan que nunca queda limpio oculta los cambios reales, así que se declaró el valor en el código. Desde entonces el criterio de cierre de un despliegue es un plan sin cambios pendientes, como el que tenía el stack al cerrar la extracción ([despliegue, validación de la operación diaria](../../operations/deployment.md#validación-de-la-operación-diaria-2026-10-18)).

## A.6 El primer *delta* diario

El 25 de octubre, la primera ejecución del *delta* en *dev* falló por dos causas que las pruebas locales no cubrían. Una consulta de fusión no citaba los nombres de columna, y uno de ellos es una palabra reservada de SQL en BigQuery. El *delta* escribió las predicciones y los casos de revisión, pero no los eventos de esos casos. En el reintento, el proceso se quedó sin memoria con 2 GiB al cargar los modelos uno tras otro para los *embeddings* y los tópicos, y la ejecución programada de ese día repitió el patrón. Según lo registrado en la operación, el costo de Gemini de las corridas fallidas no quedó en el registro de corridas.

Se aprendió que las pruebas locales con dobles de BigQuery no validan la sintaxis del motor real ni el consumo de memoria. Se citaron los nombres de columna en la consulta, la memoria del Job subió a 4 GiB y se repararon a mano los casos sin evento. La ejecución repetida terminó bien, con un pico de memoria cercano a 1.3 GiB, y la corrida programada del día siguiente, con 1.9 GiB (sección 4.2.2).

## A.7 Un usuario sin directorio de inicio

El primer intento de reentrenamiento, el 25 de octubre, terminó a los 90 segundos, al importar el cliente de Kaggle y antes de etiquetar ningún texto. La imagen corre con un usuario sin privilegios que no tiene directorio de inicio, y el cliente busca ahí su configuración.

La lección fue que la imagen de producción tiene restricciones que el entorno de desarrollo no reproduce. La imagen fija ahora un directorio de configuración para el cliente, y la prueba de humo de la imagen comprueba que el cliente se importa.

## A.8 Una API externa con errores transitorios

El segundo intento, el mismo día, armó el conjunto de entrenamiento, pagó el etiquetado de la plata reciente con Gemini y falló al subir el *dataset* a Kaggle. Con un *dataset* de prueba se midieron dos causas. Kaggle responde con un error de permiso a la consulta de estado durante unos dos segundos después de crear un *dataset*, y el Job consultaba de inmediato. Además, el modo de subida descartaba la subcarpeta que contenía el modelo base.

Se aprendió que una API externa necesita tolerancia a errores transitorios y una forma de probarla sin gastar. Ahora esos errores de estado cuentan como "pendiente", el *dataset* conserva sus subcarpetas, no se suben los pesos duplicados del modelo base y un comando de verificación prueba la conexión completa con Kaggle sin entrenar ni etiquetar. Como cada intento vuelve a sortear y etiquetar textos recientes, cada reintento que llega a esa etapa vuelve a pagar cerca de 1 USD de Gemini.

## A.9 Un redondeo que el contrato rechazó

El tercer intento, entre el 25 y el 26 de octubre, subió el *dataset*, entrenó en la GPU de Kaggle y descargó los resultados, pero falló al calcular la curva de cobertura y riesgo. Una cobertura salió apenas por encima de 1 por un error de redondeo de punto flotante, y el contrato, que exige una proporción entre 0 y 1, la rechazó con razón. Al probar el registro en Vertex AI con esa salida apareció otro fallo antes de pagar nada: Vertex rechazaba la referencia a la imagen de servicio cuando llevaba etiqueta y *digest* a la vez.

La lección fue que los contratos tipados detectan errores numéricos que, sin ellos, quedarían escondidos en una tabla. La cobertura se limita ahora a 1 y la referencia a la imagen se pasa solo con su *digest*. El cuarto intento, el 26 de octubre, terminó en menos de media hora y registró la candidata que describe la sección 4.2.3.
