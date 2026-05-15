# Mobile Readiness Plan (Antes de construir iPhone app)

## Objetivo
Definir cómo preparar Garmin4U para una futura experiencia iPhone sin comprometer calidad, confianza de datos y velocidad de evolución.

## A. Por qué estabilizar primero el producto web

### 1) Validar producto antes de empaquetado móvil
Primero debemos confirmar que:
- las páginas responden preguntas reales de entrenamiento diario,
- los datos mostrados son correctos y trazables,
- la lógica de recomendaciones aporta valor práctico.

### 2) Evitar trasladar ambigüedades al móvil
Construir iPhone sin cerrar estas decisiones duplica trabajo: cada corrección de modelo, cálculo o copy impactaría dos superficies (web + móvil).

### 3) Medir uso real del flujo diario
La sección "Hoy" debe probarse en uso continuo para verificar:
- frecuencia de consulta,
- claridad de estado de recuperación,
- utilidad de recomendación diaria.

## B. Qué preparar ahora en la web

### 1) Límites API claros
- Endpoints con contratos estables por dominio (`today`, `health`, `running`, `strength`, `correlations`, `timeline`, `coach`).
- Respuestas con metadatos de fuente (`directo/derivado/importado/estimado`) y unidades.

### 2) Modelo de dominio reutilizable
- Mantener separación explícita entre datos crudos, normalizados y derivados.
- Definir reglas de procedencia de fuerza (Garmin vs import/manual).

### 3) Lógica de recomendación desacoplada de UI
- Mantener recomendación/planificación en servicios backend reutilizables por web y móvil.
- Exponer no solo texto libre, también campos estructurados: tipo de sesión, objetivo, intensidad, confianza.

### 4) Estrategia de fuente de verdad
- Backend + DB como única fuente canónica.
- Cliente web y futuro móvil consumen los mismos contratos API.

### 5) Arquitectura de sync robusta
- Sync incremental y tolerante a datos parciales.
- Exponer estado de última sincronización para UX diaria.

### 6) Diseño system portable
- Consolidar tokens (color, tipografía, spacing, estados, badges de fuente) para mapearlos luego a componentes móviles.

## C. Opciones de camino móvil futuro

### Opción 1: Responsive web + PWA
Pros:
- Menor coste y salida rápida.
- Reutiliza 100% frontend actual.

Contras:
- Limitaciones en background sync, notificaciones avanzadas y experiencia nativa.

### Opción 2: React Native / Expo
Pros:
- Mejor UX nativa, notificaciones y capacidades offline.
- Reutilización alta de lógica de dominio y contratos API.

Contras:
- Nueva capa UI completa y testing adicional.

### Opción 3: iOS nativo (Swift)
Pros:
- Máxima integración y rendimiento iOS.

Contras:
- Coste de desarrollo y mantenimiento más alto.
- Menor reutilización de UI respecto al stack actual.

## Recomendación
Priorizar **React Native / Expo** tras validar producto web. Da equilibrio entre calidad nativa y velocidad de entrega, manteniendo backend y reglas de negocio compartidas.

## D. Secuencia recomendada
1. Refinar y validar producto web (arquitectura de páginas + claridad de datos).
2. Estabilizar modelo de datos, cálculos derivados y contratos API.
3. Validar durante varias semanas la experiencia diaria de "Hoy".
4. Validar utilidad real de recomendaciones del coach.
5. Decidir entre PWA o app iPhone según uso y necesidades (notificaciones/offline).
6. Si se confirma app, construir cliente mobile sobre APIs ya estabilizadas.

## E. Checklist de preparación móvil (ya en web)
- [ ] Endpoints con contratos estables y versionables.
- [ ] Metadatos de origen y unidades en todas las métricas.
- [ ] Recomendación diaria estructurada con nivel de confianza.
- [ ] Estados vacíos y parciales bien definidos.
- [ ] Navegación alineada con futuros screens móviles.
- [ ] Diseño tokenizado y accesible.

## F. Qué NO hacer todavía
- No construir app iPhone antes de cerrar definición funcional de dashboards y recomendaciones.
- No replicar lógica analítica en el cliente móvil; mantenerla en backend como fuente única.
