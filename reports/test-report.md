# Informe de pruebas automatizadas

- **Generado (UTC):** 2026-11-28T15:47:59+00:00
- **Python:** 3.12.10
- **Comando:** `python manage.py test --verbosity=2`
- **Base de datos:** SQLite en memoria (`sqlite:///:memory:`)
- **Duración:** 9.333 s
- **Resultado de aprobación:** 22/41 (53.66%)
- **Aprobadas:** 22
- **Fallidas:** 0
- **Omitidas:** 0
- **Errores:** 19

El porcentaje se calcula como pruebas aprobadas dividido por el total de pruebas ejecutadas.

## Descripción de errores

- **19 prueba(s):** `ValueError: Missing staticfiles manifest entry for 'portal.css'`

## Resultado por prueba

| Prueba | Resultado | Descripción / detalle |
| --- | --- | --- |
| `audit.tests.ReportsTests.test_cp12_filtro_no_interpreta_entrada_como_sql` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `audit.tests.ReportsTests.test_cp22_reportes_filtran_por_fecha_y_sala_y_calculan_indicadores` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `audit.tests.ReportsTests.test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `reservations.tests.ReservationBusinessRulesTests.test_cp03_consulta_de_disponibilidad_requiere_login_y_muestra_reservas` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `reservations.tests.ReservationBusinessRulesTests.test_cp04_crear_reserva_valida` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp05_capacidad_maxima_excedida` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp06_limite_diario_2_reservas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp07_conflicto_de_sala_ocupada` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp08_reservas_simultaneas_mismo_alumno` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp09_reservas_consecutivas_mismo_alumno` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp10_cancelacion_exitosa_24_horas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp11_rechazo_cancelacion_menos_24_horas` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp13_historial_solo_muestra_reservas_del_alumno` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `reservations.tests.ReservationBusinessRulesTests.test_cp18_cp19_cp20_noshow_y_bloqueo_3_dias` | Aprobada | — |
| `reservations.tests.ReservationBusinessRulesTests.test_cp21_limita_reserva_a_una_hora_en_formulario_y_backend` | Aprobada | — |
| `reservations.tests.ReservationConfirmationEmailTests.test_cp15_correo_se_envia_despues_de_confirmar_la_reserva` | Aprobada | — |
| `reservations.tests.ReservationConfirmationEmailTests.test_reserva_no_falla_si_el_alumno_no_tiene_correo` | Aprobada | — |
| `rooms.tests.RoomStateChangeTests.test_cp17_get_no_cambia_estado_y_post_protegido_actualiza_sala` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `rooms.tests.RoomStateChangeTests.test_secretaria_no_puede_modificar_estado_de_sala` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_admin_navigation_shows_management_links` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_alumno_no_puede_acceder_a_rutas_secretaria_admin` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_dashboard_includes_secure_logout_form` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_password_change_requires_policy_and_updates_hash` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_reserva_asistida_secretaria_por_rut` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_secretaria_no_puede_gestionar_usuarios` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.AdditionalViewsAndPermissionsIntegrationTests.test_usuario_inactivo_no_puede_iniciar_sesion` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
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
| `users.tests.LoginAttemptProtectionTests.test_cp02_bloquea_intentos_fallidos_y_registra_la_peticion` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_admin_can_create_login_and_authorize_accounts_by_role` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_duracion_maxima_informada_en_formularios_de_reserva` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_login_logout_flow` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_user_creation_requires_explicit_password` | Error | ValueError: Missing staticfiles manifest entry for 'portal.css' |

## Evidencia

Registro completo: `reports/test-run.log`.
