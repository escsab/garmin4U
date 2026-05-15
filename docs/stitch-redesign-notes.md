# Stitch Redesign Notes

Fecha: 2026-05-12

## Proyecto Stitch utilizado

- Proyecto: `Garmin4U Accessible Redesign`
- ID: `projects/3726128860209157670`
- Design System: `Hybrid Performance Analytics` (`assets/3d2b66eb6a3c485c85cecdfbe735f6ad`)

## Base visual aplicada en la web

- Dark-first con contraste alto y foco en legibilidad.
- Tipografía por rol: `Space Grotesk` (titulares), `Geist` (texto), `JetBrains Mono` (datos).
- Tarjetas tipo glass con jerarquía por capas y feedback de estado.
- Navegación y controles con objetivo de accesibilidad (áreas táctiles >=44px).

## Decisiones de UX trasladadas a implementación

- Sección `Hoy` como punto de entrada diario con feedback de sincronización.
- Claridad de procedencia en métricas (`Directo`, `Derivado`, `Estimado`, `Importado`).
- Correlaciones con framing explícito: pregunta, por qué importa, ventana, unidades y normalización.
- Trazabilidad de fuerza reforzada para evitar métricas opacas.

## Ajustes de utilidad de datos

- Fallback de `Hoy` actualizado para usar el último día disponible real en histórico, no un rango fijo corto.
- Si Garmin no cierra datos del día, la UI muestra el día útil mostrado y su completitud.
