# Registro de incidencias — Evaluación N.º 2

INC-002 fue corregida previamente y verificada de nuevo en esta rama. INC-004 fue corregida en `fix/authentication-lockout` y las pruebas SEG-01 a SEG-15 aprobaron en PostgreSQL 16 aislado. Los resultados históricos y las pruebas originales se conservaron; los criterios reemplazados se distinguen de incumplimientos vigentes.

## Historial

- **INC-001 — Manifiesto de archivos estáticos WhiteNoise:** resuelta en ejecución 2 al ejecutar `collectstatic` antes de las pruebas; no se reproduce en esta suite.

## Incidencias nuevas (3)

### INC-002 — Alta y validación de RUT

- **Casos:** E2-01, E2-02, E2-03, E2-05.
- **Descripción:** La evaluación inicial observó aceptación de RUT vacío, formato con puntos, dígito incorrecto y duplicados equivalentes.
- **Resultado esperado:** RUT obligatorio para alumnos, canónico sin puntos y con guion, módulo 11, K mayúscula y unicidad semántica; búsqueda asistida compatible con registros heredados.
- **Resultado obtenido:** La regresión independiente INC-002 y la interfaz v4 aprobaron. En la ejecución completa v5 aprobaron las 6 regresiones previas de RUT y las 4 pruebas nuevas de compatibilidad; persistieron fallos en tres pruebas históricas cuya expectativa acepta formatos o duplicados ahora rechazados.
- **Severidad:** Media.
- **Prioridad:** Alta.
- **Causa identificada:** las validaciones anteriores de formulario no normalizaban ni verificaban el dígito; unicidad de campo sólo compara cadenas almacenadas.
- **Solución:** validación en backend, normalización, control de duplicados equivalentes y compatibilidad en búsqueda asistida; sin transformación masiva de datos.
- **Estado:** Corregida y verificada. La suite histórica mantiene sus aserciones; sus fallos por expectativas reemplazadas se reportan, no se reescriben.
- **Evidencia:** `reports/test-report-v4.md`, `reports/test-run-v4.log`, `reports/test-report-v5.md`, `reports/test-run-v5.log`, `reports/ui-test-report-v4.md` y `reports/screenshots/desktop/20261128-inc002-before-rut-user-form.png`.

### INC-003 — Oportunidad preventiva: reserva directa

- **Clasificación:** Oportunidad de mejora preventiva; no defecto confirmado.
- **Casos:** E2-08.
- **Descripción:** E2-08 observó que una cuenta marcada no regular puede realizar una reserva directa. La política operativa aclarada indica que Administración es responsable de registrar alumnos tras verificar su regularidad en la nómina institucional de Excel.
- **Resultado esperado:** La expectativa original de E2-08 era rechazar la reserva; se conserva como resultado histórico de prueba, no como incumplimiento confirmado de RF02.
- **Resultado obtenido:** E2-08: AssertionError: True is not false : Direct booking was created for a non-regular student (HTTP 302).
- **Severidad:** Baja (preventiva; no defecto confirmado).
- **Prioridad:** Pendiente de priorización.
- **Posible causa:** El flujo directo confía en el estado de registro. RF02 y la especificación existente describen la comprobación de regularidad para reservas asistidas; la validación previa se realiza operacionalmente al registrar al alumno.
- **Propuesta de solución:** Si se aprueba en el futuro, evaluar una validación backend de defensa en profundidad compatible con el proceso institucional. No implementado.
- **Estado:** Oportunidad preventiva; pendiente de evaluación, sin corrección autorizada.
- **Evidencia:** `reports/test-run-v3.log`; casos `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_non_regular_student_direct_booking_is_rejected`.

### INC-004 — Bloqueo de autenticación

- **Casos:** E2-11, E2-12.
- **Descripción:** La configuración inicial usaba cinco fallos y 15 minutos. El criterio anterior de evaluación aplicaba bloqueo global por IP, con riesgo de afectar a otros usuarios de redes institucionales compartidas.
- **Requerimiento vigente:** bloquear durante 60 minutos sólo la combinación de nombre de usuario e IP después de tres fallos consecutivos; no bloquear otras cuentas por compartir IP.
- **Resultado obtenido:** 15/15 pruebas SEG aprobaron en PostgreSQL 16. Se comprobaron respuesta 429 tras el tercer fallo, rechazo de contraseña correcta durante el bloqueo, vencimiento controlado, reinicio tras éxito, aislamiento de roles y resistencia a X-Forwarded-For falsificado.
- **Severidad:** Media.
- **Prioridad:** Alta.
- **Causa identificada:** limit 5, enfriamiento 15 minutos y parámetros no agrupados en la configuración previa.
- **Solución:** Axes 8.3.1 configurado con límite 3, 60 minutos, parámetros agrupados `[['username', 'ip_address']]`, reset tras éxito y log de fallos habilitado; se añadió una plantilla de bloqueo clara.
- **Estado:** Corregida según requerimiento actualizado; pruebas independientes SEG-01–SEG-15 aprobadas. E2-11 sigue apareciendo como fallo en la suite por su antigua expectativa de bloqueo global por IP y queda marcada como histórica/reemplazada, no como incumplimiento del criterio vigente. E2-12 aprueba.
- **Evidencia:** `reports/test-report-v5.md`, `reports/test-run-v5.log`, `reports/authentication-improvement-report.md`, `reports/ui-test-report-v4.md` y capturas `UI-AUTH-01`/`UI-AUTH-02`.

## Nota sobre criterios pendientes de confirmación

RF02 y AGENTS.md §16 limitan expresamente la verificación de alumno regular al flujo asistido. El resultado de E2-08 se informa contra el criterio adicional de Eval. 2, sin declarar que infringe el requisito original. La especificación y criterios de aceptación fueron actualizados para registrar el cambio del alcance IP-global a la combinación usuario+IP. El historial anterior y los resultados E2-11/E2-12 no se sobrescriben; véase `reports/requirements-change-log.md`.

## Aclaración operativa de INC-003

Administración es responsable de registrar alumnos después de verificar su condición de alumno regular con la nómina institucional de Excel. Por ello, INC-003 queda como oportunidad de mejora preventiva y no como defecto confirmado. El resultado original fallido de E2-08 y sus evidencias históricas se conservan sin cambios.
