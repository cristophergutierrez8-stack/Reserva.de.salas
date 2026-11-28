# Informe de pruebas automatizadas — versión 4

- **Rama:** `fix/rut-validation` (creada desde `eval/automated-test-baseline`).
- **Python:** 3.12.10; **base:** SQLite en memoria aislada; sin acceso a Render/producción.
- **Preparación:** `collectstatic --noinput` completado; no se detectaron cambios de esquema.
- **Evidencia completa:** `reports/test-run-v4.log`; evidencia original previa: `reports/inc-002-before/test-run.log`.

## Resumen estadístico

| Alcance | Planificadas | Ejecutadas | Aprobadas | Fallidas | Errores | Omitidas | Ejecución | Aprobación sobre ejecutadas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Suite original (post-cambio) | 56 | 55 | 49 | 6 | 0 | 1 | 98.21% | 89.09% |
| Regresiones nuevas INC-002 | 6 | 6 | 6 | 0 | 0 | 0 | 100.00% | 100.00% |
| Total combinado | 62 | 61 | 55 | 6 | 0 | 1 | 98.39% | 90.16% |

Duración de la suite original: **13.561 s**; regresiones: **1.145 s**. La suite original muestra un caso omitido porque SQLite no implementa el bloqueo de filas requerido por E2-10.

## Comparación antes y después (misma base aislada SQLite)

| Medida — suite original de 56 | Antes | Después | Variación |
|---|---:|---:|---:|
| Aprobadas | 48 | 49 | +1 |
| Fallidas | 7 | 6 | -1 |
| Errores | 0 | 0 | +0 |
| Omitidas | 1 | 1 | +0 |
| Porcentaje de ejecución | 98.21% | 98.21% | +0.00 pp |
| Aprobación entre ejecutadas | 87.27% | 89.09% | +1.82 pp |
| Duración | 15.501 s | 13.561 s | -1.940 s |

Se corrigieron los cuatro fallos previos de validación RUT E2-01, E2-02, E2-03 y E2-05. Tres pruebas originales que dependían del almacenamiento previo en minúscula o del RUT punteado ahora fallan por la regla requerida y se mantienen intactas; además siguen fallando E2-08, E2-11 y E2-12. El balance neto de la suite original es una aprobación adicional respecto de la ejecución pre-cambio con SQLite.

La tercera ejecución histórica `reports/test-report-v3.md` fue realizada con PostgreSQL (49 aprobadas, 7 fallidas y 0 omitidas); no se mezcla con la comparación anterior porque el motor difiere.

## Incidencias y limitaciones pendientes

- **INC-002:** validación funcional implementada; regresiones nuevas aprobadas. Las aserciones históricas E2-04 y dos casos de `users.tests` conservan expectativas incompatibles con la normalización/formato ahora requerido; quedan documentadas, no editadas.
- **INC-003:** E2-08 continúa fallida; no se corrigió.
- **INC-004:** E2-11 y E2-12 continúan fallidas; no se corrigió.
- **INC-005:** no se modificó ni se re-evaluó; permanece según evidencia previa.
- **E2-10:** omitida técnicamente en SQLite por requerir PostgreSQL/bloqueos de fila. No se usó PostgreSQL en esta ejecución.
- La base de datos de Render/producción no fue consultada. No se creó migración ni se transformaron usuarios existentes. Los datos históricos reales requieren un inventario de solo lectura en una copia autorizada antes de cualquier normalización masiva.

## Resultados individuales — suite original (56)

| ID | Prueba | Estado | Resultado observado | Tipo |
|---|---|---|---|---|
| CP12 | `audit.tests.ReportsTests.test_cp12_filtro_no_interpreta_entrada_como_sql` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP22 | `audit.tests.ReportsTests.test_cp22_reportes_filtran_por_fecha_y_sala_y_calculan_indicadores` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| AUDIT:test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder | `audit.tests.ReportsTests.test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-13 | `reservations.test_eval2_additional.ReservationOwnershipEvaluationTests.test_eval2_13_student_cannot_read_or_cancel_other_students_reservation` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-07 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_07_observes_deactivation_with_confirmed_future_booking` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-08 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_non_regular_student_direct_booking_is_rejected` | Fallida | La reserva directa de alumno no regular fue creada; INC-003 no se modificó. | Original, sin modificar |
| E2-09 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_09_reservation_in_inactive_room_is_rejected` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP03 | `reservations.tests.ReservationBusinessRulesTests.test_cp03_consulta_de_disponibilidad_requiere_login_y_muestra_reservas` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP04 | `reservations.tests.ReservationBusinessRulesTests.test_cp04_crear_reserva_valida` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP05 | `reservations.tests.ReservationBusinessRulesTests.test_cp05_capacidad_maxima_excedida` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP06 | `reservations.tests.ReservationBusinessRulesTests.test_cp06_limite_diario_2_reservas` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP07 | `reservations.tests.ReservationBusinessRulesTests.test_cp07_conflicto_de_sala_ocupada` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP08 | `reservations.tests.ReservationBusinessRulesTests.test_cp08_reservas_simultaneas_mismo_alumno` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP09 | `reservations.tests.ReservationBusinessRulesTests.test_cp09_reservas_consecutivas_mismo_alumno` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP10 | `reservations.tests.ReservationBusinessRulesTests.test_cp10_cancelacion_exitosa_24_horas` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP11 | `reservations.tests.ReservationBusinessRulesTests.test_cp11_rechazo_cancelacion_menos_24_horas` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP13 | `reservations.tests.ReservationBusinessRulesTests.test_cp13_historial_solo_muestra_reservas_del_alumno` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP18 | `reservations.tests.ReservationBusinessRulesTests.test_cp18_cp19_cp20_noshow_y_bloqueo_3_dias` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP21 | `reservations.tests.ReservationBusinessRulesTests.test_cp21_limita_reserva_a_una_hora_en_formulario_y_backend` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP15 | `reservations.tests.ReservationConfirmationEmailTests.test_cp15_correo_se_envia_despues_de_confirmar_la_reserva` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| RESERVATIONS:test_reserva_no_falla_si_el_alumno_no_tiene_correo | `reservations.tests.ReservationConfirmationEmailTests.test_reserva_no_falla_si_el_alumno_no_tiene_correo` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-15 | `rooms.test_eval2_security.RoomCSRFEvaluationTests.test_eval2_15_post_without_csrf_token_is_rejected` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP17 | `rooms.tests.RoomStateChangeTests.test_cp17_get_no_cambia_estado_y_post_protegido_actualiza_sala` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| ROOMS:test_secretaria_no_puede_modificar_estado_de_sala | `rooms.tests.RoomStateChangeTests.test_secretaria_no_puede_modificar_estado_de_sala` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-11 | `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_11_blocks_ip_after_three_failed_logins` | Fallida | El cuarto intento obtuvo HTTP 302, no el HTTP 429 esperado por la prueba; INC-004 pendiente. | Original, sin modificar |
| E2-12 | `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_12_lockout_duration_is_sixty_minutes` | Fallida | La duración observada/configurada fue 15 minutos, no 60; INC-004 pendiente. | Original, sin modificar |
| E2-14 | `users.test_eval2_security.SecretariatPermissionEvaluationTests.test_eval2_14_secretariat_cannot_manage_users_or_rooms` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-01 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_01_rejects_empty_rut_on_student_registration` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-02 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_02_accepts_canonical_rut_and_rejects_dots` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-03 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_03_validates_rut_check_digit_with_modulo_11` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-04 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_04_observes_upper_and_lowercase_k_handling` | Fallida | La aserción histórica esperaba guardar la k minúscula y aceptar una segunda cuenta con el mismo RUT; ahora se normaliza a K y se rechaza el duplicado. Se conserva sin cambios; regresión independiente aprobada. | Original, sin modificar |
| E2-05 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_05_rejects_duplicate_rut_with_different_format` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| E2-06 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_06_rejects_duplicate_username` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_admin_navigation_shows_management_links | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_admin_navigation_shows_management_links` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_alumno_no_puede_acceder_a_rutas_secretaria_admin | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_alumno_no_puede_acceder_a_rutas_secretaria_admin` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_dashboard_includes_secure_logout_form | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_dashboard_includes_secure_logout_form` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_password_change_requires_policy_and_updates_hash | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_password_change_requires_policy_and_updates_hash` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_reserva_asistida_secretaria_por_rut | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_reserva_asistida_secretaria_por_rut` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_secretaria_no_puede_gestionar_usuarios | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_secretaria_no_puede_gestionar_usuarios` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_usuario_inactivo_no_puede_iniciar_sesion | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_usuario_inactivo_no_puede_iniciar_sesion` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_bootstrap_false_does_not_reset_admin_attempts | `users.tests.InitialAdminBootstrapCommandTests.test_bootstrap_false_does_not_reset_admin_attempts` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_creates_only_the_initial_admin_with_hashed_password | `users.tests.InitialAdminBootstrapCommandTests.test_creates_only_the_initial_admin_with_hashed_password` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_existing_administrator_role_does_not_prevent_creation_of_configured_admin | `users.tests.InitialAdminBootstrapCommandTests.test_existing_administrator_role_does_not_prevent_creation_of_configured_admin` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_existing_locked_admin_attempts_are_reset_without_changing_permissions | `users.tests.InitialAdminBootstrapCommandTests.test_existing_locked_admin_attempts_are_reset_without_changing_permissions` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_existing_non_admin_username_causes_error_without_modification | `users.tests.InitialAdminBootstrapCommandTests.test_existing_non_admin_username_causes_error_without_modification` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_false_or_missing_flag_does_not_create_users | `users.tests.InitialAdminBootstrapCommandTests.test_false_or_missing_flag_does_not_create_users` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_other_administrator_does_not_prevent_creation_of_configured_admin | `users.tests.InitialAdminBootstrapCommandTests.test_other_administrator_does_not_prevent_creation_of_configured_admin` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_password_must_satisfy_current_validators | `users.tests.InitialAdminBootstrapCommandTests.test_password_must_satisfy_current_validators` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_repeat_run_resets_existing_admin_password_without_changing_permissions | `users.tests.InitialAdminBootstrapCommandTests.test_repeat_run_resets_existing_admin_password_without_changing_permissions` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_unblocked_admin_preserves_other_axes_attempts | `users.tests.InitialAdminBootstrapCommandTests.test_unblocked_admin_preserves_other_axes_attempts` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| CP02 | `users.tests.LoginAttemptProtectionTests.test_cp02_bloquea_intentos_fallidos_y_registra_la_peticion` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_admin_can_create_login_and_authorize_accounts_by_role | `users.tests.ViewsAndPermissionsIntegrationTests.test_admin_can_create_login_and_authorize_accounts_by_role` | Fallida | El caso original intenta crear un alumno con RUT punteado; el formulario lo rechaza conforme al requisito corregido. Aserción histórica intacta. | Original, sin modificar |
| USERS:test_duracion_maxima_informada_en_formularios_de_reserva | `users.tests.ViewsAndPermissionsIntegrationTests.test_duracion_maxima_informada_en_formularios_de_reserva` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_login_logout_flow | `users.tests.ViewsAndPermissionsIntegrationTests.test_login_logout_flow` | Aprobada | Ejecución completada sin aserciones fallidas. | Original, sin modificar |
| USERS:test_user_creation_requires_explicit_password | `users.tests.ViewsAndPermissionsIntegrationTests.test_user_creation_requires_explicit_password` | Fallida | La prueba supera el control de contraseña vacía, pero su segundo alta usa un RUT punteado inválido y no redirige; comportamiento nuevo requerido, aserción histórica intacta. | Original, sin modificar |
| E2-10 | `reservations.test_eval2_additional.ReservationConcurrencyEvaluationTests.test_eval2_10_concurrent_same_slot_creates_one_reservation` | Omitida | Row-lock concurrency requires PostgreSQL or another supporting database. | Original, sin modificar |

## Resultados individuales — regresiones independientes (6)

| ID | Prueba | Estado | Resultado observado | Tipo |
|---|---|---|---|---|
| USERS:test_assisted_reservation_finds_legacy_dotted_rut_using_canonical_input | `users.test_inc002_rut_regression.AssistedRutLookupRegressionTests.test_assisted_reservation_finds_legacy_dotted_rut_using_canonical_input` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |
| USERS:test_model_full_clean_requires_and_normalizes_student_rut | `users.test_inc002_rut_regression.RutModelValidationTests.test_model_full_clean_requires_and_normalizes_student_rut` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |
| USERS:test_editing_student_saves_normalized_rut | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_editing_student_saves_normalized_rut` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |
| USERS:test_registration_normalizes_lowercase_k_and_persists_canonical_rut | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_normalizes_lowercase_k_and_persists_canonical_rut` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |
| USERS:test_registration_rejects_duplicate_of_legacy_dotted_rut | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_duplicate_of_legacy_dotted_rut` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |
| USERS:test_registration_rejects_empty_format_bad_digit_and_invalid_characters | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_empty_format_bad_digit_and_invalid_characters` | Aprobada | Ejecución completada sin aserciones fallidas. | Nueva regresión INC-002 |

El log vinculado contiene las trazas detalladas de los seis fallos y del caso omitido.
