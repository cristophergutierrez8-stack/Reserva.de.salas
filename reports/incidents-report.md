# Registro de incidencias — Evaluación N.º 2

No se implementaron correcciones funcionales. Las incidencias nuevas quedan pendientes. Las diferencias contra criterios propuestos se distinguen de incumplimientos de requisitos originales.

## Historial

- **INC-001 — Manifiesto de archivos estáticos WhiteNoise:** resuelta en ejecución 2 al ejecutar `collectstatic` antes de las pruebas; no se reproduce en esta suite.

## Incidencias nuevas (3)

### INC-002 — Alta y validación de RUT

- **Casos:** E2-01, E2-02, E2-03, E2-05.
- **Descripción:** El alta acepta RUT vacío, formato con puntos, dígito verificador incorrecto y/o representaciones duplicadas cuando los casos asociados fallan.
- **Resultado esperado:** Validar el formato/dígito según los criterios adicionales y evitar duplicados equivalentes.
- **Resultado obtenido:** E2-01: AssertionError: <User: Eval Dos - Alumno> is not None : Registration accepted an empty RUT (HTTP 302).; E2-02: AssertionError: <User: Eval Dos (10.000.013-K) - Alumno> is not None : Non-canonical dotted RUT was accepted (HTTP 302).; E2-03: AssertionError: <User: Eval Dos (12345678-4) - Alumno> is not None : RUT with incorrect module-11 digit was accepted (HTTP 302).; E2-05: AssertionError: <User: Eval Dos (12.345.678-5) - Alumno> is not None : Equivalent formatted RUT was stored a second time (HTTP 302).
- **Severidad:** Media.
- **Prioridad:** Alta.
- **Posible causa:** User.rut es un CharField opcional con unicidad textual; UserAdminForm no aplica validador de formato, módulo 11 ni canonicalización.
- **Propuesta de solución:** Confirmar el formato institucional y añadir validación/canonicalización y unicidad semántica. No implementado.
- **Estado:** Pendiente de corrección/autorización.
- **Evidencia:** `reports/test-run-v3.log`; casos `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_01_rejects_empty_rut_on_student_registration`, `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_02_accepts_canonical_rut_and_rejects_dots`, `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_03_validates_rut_check_digit_with_modulo_11`, `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_05_rejects_duplicate_rut_with_different_format`.

### INC-003 — Reserva directa de alumno no regular

- **Casos:** E2-08.
- **Descripción:** La prueba adicional de Eval. 2 observó que una cuenta marcada no regular puede intentar una reserva directa.
- **Resultado esperado:** El criterio propuesto en Eval. 2 solicita rechazo.
- **Resultado obtenido:** E2-08: AssertionError: True is not false : Direct booking was created for a non-regular student (HTTP 302).
- **Severidad:** Media.
- **Prioridad:** Media.
- **Posible causa:** El flujo directo no comprueba is_regular_student; el requisito RF02 existente limita expresamente la comprobación a reserva asistida.
- **Propuesta de solución:** Confirmar si el criterio propuesto debe extender RF02 a reservas directas y actualizar la especificación antes de corregir. No implementado.
- **Estado:** Pendiente de corrección/autorización.
- **Evidencia:** `reports/test-run-v3.log`; casos `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_non_regular_student_direct_booking_is_rejected`.

### INC-004 — Bloqueo de autenticación

- **Casos:** E2-11, E2-12.
- **Descripción:** El comportamiento/configuración observados no coinciden con el criterio adicional de bloqueo por IP tras tres intentos y duración de 60 minutos.
- **Resultado esperado:** Tres fallos por IP y un enfriamiento de 60 minutos, según criterio adicional Eval. 2.
- **Resultado obtenido:** E2-11: AssertionError: 302 != 429 : Expected IP lockout after 3 failed attempts; got HTTP 302.; E2-12: AssertionError: datetime.timedelta(seconds=900) != datetime.timedelta(seconds=3600) : Configured lockout duration is datetime.timedelta(seconds=900), not 60 minutes.
- **Severidad:** Media.
- **Prioridad:** Alta.
- **Posible causa:** La configuración actual de Axes establece límite 5, enfriamiento 15 minutos y parámetros username + ip_address; la especificación versionada solo dice bloqueo temporal sin cuantificarlo.
- **Propuesta de solución:** Confirmar el requisito original y luego ajustar la política efectiva de Axes. No implementado.
- **Estado:** Pendiente de corrección/autorización.
- **Evidencia:** `reports/test-run-v3.log`; casos `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_11_blocks_ip_after_three_failed_logins`, `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_12_lockout_duration_is_sixty_minutes`.

## Nota sobre criterios pendientes de confirmación

RF02 y AGENTS.md §16 limitan expresamente la verificación de alumno regular al flujo asistido. El resultado de E2-08 se informa contra el criterio adicional de Eval. 2, sin declarar que infringe el requisito original. La especificación versionada describe el bloqueo como temporal, pero no fija tres intentos ni 60 minutos; E2-11/E2-12 se contrastan con el criterio entregado en esta evaluación.
