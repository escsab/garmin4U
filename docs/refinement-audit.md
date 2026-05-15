# Product Refinement Audit

## Alcance
Este audit revisa el estado actual de Garmin4U desde cuatro ángulos: UX, claridad de datos, confianza analítica y preparación mobile. El foco es mejorar utilidad diaria real, no solo estética.

## A. Problemas actuales de UX

### 1) Flujo de uso diario poco claro
- No existe una entrada diaria explícita orientada a la pregunta principal: "¿cómo estoy hoy y qué debo entrenar hoy?".
- La home mezcla KPI, gráficos y recomendaciones sin una narrativa diaria priorizada.

### 2) Jerarquía visual irregular
- Hay demasiadas tarjetas con peso visual similar, lo que dificulta distinguir lo importante de lo secundario.
- Falta separación consistente entre resumen ejecutivo, detalle y acciones.

### 3) Navegación funcional pero poco orientada a tareas
- La estructura no guía bien por intención de uso (hoy, salud, correr, fuerza, correlaciones, historial, coach).
- Algunas vistas duplican señales sin explicar por qué están en esa página y no en otra.

### 4) Estados vacíos y parciales mejorables
- En páginas con poco dato histórico aparecen áreas vacías sin contexto suficiente.
- No siempre se explica qué falta exactamente para desbloquear cada bloque analítico.

### 5) Accesibilidad y legibilidad mejorables
- Aunque hay base de contraste y tipografía, faltan patrones homogéneos de ayuda contextual en métricas y gráficos.
- En pantallas estrechas algunos bloques pierden legibilidad y densidad informativa.

## B. Problemas actuales de claridad de datos

### 1) Ejes X/Y y unidades poco explícitos
- Varias gráficas muestran fecha recortada y valores sin indicar claramente unidad y ventana de agregación.
- No siempre se distingue si el dato es diario, semanal o rolling.

### 2) Leyendas y títulos insuficientes
- Algunos títulos no explican el propósito práctico de la visualización.
- Falta helper text consistente para responder: qué muestra, por qué importa y cómo interpretarlo.

### 3) Transparencia de origen incompleta
- No está sistematizado en UI el origen de cada métrica: Garmin directa, import manual, derivada o estimada.
- Esto afecta confianza, especialmente en fuerza y recomendaciones.

### 4) Correlaciones con lógica discutible
- La relación "running load vs strength" a nivel diario no es robusta para toma de decisiones.
- Falta normalización temporal y explicación del tipo de relación buscada.

### 5) Sección de fuerza con riesgo de baja trazabilidad
- El usuario no ve con claridad de dónde salen cargas, volumen y 1RM estimado.
- No se señala de forma visible que Garmin no suele aportar detalle estructurado de sets/reps/load con fiabilidad suficiente.

## C. Riesgos de confianza detectados
- Métricas mostradas sin etiqueta de procedencia pueden parecer inventadas.
- Recomendaciones útiles, pero con explicación insuficiente de nivel de certeza cuando falta dato diario.
- Comparaciones sin unidad o sin ventana explícita pueden inducir lecturas erróneas.

## D. Objetivos de rediseño priorizados

### Prioridad 1: Utilidad diaria
- Crear sección "Hoy" como punto de entrada.
- Responder claramente: estado actual, recuperación, foco del día, entreno propuesto y objetivo.

### Prioridad 2: Transparencia y confianza
- Añadir etiquetas de procedencia (`Directo Garmin`, `Derivado`, `Importado`, `Estimado`).
- Mostrar en cada gráfico unidad, escala temporal y fuente.

### Prioridad 3: Claridad analítica
- Replantear correlaciones con ventanas semanales/diarias coherentes.
- Eliminar o reemplazar relaciones visualmente atractivas pero analíticamente débiles.

### Prioridad 4: UX accesible y responsive
- Reforzar jerarquía de información, espaciado y semántica.
- Mejorar comportamiento mobile/tablet y legibilidad de charts.

### Prioridad 5: Preparación mobile futura
- Consolidar contratos API y modelo de dominio para reutilizar lógica en futura app iPhone.
- Mantener un sistema visual coherente y tokenizado.

## E. Criterios de éxito del refinamiento
- El usuario entiende cada gráfico sin ingeniería inversa.
- La sección "Hoy" se vuelve el flujo principal de uso diario.
- La sección de fuerza deja clara la procedencia de cada número.
- Correlaciones pasan de "curiosas" a "accionables".
- El producto queda listo para validar hábitos diarios antes de abordar app móvil nativa.

## F. Nueva arquitectura de información (propuesta)

### 1) Hoy
- Propósito: decidir cómo entrenar hoy con la menor incertidumbre posible.
- Preguntas: ¿cómo estoy hoy?, ¿qué entreno toca?, ¿con qué intensidad?
- Widgets: estado global, señales del día, última sincronización, recomendación diaria estructurada, botón de refresh.

### 2) Salud y recuperación
- Propósito: entender evolución de sueño, estrés y recuperación.
- Preguntas: ¿estoy recuperando mejor o peor?, ¿qué señal se está deteriorando?
- Widgets: series de salud, baselines, anomalías recientes.

### 3) Running
- Propósito: seguir progreso aeróbico y control de carga específica de carrera.
- Preguntas: ¿mejora mi eficiencia?, ¿cómo evoluciona el volumen y la calidad?
- Widgets: km semanales, ritmo, FC, tirada larga, sesiones de calidad.

### 4) Fuerza
- Propósito: analizar progresión real de fuerza con trazabilidad de fuente.
- Preguntas: ¿de dónde salen estos pesos?, ¿hay progreso por ejercicio?, ¿hay estancamiento?
- Widgets: procedencia de datos, volumen/frecuencia semanales, trends por ejercicio, panel de importación.

### 5) Correlaciones e insights
- Propósito: responder relaciones prácticas que ayuden a decidir mejor.
- Preguntas: ¿dormir más mejora la carga tolerada?, ¿el estrés baja la preparación?, ¿desbalanceo running/fuerza?
- Widgets: correlaciones con definición de pregunta, ventana y normalización.

### 6) Historial
- Propósito: revisar cronología unificada y contexto de decisiones.
- Preguntas: ¿qué ocurrió y cuándo?, ¿qué señales acompañaron cada bloque?
- Widgets: timeline filtrable por rango con actividades, fuerza, sync, insights y recomendaciones.

### 7) Coach y plan
- Propósito: ejecutar recomendaciones y conversar con el asistente sobre datos reales.
- Preguntas: ¿qué plan sigo esta semana?, ¿qué ajustes debo hacer?
- Widgets: recomendación diaria, microciclo híbrido, análisis por agente, chat.

## G. Plan de limpieza de gráficas y etiquetas
- Reescribir títulos para que expresen decisión práctica, no solo variable técnica.
- Mostrar siempre unidad, escala temporal y fuente del dato.
- Añadir helper text: qué muestra y por qué importa.
- Estandarizar ejes temporales (`día`, `semana`, `rolling`) y formato de fechas.
- Eliminar abreviaturas crípticas sin contexto.

## H. Estructura funcional de la nueva página "Hoy"
- Estado global diario + mensaje operativo.
- Completitud de datos de hoy.
- Última sincronización y estado.
- Acción explícita: refrescar hoy desde Garmin.
- Señales diarias clave (sueño, readiness, estrés, pasos, etc.).
- Entreno propuesto con objetivo, intensidad, razonamiento y nivel de certeza.

## I. Limpieza de procedencia en fuerza
- Definir y mostrar origen por métrica: directo, derivado, importado, estimado o mixto.
- Etiquetar claramente que 1RM es estimado (Epley), no medición directa.
- Explicar limitaciones de Garmin para detalle set/rep/carga.
- Evitar mostrar valores sin fuente explícita o justificación de cálculo.
