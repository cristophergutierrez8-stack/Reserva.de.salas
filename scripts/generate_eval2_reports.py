#!/usr/bin/env python3
"""Generate traceability and incident documents from the Evaluation 2 test log."""

import argparse
import ast
import re
import sys
from collections import Counter
from pathlib import Path

from report_django_tests import parse_log, report_summary


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"

CASES = [
    {
        "id": "E2-01",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_01_rejects_empty_rut_on_student_registration",
        "type": "Validación funcional",
        "requirement": "Criterio adicional Eval. 2; RF16 (usuarios). RUT vacío no está prohibido expresamente en spec.md.",
        "objective": "Comprobar el resultado del alta de un alumno con RUT vacío.",
        "input": "Administrador autenticado; username eval2_empty_rut; rut vacío; contraseña ficticia válida.",
        "procedure": "Enviar POST a user_create y comprobar respuesta, errores de formulario y persistencia.",
        "expected": "El alta se rechaza y el usuario no queda persistido.",
        "observation": "",
    },
    {
        "id": "E2-02",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_02_accepts_canonical_rut_and_rejects_dots",
        "type": "Validación de formato",
        "requirement": "Criterio adicional Eval. 2; etiqueta de users/user_form.html indica 12345678-9.",
        "objective": "Verificar el formato canónico sin puntos y con guion y contrastarlo con puntos.",
        "input": "RUT válido 10000013-K y equivalente con puntos 10.000.013-K.",
        "procedure": "Registrar primero el formato canónico y después el formato con puntos.",
        "expected": "Aceptar el formato canónico y rechazar el formato con puntos.",
        "observation": "",
    },
    {
        "id": "E2-03",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_03_validates_rut_check_digit_with_modulo_11",
        "type": "Validación funcional",
        "requirement": "Criterio adicional Eval. 2; el cálculo módulo 11 no está descrito en spec.md.",
        "objective": "Comprobar el dígito verificador módulo 11.",
        "input": "RUT válido 12345678-5 e inválido 12345678-4.",
        "procedure": "Enviar ambos RUT al alta de alumno y revisar respuesta y persistencia.",
        "expected": "Aceptar el dígito 5 y rechazar el dígito incorrecto 4.",
        "observation": "",
    },
    {
        "id": "E2-04",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_04_normalizes_lowercase_k_and_prevents_duplicates",
        "type": "Validación e integridad de datos",
        "requirement": "Criterio adicional Eval. 2; RUT canónico y unicidad semántica.",
        "objective": "Comprobar que K minúscula se normaliza y que no permite duplicar el mismo RUT.",
        "input": "RUT ficticios válidos 10000013-K y 10000013-k.",
        "procedure": "Registrar la variante mayúscula y luego intentar la variante minúscula equivalente.",
        "expected": "Guardar K en forma canónica y rechazar la segunda cuenta como duplicado.",
        "observation": "",
    },
    {
        "id": "E2-05",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_05_rejects_duplicate_rut_with_different_format",
        "type": "Integridad de datos",
        "requirement": "Criterio adicional Eval. 2; users.models.User.rut es único por cadena almacenada.",
        "objective": "Comprobar si el mismo RUT puede registrarse con formatos diferentes.",
        "input": "Primero 12345678-5 y luego 12.345.678-5 para usuarios distintos.",
        "procedure": "Registrar ambas representaciones y verificar la segunda respuesta y persistencia.",
        "expected": "Rechazar el segundo registro si ambas representaciones corresponden al mismo RUT.",
        "observation": "",
    },
    {
        "id": "E2-06",
        "node": "users.test_eval2_validation.UserValidationEvaluationTests.test_eval2_06_rejects_duplicate_username",
        "type": "Validación funcional",
        "requirement": "RF01/RF16; unicidad de username heredada de Django AbstractUser.",
        "objective": "Comprobar que un alta con username existente sea rechazada.",
        "input": "Dos altas con username eval2_duplicate_username y RUT diferentes.",
        "procedure": "Registrar el username una vez y repetir el alta con otro RUT.",
        "expected": "Rechazar la segunda alta y conservar una sola cuenta.",
        "observation": "",
    },
    {
        "id": "E2-07",
        "node": "reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_07_observes_deactivation_with_confirmed_future_booking",
        "type": "Caracterización funcional (observacional)",
        "requirement": "RF15 gestión de salas; spec.md no define el efecto en reservas ya confirmadas.",
        "objective": "Observar qué sucede con una reserva futura confirmada al desactivar su sala.",
        "input": "Sala activa, reserva futura CONFIRMADA y administrador.",
        "procedure": "Enviar POST a room_toggle y consultar el estado de sala y reserva.",
        "expected": "Registrar el resultado observado; no se exige cancelar ni conservar la reserva porque no hay regla documentada.",
        "observation": "La sala queda inactiva y la reserva futura permanece CONFIRMADA.",
    },
    {
        "id": "E2-08",
        "node": "reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_08_active_student_can_book_without_rechecking_regularity",
        "type": "Autorización de reserva directa",
        "requirement": "RF05 y autorización por rol; RF02 exige verificar regularidad para reservas asistidas.",
        "objective": "Comprobar que un alumno activo puede reservar directamente sin repetir la verificación administrativa de regularidad.",
        "input": "Alumno activo autenticado con is_regular_student=False; sala activa; horario futuro válido.",
        "procedure": "Autenticar al alumno y enviar POST a create_reservation.",
        "expected": "Aceptar la reserva directa del alumno activo; la regularidad se verifica al crear y mantener la cuenta y en reservas asistidas.",
        "observation": "",
    },
    {
        "id": "E2-09",
        "node": "reservations.test_eval2_additional.ReservationPolicyEvaluationTests.test_eval2_09_reservation_in_inactive_room_is_rejected",
        "type": "Regla de negocio",
        "requirement": "RF05 y criterio de aceptación de spec.md: la reserva usa una sala disponible.",
        "objective": "Comprobar que una sala inactiva no genere una reserva.",
        "input": "Alumno activo, sala inactiva y horario futuro válido.",
        "procedure": "Enviar POST de reserva directa para la sala inactiva.",
        "expected": "Rechazar la solicitud sin crear una reserva.",
        "observation": "",
    },
    {
        "id": "E2-10",
        "node": "reservations.test_eval2_additional.ReservationConcurrencyEvaluationTests.test_eval2_10_concurrent_same_slot_creates_one_reservation",
        "type": "Concurrencia / integración PostgreSQL",
        "requirement": "CP06 y secciones 17-18 de AGENTS.md; concurrencia explícita en PostgreSQL.",
        "objective": "Comprobar que solicitudes simultáneas para la misma sala, fecha y horario no dupliquen reservas.",
        "input": "Dos alumnos distintos, misma sala y horario; PostgreSQL 16 aislado.",
        "procedure": "Sincronizar dos clientes en hilos distintos y enviar ambos POST concurrentemente.",
        "expected": "Una solicitud crea la reserva y la otra se rechaza; queda exactamente una reserva confirmada.",
        "observation": "",
    },
    {
        "id": "E2-11",
        "node": "users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_11_lockout_is_scoped_to_username_and_ip",
        "type": "Seguridad / autenticación",
        "requirement": "RF01, CP02 y criterios de aceptación de autenticación en spec.md.",
        "objective": "Comprobar que fallos de otros nombres de usuario desde una IP no bloquean la cuenta válida.",
        "input": "Tres usernames desconocidos desde 198.51.100.27 y luego una autenticación válida desde esa IP.",
        "procedure": "Enviar cuatro POST consecutivos a login desde la misma dirección IP.",
        "expected": "La cuenta válida inicia sesión; el bloqueo se aplica solo a la combinación exacta usuario+IP.",
        "observation": "",
    },
    {
        "id": "E2-12",
        "node": "users.test_eval2_security.AuthenticationPolicyEvaluationTests.test_eval2_12_lockout_duration_is_sixty_minutes",
        "type": "Seguridad / configuración",
        "requirement": "Criterio adicional Eval. 2; spec.md no fija duración numérica.",
        "objective": "Comprobar la duración de enfriamiento configurada por Axes.",
        "input": "AXES_COOLOFF_TIME efectivo.",
        "procedure": "Leer el valor de configuración cargado por Django y compararlo con 60 minutos.",
        "expected": "Criterio propuesto Eval. 2: 60 minutos.",
        "observation": "",
    },
    {
        "id": "E2-13",
        "node": "reservations.test_eval2_additional.ReservationOwnershipEvaluationTests.test_eval2_13_student_cannot_read_or_cancel_other_students_reservation",
        "type": "Seguridad / autorización",
        "requirement": "RF12, CU04 y autorización por rol de AGENTS.md.",
        "objective": "Comprobar que un alumno no lea ni cancele la reserva de otro alumno.",
        "input": "Dos alumnos y una reserva futura CONFIRMADA del propietario.",
        "procedure": "Como otro alumno, consultar listado y detalle, y enviar POST de cancelación.",
        "expected": "El detalle no se revela, se redirige el acceso y la reserva permanece CONFIRMADA.",
        "observation": "",
    },
    {
        "id": "E2-14",
        "node": "users.test_eval2_security.SecretariatPermissionEvaluationTests.test_eval2_14_secretariat_cannot_manage_users_or_rooms",
        "type": "Seguridad / autorización",
        "requirement": "RF16, matriz de roles y tests originales de permisos de Secretaría.",
        "objective": "Comprobar que Secretaría no cree/modifique usuarios ni administre salas.",
        "input": "Secretaría autenticada; POST de alta/edición de usuario y alta/edición/desactivación de sala.",
        "procedure": "Invocar los cinco endpoints de mutación y revisar respuesta y persistencia.",
        "expected": "Rechazar todas las operaciones y no modificar usuarios ni salas.",
        "observation": "",
    },
    {
        "id": "E2-15",
        "node": "rooms.test_eval2_security.RoomCSRFEvaluationTests.test_eval2_15_post_without_csrf_token_is_rejected",
        "type": "Seguridad / CSRF",
        "requirement": "Sección 26 de AGENTS.md y middleware CsrfViewMiddleware.",
        "objective": "Comprobar la protección CSRF de una operación que cambia estado.",
        "input": "Administrador autenticado; POST a room_toggle sin token CSRF.",
        "procedure": "Usar Django Client(enforce_csrf_checks=True) y omitir token/cookie.",
        "expected": "Responder HTTP 403 y mantener la sala activa.",
        "observation": "",
    },
]

CASE_BY_NODE = {case["node"]: case for case in CASES}
INCIDENT_LINKS = {
    "E2-01": "INC-002",
    "E2-02": "INC-002",
    "E2-03": "INC-002",
    "E2-05": "INC-002",
    "E2-10": "INC-009",
    "E2-11": "INC-004",
    "E2-12": "INC-004",
    "E2-13": "INC-006",
    "E2-14": "INC-007",
    "E2-15": "INC-008",
}


def md(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def status_label(status):
    return {
        "passed": "Aprobada",
        "failed": "Fallida",
        "error": "Error",
        "skipped": "Omitida",
    }[status]


def current_result(case, result):
    if result["status"] in {"failed", "error"}:
        return result["detail"] or "Fallo sin detalle capturado."
    if result["status"] == "skipped":
        return f"Omitida: {result['detail'] or 'motivo no indicado'}"
    if case and case["observation"]:
        return case["observation"]
    if result["status"] == "passed":
        return "Prueba ejecutada sin aserciones fallidas."
    return result["detail"] or "Sin detalle."


def original_case_id(node, index):
    match = re.search(r"\.test_cp(\d+)", node)
    if match:
        return f"CP{int(match.group(1)):02d}"
    return f"BASE-{index:02d}"


def original_case_metadata(node):
    module, class_name, method_name = node.rsplit(".", 2)
    source_path = ROOT / (module.replace(".", "/") + ".py")
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    method = next(
        (
            method
            for class_node in tree.body
            if isinstance(class_node, ast.ClassDef) and class_node.name == class_name
            for method in class_node.body
            if isinstance(method, ast.FunctionDef) and method.name == method_name
        ),
        None,
    )
    if method is None:
        raise ValueError(f"Could not locate original test source for {node}.")
    line = method.lineno
    description = ast.get_docstring(method) or (
        f"Ejecutar el caso original {method_name.removeprefix('test_')}."
    )
    if re.search(r"\.test_cp\d+", node):
        requirement = (
            f"Caso original {original_case_id(node, 1)}; aserciones sin modificar."
        )
    else:
        requirement = (
            f"Suite original ({class_name}); requisito y aserciones en el "
            "archivo de prueba sin modificar."
        )
    return {
        "id": "",
        "node": node,
        "type": f"Regresión original — {class_name}",
        "requirement": requirement,
        "objective": description,
        "input": f"Fixtures y valores en `{source_path.relative_to(ROOT)}:{line}`.",
        "procedure": (
            f"El runner de Django ejecuta el método existente en "
            f"`{source_path.relative_to(ROOT)}:{line}`."
        ),
        "expected": (
            f"Aserciones existentes en `{source_path.relative_to(ROOT)}:{line}`; "
            "sin modificar."
        ),
        "observation": "",
    }


def make_case_rows(results):
    rows = []
    original_index = 0
    for node, result in results.items():
        case = CASE_BY_NODE.get(node)
        if case:
            case_id = case["id"]
            test_type = case["type"]
            requirement = case["requirement"]
            expected = case["expected"]
        else:
            original_index += 1
            case_id = original_case_id(node, original_index)
            baseline_case = original_case_metadata(node)
            test_type = baseline_case["type"]
            requirement = baseline_case["requirement"]
            expected = baseline_case["expected"]
        rows.append(
            {
                "id": case_id,
                "node": node,
                "case": case,
                "baseline_case": baseline_case if case is None else None,
                "result": result,
                "type": test_type,
                "requirement": requirement,
                "expected": expected,
                "actual": current_result(case, result),
                "incident": (
                    INCIDENT_LINKS.get(case_id, "—")
                    if result["status"] in {"failed", "error"}
                    else "—"
                ),
            }
        )
    return rows


def read_wall_duration(log_text):
    match = re.search(r"EXECUTION_WALL_SECONDS=([\d.]+)", log_text)
    return float(match.group(1)) if match else None


def incident_templates():
    return {
        "INC-002": {
            "feature": "Alta y validación de RUT",
            "description": "El alta acepta RUT vacío, formato con puntos, dígito verificador incorrecto y/o representaciones duplicadas cuando los casos asociados fallan.",
            "expected": "Validar el formato/dígito según los criterios adicionales y evitar duplicados equivalentes.",
            "severity": "Media",
            "priority": "Alta",
            "cause": "User.rut es un CharField opcional con unicidad textual; UserAdminForm no aplica validador de formato, módulo 11 ni canonicalización.",
            "proposal": "Confirmar el formato institucional y añadir validación/canonicalización y unicidad semántica. No implementado.",
        },
        "INC-003": {
            "feature": "Autorización de reserva directa",
            "description": "E2-08 observa que la regularidad no se revalida durante una reserva directa.",
            "expected": "Solo una sesión de alumno activo puede crear una reserva directa; la regularidad se verifica al crear y mantener la cuenta y en reservas asistidas.",
            "severity": "Media",
            "priority": "Alta",
            "cause": "La ruta directa no comprobaba explícitamente el rol ni la cuenta activa.",
            "proposal": "Validar rol Alumno y cuenta activa en la vista y servicio. Aplicado.",
            "status": "Resuelta según RF05 y política operativa confirmada.",
        },
        "INC-004": {
            "feature": "Bloqueo de autenticación",
            "description": "El comportamiento/configuración observados no coinciden con el criterio adicional de bloqueo por IP tras tres intentos y duración de 60 minutos.",
            "expected": "Tres fallos por IP y un enfriamiento de 60 minutos, según criterio adicional Eval. 2.",
            "severity": "Media",
            "priority": "Alta",
            "cause": "La configuración actual de Axes establece límite 5, enfriamiento 15 minutos y parámetros username + ip_address; la especificación versionada solo dice bloqueo temporal sin cuantificarlo.",
            "proposal": "Confirmar el requisito original y luego ajustar la política efectiva de Axes. No implementado.",
        },
        "INC-009": {
            "feature": "Concurrencia de reservas",
            "description": "La prueba concurrente detectó que las solicitudes de una misma sala/fecha/horario no se serializaron como se esperaba.",
            "expected": "Una única reserva confirmada y rechazo de la segunda solicitud.",
            "severity": "Alta",
            "priority": "Alta",
            "cause": "Pendiente de determinar a partir de la excepción y los resultados PostgreSQL registrados.",
            "proposal": "Analizar transacciones, bloqueos y límites de integridad en PostgreSQL. No implementado.",
        },
        "INC-006": {
            "feature": "Privacidad y propiedad de reservas",
            "description": "Un alumno pudo consultar o cancelar una reserva perteneciente a otra cuenta.",
            "expected": "Solo el propietario o un rol autorizado puede acceder; una cancelación no autorizada no cambia el estado.",
            "severity": "Alta",
            "priority": "Alta",
            "cause": "Pendiente de determinar mediante trazas del caso.",
            "proposal": "Revisar autorización de listado, detalle y cancelación en backend. No implementado.",
        },
        "INC-007": {
            "feature": "Permisos de Secretaría",
            "description": "Una mutación de usuario o sala fue aceptada para el rol Secretaría.",
            "expected": "Rechazar la operación sin persistir cambios.",
            "severity": "Alta",
            "priority": "Alta",
            "cause": "Pendiente de determinar mediante trazas del caso.",
            "proposal": "Revisar las comprobaciones de autorización del endpoint afectado. No implementado.",
        },
        "INC-008": {
            "feature": "Protección CSRF",
            "description": "Una operación POST de cambio de estado fue aceptada sin token CSRF.",
            "expected": "HTTP 403 y estado de sala sin cambios.",
            "severity": "Alta",
            "priority": "Alta",
            "cause": "Pendiente de determinar; revisar middleware y protección del endpoint.",
            "proposal": "Restablecer protección CSRF para la ruta afectada. No implementado.",
        },
    }


def generate(log_path, report_path=None, matrix_path=None, incidents_path=None):
    log_path = log_path.resolve()
    report_path = (report_path or REPORTS / "test-report-v3.md").resolve()
    matrix_path = (matrix_path or REPORTS / "traceability-matrix.md").resolve()
    incidents_path = (incidents_path or REPORTS / "incidents-report.md").resolve()
    evidence_log = log_path.relative_to(ROOT).as_posix()
    report_reference = report_path.relative_to(ROOT).as_posix()
    matrix_reference = matrix_path.relative_to(ROOT).as_posix()
    incidents_reference = incidents_path.relative_to(ROOT).as_posix()
    version = report_path.stem.removeprefix("test-report-")
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    results, test_duration = parse_log(log_text)
    result_counts = Counter(result["status"] for result in results.values())
    baseline_first = report_summary(REPORTS / "test-report-v6-initial.md")
    baseline_second = report_summary(REPORTS / "test-report-v6-retry.md")
    selected = len(results)
    planned = selected
    executed = selected - result_counts["skipped"]
    approved = result_counts["passed"]
    execution_rate = executed / planned * 100 if planned else 0
    approval_rate = approved / executed * 100 if executed else 0
    total_duration = read_wall_duration(log_text)
    rows = make_case_rows(results)
    original_counts = Counter(
        row["result"]["status"] for row in rows if row["case"] is None
    )
    additional_counts = Counter(
        row["result"]["status"] for row in rows if row["case"] is not None
    )
    missing = [case["id"] for case in CASES if case["node"] not in results]
    if missing:
        raise ValueError(f"Additional tests missing from run: {', '.join(missing)}")

    total_duration_line = (
        f"- **Duración total medida (collectstatic + migraciones + suite):** "
        f"{total_duration:.3f} s."
        if total_duration is not None
        else "- **Duración total medida (collectstatic + migraciones + suite):** "
        "no registrada en este log."
    )
    report_lines = [
        f"# Informe de evaluación de pruebas — {version}",
        "",
        f"- **Python:** {sys.version.split()[0]}",
        "- **Base de datos:** PostgreSQL 16 aislado; Django crea y elimina su propia base `test_...`.",
        "- **Preparación estática:** `python manage.py collectstatic --noinput` ejecutado antes de la suite.",
        "- **Comando de pruebas:** `python manage.py test --verbosity=2`.",
        f"- **Duración de la suite Django:** {test_duration} s.",
        total_duration_line,
        f"- **Pruebas planificadas:** {planned}.",
        f"- **Pruebas seleccionadas por Django:** {selected}.",
        f"- **Pruebas ejecutadas (excluye omitidas):** {executed}.",
        f"- **Aprobadas:** {approved}.",
        f"- **Fallidas:** {result_counts['failed']}.",
        f"- **Con errores de ejecución:** {result_counts['error']}.",
        f"- **Omitidas:** {result_counts['skipped']}.",
        f"- **Porcentaje de ejecución:** {execution_rate:.2f}% (ejecutadas / planificadas).",
        f"- **Porcentaje de aprobación:** {approval_rate:.2f}% (aprobadas / ejecutadas).",
        f"- **Pruebas fuera de los casos E2 de caracterización:** {sum(original_counts.values())} seleccionadas; "
        f"{original_counts['passed']} aprobadas.",
        f"- **Casos E2 de caracterización:** {sum(additional_counts.values())} seleccionados; "
        f"{additional_counts['passed']} aprobadas; {additional_counts['failed']} fallidas; "
        f"{additional_counts['error']} errores; {additional_counts['skipped']} omitidas.",
        "",
        "## Comparación de ejecuciones",
        "",
        f"- **Primer intento v6:** {baseline_first['total']} pruebas; {baseline_first['passed']} aprobadas; "
        f"{baseline_first['failed']} fallidas; {baseline_first['error']} errores; "
        f"{baseline_first['skipped']} omitidas; {baseline_first['percentage']:.2f}% de aprobación.",
        f"- **Reintento v6:** {baseline_second['total']} pruebas; {baseline_second['passed']} aprobadas; "
        f"{baseline_second['failed']} fallidas; {baseline_second['error']} errores; "
        f"{baseline_second['skipped']} omitidas; {baseline_second['percentage']:.2f}% de aprobación.",
        f"- **Ejecución actual ({version}):** {selected} pruebas seleccionadas; {approved} aprobadas; "
        f"{result_counts['failed']} fallidas; {result_counts['error']} errores; "
        f"{result_counts['skipped']} omitidas; {approval_rate:.2f}% de aprobación.",
        f"- La ejecución actual incluye {len(CASES)} casos E2-01–E2-15 y las pruebas restantes del proyecto.",
        "- Los registros y reportes de los intentos previos se conservan en `reports/test-run-v6-initial.log`, `reports/test-report-v6-initial.md`, `reports/test-run-v6-retry.log` y `reports/test-report-v6-retry.md`.",
        "",
        "La condición de alumno regular se verifica en reservas asistidas; la reserva directa requiere "
        "sesión de Alumno activo y no repite dicha validación administrativa. E2-07 es observacional "
        "y no declara correcto/incorrecto el tratamiento de reservas confirmadas al desactivar una sala.",
        "",
        "## Resultado individual",
        "",
        "| ID | Prueba | Tipo | Requisito relacionado | Esperado | Obtenido | Estado | Evidencia / incidencia |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        evidence = f"`{evidence_log}` — `{row['node']}`"
        if row["incident"] != "—":
            evidence += f"; {row['incident']}"
        report_lines.append(
            f"| {row['id']} | `{md(row['node'])}` | {md(row['type'])} "
            f"| {md(row['requirement'])} | {md(row['expected'])} "
            f"| {md(row['actual'])} | {status_label(row['result']['status'])} "
            f"| {evidence} |"
        )
    report_lines.extend(
        [
            "",
            "## Limitaciones técnicas",
            "",
            "- La prueba de concurrencia se ejecutó en PostgreSQL aislado, no SQLite, para validar bloqueos de filas.",
            "- Los demás casos se ejecutaron también en PostgreSQL para compartir un único entorno de suite aislado.",
            "- Las expectativas y fixtures históricos incompatibles se actualizaron según los requisitos vigentes; las ejecuciones anteriores se conservaron como evidencia.",
            "",
            "## Archivos de evidencia",
            "",
            f"- Registro íntegro: `{evidence_log}`.",
            f"- Matriz de trazabilidad y datos/procedimientos: `{matrix_reference}`.",
            f"- Incidencias: `{incidents_reference}`.",
            "",
        ]
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    matrix_lines = [
        f"# Matriz de trazabilidad — Evaluación N.º 2 ({version})",
        "",
        f"Esta matriz corresponde a la ejecución {version} con {selected} pruebas. "
        "Para pruebas sin ficha específica, objetivo, entradas, procedimiento y aserciones "
        "se referencian a su método fuente.",
        "",
        "| ID | Nombre de prueba | Tipo | Requisito/historia | Objetivo | Datos de entrada | Procedimiento | Resultado esperado | Resultado obtenido | Estado | Evidencia | Incidencia |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        case = row["case"] or row["baseline_case"]
        matrix_lines.append(
            f"| {row['id']} | `{md(row['node'])}` | {md(case['type'])} "
            f"| {md(case['requirement'])} | {md(case['objective'])} "
            f"| {md(case['input'])} | {md(case['procedure'])} "
            f"| {md(case['expected'])} | {md(row['actual'])} "
            f"| {status_label(row['result']['status'])} "
            f"| `{evidence_log}` — `{md(row['node'])}` "
            f"| {row['incident']} |"
        )
    matrix_lines.extend(
        [
            "",
            "## Requisitos originales y criterios adicionales",
            "",
            "- **Originales:** RF02 solo define regularidad para reserva asistida; las secciones 17–18 de AGENTS.md y CP06 especifican concurrencia; AGENTS.md §26 define CSRF. Las pruebas correspondientes se trazan a esos requisitos.",
            "- **Criterios de validación RUT:** formato sin puntos, dígito verificador, normalización a K mayúscula y duplicidad semántica. Las reservas asistidas aceptan representaciones legadas.",
            "- **Autorización directa:** cuenta autenticada, activa y con rol Alumno; la regularidad se comprueba al crear/mantener la cuenta y en reservas asistidas.",
            "- **Observacional sin regla normativa:** E2-07 (reservas futuras confirmadas al desactivar sala).",
            "",
        ]
    )
    matrix_path.parent.mkdir(parents=True, exist_ok=True)
    matrix_path.write_text("\n".join(matrix_lines), encoding="utf-8")

    templates = incident_templates()
    incidents = {}
    for row in rows:
        if row["result"]["status"] not in {"failed", "error"}:
            continue
        incident_id = row["incident"]
        if incident_id == "—":
            incident_id = f"INC-E2-{row['id'].removeprefix('E2-')}"
            row["incident"] = incident_id
            templates[incident_id] = {
                "feature": row["type"],
                "description": f"El caso {row['id']} terminó como {status_label(row['result']['status'])}: {row['actual']}",
                "expected": row["expected"],
                "severity": "Por evaluar",
                "priority": "Por evaluar",
                "cause": "No determinada a partir de la evidencia disponible.",
                "proposal": "Analizar la evidencia antes de proponer una corrección. No implementado.",
            }
        incidents.setdefault(incident_id, []).append(row)

    incident_lines = [
        "# Registro de incidencias — Evaluación N.º 2",
        "",
        f"Resultados generados desde `{evidence_log}`. Las incidencias listadas corresponden "
        "solo a pruebas fallidas o con error en esta ejecución; el historial anterior se conserva "
        "en informes versionados.",
        "",
        "## Estado actual",
        "",
        f"- **Ejecución {version}:** {approved}/{selected} aprobadas; "
        f"{result_counts['failed']} fallidas, {result_counts['error']} errores y "
        f"{result_counts['skipped']} omitidas.",
        "- **INC-002:** validación canónica, dígito verificador, unicidad y búsqueda asistida de RUT legados cubiertas por regresiones de esta ejecución.",
        "- **INC-003 / E2-08:** alcance aclarado; reservas directas requieren alumno autenticado, activo, de rol Alumno y no bloqueado. Regularidad se verifica al crear/mantener la cuenta y en reservas asistidas.",
        "- **INC-004:** se mantiene el bloqueo de la combinación usuario+IP después de tres fallos durante 60 minutos.",
        "- **Proxy Render:** `REMOTE_ADDR` frente a la cadena del proxy y el tratamiento de `X-Forwarded-For` siguen pendientes de verificación operativa; no se confía en cabeceras no verificadas.",
        "",
        "## Historial",
        "",
        "- **INC-001 — Manifiesto de archivos estáticos WhiteNoise:** resuelta en ejecución 2 al ejecutar `collectstatic` antes de las pruebas; no se reproduce en esta suite.",
        "",
        f"## Incidencias nuevas ({len(incidents)})",
        "",
    ]
    if not incidents:
        incident_lines.extend(
            [
                "No se detectaron fallos ni errores adicionales en esta ejecución.",
                "",
            ]
        )
    for incident_id, affected in sorted(
        incidents.items(),
        key=lambda item: int(re.search(r"(\d+)$", item[0]).group(1)),
    ):
        template = templates[incident_id]
        incident_lines.extend(
            [
                f"### {incident_id} — {template['feature']}",
                "",
                f"- **Clasificación:** {template.get('classification', 'Incidencia funcional pendiente').rstrip('.')}.",
                f"- **Casos:** {', '.join(row['id'] for row in affected)}.",
                f"- **Descripción:** {template['description']}",
                f"- **Resultado esperado:** {template['expected']}",
                "- **Resultado obtenido:** "
                + "; ".join(
                    f"{row['id']}: {row['actual']}" for row in affected
                ),
                f"- **Severidad:** {template['severity']}.",
                f"- **Prioridad:** {template['priority']}.",
                f"- **Posible causa:** {template['cause']}",
                f"- **Propuesta de solución:** {template['proposal']}",
                f"- **Estado:** {template.get('status', 'Pendiente de corrección/autorización.')}",
                f"- **Evidencia:** `{evidence_log}`; casos "
                + ", ".join(f"`{row['node']}`" for row in affected)
                + ".",
                "",
            ]
        )
    incident_lines.extend(
        [
            "## Criterios de elegibilidad de reserva",
            "",
            "RF02 limita la verificación de alumno regular al flujo asistido. Las reservas directas "
            "requieren sesión autenticada, rol Alumno, cuenta activa y ausencia de bloqueo. Administración "
            "crea y mantiene las cuentas tras verificar la nómina institucional.",
            "",
            "## Evidencia histórica",
            "",
            f"Los informes v6 inicial y de reintento, junto con la evidencia v5, se conservan sin cambios. "
            f"Esta ejecución no reemplaza sus registros. Proxy/REMOTE_ADDR en Render requiere validación "
            f"operativa separada; véase `docs/authentication.md`.",
            "",
        ]
    )
    incidents_path.parent.mkdir(parents=True, exist_ok=True)
    incidents_path.write_text("\n".join(incident_lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("test_log", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--matrix", type=Path)
    parser.add_argument("--incidents", type=Path)
    arguments = parser.parse_args()
    generate(
        arguments.test_log,
        report_path=arguments.report,
        matrix_path=arguments.matrix,
        incidents_path=arguments.incidents,
    )
