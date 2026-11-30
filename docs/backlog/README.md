# Guía de Ejecución del Backlog (Instrucciones para Desarrolladores y Agentes IA)

Este directorio contiene la especificación técnica detallada para implementar el
**App Store Label Noise & Incident Analyzer** de principio a fin.

El propósito de esta documentación es servir como fuente única de verdad
(*Single Source of Truth*) para que tanto ingenieros de software como agentes de
Inteligencia Artificial (LLMs) puedan construir cada módulo de forma
determinista, incremental y sin romper contratos entre componentes.

## 📂 Estructura de Archivos

* `README.md`: Este documento. Reglas de arquitectura, convenciones de código y
  flujo de ejecución para agentes.
* `epics.md`: Mapa general del proyecto en 8 épicas, con el cierre
  de EPIC-1 a EPIC-4 (lo verificado en producción).
* `epic_5.md` a `epic_8.md`: el detalle de las épicas que todavía se consultan.
  EPIC-5 es experimentación (su evidencia vive en
  [`docs/analytics/`](../analytics/README.md)) y guarda el registro de
  decisiones; EPIC-6 la despliega; EPIC-7 lleva lo que falta del portal y la
  tesis, con un archivo por paso pendiente en `epic_7/`; EPIC-8 es la lista de
  deudas.
* **Recorte del 2026-11-28:** se quitaron los archivos de lo ya implementado
  (`epic_1.md` a `epic_4.md`, los pasos 0 a 9 de `epic_7/`, su anexo y el
  cuestionario de diseño). Su resumen está en `epics.md` y el texto completo,
  en el historial de git.

---

## 🤖 Protocolo de Ejecución para Agentes de Código (LLMs)

Si eres un agente de IA encargado de implementar una *Feature* de este backlog,
**DEBES** seguir estrictamente este flujo de trabajo en cada iteración:

1. **Lectura de Contexto:**
   * Lee primero `packages/voc-common/src/voc_common/schemas.py` y `constants.py` antes de escribir código en cualquier servicio. **Nunca inventes diccionarios sueltos (`dict[str, Any]`)** para transferir datos entre capas; importa y utiliza siempre los modelos de `Pydantic` de `voc-common`.
2. **Aislamiento de Dependencias (`uv`):**
   * Este monorepo utiliza `uv workspaces`.
   * Si necesitas añadir una librería a un servicio específico, edita el `pyproject.toml` de ese paquete/servicio (ej. `services/ingestion-worker/pyproject.toml`) o ejecuta `uv add --package <nombre-paquete> <libreria>`.
   * Nunca instales paquetes manualmente con `pip install`.
3. **Estándares de Código Obligatorios:**
   * **Versión de Python:** 3.11+.
   * **Tipado Estricto:** Todas las funciones, métodos y atributos deben tener *type hints* explícitos (compatibles con `Pyrefly`).
   * **Seguridad:** Prohibido hardcodear credenciales, IDs de proyectos de GCP o llaves privadas.Todo parámetro de entorno debe leerse mediante `pydantic-settings` o variables de entorno.
4. **Definición de Hecho (Definition of Done - DoD):**
   Ninguna *Feature* o tarea se considera terminada hasta que los siguientes 4 comandos pasen sin errores desde la raíz del monorepo:

   ```bash
   # 1. Formateo y Linting
   uv run ruff check .
   uv run ruff format --check .

   # 2. Verificación de Tipos
   uv run pyrefly check

   # 3. Análisis Estático de Seguridad (SAST)
   uv run bandit -c pyproject.toml -r .

   # 4. Pruebas Unitarias y Cobertura Mínima (>= 80%)
   uv run pytest --cov-fail-under=80
   ```

---

## 🔄 Orden de Implementación Recomendado

Las épicas tienen dependencias técnicas estrictas. **No inicies una épica sin haber completado los contratos de datos de las épicas predecesoras:**

1. a 4. EPIC-1 a EPIC-4 (contratos y CI/CD, infraestructura con Pulumi, ingesta y sanitización): cerradas; su resumen está en [`epics.md`](epics.md#cierre-de-las-épicas-1-a-4).
5. `epic_5.md` (Planteamiento analítico y experimentación: EDA, etiquetado oro/plata, competencia de modelos, tópicos, calibración y registro de decisión).
6. `epic_6.md` (Despliegue del core analítico: contratos de predicción, tablas de salida y curaduría, servicio de inferencia y monitoreo). Empieza al aprobarse el registro de decisión de EPIC-5 (5.8).
7. `epic_7.md` (API Backend en FastAPI, Búsqueda Vectorial, Explicabilidad, Portal React HITL y Gobernanza). Funcional desde el 2026-10-26; lo que falta (gobernanza, cierre y tesis) está en [`epic_7/`](epic_7/README.md).
8. `epic_8.md` (Pendientes técnicos que no bloquean: respaldo en GCS de los insumos locales y otras deudas).
