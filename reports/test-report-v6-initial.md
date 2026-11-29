# Informe de pruebas automatizadas

- **Generado (UTC):** 2026-11-29T17:40:40+00:00
- **Python:** 3.12.3
- **Comando:** `python manage.py test --verbosity=2`
- **Base de datos:** PostgreSQL 16 isolated in Docker on loopback; Django created and removed its test database.
- **Duración:** 39.244 s
- **Resultado de aprobación:** 80/82 (97.56%)
- **Aprobadas:** 80
- **Fallidas:** 2
- **Omitidas:** 0
- **Errores:** 0

El porcentaje se calcula como pruebas aprobadas dividido por el total de pruebas ejecutadas.

## Descripción de errores

- **1 prueba(s):** ``
- **1 prueba(s):** `AssertionError: 200 != 302 : Response didn't redirect as expected: Response code was 200 (expected 302)`

## Resultado por prueba

| Prueba | Resultado | Descripción / detalle |
| --- | --- | --- |
| `audit.tests.ReportsTests.test_cp12_filtro_no_interpreta_entrada_como_sql` | Aprobada | — |
| `audit.tests.ReportsTests.test_cp22_reportes_filtran_por_fecha_y_sala_y_calculan_indicadores` | Aprobada | — |
| `audit.tests.ReportsTests.test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder` | Aprobada | — |
| `reservations.test_eval2_additional.ReservationOwnershipEvaluationTests.test_eval2_13_student_cannot_read_or_cancel_other_students_reservation` | Aprobada | — |
| `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_direct_reservation_requires_an_active_student_account` | Fallida | — |
| `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_07_observes_deactivation_with_confirmed_future_booking` | Aprobada | — |
| `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_active_student_can_book_without_rechecking_regularity` | Aprobada | — |
| `reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_09_reservation_in_inactive_room_is_rejected` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp03_consulta_de_disponibilidad_requiere_login_y_muestra_reservas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp04_crear_reserva_valida` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp05_capacidad_maxima_excedida` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp06_limite_diario_2_reservas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp07_conflicto_de_sala_ocupada` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp08_reservas_simultaneas_mismo_alumno` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp09_reservas_consecutivas_mismo_alumno` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp10_cancelacion_exitosa_24_horas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp11_rechazo_cancelacion_menos_24_horas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp13_historial_solo_muestra_reservas_del_alumno` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp18_cp19_cp20_noshow_y_bloqueo_3_dias` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp21_limita_reserva_a_una_hora_en_formulario_y_backend` | Aprobada | — |
| `reservations.tests.ReservationConfirmationEmailTests.test_cp15_correo_se_envia_despues_de_confirmar_la_reserva` | Aprobada | — |
| `reservations.tests.ReservationConfirmationEmailTests.test_reserva_no_falla_si_el_alumno_no_tiene_correo` | Aprobada | — |
| `rooms.test_eval2_security.RoomCSRFEvaluationTests.test_eval2_15_post_without_csrf_token_is_rejected` | Aprobada | — |
| `rooms.tests.RoomStateChangeTests.test_cp17_get_no_cambia_estado_y_post_protegido_actualiza_sala` | Aprobada | — |
| `rooms.tests.RoomStateChangeTests.test_secretaria_no_puede_modificar_estado_de_sala` | Aprobada | — |
| `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_11_lockout_is_scoped_to_username_and_ip` | Aprobada | — |
| `users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_12_lockout_duration_is_sixty_minutes` | Aprobada | — |
| `users.test_eval2_security.SecretariatPermissionEvaluationTests.test_eval2_14_secretariat_cannot_manage_users_or_rooms` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_01_rejects_empty_rut_on_student_registration` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_02_accepts_canonical_rut_and_rejects_dots` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_03_validates_rut_check_digit_with_modulo_11` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_04_normalizes_lowercase_k_and_prevents_duplicates` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_05_rejects_duplicate_rut_with_different_format` | Aprobada | — |
| `users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_06_rejects_duplicate_username` | Aprobada | — |
| `users.test_inc002_rut_regression.AssistedRutLookupRegressionTests.test_assisted_reservation_finds_legacy_dotted_rut_using_canonical_input` | Aprobada | — |
| `users.test_inc002_rut_regression.RutModelValidationTests.test_model_full_clean_requires_and_normalizes_student_rut` | Aprobada | — |
| `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_editing_student_saves_normalized_rut` | Aprobada | — |
| `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_normalizes_lowercase_k_and_persists_canonical_rut` | Aprobada | — |
| `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_duplicate_of_legacy_dotted_rut` | Aprobada | — |
| `users.test_inc002_rut_regression.RutRegistrationRegressionTests.test_registration_rejects_empty_format_bad_digit_and_invalid_characters` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg01_valid_credentials_sign_in` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg02_first_incorrect_attempt_is_recorded_without_lockout` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg03_second_incorrect_attempt_does_not_lock` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg04_third_incorrect_attempt_locks_and_shows_clear_message` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg05_fourth_incorrect_attempt_remains_blocked` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg06_correct_password_is_rejected_during_lockout` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg07_another_student_can_sign_in_from_same_ip` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg08_secretariat_can_sign_in_from_same_ip` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg09_administrator_can_sign_in_from_same_ip` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg10_same_user_can_sign_in_from_a_different_ip` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg11_pair_remains_locked_before_sixty_minutes` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg12_pair_unlocks_after_sixty_minutes` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg13_success_resets_consecutive_failure_counter` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg14_attempt_and_lockout_logs_do_not_store_passwords` | Aprobada | — |
| `users.test_inc004_lockout_regression.AuthenticationLockoutRegressionTests.test_seg15_client_forwarded_ip_headers_cannot_evade_lockout` | Aprobada | — |
| `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_administrator_can_create_and_role_accounts_can_log_in` | Aprobada | — |
| `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_secretariat_permissions_remain_restricted_with_valid_rut_fixtures` | Aprobada | — |
| `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_student_rut_cannot_be_changed_to_invalid_value` | Aprobada | — |
| `users.test_rut_compatibility_regression.RutCompatibleAccountFlowTests.test_user_creation_still_requires_a_valid_explicit_password` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_admin_navigation_shows_management_links` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_alumno_no_puede_acceder_a_rutas_secretaria_admin` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_dashboard_includes_secure_logout_form` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_password_change_requires_policy_and_updates_hash` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_reserva_asistida_secretaria_por_rut` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_secretaria_no_puede_gestionar_usuarios` | Aprobada | — |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_usuario_inactivo_no_puede_iniciar_sesion` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_bootstrap_false_does_not_reset_admin_attempts` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_creates_only_the_initial_admin_with_hashed_password` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_existing_administrator_role_does_not_prevent_creation_of_configured_admin` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_existing_locked_admin_attempts_are_reset_without_changing_permissions` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_existing_non_admin_username_causes_error_without_modification` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_false_or_missing_flag_does_not_create_users` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_other_administrator_does_not_prevent_creation_of_configured_admin` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_password_must_satisfy_current_validators` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_repeat_run_resets_existing_admin_password_without_changing_permissions` | Aprobada | — |
| `users.tests.InitialAdminBootstrapCommandTests.test_unblocked_admin_preserves_other_axes_attempts` | Aprobada | — |
| `users.tests.LoginAttemptProtectionTests.test_cp02_bloquea_intentos_fallidos_y_registra_la_peticion` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_admin_can_create_login_and_authorize_accounts_by_role` | Fallida | AssertionError: 200 != 302 : Response didn't redirect as expected: Response code was 200 (expected 302) |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_duracion_maxima_informada_en_formularios_de_reserva` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_login_logout_flow` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_user_creation_requires_explicit_password` | Aprobada | — |
| `reservations.test_eval2_additional.ReservationConcurrencyEvaluationTests.test_eval2_10_concurrent_same_slot_creates_one_reservation` | Aprobada | — |

## Evidencia

Registro completo: `reports/test-run-v6.log`.
