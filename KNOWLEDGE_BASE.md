# Base de conocimiento técnico

Registro informativo; CLAUDE.md conserva autoridad. No incluir secretos ni datos personales.

## Recursos comprobados
- Python 3.11 y 3.14, uv 0.14.0, lock de dependencias, pytest, pytest-cov, Hypothesis, Ruff, Black, MyPy strict, Bandit y pip-audit.
- CI de PR con permisos contents: read, acciones fijadas por SHA, checkout sin persistir credenciales y timeout.
- Evidencia: https://github.com/crostinam99/Python-AI-CodeLoop/actions/runs/53192523370
- Auditoría y reproducciones: https://github.com/crostinam99/Python-AI-CodeLoop/pull/3#issuecomment-8290298908

## Lecciones reutilizables
- Una cobertura alta no demuestra fiabilidad operativa. Medir ejecuciones representativas y registrar fallos.
- Validación fail-closed: ausencia, duplicación, error o salto de un validador obligatorio bloquean aprobación.
- Un informe construido por una IA no sustituye evidencia de ejecución auténtica.
- Separar ejecución aislada de publicación; no dar credenciales de administración al ejecutor.
- La API PATCH de checks obligatorios devolvió 404 al intentar habilitarlos inicialmente. Se habilitaron mediante interfaz GitHub y se verificó posteriormente mediante lectura.
- Los proveedores gratuitos pueden limitar solicitudes; no activar fallback de pago.
- Preferir validaciones deterministas a razonamiento repetitivo.

## Pendiente de validar
Integración Grok por eventos, ejecutor aislado, procedencia de resultados, pruebas negativas reales en CI, actionlint/zizmor, pruebas de mutación y métricas operativas. No considerar implementadas estas propuestas.
