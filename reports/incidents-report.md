# Registro de incidencias — Evaluación N.º 2

Resultados generados desde `reports/test-run-v6.log`. Las incidencias listadas corresponden solo a pruebas fallidas o con error en esta ejecución; el historial anterior se conserva en informes versionados.

## Estado actual

- **Ejecución v6:** 82/82 aprobadas; 0 fallidas, 0 errores y 0 omitidas.
- **INC-002:** validación canónica, dígito verificador, unicidad y búsqueda asistida de RUT legados cubiertas por regresiones de esta ejecución.
- **INC-003 / E2-08:** alcance aclarado; reservas directas requieren alumno autenticado, activo, de rol Alumno y no bloqueado. Regularidad se verifica al crear/mantener la cuenta y en reservas asistidas.
- **INC-004:** se mantiene el bloqueo de la combinación usuario+IP después de tres fallos durante 60 minutos.
- **Proxy Render:** `REMOTE_ADDR` frente a la cadena del proxy y el tratamiento de `X-Forwarded-For` siguen pendientes de verificación operativa; no se confía en cabeceras no verificadas.

## Historial

- **INC-001 — Manifiesto de archivos estáticos WhiteNoise:** resuelta en ejecución 2 al ejecutar `collectstatic` antes de las pruebas; no se reproduce en esta suite.

## Incidencias nuevas (0)

No se detectaron fallos ni errores adicionales en esta ejecución.

## Criterios de elegibilidad de reserva

RF02 limita la verificación de alumno regular al flujo asistido. Las reservas directas requieren sesión autenticada, rol Alumno, cuenta activa y ausencia de bloqueo. Administración crea y mantiene las cuentas tras verificar la nómina institucional.

## Evidencia histórica

Los informes v6 inicial y de reintento, junto con la evidencia v5, se conservan sin cambios. Esta ejecución no reemplaza sus registros. Proxy/REMOTE_ADDR en Render requiere validación operativa separada; véase `docs/authentication.md`.
