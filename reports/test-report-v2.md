# Informe de pruebas automatizadas

- **Generado (UTC):** 2026-11-28T15:57:15+00:00
- **Python:** 3.12.10
- **Comando:** `python manage.py test --verbosity=2`
- **Base de datos:** SQLite en memoria (`sqlite:///:memory:`)
- **Duración:** 11.536 s
- **Resultado de aprobación:** 41/41 (100.00%)
- **Aprobadas:** 41
- **Fallidas:** 0
- **Omitidas:** 0
- **Errores:** 0

El porcentaje se calcula como pruebas aprobadas dividido por el total de pruebas ejecutadas.

## Causa raíz y corrección aplicada

La configuración de Django usa `whitenoise.storage.CompressedManifestStaticFilesStorage`, que requiere el manifiesto generado en `STATIC_ROOT`. La primera ejecución no ejecutó `collectstatic` antes de las pruebas; al renderizar plantillas, WhiteNoise no encontró la entrada `portal.css` y lanzó `ValueError: Missing staticfiles manifest entry for 'portal.css'`.

Como corrección exclusiva del entorno de pruebas, se ejecutó `python manage.py collectstatic --noinput` antes de la suite. No se modificaron la configuración funcional de la aplicación, las pruebas ni sus aserciones.

## Comparación con la primera ejecución

- **Primera ejecución:** 22/41 aprobadas (53.66%), 0 fallidas, 0 omitidas, 19 errores.
- **Segunda ejecución:** 41/41 aprobadas (100.00%), 0 fallidas, 0 omitidas, 0 errores.
- **Cambio en aprobación:** +46.34 puntos porcentuales.

## Resultado por prueba

| Prueba | Resultado | Descripción / detalle |
| --- | --- | --- |
| `audit.tests.ReportsTests.test_cp12_filtro_no_interpreta_entrada_como_sql` | Aprobada | — |
| `audit.tests.ReportsTests.test_cp22_reportes_filtran_por_fecha_y_sala_y_calculan_indicadores` | Aprobada | — |
| `audit.tests.ReportsTests.test_reportes_son_restringidos_por_rol_y_administracion_puede_acceder` | Aprobada | — |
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
| `rooms.tests.RoomStateChangeTests.test_cp17_get_no_cambia_estado_y_post_protegido_actualiza_sala` | Aprobada | — |
| `rooms.tests.RoomStateChangeTests.test_secretaria_no_puede_modificar_estado_de_sala` | Aprobada | — |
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
| `users.tests.ViewsAndPermissionsIntegrationTests.test_admin_can_create_login_and_authorize_accounts_by_role` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_duracion_maxima_informada_en_formularios_de_reserva` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_login_logout_flow` | Aprobada | — |
| `users.tests.ViewsAndPermissionsIntegrationTests.test_user_creation_requires_explicit_password` | Aprobada | — |

## Evidencia

Registro completo: `reports/test-run-v2.log`.
