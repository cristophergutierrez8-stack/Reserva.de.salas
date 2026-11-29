# Inspección técnica de usabilidad

## Alcance y método

Evaluación heurística automatizada de rutas, formularios, navegación, mensajes, etiquetas, foco y geometría en Google Chrome con Playwright. Se usaron cuentas y datos ficticios en una base SQLite temporal. **No se realizaron entrevistas, encuestas ni pruebas con personas**, por lo que este informe no presenta opiniones de usuarios.

Se ejecutaron 18 comprobaciones automatizadas: 18 aprobadas, 0 fallidas, 0 con error y 24 omitidas. El detalle reproducible está en `reports/ui-test-results.csv`.

## Hallazgos observables

- **Navegación:** se registró la presencia del menú; no se pudo comprobar su apertura/navegación porque el entorno no cargó los recursos Bootstrap CDN.
- **Encontrabilidad:** las opciones se inspeccionaron según los textos de navegación y accesos rápidos visibles; la interpretación de claridad sigue siendo heurística.
- **Confirmación y errores:** se verificaron el aviso de credenciales inválidas, confirmaciones de creación, confirmación nativa de cancelación y confirmación de No-Show.
- **Validación:** se comprobó la restricción HTML `required` en la fecha de reserva y el resultado del envío válido.
- **Formularios/tablas:** se verificó la existencia y visibilidad de controles; la presentación responsive se omitió porque no cargó Bootstrap CSS.
- **Consistencia:** la comparación visual de estilos se omitió por falta de Bootstrap CSS; no se concluye consistencia visual.
- **Accesibilidad básica:** se comprobaron nombres detectables de controles y el foco inicial de teclado; no constituye una auditoría WCAG ni una prueba con lector de pantalla.

## Pasos observados para una reserva directa

En el recorrido automatizado, un alumno ya autenticado abre Nueva Reserva, selecciona sala y fecha, completa inicio/fin y asistentes, y envía el formulario. El recorrido incluye una navegación a formulario, cinco valores del formulario y un envío. Este conteo describe las acciones del guion, no el esfuerzo percibido por usuarios. La reserva asistida añade la identificación del alumno por RUT y se ejecuta con el rol Secretaría.

## Observaciones responsive

Comprobaciones responsive fallidas o con error: **0**; omitidas por limitación CDN: **24**. Consulte las filas `RSP-*` del CSV y las capturas correspondientes. El tamaño mínimo de fuente es una heurística y no certifica legibilidad para todas las personas.

## Pendiente de validación con personas

Aplicar `reports/manual-test-plan.md` con participantes reales, consentimiento y registro anonimizado. Deben observarse tiempos, errores y necesidad de ayuda sin sugerir respuestas.
