<p align="center">
  <img src="docs/branding/assets/banner.png" alt="Python-AI-CodeLoop — Ingeniería de software con IA. Desarrollar, validar y mejorar." width="100%">
</p>

<p align="center"><strong>Una fábrica digital de software, coordinada por inteligencia artificial y guiada por evidencias.</strong></p>

<p align="center">
  <a href="https://github.com/crostinam99/Python-AI-CodeLoop/pull/3"><img src="docs/branding/assets/status-review.svg" alt="Fase 1: en revisión"></a>
  <a href="https://github.com/crostinam99/Python-AI-CodeLoop/actions/runs/53232523043"><img src="docs/branding/assets/status-ci.svg" alt="CI de la versión candidata: exitosa"></a>
</p>

**[Estado](#estado-del-proyecto) · [Cómo funciona](#cómo-funciona) · [Seguridad](#seguridad-y-límites) · [Roadmap](docs/roadmap.md)**

> [!IMPORTANT]
> **Proyecto en desarrollo.** La base Python cuenta con una versión candidata validada en CI, aún pendiente de integración. El motor de coordinación y la autonomía integral en la nube son objetivos en desarrollo, no prestaciones disponibles.

## Estado rápido

| **Estado** | **Detalle** |
| :-- | :-- |
| **Hoy** | Fase 1 en revisión · [PR #3](https://github.com/crostinam99/Python-AI-CodeLoop/pull/3) |
| **Próximo paso** | Demostrar un ciclo completo entre agentes |
| **Control** | Sin merges automáticos a `main` |

**Evidencia de la candidata (no de `main`):** 98/98 pruebas · 7/7 validadores · [CI verificada](https://github.com/crostinam99/Python-AI-CodeLoop/actions/runs/53232523043). [Ver alcance y cobertura](#estado-del-proyecto).

## En pocas palabras

**CodeLoop busca convertir una idea en software verificable sin tener que coordinar manualmente cada paso entre asistentes.** El sistema se construye por fases y conserva el control humano sobre las decisiones críticas.

- **🧭 Dirección técnica:** Grok supervisa y revisa; Claude desarrolla en la configuración inicial. Los proveedores y roles intercambiables son un objetivo futuro.
- **⚙️ Coordinación:** Python gestionará las tareas repetitivas, el estado y la recuperación; GitHub registrará cambios y evidencias.
- **🛡️ Validación:** pruebas, revisión de seguridad y pull requests antes de proponer la integración en `main`.
- **🔁 Autonomía:** prioridad actual: demostrar un ciclo completo bajo demanda sin intervención manual constante.

## Visión

CodeLoop nace para evitar que una persona tenga que trasladar instrucciones entre asistentes, repetir contexto y comprobar manualmente cada resultado. Su propósito es convertir una idea en software verificable a través de un circuito de desarrollo, validación, diagnóstico y mejora.

El sistema se diseña alrededor de tres principios:

| Principio | Qué significa |
| :-- | :-- |
| **Evidencia antes que confianza** | Las pruebas independientes y los resultados reproducibles respaldan las decisiones. |
| **Automatización con criterio** | Python ejecuta tareas deterministas; la IA interviene cuando aporta valor. |
| **Control humano** | La incorporación de cambios a `main` y las decisiones críticas requieren autorización humana. |

## Cómo funciona

El siguiente esquema representa la **arquitectura objetivo**, no el estado de implementación actual.

**Recorrido previsto:** idea → Grok → Python → Claude → GitHub Actions → PR → aprobación humana. Ante fallos, diagnóstico y reintentos limitados o escalado.

<details>
<summary><strong>Esquema de arquitectura · desplegar u ocultar</strong></summary>

```mermaid
flowchart TD
    A["Idea del usuario"] --> B["Grok · supervisión"]
    B --> C["Python · coordinación"]
    C --> D["Claude · desarrollo"]
    D --> E["GitHub Actions · pruebas"]
    E --> F{"¿Validado?"}
    F -->|Sí| G["PR · evidencias"]
    G --> H["Usuario · aprobación"]
    F -->|No| I["Diagnóstico y reparación"]
    I -->|"Si procede: volver a validar"| C
    I -->|"Límite o bloqueo"| B
    classDef base fill:#111E35,stroke:#36516B,color:#D9E7F5,stroke-width:1.5px;
    classDef accent fill:#116D72,stroke:#45D9C6,color:#FFFFFF,stroke-width:2px;
    classDef decision fill:#F2C46A,stroke:#A66A16,color:#111E35,stroke-width:2px;
    class A,B,C,D,E,I base;
    class G,H accent;
    class F decision;
    linkStyle default stroke:#45A9B2,stroke-width:1.5px;
```

</details>

**Responsabilidades previstas:**

- **Grok:** supervisar, investigar alternativas, revisar decisiones técnicas y resolver escalaciones.
- **Claude:** desarrollar cambios, corregir errores y aportar propuestas verificables.
- **Python:** coordinar tareas por eventos, ejecutar automatizaciones y conservar el estado.
- **GitHub + Actions:** centralizar historial, tareas, pull requests y evidencias de validación.
- **Usuario:** aprobar decisiones críticas y mantener el control de la rama principal.

El objetivo es actuar bajo demanda, limitar reintentos, ahorrar cuota y preservar el progreso cuando una tarea se interrumpe. La ejecución con el ordenador apagado y la comunicación autónoma entre agentes todavía deben demostrarse.

## Próximo objetivo · demostrar la autonomía

El siguiente hito es verificar, con una tarea real y evidencias reproducibles, que el circuito puede avanzar sin trasladar manualmente instrucciones entre asistentes:

1. Grok define o supervisa la tarea.
2. Claude prepara cambios en una rama aislada.
3. Python coordina el estado, los límites y la recuperación.
4. GitHub Actions ejecuta las comprobaciones.
5. Se presenta una pull request con resultados para revisión.
6. **La incorporación a `main` requiere autorización humana explícita.**

La demostración de extremo a extremo sigue pendiente; se exigirá evidencia reproducible antes de presentarla como funcional.

## Estado del proyecto

**Referencia: 2 de enero de 2027 · Fundación Python en revisión**

| Evidencia de la versión candidata | Resultado comunicado en la PR |
| :-- | :-- |
| Pruebas | 98/98 en Python 3.11 y 3.14 |
| Validadores | 7/7 |
| Cobertura de líneas | 220/220 (100 %) |
| Cobertura de ramas | 82/82 (100 %) |
| Ejecución remota | [CI #53232523043 — satisfactoria](https://github.com/crostinam99/Python-AI-CodeLoop/actions/runs/53232523043) |

Fuente de las métricas: [PR #3 · Python foundation and CI](https://github.com/crostinam99/Python-AI-CodeLoop/pull/3), candidata `7f91d72`. La CI exitosa corresponde a esa rama, **no a una entrega integrada en `main`**. La cobertura no garantiza ausencia de errores ni autonomía del sistema completo.

La base actualmente integra comprobaciones de compilación, lint, formato, tipos, tests y auditorías de seguridad y dependencias en la rama candidata. No se ofrece instalador, release estable ni instrucciones de ejecución del sistema completo hasta disponer de una versión revisada.

## Seguridad y límites

- **Sin fusiones automáticas a `main`:** los cambios críticos requieren aprobación del propietario.
- **Pruebas antes de integrar:** cada propuesta debe acompañarse de resultados verificables y revisión de seguridad.
- **Coste controlado:** objetivo de coste incremental de 0 €, sin cambios automáticos a proveedores de pago cuando se agoten las cuotas.
- **Operación bajo demanda:** evitar procesos de IA permanentes y reintentos ilimitados.
- **Estado recuperable:** preservar contexto y progreso para reanudar tareas sin empezar desde cero (objetivo del motor en desarrollo).

## Roadmap

**En revisión:** Fase 1 · Fundación Python y controles de calidad.

**En desarrollo:** Fase 2 · Motor de coordinación y recuperación.

**Planificadas:** Fases 3–8 · Integración Grok–Claude, autonomía en nube, proveedores intercambiables, especialización, plataforma y evaluación integral.

[Ver las ocho fases y sus criterios de aceptación](docs/roadmap.md).

## Explorar el proyecto

- [Pull requests](https://github.com/crostinam99/Python-AI-CodeLoop/pulls) — cambios propuestos y revisiones.
- [GitHub Actions](https://github.com/crostinam99/Python-AI-CodeLoop/actions) — ejecuciones y resultados.
- [Issues](https://github.com/crostinam99/Python-AI-CodeLoop/issues) — tareas, incidencias y decisiones.
- [Instrucciones maestras](CLAUDE.md) — reglas operativas y de seguridad vigentes.
- [Identidad visual](docs/branding/README.md) — mascota, colores y recursos de presentación.

## Participación y transparencia

Las contribuciones se proponen mediante ramas aisladas y pull requests. Las decisiones operativas se rigen por las [instrucciones maestras](CLAUDE.md); este README las resume sin sustituirlas.

El objetivo de coste incremental es **0 €**, sujeto a las cuotas y condiciones de cada proveedor. No se asume disponibilidad gratuita permanente ni se prometen resultados antes de verificarlos.

La licencia del proyecto está pendiente de decisión; la publicación del repositorio no implica una licencia de reutilización. CodeLoop es una iniciativa independiente y no está afiliada a los proveedores de IA mencionados.

---

<p align="center">
  <img src="docs/branding/assets/mascot.png" width="76" alt="Mascota de CodeLoop: robot con flechas en bucle">
  <br>
  <strong>CodeLoop</strong> · Mejora continua con evidencias.
</p>
