# Paso 11. Feature 7.12: Pruebas, *quality gates* y cierre del portal

* **Estado (2026-11-30):** Pendiente. Las pruebas por paso existen y corren en CI; faltan la revisión de seguridad en dev, la tabla de costo, la documentación y la presentación.
* **Nivel:** imprescindible.
* **Depende de:** nada; los demás pasos están terminados.
* **Objetivo:** revisar la seguridad y el costo del portal, cerrar su documentación y preparar la presentación.

## 1. Pruebas

Las pruebas de la API, del portal y del monorepo, con sus umbrales de cobertura, corren en CI ([`ci.yaml`](../../../.github/workflows/ci.yaml)). Queda una, deseable: un recorrido de punta a punta con Playwright, con la API local y datos de prueba, por cada sección y rol.

## 2. Revisión de seguridad (en dev)

* [ ] La URL de Cloud Run sin pasar por IAP no llega a la API (401 o 403 de IAP).
* [ ] Una cuenta con IAP pero sin entrada en el mapa recibe 403 en `/api/*`.
* [ ] Los registros de la API en Cloud Logging de un día de uso no contienen texto de reseñas, comentarios, consultas de búsqueda ni correos (búsqueda por el centinela y por `@`).
* [ ] Los encabezados de seguridad están en las respuestas (`curl -I`).
* [ ] La cuenta `voc-sa-portal-api` solo puede escribir en las tablas de la lista del paso 1 (prueba: un `INSERT` en `review_predictions` con esa cuenta falla).
* [ ] El autor corre una revisión de código del diff de la épica (por ejemplo `/code-review`) y se atienden los hallazgos.

## 3. Costo

Una tabla en "Avance" con los bytes facturados por carga de cada pantalla (de los registros de la API o de `INFORMATION_SCHEMA.JOBS`), el costo mensual estimado con el uso esperado y el de `voc-ml-online` (Cloud Run con mínimo 0).

## 4. Documentación y estado

* `docs/operations/deployment.md`: la sección del portal completa (despliegue, personas, roles, IAP, el servicio en línea, cómo se publica una versión del reporte).
* `docs/backlog/epic_7.md` y `epics.md`: el checklist marcado y el estado final.
* `docs/contracts/analytics_outputs_v3.md`: los cambios de contrato de la épica (`occlusion_v2`, `topic_refit`, revisión "no evaluable") en la sección 8.
* `CLAUDE.md`: el mapa de áreas al día.
* EPIC-8: las deudas que deje la épica, con su motivo.

## 5. Presentación

* [ ] Las cuentas de quienes van a ver la demo entran (probado con días de anticipación, sobre todo las de `bbva.com`).
* [ ] Un guion por sección: qué se muestra, con qué filtro y qué número se comenta.
* [ ] Datos frescos: el delta del día corrió.
* [ ] Respaldo sin red: la API y el portal en la máquina del autor con datos sintéticos (`PORTAL_DATA=fixtures`), por si falla la conexión.

## Terminado cuando

* [ ] Las secciones 1 a 4 están completas y la 5 está lista antes de la presentación.
* [ ] El checklist de aceptación de [`epic_7.md`](../epic_7.md) está marcado, salvo la versión 1 del reporte si todavía no se publica.

## Avance

_(Se llena al ejecutar.)_
