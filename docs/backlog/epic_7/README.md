# EPIC-7: pasos pendientes

> **Estado (2026-11-28):** el portal está funcional y desplegado; los pasos 0 a 9 se quitaron de esta carpeta al terminarse (siguen en el historial de git, último commit con ellos: `5fbff2c`). El resumen de la épica está en [`../epic_7.md`](../epic_7.md).

| Paso | Archivo | Feature | Prioridad |
| :-: | :--- | :--- | :--- |
| 10 | [`10_gobernanza.md`](10_gobernanza.md) | 7.11 Data Card, Model Card y FMEA | Terminado (2026-11-29); la página `/gobernanza`, deseable |
| 11 | [`11_cierre_y_pruebas.md`](11_cierre_y_pruebas.md) | 7.12 Revisión de seguridad, costo y cierre | Después del 10 |
| 12 | [`12_reporte_tesis.md`](12_reporte_tesis.md) | 7.4 Reporte de la tesis | Borrador terminado (2026-11-29); falta la revisión del autor |

Los pasos 10 (solo `docs/governance/`) y 12 (solo `docs/thesis/`) no comparten rutas: uno puede ir en una sesión paralela.

## Protocolo

1. **Al empezar un paso:** lee [`CLAUDE.md`](../../../CLAUDE.md), este archivo y el del paso. Cambia su "Estado" a "En curso (fecha)".
2. **Detente y pregunta al autor** antes de cambiar un contrato de `voc-common` o una tabla, gastar dinero (Gemini, consultas de más de 5 GB), aplicar infraestructura (`pulumi up`), dar acceso a personas o enviar texto fuera de GCP.
3. **Al terminar:** pasan las puertas de calidad, el paso queda "Terminado (fecha)" con su avance, y se proponen los commits agrupados por tema (regla 6 de `CLAUDE.md`). Un paso terminado se quita de esta carpeta y se resume en `epic_7.md`.

## Puertas de calidad

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyrefly check
uv run bandit -c pyproject.toml -r .
uv run pytest services/api-backend --cov=api_backend --cov-fail-under=85
```

Y, si se toca el portal, desde `web/portal/`: `npm run check`, `npm test` y `npm run build`.

## Reglas

* **Nada de texto de reseñas en git**, tampoco en fixtures ni en la tesis: solo agregados y ejemplos sintéticos.
* **Lenguaje común:** sin códigos del backlog (`M4`, `P8-9`, `D12`) fuera de `docs/backlog/`.
* **Bancos con seudónimo** en la tesis y en el portal: Banco Azul, Verde, Rojo, Morado y Gris.
