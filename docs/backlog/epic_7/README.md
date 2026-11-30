# EPIC-7: pasos pendientes

> **Estado (2026-11-30):** el portal está funcional y desplegado, y solo queda el paso 11. Los pasos terminados se quitaron de esta carpeta y siguen en el historial de git (0 a 9 en `5fbff2c`; el 12, en `029f204`). El resumen de la épica está en [`../epic_7.md`](../epic_7.md).

| Paso | Archivo | Feature | Prioridad |
| :-: | :--- | :--- | :--- |
| 11 | [`11_cierre_y_pruebas.md`](11_cierre_y_pruebas.md) | 7.12 Revisión de seguridad, costo y cierre | Pendiente |

Los pasos 10 (gobernanza) y 12 (reporte) se resumen en `epic_7.md`; del 12 solo falta que el autor publique la versión 1.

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
