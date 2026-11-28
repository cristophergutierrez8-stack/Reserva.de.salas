# Informe de pruebas automatizadas — versión 5

- **Rama:** `fix/authentication-lockout`, derivada de `fix/rut-validation`.
- **Python:** 3.12.10; **Django:** 4.2.30; **Django Axes:** 8.3.1.
- **Base de pruebas:** PostgreSQL 16.16 aislado en Docker, enlazado sólo a loopback. Django creó y destruyó su base `test_eval_lockout`; no se usó Render ni producción.
- **Archivos estáticos:** `collectstatic --noinput` ejecutado antes de la suite.
- **Duración:** 26.328 s reportados por Django; 27.147 s de pared para la suite.
- **Registro completo:** `reports/test-run-v5.log`.

## Resumen estadístico

| Grupo | Planificadas | Ejecutadas | Aprobadas | Fallidas | Errores | Omitidas | Ejecución | Aprobación sobre ejecutadas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 56 pruebas históricas, intactas | 56 | 56 | 51 | 5 | 0 | 0 | 100.00% | 91.07% |
| Regresiones RUT previas | 6 | 6 | 6 | 0 | 0 | 0 | 100.00% | 100.00% |
| Nuevas SEG-01–SEG-15 | 15 | 15 | 15 | 0 | 0 | 0 | 100.00% | 100.00% |
| Compatibilidad RUT independiente | 4 | 4 | 4 | 0 | 0 | 0 | 100.00% | 100.00% |
| **Total** | **81** | **81** | **76** | **5** | **0** | **0** | **100.00%** | **93.83%** |

Se ejecutaron las 62 pruebas existentes (56 históricas más seis regresiones INC-002) y se incorporaron 19 pruebas independientes (15 SEG y cuatro de compatibilidad RUT). PostgreSQL permitió ejecutar E2-10, que antes se omitía con SQLite.

## Comparación con la ejecución v4

| Medida | v4, SQLite aislado | v5, PostgreSQL 16 | Cambio |
|---|---:|---:|---:|
| Suite existente de 62 casos (aprobadas) | 55 | 57 | +2 |
| Suite existente de 62 casos (fallidas) | 6 | 5 | -1 |
| Suite existente de 62 casos (omitidas) | 1 | 0 | -1 |
| Ejecución de los 62 casos | 98.39% | 100.00% | +1.61 pp |
| Aprobación de los 62 casos ejecutados | 90.16% | 91.94% | +1.78 pp |
| Casos totales con las pruebas nuevas | 62 | 81 | +19 |

La comparación de porcentajes es informativa: la ejecución v4 usó SQLite y omitió la prueba E2-10 de bloqueo de filas; v5 usó PostgreSQL 16. Además, el criterio de INC-004 fue actualizado. No se atribuye toda variación a un único cambio.

## Incumplimientos vigentes y expectativas reemplazadas

- **INC-003 / E2-08:** continúa fallida; una reserva directa de alumno no regular fue creada. Se conserva como oportunidad preventiva y no se modificó en esta rama.
- **E2-11 histórica:** sigue fallida porque su aserción exige bloqueo global de IP después de fallos con tres nombres distintos. Ese requisito fue reemplazado por bloqueo de la combinación usuario+IP; no es incumplimiento del requisito vigente. Las 15 pruebas SEG actuales aprobaron.
- **RUT histórico:** E2-04 y dos pruebas de `users.tests` fallan por expectativas de aceptar `k` independiente o RUT punteados. Las pruebas permanecen intactas; los equivalentes independientes con formato canónico aprobaron.
- **E2-12:** ahora aprobada con duración de 60 minutos.
- **E2-10:** aprobada con PostgreSQL 16.
- **INC-005:** no modificada ni evaluada en esta tarea; continúa pendiente de confirmación conforme a su evidencia previa.
- **Proxy de producción:** se probó que `X-Forwarded-For` falsificado no altera `REMOTE_ADDR` en este entorno. No se accedió a producción y no puede confirmarse qué dirección de cliente establece la infraestructura pública; ver `docs/authentication.md`.
- **Integridad de RUT legado:** se probaron datos ficticios con representación punteada, duplicidad semántica, edición y búsqueda asistida. No se consultaron ni transformaron datos reales. Las rutas públicas de alta/edición usan `UserAdminForm`; el guardado directo de ORM/`QuerySet.update()` no ejecuta `full_clean()` automáticamente, por lo que código interno que evite los formularios aún requiere controles de operación/revisión.

## Resultados individuales de las 81 pruebas

| ID | Prueba | Tipo | Resultado observado | Estado | Clasificación | Evidencia |
|---|---|---|---|---|---|---|
| CP12 | `audit.tests.ReportsTests.test_cp12_filtro_no_interpreta_entrada_como_sql` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP22 | `audit.tests.ReportsTests.test_cp22_reportes_filtran_por_fecha_y_sala_y_calculan_indicadores` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-01 | `audit.tests.ReportsTests.test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-13 | `reservations.test_eval2_additional.ReservationOwnershipEvaluationTests.test_eval2_13_student_cannot_read_or_cancel_other_students_reservation` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-07 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_07_observes_deactivation_with_confirmed_future_booking` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-08 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_non_regular_student_direct_booking_is_rejected` | Prueba histórica | La reserva directa se creó (HTTP 302); INC-003 es una oportunidad preventiva y no se modificó. | Fallida | INC-003 | `reports/test-run-v5.log` |
| E2-09 | `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_09_reservation_in_inactive_room_is_rejected` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP03 | `reservations.tests.ReservationBusinessRulesTests.test_cp03_consulta_de_disponibilidad_requiere_login_y_muestra_reservas` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP04 | `reservations.tests.ReservationBusinessRulesTests.test_cp04_crear_reserva_valida` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP05 | `reservations.tests.ReservationBusinessRulesTests.test_cp05_capacidad_maxima_excedida` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP06 | `reservations.tests.ReservationBusinessRulesTests.test_cp06_limite_diario_2_reservas` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP07 | `reservations.tests.ReservationBusinessRulesTests.test_cp07_conflicto_de_sala_ocupada` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP08 | `reservations.tests.ReservationBusinessRulesTests.test_cp08_reservas_simultaneas_mismo_alumno` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP09 | `reservations.tests.ReservationBusinessRulesTests.test_cp09_reservas_consecutivas_mismo_alumno` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP10 | `reservations.tests.ReservationBusinessRulesTests.test_cp10_cancelacion_exitosa_24_horas` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP11 | `reservations.tests.ReservationBusinessRulesTests.test_cp11_rechazo_cancelacion_menos_24_horas` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP13 | `reservations.tests.ReservationBusinessRulesTests.test_cp13_historial_solo_muestra_reservas_del_alumno` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP18 | `reservations.tests.ReservationBusinessRulesTests.test_cp18_cp19_cp20_noshow_y_bloqueo_3_dias` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP21 | `reservations.tests.ReservationBusinessRulesTests.test_cp21_limita_reserva_a_una_hora_en_formulario_y_backend` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP15 | `reservations.tests.ReservationConfirmationEmailTests.test_cp15_correo_se_envia_despues_de_confirmar_la_reserva` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-02 | `reservations.tests.ReservationConfirmationEmailTests.test_reserva_no_falla_si_el_alumno_no_tiene_correo` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-15 | `rooms.test_eval2_security.RoomCSRFEvaluationTests.test_eval2_15_post_without_csrf_token_is_rejected` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP17 | `rooms.tests.RoomStateChangeTests.test_cp17_get_no_cambia_estado_y_post_protegido_actualiza_sala` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-03 | `rooms.tests.RoomStateChangeTests.test_secretaria_no_puede_modificar_estado_de_sala` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-11 | `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_11_blocks_ip_after_three_failed_logins` | Prueba histórica | La prueba histórica envía fallos para tres usernames diferentes y espera bloqueo global por IP; la cuenta posterior pudo iniciar sesión (HTTP 302), como requiere la política nueva por pareja usuario+IP. Expectativa reemplazada. | Fallida | Requisito de bloqueo anterior, reemplazado | `reports/test-run-v5.log` |
| E2-12 | `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_12_lockout_duration_is_sixty_minutes` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-14 | `users.test_eval2_security.SecretariatPermissionEvaluationTests.test_eval2_14_secretariat_cannot_manage_users_or_rooms` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-01 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_01_rejects_empty_rut_on_student_registration` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-02 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_02_accepts_canonical_rut_and_rejects_dots` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-03 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_03_validates_rut_check_digit_with_modulo_11` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-04 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_04_observes_upper_and_lowercase_k_handling` | Prueba histórica | La prueba esperaba que la variante k se guardara separada; la validación la normaliza a K y rechaza el duplicado equivalente. Aserción histórica intacta; caso reemplazado por regresiones independientes. | Fallida | Expectativa anterior de RUT, reemplazada | `reports/test-run-v5.log` |
| E2-05 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_05_rejects_duplicate_rut_with_different_format` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| E2-06 | `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_06_rejects_duplicate_username` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-06 | `users.test_inc002_rut_regression.AssistedRutLookupRegressionTests.test_assisted_reservation_finds_legacy_dotted_rut_using_canonical_input` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-01 | `users.test_inc002_rut_regression.RutModelValidationTests.test_model_full_clean_requires_and_normalizes_student_rut` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-05 | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_editing_student_saves_normalized_rut` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-03 | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_normalizes_lowercase_k_and_persists_canonical_rut` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-04 | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_duplicate_of_legacy_dotted_rut` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-REG-02 | `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_empty_format_bad_digit_and_invalid_characters` | Regresión RUT INC-002 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-01 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg01_valid_credentials_sign_in` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-02 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg02_first_incorrect_attempt_is_recorded_without_lockout` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-03 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg03_second_incorrect_attempt_does_not_lock` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-04 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg04_third_incorrect_attempt_locks_and_shows_clear_message` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-05 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg05_fourth_incorrect_attempt_remains_blocked` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-06 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg06_correct_password_is_rejected_during_lockout` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-07 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg07_another_student_can_sign_in_from_same_ip` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-08 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg08_secretariat_can_sign_in_from_same_ip` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-09 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg09_administrator_can_sign_in_from_same_ip` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-10 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg10_same_user_can_sign_in_from_a_different_ip` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-11 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg11_pair_remains_locked_before_sixty_minutes` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-12 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg12_pair_unlocks_after_sixty_minutes` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-13 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg13_success_resets_consecutive_failure_counter` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-14 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg14_attempt_and_lockout_logs_do_not_store_passwords` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| SEG-15 | `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg15_client_forwarded_ip_headers_cannot_evade_lockout` | Seguridad INC-004 | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-COMP-02 | `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_administrator_can_create_and_role_accounts_can_log_in` | Compatibilidad RUT y regresión | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-COMP-04 | `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_secretariat_permissions_remain_restricted_with_valid_rut_fixtures` | Compatibilidad RUT y regresión | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-COMP-03 | `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_student_rut_cannot_be_changed_to_invalid_value` | Compatibilidad RUT y regresión | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| RUT-COMP-01 | `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_user_creation_still_requires_a_valid_explicit_password` | Compatibilidad RUT y regresión | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-04 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_admin_navigation_shows_management_links` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-05 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_alumno_no_puede_acceder_a_rutas_secretaria_admin` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-06 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_dashboard_includes_secure_logout_form` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-07 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_password_change_requires_policy_and_updates_hash` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-08 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_reserva_asistida_secretaria_por_rut` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-09 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_secretaria_no_puede_gestionar_usuarios` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-10 | `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_usuario_inactivo_no_puede_iniciar_sesion` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-11 | `users.tests.InitialAdminBootstrapCommandTests.test_bootstrap_false_does_not_reset_admin_attempts` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-12 | `users.tests.InitialAdminBootstrapCommandTests.test_creates_only_the_initial_admin_with_hashed_password` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-13 | `users.tests.InitialAdminBootstrapCommandTests.test_existing_administrator_role_does_not_prevent_creation_of_configured_admin` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-14 | `users.tests.InitialAdminBootstrapCommandTests.test_existing_locked_admin_attempts_are_reset_without_changing_permissions` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-15 | `users.tests.InitialAdminBootstrapCommandTests.test_existing_non_admin_username_causes_error_without_modification` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-16 | `users.tests.InitialAdminBootstrapCommandTests.test_false_or_missing_flag_does_not_create_users` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-17 | `users.tests.InitialAdminBootstrapCommandTests.test_other_administrator_does_not_prevent_creation_of_configured_admin` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-18 | `users.tests.InitialAdminBootstrapCommandTests.test_password_must_satisfy_current_validators` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-19 | `users.tests.InitialAdminBootstrapCommandTests.test_repeat_run_resets_existing_admin_password_without_changing_permissions` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-20 | `users.tests.InitialAdminBootstrapCommandTests.test_unblocked_admin_preserves_other_axes_attempts` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| CP02 | `users.tests.LoginAttemptProtectionTests.test_cp02_bloquea_intentos_fallidos_y_registra_la_peticion` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-21 | `users.tests.ViewsAndPermissionsIntegrationTests.test_admin_can_create_login_and_authorize_accounts_by_role` | Prueba histórica | El formulario respondió HTTP 200 en lugar de redirigir porque el fixture original registra alumnos con RUT punteados/formato anterior. La prueba independiente con RUT canónicos válidos aprobó. | Fallida | INC-002 / fixture histórica con formato antiguo | `reports/test-run-v5.log` |
| HIST-22 | `users.tests.ViewsAndPermissionsIntegrationTests.test_duracion_maxima_informada_en_formularios_de_reserva` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-23 | `users.tests.ViewsAndPermissionsIntegrationTests.test_login_logout_flow` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |
| HIST-24 | `users.tests.ViewsAndPermissionsIntegrationTests.test_user_creation_requires_explicit_password` | Prueba histórica | El caso de contraseña vacía se comportó como se esperaba; el alta posterior usa RUT punteado antiguo y devuelve HTTP 200 en vez de redirigir. La prueba independiente con RUT válido aprobó. | Fallida | INC-002 / fixture histórica con formato antiguo | `reports/test-run-v5.log` |
| E2-10 | `reservations.test_eval2_additional.ReservationConcurrencyEvaluationTests.test_eval2_10_concurrent_same_slot_creates_one_reservation` | Prueba histórica | Aprobada; no se produjo una aserción fallida. | Aprobada | — | `reports/test-run-v5.log` |

## Trazabilidad adicional

Los 15 casos SEG prueban explícitamente threshold 3, cooloff 60 minutos, aislamiento por usuario+IP, contraseñas no registradas y rechazo de IP forwarding falsificado. Las regresiones RUT y los flujos de creación/edición/permisos se encuentran en `reports/traceability-matrix.md` y `users/test_rut_compatibility_regression.py`.
