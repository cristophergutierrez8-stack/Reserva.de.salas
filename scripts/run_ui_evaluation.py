#!/usr/bin/env python3
import argparse
import csv
import hashlib
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from collections import Counter
from datetime import date, datetime, timedelta
from importlib.metadata import version as package_version
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SCREENSHOTS = REPORTS / "screenshots"
SEED_SCRIPT = ROOT / "performance" / "seed_ui_data.py"
BOOTSTRAP_ASSETS = ROOT / "tests" / "ui_assets" / "bootstrap-5.3.2"
BOOTSTRAP_VERSION = "5.3.2"
BOOTSTRAP_CSS_URL = (
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css"
)
BOOTSTRAP_JS_URL = (
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"
)
BOOTSTRAP_ASSET_FILES = {
    BOOTSTRAP_CSS_URL: (
        BOOTSTRAP_ASSETS / "bootstrap.min.css",
        "text/css",
        "3017df4a76db5f01c2b99b603d88b03106df13bcfe18e67b7c13c2341d3a67df",
    ),
    BOOTSTRAP_JS_URL: (
        BOOTSTRAP_ASSETS / "bootstrap.bundle.min.js",
        "text/javascript",
        "82f64f62bb03c1bc1824b0f9c9e05f70dba33e146818e63cdf5c306c8cf3dedd",
    ),
}
BASE_URL = "http://127.0.0.1:8001"
PORT = 8001
UI_TEST_PASSWORD = "UiEvaluation!2026"
VIEWPORTS = {
    "desktop": (1920, 1080),
    "notebook": (1366, 768),
    "tablet": (768, 1024),
    "mobile": (390, 844),
}
CSV_FIELDS = [
    "case_id",
    "name",
    "test_type",
    "related_requirement",
    "objective",
    "test_data",
    "procedure",
    "role",
    "resolution",
    "expected",
    "obtained",
    "status",
    "duration_seconds",
    "evidence",
    "incident",
]
RESPONSIVE_CASES = [
    ("MENU", "Visualización y apertura del menú"),
    ("OVERLAP", "Ausencia de superposición y desbordamiento"),
    ("TEXT", "Legibilidad básica de textos"),
    ("FORMS-TABLES", "Visualización de formularios y tablas"),
    ("TABLE-CARDS", "Tablas en tarjetas sin desplazamiento horizontal"),
    ("BUTTONS", "Accesibilidad básica de controles"),
    ("NAVIGATION", "Navegación entre pantallas"),
    ("CONSISTENCY", "Consistencia de colores y tipografías"),
]
FUNCTIONAL_CASES = [
    ("UI-01", "Inicio y cierre de sesión", "Acceso al portal; ingresar usuario/clave y salir"),
    ("UI-02", "Panel principal del alumno", "Inicio autenticado con rol alumno"),
    ("UI-03", "Panel principal de Secretaría", "Inicio autenticado con rol Secretaría"),
    ("UI-04", "Panel principal del administrador", "Inicio autenticado con rol administrador"),
    ("UI-05", "Consulta de disponibilidad", "Consultar salas y filtro de fecha"),
    ("UI-06", "Creación de reserva directa", "Completar y enviar reserva como alumno"),
    ("UI-07", "Creación de reserva asistida", "Registrar reserva para alumno como Secretaría"),
    ("UI-08", "Cancelación de reserva", "Confirmar cancelación de reserva futura"),
    ("UI-09", "Historial de reservas", "Consultar reservas canceladas del alumno"),
    ("UI-10", "Administración de usuarios", "Crear una cuenta ficticia desde el panel admin"),
    ("UI-11", "Administración de salas", "Crear una sala ficticia desde el panel admin"),
    ("UI-12", "Gestión de inasistencias", "Registrar No-Show sobre una reserva ficticia pasada"),
    ("UI-13", "Reportes", "Consultar indicadores de reservas"),
    ("UI-14", "Auditoría", "Consultar acciones administrativas registradas"),
    ("UI-PASSWORD-01", "Validación de confirmación de contraseña", "Rechazar confirmación vacía o distinta"),
    ("UI-PASSWORD-02", "Visibilidad y vista móvil de contraseñas", "Alternar cada contraseña y revisar en móvil"),
]
RUT_REGRESSION_CASES = [
    ("UI-RUT-01", "Validación de RUT y mensajes"),
    ("UI-RUT-02", "Registro de alumno con RUT canónico"),
    ("UI-RUT-03", "Edición y normalización de RUT"),
    ("UI-RUT-04", "Búsqueda asistida de RUT legado"),
]
CASE_DETAILS = {
    "UI-AUTH-01": (
        "INC-004; RF01/CP02; bloqueo de autenticación actualizado",
        "Comprobar en navegador que el tercer fallo de la misma cuenta devuelve el mensaje de bloqueo de 60 minutos.",
        "Cuenta ficticia ui_student; tres contraseñas incorrectas desde 127.0.0.1.",
        "Enviar tres intentos erróneos en el formulario y verificar la página HTTP 429 con el mensaje temporal.",
    ),
    "UI-AUTH-02": (
        "INC-004; RF01/CP02; aislamiento por combinación cuenta/IP",
        "Comprobar que otros roles pueden iniciar sesión desde la misma IP después de bloquear una cuenta.",
        "Cuentas ficticias ui_student_assisted, ui_secretaria y ui_admin desde 127.0.0.1.",
        "Bloquear ui_student y después iniciar sesión como alumno, Secretaría y Administración desde el mismo navegador local.",
    ),
    "UI-01": (
        "Solicitud UI, pruebas de interfaz: inicio y cierre de sesión",
        "Comprobar el rechazo de credenciales incorrectas y el acceso/salida de un alumno.",
        "Cuenta ficticia ui_student; contraseña incorrecta y contraseña de prueba.",
        "Abrir login, enviar credenciales incorrectas, comprobar mensaje, iniciar sesión correctamente y cerrar sesión.",
    ),
    "UI-02": (
        "Solicitud UI, pruebas de interfaz: panel principal del alumno",
        "Verificar que el panel autenticado muestre bienvenida y rol Alumno.",
        "Cuenta ficticia ui_student.",
        "Iniciar sesión como alumno y revisar el contenido del panel.",
    ),
    "UI-03": (
        "Solicitud UI, pruebas de interfaz: panel principal de Secretaría",
        "Verificar que el panel autenticado muestre bienvenida y rol Secretaría.",
        "Cuenta ficticia ui_secretaria.",
        "Iniciar sesión como Secretaría y revisar el contenido del panel.",
    ),
    "UI-04": (
        "Solicitud UI, pruebas de interfaz: panel principal del administrador",
        "Verificar que el panel autenticado muestre bienvenida y rol Administrador.",
        "Cuenta ficticia ui_admin.",
        "Iniciar sesión como administrador y revisar el contenido del panel.",
    ),
    "UI-05": (
        "Solicitud UI, pruebas de interfaz: consulta de disponibilidad",
        "Comprobar filtros y presencia de salas ficticias en la consulta.",
        "Cuenta ui_student; salas ficticias; filtros de fecha y sala.",
        "Abrir disponibilidad y verificar título, filtros y una sala ficticia.",
    ),
    "UI-06": (
        "Solicitud UI, pruebas de interfaz: creación de reservas directas",
        "Comprobar validación requerida y crear una reserva futura como alumno.",
        "Cuenta ui_student; sala ficticia; fecha futura; horario 15:00–16:00; 1 asistente.",
        "Abrir formulario, probar fecha requerida, completar sala/fecha/horario/asistentes y enviar.",
    ),
    "UI-07": (
        "Solicitud UI, pruebas de interfaz: creación de reservas asistidas",
        "Comprobar que Secretaría pueda crear una reserva para el alumno ficticio.",
        "Cuenta ui_secretaria; beneficiario ficticio de RUT 12000001-2; sala y horario futuros.",
        "Abrir reserva asistida, identificar beneficiario, completar horario y enviar.",
    ),
    "UI-08": (
        "Solicitud UI, pruebas de interfaz: cancelación de reservas",
        "Comprobar el diálogo de confirmación y el estado cancelado.",
        "Reserva futura ficticia creada en UI-06.",
        "Abrir reservas del alumno, aceptar el diálogo de cancelación y revisar el estado.",
    ),
    "UI-09": (
        "Solicitud UI, pruebas de interfaz: historial de reservas",
        "Comprobar que el historial muestre la reserva cancelada.",
        "Cuenta ui_student; reserva cancelada en UI-08.",
        "Abrir el historial y comprobar la fila de la reserva y su estado.",
    ),
    "UI-10": (
        "Solicitud UI, pruebas de interfaz: administración de usuarios",
        "Crear y listar una cuenta de prueba desde el administrador.",
        "Cuenta ui_admin; usuario ficticio ui_extra y datos de prueba no personales.",
        "Abrir gestión de usuarios, crear la cuenta y revisar la lista y confirmación.",
    ),
    "UI-RUT-01": (
        "INC-002; validación adicional de RUT",
        "Comprobar texto de ayuda y mensajes para RUT vacío, formato incorrecto y dígito inválido.",
        "Administrador ficticio; entradas vacía, con puntos y con dígito verificador incorrecto.",
        "Enviar el formulario de alta de alumno con cada entrada inválida y comprobar el mensaje del servidor.",
    ),
    "UI-RUT-02": (
        "INC-002; validación adicional de RUT",
        "Registrar un alumno con RUT válido ingresado con k minúscula y verificar la forma canónica.",
        "Cuenta ui_rut_created; RUT 10000013-k.",
        "Crear el alumno y verificar que se guarde como 10000013-K.",
    ),
    "UI-RUT-03": (
        "INC-002; validación adicional de RUT",
        "Editar un alumno y verificar la normalización del RUT en el backend.",
        "Alumno ficticio ui_rut_created; RUT 12345678-5.",
        "Editar el RUT a través del panel administrativo y verificar el valor persistido canónico.",
    ),
    "UI-RUT-04": (
        "INC-002; validación adicional de RUT",
        "Comprobar que la reserva asistida encuentre un alumno legado con puntos.",
        "Alumno ficticio cuyo RUT almacenado está como 12.000.001-2; búsqueda 12000001-2.",
        "Enviar una reserva asistida con el formato canónico y verificar el alumno beneficiario.",
    ),
    "UI-11": (
        "Solicitud UI, pruebas de interfaz: administración de salas",
        "Crear y listar una sala ficticia desde el administrador.",
        "Cuenta ui_admin; sala ficticia UI-EXTRA con capacidad 16.",
        "Abrir gestión de salas, crear la sala y revisar la lista y confirmación.",
    ),
    "UI-12": (
        "Solicitud UI, pruebas de interfaz: gestión de inasistencias",
        "Registrar No-Show sobre una reserva ficticia pasada y verificar confirmación.",
        "Cuenta ui_secretaria; alumno ficticio NoShow Prueba y reserva pasada preparada.",
        "Abrir gestión No-Show, aceptar el diálogo de registro y revisar el aviso.",
    ),
    "UI-13": (
        "Solicitud UI, pruebas de interfaz: reportes",
        "Comprobar que los indicadores y tablas de reportes se rendericen.",
        "Cuenta ui_admin; datos sintéticos de reservas.",
        "Abrir Reportes y comprobar título y presencia de tablas.",
    ),
    "UI-14": (
        "Solicitud UI, pruebas de interfaz: auditoría",
        "Comprobar que auditoría muestre acciones administrativas generadas en la ejecución.",
        "Cuenta ui_admin; acciones de creación de usuario/sala y registro No-Show.",
        "Abrir Auditoría y buscar las tres acciones sintéticas esperadas.",
    ),
    "UI-PASSWORD-01": (
        "Solicitud de mejora; confirmación de contraseña",
        "Comprobar en el navegador que una confirmación vacía o distinta impida el envío.",
        "Administrador ficticio; contraseña y confirmación de prueba.",
        "Intentar enviar sin confirmación y después con valores distintos; verificar un único aviso.",
    ),
    "UI-PASSWORD-02": (
        "Solicitud de mejora; accesibilidad y diseño responsive",
        "Verificar controles de visibilidad independientes y formulario usable en móvil.",
        "Administrador ficticio; viewport de 390×844.",
        "Alternar cada control y comprobar tipos de entrada, nombres accesibles y ancho del documento.",
    ),
}
RESPONSIVE_DETAILS = {
    "MENU": (
        "Solicitud UI, adaptabilidad 2: visualización correcta de los menús",
        "Comprobar la visibilidad y operación del menú según el viewport.",
        "Viewport solicitado; sesión ficticia ui_student.",
        "Abrir el panel y comprobar el toggle/menú y el primer foco de teclado.",
    ),
    "OVERLAP": (
        "Solicitud UI, adaptabilidad 2: ausencia de superposición y scroll horizontal",
        "Buscar controles superpuestos y contenido principal fuera del viewport.",
        "Rutas evaluadas de alumno, Secretaría y administrador.",
        "Medir límites de controles, ancho del documento y relación entre navegación y contenido.",
    ),
    "TEXT": (
        "Solicitud UI, adaptabilidad 2: legibilidad de textos",
        "Inspeccionar tamaño base de fuente y encabezados visibles.",
        "Páginas de alumno, Secretaría y administrador.",
        "Medir estilos computados de texto en las páginas capturadas.",
    ),
    "FORMS-TABLES": (
        "Solicitud UI, adaptabilidad 2: formularios y tablas",
        "Comprobar la visualización de formularios de reserva y adaptación de tablas.",
        "Formularios directos/asistidos y páginas con tablas.",
        "Medir controles visibles y contenedores de tablas responsivas.",
    ),
    "TABLE-CARDS": (
        "Solicitud INACAP: tablas legibles en pantallas pequeñas",
        "Verificar que todas las columnas de cada tabla sean visibles sin desplazamiento horizontal en móvil.",
        "Páginas de reservas, usuarios, salas, No-Show, reportes y auditoría con datos ficticios.",
        "En viewport móvil, comprobar diseño de filas en tarjetas, rótulos por celda y ausencia de overflow en tabla/contenedor; en escritorio, conservar display de tabla.",
    ),
    "BUTTONS": (
        "Solicitud UI, adaptabilidad 2: accesibilidad de botones",
        "Comprobar nombres accesibles detectables y foco inicial de teclado visible.",
        "Controles visibles de las páginas evaluadas.",
        "Inspeccionar nombres de enlaces, botones y campos; usar Tab y verificar el foco visible.",
    ),
    "NAVIGATION": (
        "Solicitud UI, adaptabilidad 2: navegación entre pantallas",
        "Comprobar navegación desde el menú hacia Disponibilidad.",
        "Sesión ficticia ui_student; enlace Disponibilidad.",
        "Abrir menú cuando aplique, activar el enlace y verificar la ruta resultante.",
    ),
    "CONSISTENCY": (
        "Solicitud UI, adaptabilidad 2: consistencia visual",
        "Comparar colores y familias tipográficas entre pantallas.",
        "Páginas capturadas de los tres roles.",
        "Comparar estilos computados de navegación, texto y fondo.",
    ),
}
PAGE_METRICS = r"""
() => {
    const visible = (el) => {
        const style = getComputedStyle(el);
        const rect = el.getBoundingClientRect();
        return style.display !== "none" && style.visibility !== "hidden" &&
            Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
    };
    const nameOf = (el) => {
        const labelled = el.id && document.querySelector(`label[for="${el.id}"]`);
        return (el.getAttribute("aria-label") || el.getAttribute("title") ||
            el.innerText || (labelled && labelled.innerText) ||
            el.getAttribute("placeholder") || "").trim();
    };
    const allControls = [...document.querySelectorAll(
        'a[href], button, input:not([type="hidden"]), select, textarea'
    )];
    const controls = allControls.filter(visible);
    const tables = [...document.querySelectorAll("main table")].filter(visible);
    const tableLayouts = tables.map((table) => {
        const wrapper = table.closest(".table-responsive");
        const rows = [...table.querySelectorAll("tbody > tr")];
        const cells = [...table.querySelectorAll("tbody > tr > td")];
        return {
            hasMobileCardClass: table.classList.contains("table-cards-mobile"),
            display: getComputedStyle(table).display,
            rowsDisplayBlock: rows.length > 0 &&
                rows.every((row) => getComputedStyle(row).display === "block"),
            cellCount: cells.length,
            labeledCellCount: cells.filter((cell) => cell.dataset.label?.trim()).length,
            wrapperClientWidth: wrapper ? wrapper.clientWidth : 0,
            wrapperScrollWidth: wrapper ? wrapper.scrollWidth : 0,
            tableScrollWidth: table.scrollWidth,
        };
    });
    const main = document.querySelector("main");
    const nav = document.querySelector(".navbar-custom");
    const navRect = nav ? nav.getBoundingClientRect() : null;
    const mainRect = main ? main.getBoundingClientRect() : null;
    const navMainOverlap = Boolean(navRect && mainRect &&
        navRect.left < mainRect.right && navRect.right > mainRect.left &&
        navRect.top < mainRect.bottom && navRect.bottom > mainRect.top);
    const contentCandidates = [
        ...document.querySelectorAll("main h1, main h2, main h3, main input, main select, main button, main img")
    ].filter(visible);
    const overflowingElements = contentCandidates.filter((el) => {
        if (el.closest(".table-responsive")) return false;
        const rect = el.getBoundingClientRect();
        return rect.left < -1 || rect.right > window.innerWidth + 1;
    });
    let overlapCount = 0;
    const actionControls = controls.filter((el) =>
        el.matches("button, input, select, textarea, .btn")
    );
    for (let i = 0; i < actionControls.length; i += 1) {
        const a = actionControls[i].getBoundingClientRect();
        for (let j = i + 1; j < actionControls.length; j += 1) {
            const b = actionControls[j].getBoundingClientRect();
            const nested = actionControls[i].contains(actionControls[j]) ||
                actionControls[j].contains(actionControls[i]);
            if (!nested && a.left < b.right - 1 && a.right > b.left + 1 &&
                a.top < b.bottom - 1 && a.bottom > b.top + 1) overlapCount += 1;
        }
    }
    const bodyStyle = getComputedStyle(document.body);
    const brand = document.querySelector(".navbar-brand");
    const navStyle = nav ? getComputedStyle(nav) : null;
    const headings = [...document.querySelectorAll("main h1, main h2, main h3")]
        .filter(visible)
        .map((el) => parseFloat(getComputedStyle(el).fontSize));
    const unnamedControls = controls.filter((el) => !nameOf(el)).length;
    return {
        viewportWidth: window.innerWidth,
        documentWidth: document.documentElement.scrollWidth,
        bodyFontSize: parseFloat(bodyStyle.fontSize),
        smallestHeadingPx: headings.length ? Math.min(...headings) : null,
        visibleControlCount: controls.length,
        unnamedControlCount: unnamedControls,
        unnamedInteractiveControlCount: allControls.filter((el) => !nameOf(el)).length,
        visibleFormControls: [...document.querySelectorAll(
            "main input:not([type=hidden]), main select, main textarea"
        )].filter(visible).length,
        tableCount: tables.length,
        wrappedTableCount: tables.filter((table) => table.closest(".table-responsive")).length,
        tableLayouts,
        contentOverflowCount: overflowingElements.length,
        overflowingElements: overflowingElements.slice(0, 10).map((el) => ({
            tag: el.tagName,
            id: el.id,
            className: typeof el.className === "string" ? el.className : "",
            left: Math.round(el.getBoundingClientRect().left),
            right: Math.round(el.getBoundingClientRect().right),
        })),
        overlappingControlPairs: overlapCount,
        navMainOverlap,
        navBounds: navRect ? {
            left: Math.round(navRect.left),
            right: Math.round(navRect.right),
            top: Math.round(navRect.top),
            bottom: Math.round(navRect.bottom),
        } : null,
        mainBounds: mainRect ? {
            left: Math.round(mainRect.left),
            right: Math.round(mainRect.right),
            top: Math.round(mainRect.top),
            bottom: Math.round(mainRect.bottom),
        } : null,
        navbarBackground: navStyle ? navStyle.backgroundColor : "",
        bootstrapCssLoaded: getComputedStyle(document.body).boxSizing === "border-box",
        bootstrapVersion: window.bootstrap?.Alert?.VERSION || null,
        brandFont: brand ? getComputedStyle(brand).fontFamily : "",
        bodyFont: bodyStyle.fontFamily,
        bodyColor: bodyStyle.color,
        bodyBackground: bodyStyle.backgroundColor,
    };
}
"""


def write_log(log, message):
    log.write(f"{message}\n")
    log.flush()


def verify_bootstrap_asset_files():
    hashes = {}
    version_markers = {
        "bootstrap.min.css": f"Bootstrap  v{BOOTSTRAP_VERSION}",
        "bootstrap.bundle.min.js": f"Bootstrap v{BOOTSTRAP_VERSION}",
    }
    for path, _, expected_hash in BOOTSTRAP_ASSET_FILES.values():
        if not path.is_file():
            raise RuntimeError(f"Required official test asset is missing: {path}.")
        content = path.read_bytes()
        actual_hash = hashlib.sha256(content).hexdigest()
        if actual_hash != expected_hash:
            raise RuntimeError(f"Official test asset checksum mismatch: {path.name}.")
        marker = version_markers[path.name]
        if marker.encode("ascii") not in content[:512]:
            raise RuntimeError(f"Unexpected Bootstrap version banner in {path.name}.")
        hashes[path.name] = actual_hash
    return hashes


def install_bootstrap_interception(page, log):
    context = page.context
    asset_urls = set(BOOTSTRAP_ASSET_FILES)
    for url, (path, content_type, _) in BOOTSTRAP_ASSET_FILES.items():
        def fulfill(route, requested_url=url, local_path=path, media_type=content_type):
            write_log(
                log,
                f"INTERCEPT {requested_url} -> {local_path.relative_to(ROOT)} "
                f"({local_path.stat().st_size} bytes)",
            )
            route.fulfill(
                path=str(local_path),
                status=200,
                content_type=media_type,
            )

        context.route(url, fulfill)

    def record_response(response):
        if response.url in asset_urls:
            write_log(log, f"BOOTSTRAP_RESPONSE {response.status} {response.url}")

    context.on("response", record_response)

    def record_failed_request(request):
        if request.url in asset_urls:
            write_log(log, f"BOOTSTRAP_REQUEST_FAILED {request.url}: {request.failure}")
        elif request.url.startswith("https://"):
            write_log(log, f"EXTERNAL_REQUEST_FAILED {request.url}: {request.failure}")

    context.on("requestfailed", record_failed_request)


def verify_bootstrap_page(page, log):
    state = page.evaluate(
        """() => ({
            version: window.bootstrap?.Alert?.VERSION || null,
            cssBoxSizing: getComputedStyle(document.body).boxSizing,
            cssHrefLoaded: [...document.styleSheets].some((sheet) =>
                sheet.href === "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css"
            )
        })"""
    )
    if state["version"] != BOOTSTRAP_VERSION:
        raise AssertionError(
            f"Bootstrap JavaScript version was {state['version']!r}, "
            f"expected {BOOTSTRAP_VERSION}."
        )
    if state["cssBoxSizing"] != "border-box" or not state["cssHrefLoaded"]:
        raise AssertionError("Bootstrap CSS did not load from the intercepted test asset.")
    write_log(
        log,
        f"BOOTSTRAP_VERIFIED css=200 js=200 version={state['version']} "
        f"box-sizing={state['cssBoxSizing']}",
    )
    return state


def run_command(command, env, log, label, input_text=None):
    write_log(log, f"\n[{datetime.now().astimezone().isoformat()}] {label}")
    process = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
        timeout=120,
    )
    if process.stdout:
        log.write(process.stdout)
    if process.stderr:
        log.write(process.stderr)
    log.flush()
    if process.returncode:
        raise RuntimeError(f"{label} exited with status {process.returncode}.")


def check_port_available(port):
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError(f"Loopback port {port} is already occupied.")


def wait_for_server(server, log):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError("Gunicorn exited before becoming ready.")
        try:
            with urlopen(f"{BASE_URL}/login/", timeout=2) as response:
                if response.status == 200:
                    write_log(log, "Local Django health check: HTTP 200 on loopback.")
                    return
        except (OSError, TimeoutError):
            time.sleep(0.5)
    raise RuntimeError("Timed out waiting for the local Django server.")


def goto(page, path):
    response = page.goto(f"{BASE_URL}{path}", wait_until="domcontentloaded", timeout=25000)
    if response is None or response.status >= 400:
        status = response.status if response else "no response"
        raise AssertionError(f"{path} returned {status}.")
    return response


def login(page, username):
    goto(page, "/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(UI_TEST_PASSWORD)
    page.locator('#loginForm button[type="submit"]').click()
    page.wait_for_url(f"{BASE_URL}/dashboard/", timeout=15000)


def screenshot(page, device, name, run_stamp):
    folder = SCREENSHOTS / device
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{run_stamp}-{name}.png"
    page.screenshot(path=str(path), full_page=False, animations="disabled", timeout=20000)
    return path.relative_to(ROOT).as_posix()


def add_result(results, case_id, name, test_type, role, resolution, expected,
               obtained, status, duration, evidence="", incident=""):
    details = case_details_for(case_id)
    results.append(
        {
            "case_id": case_id,
            "name": name,
            "test_type": test_type,
            "related_requirement": details[0],
            "objective": details[1],
            "test_data": details[2],
            "procedure": details[3],
            "role": role,
            "resolution": resolution,
            "expected": expected,
            "obtained": obtained,
            "status": status,
            "duration_seconds": round(duration, 3),
            "evidence": evidence,
            "incident": incident,
        }
    )


def case_details_for(case_id):
    if case_id in CASE_DETAILS:
        return CASE_DETAILS[case_id]
    return next(
        (
            details
            for suffix, details in RESPONSIVE_DETAILS.items()
            if case_id.endswith(f"-{suffix}")
        ),
        ("Sin mapeo", "", "", ""),
    )


def run_ui_case(browser, log, results, case_id, name, role, expected, action,
                run_stamp):
    started = time.monotonic()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    install_bootstrap_interception(page, log)
    page.set_default_timeout(10000)
    page.set_default_navigation_timeout(20000)
    evidence = ""
    resolution = "1920x1080"
    try:
        obtained, evidence = action(page)
        viewport = page.evaluate(
            "() => ({width: window.innerWidth, height: window.innerHeight})"
        )
        resolution = f"{viewport['width']}x{viewport['height']}"
        verify_bootstrap_page(page, log)
        status = "Aprobada"
    except AssertionError as error:
        obtained = str(error)
        status = "Fallida"
    except Exception as error:
        obtained = f"{type(error).__name__}: {error}"
        status = "Error"
        write_log(log, traceback.format_exc())
    finally:
        page.close()
    add_result(
        results,
        case_id,
        name,
        "Regresión RUT" if case_id.startswith("UI-RUT-") else "Funcional",
        role,
        resolution,
        expected, obtained, status, time.monotonic() - started, evidence,
    )
    write_log(log, f"{case_id} {status}: {obtained}")


def capture_auth_lockout_evidence(browser, log, results, run_stamp):
    started = time.monotonic()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    install_bootstrap_interception(page, log)
    page.set_default_timeout(10000)
    evidence = ""
    try:
        goto(page, "/login/")
        for attempt in range(3):
            page.locator("#id_username").fill("ui_student")
            page.locator("#id_password").fill(f"IncorrectUiPassword{attempt}!")
            page.locator('#loginForm button[type="submit"]').click()
            if attempt < 2:
                page.get_by_text(
                    "Credenciales de inicio de sesión inválidas.",
                    exact=False,
                ).wait_for()
        page.get_by_role(
            "heading",
            name="Acceso bloqueado temporalmente",
        ).wait_for()
        evidence = screenshot(
            page,
            "desktop",
            "UI-AUTH-01-lockout-message",
            run_stamp,
        )
        obtained = "El tercer fallo mostró el mensaje de bloqueo HTTP 429 por 60 minutos."
        status = "Aprobada"
    except AssertionError as error:
        obtained = str(error)
        status = "Fallida"
    except Exception as error:
        obtained = f"{type(error).__name__}: {error}"
        status = "Error"
        write_log(log, traceback.format_exc())
    finally:
        page.close()
    add_result(
        results,
        "UI-AUTH-01",
        "Mensaje visual de bloqueo temporal",
        "Autenticación",
        "Alumno",
        "1920x1080",
        "Tras tres fallos consecutivos, mostrar un mensaje claro y una espera de 60 minutos.",
        obtained,
        status,
        time.monotonic() - started,
        evidence,
    )
    write_log(log, f"UI-AUTH-01 {status}: {obtained}")

    started = time.monotonic()
    screenshots = []
    obtained = ""
    status = "Aprobada"
    role_users = (
        ("ui_student_assisted", "Alumno"),
        ("ui_secretaria", "Secretaría"),
        ("ui_admin", "Administración"),
    )
    try:
        for username, role in role_users:
            role_page = browser.new_page(viewport={"width": 1920, "height": 1080})
            install_bootstrap_interception(role_page, log)
            role_page.set_default_timeout(10000)
            try:
                login(role_page, username)
                body = role_page.locator("body").inner_text()
                if "Bienvenido(a)" not in body:
                    raise AssertionError(f"{role} welcome message was missing.")
                screenshots.append(
                    screenshot(
                        role_page,
                        "desktop",
                        f"UI-AUTH-02-{username}-same-ip",
                        run_stamp,
                    )
                )
            finally:
                role_page.close()
        obtained = (
            "Alumno, Secretaría y Administración iniciaron sesión desde REMOTE_ADDR "
            "127.0.0.1 después del bloqueo de otra cuenta."
        )
    except AssertionError as error:
        obtained = str(error)
        status = "Fallida"
    except Exception as error:
        obtained = f"{type(error).__name__}: {error}"
        status = "Error"
        write_log(log, traceback.format_exc())
    add_result(
        results,
        "UI-AUTH-02",
        "Otros roles inician sesión desde la misma IP",
        "Autenticación",
        "Alumno, Secretaría y Administración",
        "1920x1080",
        "Otras cuentas válidas de la IP compartida no quedan bloqueadas.",
        obtained,
        status,
        time.monotonic() - started,
        "; ".join(screenshots),
    )
    write_log(log, f"UI-AUTH-02 {status}: {obtained}")


def select_room(page, option_index):
    select = page.locator("#id_room")
    options = select.locator("option")
    if options.count() <= option_index:
        raise AssertionError(f"Expected room option index {option_index}; found {options.count()}.")
    value = options.nth(option_index).get_attribute("value")
    if not value:
        raise AssertionError(f"Room option {option_index} has no value.")
    select.select_option(value=value)


def functional_actions(run_stamp):
    def ui01(page):
        goto(page, "/login/")
        evidence = screenshot(page, "desktop", "UI-01-login", run_stamp)
        page.locator("#id_username").fill("ui_student")
        page.locator("#id_password").fill("Incorrect!123")
        page.locator('#loginForm button[type="submit"]').click()
        if "Credenciales de inicio de sesión inválidas." not in page.locator("body").inner_text():
            raise AssertionError("Invalid-credential feedback was not shown.")
        page.locator("#id_username").fill("ui_student")
        page.locator("#id_password").fill(UI_TEST_PASSWORD)
        page.locator('#loginForm button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/dashboard/", timeout=15000)
        page.locator('form[action="/logout/"] button').click()
        page.wait_for_url(f"{BASE_URL}/login/", timeout=15000)
        return "Invalid login message appeared; valid student login and logout returned to the login page.", evidence

    def dashboard(username, expected_role, case_name):
        def action(page):
            login(page, username)
            body = page.locator("body").inner_text()
            if expected_role not in body or "Bienvenido(a)" not in body:
                raise AssertionError(f"Expected dashboard for {expected_role}; page text did not match.")
            evidence = screenshot(page, "desktop", case_name, run_stamp)
            return f"Dashboard rendered with role {expected_role} and welcome heading.", evidence
        return action

    def availability(page):
        login(page, "ui_student")
        goto(page, "/disponibilidad/")
        if "Consulta de Disponibilidad de Salas" not in page.locator("main").inner_text():
            raise AssertionError("Availability heading was not rendered.")
        if page.locator("#id_date").count() != 1 or page.locator("#id_room_id").count() != 1:
            raise AssertionError("Date or room filter was missing.")
        if page.get_by_text("Sala de Pruebas UI 01", exact=False).count() == 0:
            raise AssertionError("Fictitious room did not appear in availability results.")
        evidence = screenshot(page, "desktop", "UI-05-availability", run_stamp)
        return "Availability heading, date/room filters, and fictitious room were visible.", evidence

    def direct_reservation(page):
        login(page, "ui_student")
        goto(page, "/reservas/nueva/")
        if not page.locator("#id_date").evaluate("(el) => el.required && el.validity.valueMissing"):
            raise AssertionError("Blank required date did not expose native form validation.")
        select_room(page, 1)
        booking_date = (date.today() + timedelta(days=5)).isoformat()
        page.locator("#id_date").fill(booking_date)
        page.locator("#id_start_time").fill("15:00")
        page.locator("#id_end_time").fill("16:00")
        page.locator("#id_attendees_count").fill("1")
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/reservas/mis-reservas/", timeout=15000)
        body = page.locator("body").inner_text()
        if "creada exitosamente" not in body:
            raise AssertionError("No booking success message appeared.")
        if "Sala de Pruebas UI 01" not in body:
            raise AssertionError("Created reservation was not listed.")
        evidence = screenshot(page, "desktop", "UI-06-direct-reservation-created", run_stamp)
        return f"Booking for {booking_date} was created; required-date validation was present.", evidence

    def assisted_reservation(page):
        login(page, "ui_secretaria")
        goto(page, "/reservas/asistida/")
        page.locator("#id_rut").fill("12000001-2")
        select_room(page, 2)
        booking_date = (date.today() + timedelta(days=6)).isoformat()
        page.locator("#id_date").fill(booking_date)
        page.locator("#id_start_time").fill("10:00")
        page.locator("#id_end_time").fill("11:00")
        page.locator("#id_attendees_count").fill("1")
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/reservas/mis-reservas/", timeout=15000)
        body = page.locator("body").inner_text()
        if "creada exitosamente" not in body or "Beneficiario Prueba" not in body:
            raise AssertionError("Assisted reservation confirmation or beneficiary was missing.")
        evidence = screenshot(page, "desktop", "UI-07-assisted-reservation-created", run_stamp)
        return f"Secretary created a reservation for the fictitious beneficiary on {booking_date}.", evidence

    def cancel_reservation(page):
        login(page, "ui_student")
        goto(page, "/reservas/mis-reservas/")
        row = page.locator("tbody tr").filter(has_text="Sala de Pruebas UI 01").first
        if row.count() == 0:
            raise AssertionError("No direct reservation row was available to cancel.")
        page.once("dialog", lambda dialog: dialog.accept())
        row.locator('form[action*="/cancelar/"] button').click()
        page.wait_for_url(f"{BASE_URL}/reservas/mis-reservas/", timeout=15000)
        if "fue cancelada correctamente" not in page.locator("body").inner_text():
            raise AssertionError("Cancellation confirmation message was missing.")
        cancelled_row = page.locator("tbody tr").filter(has_text="Sala de Pruebas UI 01").first
        if "Cancelada" not in cancelled_row.inner_text():
            raise AssertionError("Reservation row did not display its cancelled status.")
        evidence = screenshot(page, "desktop", "UI-08-cancelled-reservation", run_stamp)
        return "Confirmation dialog was accepted; reservation now displays Cancelada.", evidence

    def history(page):
        login(page, "ui_student")
        goto(page, "/reservas/mis-reservas/")
        text = page.locator("main").inner_text()
        if "Mis Reservas e Historial" not in text or "Sala de Pruebas UI 01" not in text:
            raise AssertionError("Student reservation history or cancelled entry was missing.")
        if "Cancelada" not in text:
            raise AssertionError("Cancelled reservation was not retained in history.")
        evidence = screenshot(page, "desktop", "UI-09-reservation-history", run_stamp)
        return "Student history included the cancelled fictitious reservation.", evidence

    def create_user(page):
        login(page, "ui_admin")
        goto(page, "/usuarios/")
        page.get_by_role("link", name="Crear Nuevo Usuario").click()
        page.wait_for_url(f"{BASE_URL}/usuarios/nuevo/", timeout=10000)
        page.locator("#id_username").fill("ui_extra")
        page.locator("#id_rut").fill("12000003-9")
        page.locator("#id_first_name").fill("Cuenta")
        page.locator("#id_last_name").fill("Ficticia")
        page.locator("#id_email").fill("ui_extra@example.invalid")
        page.locator("#id_role").select_option(value="ALUMNO")
        page.locator("#id_password").fill("Vx9!Qz2mNp7K")
        page.locator("#id_password_confirmation").fill("Vx9!Qz2mNp7K")
        page.locator("#id_is_regular_student").check()
        page.locator("#id_is_active").check()
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/usuarios/", timeout=15000)
        if "ui_extra" not in page.locator("main").inner_text():
            raise AssertionError("Created fictitious user did not appear in the user list.")
        if "creado exitosamente" not in page.locator("body").inner_text():
            raise AssertionError("User creation confirmation message was missing.")
        evidence = screenshot(page, "desktop", "UI-10-user-management", run_stamp)
        return "Admin created and listed the fictitious ui_extra account with a success message.", evidence

    def password_confirmation_validation(page):
        login(page, "ui_admin")
        goto(page, "/usuarios/nuevo/")
        page.locator("#id_username").fill("ui_password_confirmation_invalid")
        page.locator("#id_password").fill("Vx9!Qz2mNp7K")
        confirmation = page.locator("#id_password_confirmation")
        if not confirmation.evaluate("(input) => input.required"):
            raise AssertionError("Password confirmation was not required by the browser.")
        page.locator('main form button[type="submit"]').click()
        if page.url != f"{BASE_URL}/usuarios/nuevo/":
            raise AssertionError("The form submitted without password confirmation.")

        confirmation.fill("DifferentPassword2026!")
        error = page.locator("#password-confirmation-error")
        if error.inner_text() != "Las contraseñas no coinciden.":
            raise AssertionError("A clear mismatch warning was not displayed.")
        if (
            error.get_attribute("role") != "alert"
            or confirmation.get_attribute("aria-invalid") != "true"
        ):
            raise AssertionError("The mismatch warning was not exposed accessibly.")
        evidence = screenshot(
            page,
            "desktop",
            "UI-PASSWORD-01-confirmation-mismatch",
            run_stamp,
        )
        page.locator('main form button[type="submit"]').click()
        if page.url != f"{BASE_URL}/usuarios/nuevo/":
            raise AssertionError("The form submitted mismatched passwords.")
        if error.inner_text().count("Las contraseñas no coinciden.") != 1:
            raise AssertionError("The mismatch warning was duplicated or missing.")
        return "Empty confirmation was blocked and mismatched values stayed on the form with one warning.", evidence

    def password_visibility_mobile(page):
        page.set_viewport_size({"width": 390, "height": 844})
        login(page, "ui_admin")
        goto(page, "/usuarios/nuevo/")
        password_toggle = page.get_by_role(
            "button",
            name="Mostrar contraseña",
            exact=True,
        )
        confirmation_toggle = page.get_by_role(
            "button",
            name="Mostrar confirmación de contraseña",
            exact=True,
        )
        if password_toggle.count() != 1 or confirmation_toggle.count() != 1:
            raise AssertionError("Password visibility controls did not have unique accessible names.")
        if not password_toggle.locator("[data-eye-icon]").is_visible():
            raise AssertionError("The password visibility icon was not visible.")

        password_toggle.click()
        if page.locator("#id_password").get_attribute("type") != "text":
            raise AssertionError("The password visibility control did not reveal its field.")
        if not page.locator(
            '[data-password-toggle="id_password"] [data-eye-slash-icon]'
        ).is_visible():
            raise AssertionError("The revealed password icon state was not displayed.")
        if page.locator('[data-password-toggle="id_password"]').get_attribute(
            "aria-pressed"
        ) != "true":
            raise AssertionError("The password visibility state was not announced.")
        if page.locator("#id_password_confirmation").get_attribute("type") != "password":
            raise AssertionError("Revealing the password also revealed its confirmation.")

        confirmation_toggle.click()
        if page.locator("#id_password_confirmation").get_attribute("type") != "text":
            raise AssertionError("The confirmation visibility control did not reveal its field.")
        if not page.locator(
            '[data-password-toggle="id_password_confirmation"] [data-eye-slash-icon]'
        ).is_visible():
            raise AssertionError("The revealed confirmation icon state was not displayed.")
        if page.locator(
            '[data-password-toggle="id_password_confirmation"]'
        ).get_attribute("aria-pressed") != "true":
            raise AssertionError("The confirmation visibility state was not announced.")
        if page.locator("#id_password").get_attribute("type") != "text":
            raise AssertionError("Revealing the confirmation changed the password visibility.")

        password_toggle = page.get_by_role(
            "button",
            name="Ocultar contraseña",
            exact=True,
        )
        password_toggle.click()
        if page.locator("#id_password").get_attribute("type") != "password":
            raise AssertionError("The password visibility control did not hide its field.")
        if not page.locator(
            '[data-password-toggle="id_password"] [data-eye-icon]'
        ).is_visible():
            raise AssertionError("The hidden password icon state was not displayed.")
        if page.locator("#id_password_confirmation").get_attribute("type") != "text":
            raise AssertionError("Hiding the password also hid its confirmation.")

        dimensions = page.evaluate(
            "() => ({viewport: window.innerWidth, document: document.documentElement.scrollWidth})"
        )
        if dimensions["document"] > dimensions["viewport"]:
            raise AssertionError(f"Mobile form overflows horizontally: {dimensions!r}.")
        evidence = screenshot(
            page,
            "mobile",
            "UI-PASSWORD-02-visibility-mobile",
            run_stamp,
        )
        return "Visibility controls toggled independently; mobile document had no horizontal overflow.", evidence

    def create_room(page):
        login(page, "ui_admin")
        goto(page, "/salas/")
        page.get_by_role("link", name="Crear Nueva Sala").click()
        page.wait_for_url(f"{BASE_URL}/salas/nueva/", timeout=10000)
        page.locator("#id_name").fill("Sala UI Extra")
        page.locator("#id_code").fill("UI-EXTRA")
        page.locator("#id_capacity").fill("16")
        page.locator("#id_description").fill("Sala ficticia creada durante evaluación UI.")
        page.locator("#id_is_active").check()
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/salas/", timeout=15000)
        body = page.locator("main").inner_text()
        if "UI-EXTRA" not in body or "Sala UI Extra" not in body:
            raise AssertionError("Created fictitious room did not appear in room administration.")
        if "fue creada exitosamente" not in page.locator("body").inner_text():
            raise AssertionError("Room creation confirmation message was missing.")
        evidence = screenshot(page, "desktop", "UI-11-room-management", run_stamp)
        return "Admin created and listed the fictitious UI-EXTRA room.", evidence

    def noshow(page):
        login(page, "ui_secretaria")
        goto(page, "/noshow/")
        if "NoShow Prueba" not in page.locator("main").inner_text():
            raise AssertionError("Seeded past reservation was not listed for No-Show.")
        row = page.locator("tbody tr").filter(has_text="NoShow Prueba").first
        if row.count() == 0:
            raise AssertionError("No-Show row for fictitious student was missing.")
        page.once("dialog", lambda dialog: dialog.accept())
        row.get_by_role("button", name="Registrar No-Show").click()
        page.wait_for_url(f"{BASE_URL}/noshow/", timeout=15000)
        if "Se registró el No-Show" not in page.locator("body").inner_text():
            raise AssertionError("No-Show confirmation message was missing.")
        evidence = screenshot(page, "desktop", "UI-12-noshow-management", run_stamp)
        return "Secretary confirmed No-Show for the seeded past booking; confirmation message appeared.", evidence

    def reports(page):
        login(page, "ui_admin")
        goto(page, "/reportes/")
        if "Reportes e Indicadores" not in page.locator("main").inner_text():
            raise AssertionError("Report indicators heading was missing.")
        if page.locator("main table").count() == 0:
            raise AssertionError("Report tables were not rendered.")
        evidence = screenshot(page, "desktop", "UI-13-reports", run_stamp)
        return "Reports page displayed reservation indicators and tables.", evidence

    def audit(page):
        login(page, "ui_admin")
        goto(page, "/auditoria/")
        text = page.locator("main").inner_text()
        for action in ("Usuario Creado", "Sala Creada", "Registro No-Show"):
            if action not in text:
                raise AssertionError(f"Audit action {action!r} was not found.")
        evidence = screenshot(page, "desktop", "UI-14-audit", run_stamp)
        return "Audit page displayed the user, room, and No-Show actions from this run.", evidence

    return [
        ("UI-01", "Inicio y cierre de sesión", "Alumno", "Validar error de credenciales, iniciar sesión y volver a pantalla de acceso.", ui01),
        ("UI-02", "Panel principal del alumno", "Alumno", "Mostrar bienvenida y rol Alumno.", dashboard("ui_student", "Alumno", "UI-02-student-dashboard")),
        ("UI-03", "Panel principal de Secretaría", "Secretaría", "Mostrar bienvenida y rol Secretaría.", dashboard("ui_secretaria", "Secretaría", "UI-03-secretary-dashboard")),
        ("UI-04", "Panel principal del administrador", "Administrador", "Mostrar bienvenida y rol Administrador.", dashboard("ui_admin", "Administrador", "UI-04-admin-dashboard")),
        ("UI-05", "Consulta de disponibilidad", "Alumno", "Mostrar filtro de fecha, filtro de sala y salas ficticias.", availability),
        ("UI-06", "Creación de reserva directa", "Alumno", "Crear una reserva futura, confirmar el mensaje y validar campo requerido.", direct_reservation),
        ("UI-07", "Creación de reserva asistida", "Secretaría", "Crear reserva para alumno regular ficticio y mostrar confirmación.", assisted_reservation),
        ("UI-08", "Cancelación de reservas", "Alumno", "Aceptar confirmación y ver estado Cancelada.", cancel_reservation),
        ("UI-09", "Historial de reservas", "Alumno", "Mostrar reserva cancelada en historial.", history),
        ("UI-10", "Administración de usuarios", "Administrador", "Crear y listar una cuenta ficticia.", create_user),
        ("UI-11", "Administración de salas", "Administrador", "Crear y listar una sala ficticia.", create_room),
        ("UI-12", "Gestión de inasistencias", "Secretaría", "Registrar No-Show y mostrar confirmación.", noshow),
        ("UI-13", "Reportes", "Administrador", "Mostrar indicadores y tablas de reportes.", reports),
        ("UI-14", "Auditoría", "Administrador", "Mostrar acciones administrativas recientes.", audit),
        ("UI-PASSWORD-01", "Confirmación de contraseña", "Administrador", "Bloquear confirmación vacía o distinta y mostrar un aviso único.", password_confirmation_validation),
        ("UI-PASSWORD-02", "Controles de contraseña en móvil", "Administrador", "Alternar campos independientemente sin desbordamiento en móvil.", password_visibility_mobile),
    ]


def rut_regression_actions(run_stamp):
    def populate_user_form(page, username):
        page.locator("#id_username").fill(username)
        page.locator("#id_first_name").fill("Alumno")
        page.locator("#id_last_name").fill("RUT")
        page.locator("#id_email").fill(f"{username}@example.invalid")
        page.locator("#id_role").select_option(value="ALUMNO")
        page.locator("#id_password").fill("Vx9!Qz2mNp7K")
        page.locator("#id_password_confirmation").fill("Vx9!Qz2mNp7K")
        page.locator("#id_is_regular_student").check()
        page.locator("#id_is_active").check()

    def base_form(page, username):
        login(page, "ui_admin")
        goto(page, "/usuarios/nuevo/")
        populate_user_form(page, username)

    def validation_messages(page):
        hint = "Ingrese el RUT sin puntos y con guion. Ejemplo: 12345678-5"
        login(page, "ui_admin")
        goto(page, "/usuarios/nuevo/")
        if hint not in page.locator("main").inner_text():
            raise AssertionError("The required RUT format hint was missing.")
        expected_errors = [
            ("", "El RUT es obligatorio para alumnos."),
            ("12.345.678-5", "Formato de RUT inválido."),
            ("12345678-4", "El dígito verificador del RUT no es válido."),
            ("1234567X-5", "Formato de RUT inválido."),
        ]
        observed = []
        for index, (rut, expected) in enumerate(expected_errors):
            if index:
                goto(page, "/usuarios/nuevo/")
            populate_user_form(page, f"ui_rut_invalid_{index}")
            page.locator("#id_rut").fill(rut)
            page.locator('main form button[type="submit"]').click()
            body = page.locator("main").inner_text()
            if expected not in body:
                raise AssertionError(
                    f"Expected RUT error {expected!r} for {rut!r}; observed page text: {body!r}."
                )
            observed.append(f"{rut or '<vacío>'}: {expected}")
        evidence = screenshot(page, "desktop", "UI-RUT-01-validation-errors", run_stamp)
        return "Formato de ayuda presente; " + "; ".join(observed), evidence

    def register_lowercase_k(page):
        base_form(page, "ui_rut_created")
        page.locator("#id_rut").fill("10000013-k")
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/usuarios/", timeout=15000)
        row = page.locator("tbody tr").filter(has_text="ui_rut_created")
        if "10000013-K" not in row.inner_text():
            raise AssertionError("Registered student RUT was not normalized to uppercase K.")
        evidence = screenshot(page, "desktop", "UI-RUT-02-student-created", run_stamp)
        return "Alumno registrado; el RUT ingresado como 10000013-k se guardó como 10000013-K.", evidence

    def edit_student(page):
        login(page, "ui_admin")
        goto(page, "/usuarios/")
        row = page.locator("tbody tr").filter(has_text="ui_rut_created")
        row.get_by_role("link", name="Editar").click()
        page.wait_for_url(re.compile(rf"{BASE_URL}/usuarios/\d+/editar/"), timeout=10000)
        page.locator("#id_rut").fill("12345678-5")
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/usuarios/", timeout=15000)
        row = page.locator("tbody tr").filter(has_text="ui_rut_created")
        if "12345678-5" not in row.inner_text():
            raise AssertionError("Edited student RUT was not saved.")
        evidence = screenshot(page, "desktop", "UI-RUT-03-student-edited", run_stamp)
        return "Alumno editado; se guardó el RUT válido actualizado 12345678-5.", evidence

    def assisted_legacy_lookup(page):
        login(page, "ui_secretaria")
        goto(page, "/reservas/asistida/")
        page.locator("#id_rut").fill("12000001-2")
        select_room(page, 2)
        booking_date = (date.today() + timedelta(days=8)).isoformat()
        page.locator("#id_date").fill(booking_date)
        page.locator("#id_start_time").fill("12:00")
        page.locator("#id_end_time").fill("13:00")
        page.locator("#id_attendees_count").fill("1")
        page.locator('main form button[type="submit"]').click()
        page.wait_for_url(f"{BASE_URL}/reservas/mis-reservas/", timeout=15000)
        body = page.locator("main").inner_text()
        if "Beneficiario Prueba" not in body:
            raise AssertionError("Canonical RUT did not find the legacy dotted student.")
        evidence = screenshot(page, "desktop", "UI-RUT-04-assisted-legacy-lookup", run_stamp)
        return (
            f"RUT canónico encontró al alumno con formato legado y creó la reserva para {booking_date}.",
            evidence,
        )

    return [
        ("UI-RUT-01", "Validación de RUT y mensajes", "Administrador", "Mostrar instrucciones y errores específicos del RUT.", validation_messages),
        ("UI-RUT-02", "Registro de alumno con RUT canónico", "Administrador", "Guardar un alumno con RUT canónico y K mayúscula.", register_lowercase_k),
        ("UI-RUT-03", "Edición y normalización de RUT", "Administrador", "Editar un alumno y persistir un RUT válido.", edit_student),
        ("UI-RUT-04", "Búsqueda asistida de RUT legado", "Secretaría", "Encontrar por RUT canónico un registro legado con puntos.", assisted_legacy_lookup),
    ]


def capture_responsive(browser, log, results, run_stamp):
    page_specs = {
        "Alumno": [
            ("RSP-student-dashboard", "/dashboard/"),
            ("RSP-availability", "/disponibilidad/"),
            ("RSP-direct-reservation-form", "/reservas/nueva/"),
            ("RSP-reservation-history", "/reservas/mis-reservas/"),
        ],
        "Secretaría": [
            ("RSP-secretary-dashboard", "/dashboard/"),
            ("RSP-assisted-reservation-form", "/reservas/asistida/"),
            ("RSP-noshow-management", "/noshow/"),
        ],
        "Administrador": [
            ("RSP-admin-dashboard", "/dashboard/"),
            ("RSP-user-management", "/usuarios/"),
            ("RSP-room-management", "/salas/"),
            ("RSP-reports", "/reportes/"),
            ("RSP-audit", "/auditoria/"),
        ],
    }
    account_for_role = {
        "Alumno": "ui_student",
        "Secretaría": "ui_secretaria",
        "Administrador": "ui_admin",
    }
    samples_by_device = {}

    for device, (width, height) in VIEWPORTS.items():
        device_samples = []
        folder = SCREENSHOTS / device
        folder.mkdir(parents=True, exist_ok=True)
        page = browser.new_page(viewport={"width": width, "height": height})
        install_bootstrap_interception(page, log)
        page.set_default_timeout(10000)
        page.set_default_navigation_timeout(20000)
        menu_started = time.monotonic()
        keyboard_focus_ok = False
        try:
            goto(page, "/login/")
            login_evidence = screenshot(page, device, "UI-01-login", run_stamp)

            login(page, "ui_student")
            goto(page, "/dashboard/")
            verify_bootstrap_page(page, log)
            page.keyboard.press("Tab")
            keyboard_focus_ok = page.evaluate(
                """() => {
                    const el = document.activeElement;
                    const rect = el.getBoundingClientRect();
                    return el !== document.body && rect.width > 0 && rect.height > 0;
                }"""
            )
            if not keyboard_focus_ok:
                raise AssertionError("Tab did not focus a visible control.")
            toggler = page.locator(".navbar-toggler")
            bootstrap_css_loaded = page.evaluate(
                "() => getComputedStyle(document.body).boxSizing === 'border-box'"
            )
            bootstrap_js_loaded = page.evaluate(
                "() => typeof window.bootstrap !== 'undefined'"
            )
            missing_assets = []
            if not bootstrap_css_loaded:
                missing_assets.append("Bootstrap CSS no cargó")
            if width <= 1199 and not bootstrap_js_loaded:
                missing_assets.append("Bootstrap JS no cargó")
            if missing_assets:
                limitation = (
                    "Omitida: "
                    + " y ".join(missing_assets)
                    + " porque el entorno no resuelve cdn.jsdelivr.net."
                )
                evidence = screenshot(page, device, "RSP-navigation-limitation", run_stamp)
                for suffix, name, expected in (
                    (
                        "MENU",
                        "Visualización y apertura del menú",
                        "Abrir el menú colapsado con el control de navegación.",
                    ),
                    (
                        "NAVIGATION",
                        "Navegación entre pantallas",
                        "Abrir el menú y navegar a Disponibilidad.",
                    ),
                ):
                    add_result(
                        results,
                        f"RSP-{device}-{suffix}",
                        name,
                        "Responsive",
                        "Alumno",
                        f"{width}x{height}",
                        expected,
                        limitation,
                        "Omitida",
                        time.monotonic() - menu_started,
                        f"{login_evidence}; {evidence}",
                        "LIM-UI-CDN",
                    )
                write_log(log, f"RSP-{device} MENU/NAVIGATION omitted: {limitation}")
            else:
                if width <= 1199:
                    if not toggler.is_visible():
                        raise AssertionError("Responsive navigation toggle was not visible.")
                    toggler.click()
                    page.wait_for_function(
                        "() => document.querySelector('#navbarMain').classList.contains('show')",
                        timeout=5000,
                    )
                    screenshot(page, device, "RSP-navigation-open", run_stamp)
                elif not page.locator(".navbar-nav a[href='/disponibilidad/']").is_visible():
                    raise AssertionError("Expanded desktop navigation link was not visible.")
                add_result(
                    results,
                    f"RSP-{device}-MENU",
                    "Visualización y apertura del menú",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "Menú accesible; colapsado con botón en pantallas <=1199px y expandido en escritorio.",
                    f"Toggle visible={toggler.is_visible()}; primer foco de teclado visible="
                    f"{keyboard_focus_ok}; navegación disponible a {width}px.",
                    "Aprobada",
                    time.monotonic() - menu_started,
                    f"{login_evidence}; reports/screenshots/{device}/{run_stamp}-"
                    + (
                        "RSP-navigation-open.png"
                        if width <= 1199
                        else "RSP-student-dashboard.png"
                    ),
                )

                navigation_started = time.monotonic()
                nav_link = page.locator(".navbar-nav a[href='/disponibilidad/']")
                if width <= 1199 and not nav_link.is_visible():
                    nav_link = page.locator("#navbarMain a[href='/disponibilidad/']")
                nav_link.click()
                page.wait_for_url(f"{BASE_URL}/disponibilidad/", timeout=10000)
                add_result(
                    results,
                    f"RSP-{device}-NAVIGATION",
                    "Navegación entre pantallas",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "El enlace Disponibilidad conduce a la consulta de salas.",
                    f"Se navegó al endpoint {page.url}.",
                    "Aprobada",
                    time.monotonic() - navigation_started,
                    f"reports/screenshots/{device}/{run_stamp}-RSP-availability.png",
                )
        except AssertionError as error:
            if not any(row["case_id"] == f"RSP-{device}-MENU" for row in results):
                add_result(
                    results,
                    f"RSP-{device}-MENU",
                    "Visualización y apertura del menú",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "Menú visible y operable.",
                    str(error),
                    "Fallida",
                    time.monotonic() - menu_started,
                )
            if not any(row["case_id"] == f"RSP-{device}-NAVIGATION" for row in results):
                add_result(
                    results,
                    f"RSP-{device}-NAVIGATION",
                    "Navegación entre pantallas",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "El enlace Disponibilidad conduce a la consulta de salas.",
                    "No pudo completarse el clic de navegación.",
                    "Error",
                    time.monotonic() - menu_started,
                )
            write_log(log, traceback.format_exc())
        except Exception as error:
            if not any(row["case_id"] == f"RSP-{device}-MENU" for row in results):
                add_result(
                    results,
                    f"RSP-{device}-MENU",
                    "Visualización y apertura del menú",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "Menú visible y operable.",
                    f"{type(error).__name__}: {error}",
                    "Error",
                    time.monotonic() - menu_started,
                )
            if not any(row["case_id"] == f"RSP-{device}-NAVIGATION" for row in results):
                add_result(
                    results,
                    f"RSP-{device}-NAVIGATION",
                    "Navegación entre pantallas",
                    "Responsive",
                    "Alumno",
                    f"{width}x{height}",
                    "El enlace Disponibilidad conduce a la consulta de salas.",
                    "No pudo completarse por un error de automatización.",
                    "Error",
                    time.monotonic() - menu_started,
                )
            write_log(log, traceback.format_exc())

        for role, specs in page_specs.items():
            role_page = browser.new_page(viewport={"width": width, "height": height})
            install_bootstrap_interception(role_page, log)
            role_page.set_default_timeout(10000)
            role_page.set_default_navigation_timeout(20000)
            try:
                login(role_page, account_for_role[role])
                verify_bootstrap_page(role_page, log)
                for screenshot_name, path in specs:
                    try:
                        goto(role_page, path)
                        verify_bootstrap_page(role_page, log)
                        image = screenshot(role_page, device, screenshot_name, run_stamp)
                        metrics = role_page.evaluate(PAGE_METRICS)
                        metrics.update(
                            {
                                "device": device,
                                "role": role,
                                "path": path,
                                "screenshot": image,
                            }
                        )
                        if metrics["contentOverflowCount"] or metrics["navMainOverlap"]:
                            write_log(
                                log,
                                f"LAYOUT {device} {role} {path}: "
                                f"nav={metrics['navBounds']}; main={metrics['mainBounds']}; "
                                f"overflow={metrics['overflowingElements']}",
                            )
                        device_samples.append(metrics)
                    except Exception as error:
                        write_log(
                            log,
                            f"SCREENSHOT/VIEW ERROR {device} {role} {path}: "
                            f"{type(error).__name__}: {error}",
                        )
            except Exception as error:
                write_log(
                    log,
                    f"ROLE SCREENSHOT SET ERROR {device} {role}: "
                    f"{type(error).__name__}: {error}",
                )
                write_log(log, traceback.format_exc())
            finally:
                role_page.close()
        page.close()
        samples_by_device[device] = device_samples
        add_responsive_metrics(
            results, device, width, height, device_samples, keyboard_focus_ok
        )
    return samples_by_device


def add_responsive_metrics(results, device, width, height, samples, keyboard_focus_ok):
    resolution = f"{width}x{height}"
    evidence = "; ".join(sample["screenshot"] for sample in samples)
    if not samples:
        reason = "No se recopilaron páginas para esta resolución."
        for suffix, name in RESPONSIVE_CASES:
            add_result(
                results, f"RSP-{device}-{suffix}", name, "Responsive", "Varios",
                resolution, "Inspección de interfaz en navegador.",
                reason, "Error", 0, incident="INC-UI-RESP",
            )
        return

    framework_css_loaded = all(sample["bootstrapCssLoaded"] for sample in samples)
    if not framework_css_loaded:
        limitation = (
            "Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación "
            "y geometría no representan el estilo previsto."
        )
        for suffix, name in (
            ("OVERLAP", "Ausencia de superposición y desbordamiento"),
            ("TEXT", "Legibilidad básica de textos"),
            ("FORMS-TABLES", "Visualización de formularios y tablas"),
            ("TABLE-CARDS", "Tablas en tarjetas sin desplazamiento horizontal"),
            ("CONSISTENCY", "Consistencia de colores y tipografías"),
        ):
            add_result(
                results,
                f"RSP-{device}-{suffix}",
                name,
                "Responsive",
                "Varios",
                resolution,
                "Evaluar presentación responsive con las hojas de estilo de la aplicación cargadas.",
                limitation,
                "Omitida",
                0,
                evidence,
                "LIM-UI-CDN",
            )
    else:
        overflows = [
            f"{sample['role']} {sample['path']}: documentWidth={sample['documentWidth']}, "
            f"contentOverflow={sample['contentOverflowCount']}, overlaps={sample['overlappingControlPairs']}, "
            f"navMainOverlap={sample['navMainOverlap']}"
            for sample in samples
            if sample["documentWidth"] > width + 1
            or sample["contentOverflowCount"] > 0
            or sample["overlappingControlPairs"] > 0
            or sample["navMainOverlap"]
        ]
        add_result(
            results,
            f"RSP-{device}-OVERLAP",
            "Ausencia de superposición y desbordamiento",
            "Responsive",
            "Varios",
            resolution,
            "Sin controles superpuestos ni contenido principal fuera del viewport; sin scroll horizontal global.",
            "Sin incidencias geométricas." if not overflows else " | ".join(overflows),
            "Aprobada" if not overflows else "Fallida",
            0,
            evidence,
            "" if not overflows else "INC-UI-RESP",
        )

        font_sizes = [sample["bodyFontSize"] for sample in samples]
        headings = [sample["smallestHeadingPx"] for sample in samples if sample["smallestHeadingPx"]]
        text_ok = min(font_sizes) >= 12 and bool(headings)
        add_result(
            results,
            f"RSP-{device}-TEXT",
            "Legibilidad básica de textos",
            "Responsive",
            "Varios",
            resolution,
            "Texto base >=12 CSS px y encabezados principales visibles (heurística; no reemplaza evaluación humana).",
            f"Fuente base mínima={min(font_sizes):.1f}px; encabezado mínimo={min(headings):.1f}px."
            if headings
            else f"Fuente base mínima={min(font_sizes):.1f}px; no se detectó encabezado.",
            "Aprobada" if text_ok else "Fallida",
            0,
            evidence,
            "" if text_ok else "INC-UI-RESP",
        )

        form_samples = [sample for sample in samples if sample["path"] in ("/reservas/nueva/", "/reservas/asistida/")]
        table_samples = [sample for sample in samples if sample["tableCount"]]
        forms_ok = len(form_samples) == 2 and all(sample["visibleFormControls"] >= 5 for sample in form_samples)
        tables_ok = bool(table_samples) and all(
            sample["wrappedTableCount"] == sample["tableCount"] for sample in table_samples
        )
        add_result(
            results,
            f"RSP-{device}-FORMS-TABLES",
            "Visualización de formularios y tablas",
            "Responsive",
            "Varios",
            resolution,
            "Formularios de reserva visibles y tablas incluidas en contenedores adaptables.",
            f"Formularios visibles={len(form_samples)}/2; páginas con tabla adaptada="
            f"{sum(s['wrappedTableCount'] == s['tableCount'] for s in table_samples)}/{len(table_samples)}.",
            "Aprobada" if forms_ok and tables_ok else "Fallida",
            0,
            evidence,
            "" if forms_ok and tables_ok else "INC-UI-RESP",
        )

        mobile_cards = width <= 575.98
        table_layouts = [
            layout
            for sample in samples
            for layout in sample["tableLayouts"]
        ]
        if mobile_cards:
            table_layouts_ok = bool(table_layouts) and all(
                layout["hasMobileCardClass"]
                and layout["display"] == "block"
                and layout["rowsDisplayBlock"]
                and layout["cellCount"] > 0
                and layout["cellCount"] == layout["labeledCellCount"]
                and layout["wrapperClientWidth"] > 0
                and layout["wrapperScrollWidth"] <= layout["wrapperClientWidth"] + 1
                and layout["tableScrollWidth"] <= layout["wrapperClientWidth"] + 1
                for layout in table_layouts
            )
            obtained = (
                f"Tarjetas verificadas={sum(layout['hasMobileCardClass'] and layout['rowsDisplayBlock'] for layout in table_layouts)}/{len(table_layouts)}; "
                f"celdas con rótulo={sum(layout['labeledCellCount'] for layout in table_layouts)}/{sum(layout['cellCount'] for layout in table_layouts)}; "
                f"tablas sin overflow horizontal={sum(layout['wrapperScrollWidth'] <= layout['wrapperClientWidth'] + 1 and layout['tableScrollWidth'] <= layout['wrapperClientWidth'] + 1 for layout in table_layouts)}/{len(table_layouts)}."
            )
            expected = "Todas las celdas visibles como tarjetas rotuladas y sin scroll horizontal."
        else:
            table_layouts_ok = bool(table_layouts) and all(
                layout["display"] == "table"
                and layout["cellCount"] == layout["labeledCellCount"]
                for layout in table_layouts
            )
            obtained = (
                f"Tablas con presentación de escritorio={sum(layout['display'] == 'table' for layout in table_layouts)}/{len(table_layouts)}; "
                f"celdas rotuladas={sum(layout['labeledCellCount'] for layout in table_layouts)}/{sum(layout['cellCount'] for layout in table_layouts)}."
            )
            expected = "Conservar el diseño tabular de escritorio y los rótulos de las celdas."
        add_result(
            results,
            f"RSP-{device}-TABLE-CARDS",
            "Tablas en tarjetas sin desplazamiento horizontal",
            "Responsive",
            "Tablas con datos",
            resolution,
            expected,
            obtained,
            "Aprobada" if table_layouts_ok else "Fallida",
            0,
            evidence,
            "" if table_layouts_ok else "INC-UI-TABLES",
        )

        style_values = {
            (
                sample["navbarBackground"],
                sample["bodyColor"],
                sample["bodyBackground"],
                sample["brandFont"],
                sample["bodyFont"],
            )
            for sample in samples
        }
        style_ok = len(style_values) == 1 and all(all(value) for value in next(iter(style_values)))
        add_result(
            results,
            f"RSP-{device}-CONSISTENCY",
            "Consistencia de colores y tipografías",
            "Responsive",
            "Varios",
            resolution,
            "Fondo de navegación y familias tipográficas consistentes entre las pantallas inspeccionadas.",
            f"Combinaciones navbar/font-family distintas={len(style_values)}.",
            "Aprobada" if style_ok else "Fallida",
            0,
            evidence,
            "" if style_ok else "INC-UI-VISUAL",
        )

    unnamed = sum(sample["unnamedInteractiveControlCount"] for sample in samples)
    buttons_ok = unnamed == 0 and keyboard_focus_ok
    add_result(
        results,
        f"RSP-{device}-BUTTONS",
        "Accesibilidad básica de controles",
        "Responsive",
        "Varios",
        resolution,
        "Controles del DOM con nombre accesible detectable y primer foco de teclado visible.",
        f"Controles sin nombre detectable={unnamed}; primer foco de teclado visible={keyboard_focus_ok}.",
        "Aprobada" if buttons_ok else "Fallida",
        0,
        evidence,
        "" if buttons_ok else "INC-UI-A11Y",
    )


def build_reconciliation():
    return [
        ("PR01", 46, 184, 45, 181),
        ("PR02", 47, 49, 46, 48),
        ("PR03", 55, 112, 53, 108),
        ("PR04", 361, 381, 358, 378),
        ("PR05", 488, 538, 487, 537),
        ("PR06", 504, 604, 498, 598),
    ]


def load_previous_ui_run(version):
    results_path = REPORTS / f"ui-test-results-{version}.csv" if version != "v1" else REPORTS / "ui-test-results.csv"
    report_path = REPORTS / f"ui-test-report-{version}.md" if version != "v1" else REPORTS / "ui-test-report.md"
    if not results_path.is_file() or not report_path.is_file():
        raise RuntimeError(f"Original UI evidence for {version} is required for comparison.")
    with results_path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    report = report_path.read_text(encoding="utf-8")
    duration_match = re.search(r"\*\*Duración total:\*\*\s*([0-9.]+)\s*s", report)
    if not duration_match:
        raise RuntimeError("Could not read the v1 run duration from its original report.")
    screenshots_match = re.search(r"Capturas reales guardadas: \*\*(\d+)\*\*", report)
    return {
        "version": version,
        "rows": rows,
        "duration": float(duration_match.group(1)),
        "screenshots": int(screenshots_match.group(1)) if screenshots_match else None,
    }


def failed_external_resources(log_path):
    resources = set()
    if not log_path.is_file():
        return []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        prefix = "EXTERNAL_REQUEST_FAILED "
        if line.startswith(prefix):
            url = line[len(prefix):].split(" ", 1)[0].rstrip(":")
            resources.add(f"{urlparse(url).netloc}{urlparse(url).path}")
    return sorted(resources)


def result_counts(rows):
    totals = Counter(row["status"] for row in rows)
    executed = totals["Aprobada"] + totals["Fallida"] + totals["Error"]
    planned = len(rows)
    return {
        "planned": planned,
        "executed": executed,
        "passed": totals["Aprobada"],
        "failed": totals["Fallida"],
        "errors": totals["Error"],
        "omitted": totals["Omitida"],
        "execution_rate": 100 * executed / planned if planned else 0,
        "approval_rate": 100 * totals["Aprobada"] / executed if executed else 0,
        "totals": totals,
    }


def add_previous_run_comparison(
    lines,
    previous,
    results,
    duration,
    screenshot_count,
    current_version,
):
    old = result_counts(previous["rows"])
    current = result_counts(results)
    lines.extend(
        [
            "",
            f"## Comparación con la ejecución {previous['version']}",
            "",
            f"| Métrica | {previous['version']} | {current_version} | "
            f"Cambio {current_version}−{previous['version']} |",
            "|---|---:|---:|---:|",
        ]
    )
    metric_rows = [
        ("Casos planificados", old["planned"], current["planned"], "count"),
        ("Casos ejecutados", old["executed"], current["executed"], "count"),
        ("Aprobadas", old["passed"], current["passed"], "count"),
        ("Fallidas", old["failed"], current["failed"], "count"),
        ("Errores", old["errors"], current["errors"], "count"),
        ("Omitidas", old["omitted"], current["omitted"], "count"),
        ("Ejecución", old["execution_rate"], current["execution_rate"], "percent"),
        ("Aprobación sobre ejecutadas", old["approval_rate"], current["approval_rate"], "percent"),
        ("Duración total (s)", previous["duration"], duration, "duration"),
    ]
    if previous["screenshots"] is not None:
        metric_rows.append(
            ("Capturas", previous["screenshots"], screenshot_count, "count")
        )
    for label, old_value, new_value, kind in metric_rows:
        if kind == "percent":
            old_text = f"{old_value:.2f}%"
            new_text = f"{new_value:.2f}%"
            delta = f"{new_value - old_value:+.2f} pp"
        elif kind == "duration":
            old_text = f"{old_value:.1f}"
            new_text = f"{new_value:.1f}"
            delta = f"{new_value - old_value:+.1f} s"
        else:
            old_text = str(old_value)
            new_text = str(new_value)
            delta = f"{new_value - old_value:+d}"
        lines.append(f"| {label} | {old_text} | {new_text} | {delta} |")

    previous_by_case = {row["case_id"]: row for row in previous["rows"]}
    transitions = [
        (row["case_id"], previous_by_case[row["case_id"]]["status"], row["status"])
        for row in results
        if row["case_id"] in previous_by_case
        and previous_by_case[row["case_id"]]["status"] != row["status"]
    ]
    transitions.extend(
        (row["case_id"], "Caso nuevo", row["status"])
        for row in results
        if row["case_id"] not in previous_by_case
    )
    lines.extend(
        [
            "",
            "### Cambios de estado por caso",
            "",
            f"| ID | Estado {previous['version']} | Estado {current_version} |",
            "|---|---|---|",
        ]
    )
    if transitions:
        lines.extend(f"| {case_id} | {old_status} | {new_status} |" for case_id, old_status, new_status in transitions)
    else:
        lines.append("| — | Sin cambios | Sin cambios |")


def render_ui_report(
    results,
    screenshots,
    start,
    duration,
    browser_version,
    infrastructure_error,
    results_filename="ui-test-results.csv",
    previous_run=None,
    bootstrap_hashes=None,
    external_failures=None,
    current_version="v3",
):
    totals = Counter(row["status"] for row in results)
    planned = len(FUNCTIONAL_CASES) + len(VIEWPORTS) * len(RESPONSIVE_CASES)
    rut_case_count = (
        len(RUT_REGRESSION_CASES)
        if previous_run and previous_run["version"] in ("v2", "v3", "v4")
        else 0
    )
    auth_case_count = 2 if previous_run and previous_run["version"] in ("v3", "v4") else 0
    planned += rut_case_count
    planned += auth_case_count
    executed = totals["Aprobada"] + totals["Fallida"] + totals["Error"]
    screenshots_by_device = {
        device: sum(
            path.startswith(f"reports/screenshots/{device}/") for path in screenshots
        )
        for device in VIEWPORTS
    }
    reconciliation = build_reconciliation()
    branch_name = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    lines = [
        "# Informe de pruebas de interfaz y adaptabilidad",
        "",
        f"- **Inicio:** {start}",
        f"- **Duración total:** {duration:.1f} s",
        f"- **Rama:** `{branch_name}`",
        "- **Aplicación:** local, `127.0.0.1:8001`; SQLite en archivo temporal aislado.",
        "- **Datos:** cuentas, RUT y salas ficticios; backend de correo en memoria; sin base de producción.",
        f"- **Entorno visual:** Python {sys.version.split()[0]}, Playwright {package_version('playwright')}, Google Chrome {browser_version}; `collectstatic` completado.",
        f"- **Bootstrap:** versión {BOOTSTRAP_VERSION}; CSS y JavaScript originales desde `tests/ui_assets/bootstrap-5.3.2/`, servidos localmente al interceptar las URLs CDN exactas en Playwright.",
        "- **Validación de Bootstrap:** ambas respuestas interceptadas como HTTP 200; banner JavaScript y API runtime verificados como 5.3.2; CSS verificado por `box-sizing: border-box`.",
        "- **Procedencia:** archivos originales del tag oficial `twbs/bootstrap` v5.3.2; fuentes y hashes en `tests/ui_assets/bootstrap-5.3.2/PROVENANCE.md`.",
        f"- **SHA-256:** CSS `{(bootstrap_hashes or {}).get('bootstrap.min.css', 'no verificado')}`; JavaScript `{(bootstrap_hashes or {}).get('bootstrap.bundle.min.js', 'no verificado')}`.",
        "- **Resoluciones:** 1920×1080, 1366×768, 768×1024 y 390×844; capturas a escala CSS.",
        "",
        "## Resumen",
        "",
        f"- Casos planificados: **{planned}** ({len(FUNCTIONAL_CASES)} funcionales, "
        f"{len(VIEWPORTS) * len(RESPONSIVE_CASES)} responsive"
        f"{f' y {rut_case_count} regresiones RUT' if rut_case_count else ''}"
        f"{f' y {auth_case_count} evidencias UI de autenticación' if auth_case_count else ''}).",
        f"- Casos ejecutados: **{executed}**.",
        f"- Aprobados: **{totals['Aprobada']}**; fallidos: **{totals['Fallida']}**; errores: **{totals['Error']}**; omitidos: **{totals['Omitida']}**.",
        f"- Porcentaje de ejecución: **{100 * executed / planned:.2f}%**.",
        f"- Porcentaje de aprobación sobre ejecutados: **{100 * totals['Aprobada'] / executed:.2f}%**."
        if executed
        else "- Porcentaje de aprobación sobre ejecutados: no calculable (0 ejecutados).",
        f"- Capturas reales guardadas: **{len(screenshots)}**.",
        "- Capturas por resolución: "
        + "; ".join(
            f"{device} {VIEWPORTS[device][0]}×{VIEWPORTS[device][1]}: {count}"
            for device, count in screenshots_by_device.items()
        )
        + ".",
        "",
        "La inspección es automatizada con navegador; no representa entrevistas, opiniones ni pruebas con usuarios reales. Los flujos y regresiones UI existentes se conservaron.",
    ]
    if rut_case_count:
        original_cases = [
            row for row in results
            if not row["case_id"].startswith("UI-AUTH-")
            and not row["case_id"].startswith("UI-PASSWORD-")
            and (
                previous_run["version"] != "v2"
                or row["case_id"] not in {case[0] for case in RUT_REGRESSION_CASES}
            )
        ]
        original_totals = Counter(row["status"] for row in original_cases)
        baseline_label = (
            "42 casos UI v2 originales"
            if previous_run["version"] == "v2"
            else "46 casos UI v3"
        )
        lines.extend(
            [
                "",
                f"Los **{baseline_label}** se repitieron: {original_totals['Aprobada']} aprobados, "
                f"{original_totals['Fallida']} fallidos, {original_totals['Error']} errores y "
                f"{original_totals['Omitida']} omitidos."
                + (
                    f" Se agregaron aparte {rut_case_count} casos de regresión RUT."
                    if previous_run["version"] == "v2"
                    else f" Se mantuvieron las regresiones RUT y las evidencias UI de autenticación, y se añadieron "
                    f"{sum(row['case_id'].startswith('UI-PASSWORD-') for row in results)} casos de confirmación de contraseña."
                ),
            ]
        )
    if previous_run:
        add_previous_run_comparison(
            lines,
            previous_run,
            results,
            duration,
            len(screenshots),
            current_version,
        )
        lines.extend(
            [
                "",
                "## Resultados por caso",
                "",
                "| ID | Prueba | Tipo | Relación | Objetivo | Datos de entrada | Procedimiento | Rol/resolución | Resultado esperado | Resultado obtenido | Estado | Incidencia | Evidencia |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
            ]
        )
    else:
        lines.extend(
            [
                "",
                "## Resultados por caso",
                "",
                "| ID | Prueba | Tipo | Relación | Objetivo | Datos de entrada | Procedimiento | Rol/resolución | Resultado esperado | Resultado obtenido | Estado | Incidencia | Evidencia |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
            ]
        )
    for row in results:
        lines.append(
            "| {case_id} | {name} | {test_type} | {related_requirement} | {objective} | "
            "{test_data} | {procedure} | {role} / {resolution} | {expected} | "
            "{obtained} | {status} | {incident} | {evidence} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Reconciliación de evidencia Locust",
            "",
            "Se comparó la última tabla final de consola de cada ejecución con `reports/performance-results.csv`. La diferencia se documenta aquí sin modificar `performance-run.log`, `performance-results.csv` ni el informe de rendimiento original.",
            "",
            "| Escenario | Consola final endpoint | CSV endpoint | Delta | Consola final agregado | CSV agregado | Delta |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for scenario, console_target, console_total, csv_target, csv_total in reconciliation:
        lines.append(
            f"| {scenario} | {console_target} | {csv_target} | +{console_target - csv_target} "
            f"| {console_total} | {csv_total} | +{console_total - csv_total} |"
        )
    target_console = sum(row[1] for row in reconciliation)
    target_csv = sum(row[3] for row in reconciliation)
    total_console = sum(row[2] for row in reconciliation)
    total_csv = sum(row[4] for row in reconciliation)
    lines.extend(
        [
            "",
            f"Rectificación de lectura: los contadores endpoint suman **{target_console}** en las tablas finales de consola frente a **{target_csv}** en el CSV (delta **+{target_console - target_csv}**); los agregados suman **{total_console}** frente a **{total_csv}** (delta **+{total_console - total_csv}**). Los seis agregados finales registran 0 fallos, al igual que el CSV. La causa exacta no se puede demostrar con los artefactos conservados; una posible desalineación entre el último vaciado de estadísticas y la escritura CSV debe confirmarse con una nueva ejecución instrumentada. Los percentiles anteriores no se recalculan a partir de contadores y siguen siendo históricos.",
            "Conservar los archivos originales como evidencia inmutable. Para interpretación de cantidad procesada, se informa el conteo terminal de Locust y se deja el CSV histórico con sus conteos originales. INC-005 queda pendiente de confirmación mediante mediciones repetidas; no se atribuye todavía a un defecto funcional.",
            "",
            "El caso E2-10 de concurrencia permanece **aprobado** en el informe histórico de 56 pruebas. Su resultado no se cambia ni se confunde con INC-005, que en este informe es exclusivamente de rendimiento.",
            "",
            "## Limitaciones",
            "",
            "- Las comprobaciones de legibilidad, foco y geometría son heurísticas de navegador; no sustituyen contraste WCAG completo, lector de pantalla ni revisión humana.",
            *(
                [
                    "- El entorno no resolvió el CDN Bootstrap; las comprobaciones de menú/navegación y presentación responsive que dependen de sus hojas o scripts se marcaron omitidas. Las capturas son páginas locales reales, pero se renderizaron sin esos recursos y no representan una inspección visual completa."
                ]
                if any(row["incident"] == "LIM-UI-CDN" for row in results)
                else []
            ),
            f"- El archivo `reports/{results_filename}` conserva los resultados individuales y rutas de evidencia. Las capturas son de las páginas locales con datos ficticios.",
            "- El plan manual adjunto está preparado para usuarios reales; no se ejecutó en esta evaluación.",
        ]
    )
    if infrastructure_error:
        lines.extend(["", f"**Limitación de ejecución:** {infrastructure_error}"])
    if external_failures:
        lines.extend(
            [
                "",
                "## Otros recursos externos no disponibles",
                "",
                "El runner interceptó únicamente los dos archivos Bootstrap solicitados. No sustituyó otras dependencias externas; sus fallos se conservan como limitación ambiental y no se reportan como defectos funcionales.",
                "",
                *[f"- `{resource}`" for resource in external_failures],
            ]
        )
    return "\n".join(lines) + "\n"


def render_usability_report(results):
    totals = Counter(row["status"] for row in results)
    responsive = [row for row in results if row["test_type"] == "Responsive"]
    responsive_failed = [row for row in responsive if row["status"] in ("Fallida", "Error")]
    responsive_omitted = [row for row in responsive if row["status"] == "Omitida"]
    lines = [
        "# Inspección técnica de usabilidad",
        "",
        "## Alcance y método",
        "",
        "Evaluación heurística automatizada de rutas, formularios, navegación, mensajes, etiquetas, foco y geometría en Google Chrome con Playwright. Se usaron cuentas y datos ficticios en una base SQLite temporal. **No se realizaron entrevistas, encuestas ni pruebas con personas**, por lo que este informe no presenta opiniones de usuarios.",
        "",
        f"Se ejecutaron {totals['Aprobada'] + totals['Fallida'] + totals['Error']} comprobaciones automatizadas: {totals['Aprobada']} aprobadas, {totals['Fallida']} fallidas, {totals['Error']} con error y {totals['Omitida']} omitidas. El detalle reproducible está en `reports/ui-test-results.csv`.",
        "",
        "## Hallazgos observables",
        "",
        "- **Navegación:** se registró la presencia del menú; no se pudo comprobar su apertura/navegación porque el entorno no cargó los recursos Bootstrap CDN.",
        "- **Encontrabilidad:** las opciones se inspeccionaron según los textos de navegación y accesos rápidos visibles; la interpretación de claridad sigue siendo heurística.",
        "- **Confirmación y errores:** se verificaron el aviso de credenciales inválidas, confirmaciones de creación, confirmación nativa de cancelación y confirmación de No-Show.",
        "- **Validación:** se comprobó la restricción HTML `required` en la fecha de reserva y el resultado del envío válido.",
        "- **Formularios/tablas:** se verificó la existencia y visibilidad de controles; la presentación responsive se omitió porque no cargó Bootstrap CSS.",
        "- **Consistencia:** la comparación visual de estilos se omitió por falta de Bootstrap CSS; no se concluye consistencia visual.",
        "- **Accesibilidad básica:** se comprobaron nombres detectables de controles y el foco inicial de teclado; no constituye una auditoría WCAG ni una prueba con lector de pantalla.",
        "",
        "## Pasos observados para una reserva directa",
        "",
        "En el recorrido automatizado, un alumno ya autenticado abre Nueva Reserva, selecciona sala y fecha, completa inicio/fin y asistentes, y envía el formulario. El recorrido incluye una navegación a formulario, cinco valores del formulario y un envío. Este conteo describe las acciones del guion, no el esfuerzo percibido por usuarios. La reserva asistida añade la identificación del alumno por RUT y se ejecuta con el rol Secretaría.",
        "",
        "## Observaciones responsive",
        "",
        f"Comprobaciones responsive fallidas o con error: **{len(responsive_failed)}**; omitidas por limitación CDN: **{len(responsive_omitted)}**. Consulte las filas `RSP-*` del CSV y las capturas correspondientes. El tamaño mínimo de fuente es una heurística y no certifica legibilidad para todas las personas.",
        "",
        "## Pendiente de validación con personas",
        "",
        "Aplicar `reports/manual-test-plan.md` con participantes reales, consentimiento y registro anonimizado. Deben observarse tiempos, errores y necesidad de ayuda sin sugerir respuestas.",
        "",
    ]
    if responsive_failed:
        lines.append("### Comprobaciones responsive que requieren revisión")
        lines.append("")
        for row in responsive_failed:
            lines.append(f"- **{row['case_id']} ({row['resolution']}):** {row['obtained']}")
        lines.append("")
    return "\n".join(lines)


def render_manual_plan():
    return """# Protocolo manual de evaluación de interfaz y usabilidad

## Propósito

Obtener observaciones de personas reales sobre navegación, claridad, formularios, mensajes, accesibilidad básica y adaptación a dispositivos. Este protocolo no presupone resultados ni sustituye las pruebas automatizadas.

## Preparación

- Realizar la sesión en un entorno de pruebas aislado con cuentas, RUT, salas y reservas ficticios.
- No usar nóminas institucionales ni datos de estudiantes reales.
- Invitar voluntariamente a participantes con perfiles de alumno y personal administrativo; explicar propósito, duración, registro y derecho a detenerse.
- Solicitar consentimiento antes de tomar notas o grabar. No registrar contraseñas, RUT reales ni información personal innecesaria.
- Probar en 1920×1080, 1366×768, 768×1024 y 390×844. Anotar navegador y sistema operativo.
- El moderador debe leer las tareas sin indicar qué botón pulsar; registrar observaciones, no corregir al participante.

## Tareas

1. **Alumno:** iniciar sesión, localizar la disponibilidad para una fecha, crear una reserva de prueba, encontrarla en el historial y cancelarla.
2. **Secretaría:** localizar reserva asistida, registrar una reserva para el alumno ficticio y encontrar la sección de inasistencias.
3. **Administrador:** localizar administración de usuarios y salas, crear un registro de prueba y encontrar reportes y auditoría.
4. **Responsive:** repetir tareas esenciales en las cuatro resoluciones; observar menú, lectura, formularios, tablas, botones y desplazamiento.

## Registro por tarea

| Campo | Qué anotar |
|---|---|
| Participante anonimizado / perfil | Código aleatorio y perfil; no nombre ni identificadores personales |
| Dispositivo y resolución | Resolución efectiva y navegador |
| Tarea / resultado | Completada, completada con ayuda o no completada |
| Tiempo | Desde lectura de la tarea hasta finalización |
| Errores y retrocesos | Acciones equivocadas, validaciones y recuperación |
| Ayuda | Preguntas o pistas solicitadas; texto exacto de la intervención |
| Comentario voluntario | Cita anonimizada o paráfrasis identificada como tal |
| Incidente | Paso, pantalla y evidencia autorizada; sin datos personales |

## Preguntas posteriores

- ¿Qué parte fue más fácil o difícil de encontrar?
- ¿Qué mensaje le indicó qué hacer después?
- ¿Hubo texto, controles o tablas difíciles de leer en su dispositivo?
- ¿Qué cambiaría primero y por qué?
- ¿La tarea se completó sin ayuda? ¿Qué causó la ayuda?

Usar escala de facilidad 1–5 solo como respuesta del participante, documentando la pregunta y sin convertirla en métrica agregada hasta contar con sesiones suficientes. Separar observaciones de hechos y opiniones.

## Cierre y análisis

Confirmar que no queden datos de prueba innecesarios, explicar próximos pasos y permitir retirar notas identificables. Consolidar hallazgos por tarea y dispositivo; reportar número de participantes y limitaciones. No publicar citas identificables ni presentar el plan como si ya se hubiese ejecutado.
"""


def render_incidents(results):
    failures = [row for row in results if row["status"] in ("Fallida", "Error")]
    reconciliation = build_reconciliation()
    target_delta = sum(row[1] - row[3] for row in reconciliation)
    total_delta = sum(row[2] - row[4] for row in reconciliation)
    lines = [
        "# Incidencias de interfaz y revisión de evidencia",
        "",
        "No se implementaron correcciones funcionales ni de presentación. Las incidencias permanecen pendientes.",
        "",
        "## INC-005 — Rendimiento y consistencia de contadores Locust",
        "",
        "- **Funcionalidad afectada:** medición del flujo de consulta de disponibilidad bajo carga.",
        "- **Descripción:** las últimas tablas de consola de Locust y el CSV histórico no coinciden en los contadores de solicitudes.",
        "- **Resultado esperado:** conteos finales del endpoint y agregados consistentes entre la salida de consola y CSV.",
        f"- **Resultado obtenido:** diferencia acumulada de +{target_delta} solicitudes objetivo y +{total_delta} solicitudes agregadas en consola respecto del CSV. PR06 registró p95 histórico de 3.100 ms frente al criterio propuesto de 3.000 ms.",
        "- **Posible causa:** posible desfase entre el último vaciado de estadísticas y la escritura del CSV; no demostrable con los artefactos actuales.",
        "- **Propuesta:** realizar nuevas ejecuciones instrumentadas y comparar la tabla terminal, CSV y percentiles; no cambiar el código funcional.",
        "- **Estado:** pendiente de confirmación mediante nuevas mediciones. No se modifica la evidencia histórica.",
        "",
        "### Detalle reconciliado",
        "",
        "| Escenario | Consola endpoint | CSV endpoint | Delta | Consola agregado | CSV agregado | Delta |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for scenario, console_target, console_total, csv_target, csv_total in reconciliation:
        lines.append(
            f"| {scenario} | {console_target} | {csv_target} | +{console_target - csv_target} "
            f"| {console_total} | {csv_total} | +{console_total - csv_total} |"
        )
    lines.extend(
        [
            "",
            "Los seis conteos finales de errores técnicos en consola y CSV son 0. Los archivos `performance-run.log`, `performance-results.csv` y `performance-report.md` se conservan sin modificación; esta tabla es el addendum de reconciliación. No se reescriben los percentiles ni se presenta la diferencia como defecto funcional confirmado.",
            "",
            "El caso histórico E2-10 de concurrencia continúa aprobado; INC-005 se reserva aquí para rendimiento.",
            "",
            "## Hallazgos de interfaz de esta ejecución",
            "",
        ]
    )
    if not failures:
        lines.append("No se observaron casos de interfaz fallidos ni errores de automatización en los resultados registrados.")
    else:
        for row in failures:
            lines.extend(
                [
                    f"### {row['case_id']} — {row['name']} ({row['resolution']})",
                    "",
                    f"- **Estado:** {row['status']}.",
                    f"- **Esperado:** {row['expected']}",
                    f"- **Obtenido:** {row['obtained']}",
                    f"- **Evidencia:** {row['evidence'] or 'Sin captura disponible.'}",
                    "- **Estado de seguimiento:** pendiente de triage; sin corrección implementada.",
                    "",
                ]
            )
    omitted = [row for row in results if row["status"] == "Omitida"]
    if omitted:
        lines.extend(
            [
                "## Limitación técnica LIM-UI-CDN — Recursos Bootstrap no disponibles",
                "",
                "- **Funcionalidad afectada:** estilos responsive de Bootstrap en los cuatro viewports y operación del menú colapsado en tablet/móvil.",
                "- **Resultado esperado:** el navegador carga Bootstrap CSS desde el CDN en todas las resoluciones y Bootstrap JavaScript para el menú colapsado.",
                "- **Resultado obtenido:** el entorno no resuelve `cdn.jsdelivr.net`; el navegador no cargó Bootstrap CSS/JavaScript. La limitación se reproduce con solicitudes de red y con ausencia de `window.bootstrap`/hoja Bootstrap en el navegador.",
                f"- **Impacto:** {sum(row['incident'] == 'LIM-UI-CDN' for row in omitted)} checks responsive marcados como omitidos, no como fallidos.",
                "- **Propuesta:** repetir en una red controlada con acceso a los recursos esperados o preparar recursos de Bootstrap en el entorno de pruebas, sin modificar la aplicación.",
                "- **Estado:** limitación técnica pendiente de repetir; no se atribuye como defecto funcional confirmado.",
                "",
            ]
        )
        for row in omitted:
            lines.append(f"- **{row['case_id']}:** {row['obtained']}")
    return "\n".join(lines) + "\n"


def planned_case_rows(results, reason, include_rut=False, include_auth=False):
    existing = {row["case_id"] for row in results}
    planned = [
        (case_id, name, "Funcional", "Varios", "Todos", expected)
        for case_id, name, expected in FUNCTIONAL_CASES
    ]
    planned.extend(
        (
            f"RSP-{device}-{suffix}",
            name,
            "Responsive",
            "Varios",
            f"{width}x{height}",
            "Inspección de pantalla en viewport y capturas reales.",
        )
        for device, (width, height) in VIEWPORTS.items()
        for suffix, name in RESPONSIVE_CASES
    )
    if include_rut:
        planned.extend(
            (case_id, name, "Regresión RUT", "Administrador/Secretaría", "1920x1080", name)
            for case_id, name in RUT_REGRESSION_CASES
        )
    if include_auth:
        planned.extend(
            (
                ("UI-AUTH-01", "Mensaje visual de bloqueo temporal", "Autenticación", "Alumno", "1920x1080", "Bloqueo visible"),
                ("UI-AUTH-02", "Otros roles inician sesión desde la misma IP", "Autenticación", "Alumno/Secretaría/Administración", "1920x1080", "Acceso de otras cuentas"),
            )
        )
    for case_id, name, test_type, role, resolution, expected in planned:
        if case_id not in existing:
            details = case_details_for(case_id)
            results.append(
                {
                    "case_id": case_id,
                    "name": name,
                    "test_type": test_type,
                    "related_requirement": details[0],
                    "objective": details[1],
                    "test_data": details[2],
                    "procedure": details[3],
                    "role": role,
                    "resolution": resolution,
                    "expected": expected,
                    "obtained": f"Omitida por limitación de ejecución: {reason}",
                    "status": "Omitida",
                    "duration_seconds": 0,
                    "evidence": "",
                    "incident": "",
                }
            )


def main():
    parser = argparse.ArgumentParser(description="Run isolated Playwright UI evaluation.")
    parser.add_argument("--version", choices=("v2", "v3", "v4", "v5"), help="Write versioned evidence without replacing earlier runs.")
    args = parser.parse_args()
    suffix = f"-{args.version}" if args.version else ""
    previous_version = {"v2": "v1", "v3": "v2", "v4": "v3", "v5": "v4"}.get(args.version)
    previous_run = load_previous_ui_run(previous_version) if previous_version else None
    REPORTS.mkdir(exist_ok=True)
    run_stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    start = datetime.now().astimezone().isoformat(timespec="seconds")
    started = time.monotonic()
    log_path = REPORTS / f"ui-test-run{suffix}.log"
    results_path = REPORTS / f"ui-test-results{suffix}.csv"
    report_path = REPORTS / f"ui-test-report{suffix}.md"
    results = []
    screenshots = []
    infrastructure_error = ""
    bootstrap_hashes = {}
    browser = None
    server = None
    chrome_path = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    browser_version = "not started"

    with log_path.open("w", encoding="utf-8", buffering=1) as log:
        write_log(log, "UI/responsive evaluation; isolated local SQLite database.")
        write_log(log, f"Started: {start}")
        write_log(log, f"Python: {sys.version.split()[0]}; Playwright: {package_version('playwright')}")
        write_log(log, f"Target: {BASE_URL}; Chrome executable: {chrome_path}")
        write_log(log, f"Run version: {args.version or 'default'}; report: {report_path.name}")
        if previous_run:
            baseline = result_counts(previous_run["rows"])
            write_log(
                log,
                f"{previous_run['version']} baseline: {baseline['planned']} planned; {baseline['passed']} passed; "
                f"{baseline['failed']} failed; {baseline['errors']} errors; "
                f"{baseline['omitted']} omitted; duration={previous_run['duration']:.1f}s.",
            )
        try:
            if sys.version_info[:2] != (3, 12):
                raise RuntimeError(f"Expected Python 3.12.x, found {sys.version.split()[0]}.")
            if not chrome_path:
                raise RuntimeError("Google Chrome executable was not found.")
            bootstrap_hashes = verify_bootstrap_asset_files()
            write_log(
                log,
                f"Bootstrap official source: twbs/bootstrap v{BOOTSTRAP_VERSION}; "
                f"SHA256={bootstrap_hashes}",
            )
            check_port_available(PORT)

            with tempfile.TemporaryDirectory(prefix="reserva-ui-eval-") as temp_dir:
                temp_path = Path(temp_dir)
                env = os.environ.copy()
                env.update(
                    {
                        "DATABASE_URL": f"sqlite:///{temp_path / 'ui-evaluation.sqlite3'}",
                        "SECRET_KEY": secrets.token_urlsafe(64),
                        "DEBUG": "True",
                        "ALLOWED_HOSTS": "127.0.0.1,localhost",
                        "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
                        "UI_TEST_PASSWORD": UI_TEST_PASSWORD,
                        "PYTHONUNBUFFERED": "1",
                    }
                )
                env.pop("RENDER_EXTERNAL_HOSTNAME", None)
                python = sys.executable
                run_command([python, "manage.py", "migrate", "--noinput"], env, log, "Migrate isolated SQLite")
                run_command([python, "manage.py", "collectstatic", "--noinput"], env, log, "Collect static files")
                run_command(
                    [python, "manage.py", "shell"],
                    env,
                    log,
                    "Seed fictitious UI data",
                    input_text=SEED_SCRIPT.read_text(encoding="utf-8"),
                )

                server_command = [
                    python,
                    "-m",
                    "gunicorn",
                    "config.wsgi:application",
                    "--bind",
                    f"127.0.0.1:{PORT}",
                    "--workers",
                    "2",
                    "--threads",
                    "4",
                    "--timeout",
                    "45",
                    "--access-logfile",
                    "-",
                    "--error-logfile",
                    "-",
                ]
                server = subprocess.Popen(
                    server_command,
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                wait_for_server(server, log)

                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(
                        headless=True,
                        executable_path=chrome_path,
                        args=["--no-sandbox", "--disable-dev-shm-usage"],
                    )
                    browser_version = browser.version
                    write_log(log, f"Chrome browser version: {browser_version}")
                    for case_id, name, role, expected, action in functional_actions(run_stamp):
                        run_ui_case(
                            browser,
                            log,
                            results,
                            case_id,
                            name,
                            role,
                            expected,
                            action,
                            run_stamp,
                        )
                    if args.version in ("v3", "v4", "v5"):
                        for case_id, name, role, expected, action in rut_regression_actions(run_stamp):
                            run_ui_case(
                                browser,
                                log,
                                results,
                                case_id,
                                name,
                                role,
                                expected,
                                action,
                                run_stamp,
                            )
                    capture_responsive(browser, log, results, run_stamp)
                    if args.version in ("v4", "v5"):
                        capture_auth_lockout_evidence(
                            browser,
                            log,
                            results,
                            run_stamp,
                        )
                    browser.close()
                    browser = None
                    screenshots = [
                        path.relative_to(ROOT).as_posix()
                        for directory in SCREENSHOTS.iterdir()
                        if directory.is_dir()
                        for path in directory.glob(f"{run_stamp}-*.png")
                    ]
                    write_log(
                        log,
                        "Captured screenshots: "
                        + ", ".join(sorted(screenshots)),
                    )
        except Exception as error:
            infrastructure_error = f"{type(error).__name__}: {error}"
            write_log(log, f"INFRASTRUCTURE ERROR: {infrastructure_error}")
            write_log(log, traceback.format_exc())
        finally:
            if browser is not None:
                browser.close()
            if server is not None and server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()

        if infrastructure_error:
            planned_case_rows(
                results,
                infrastructure_error,
                include_rut=args.version in ("v3", "v4", "v5"),
                include_auth=args.version in ("v4", "v5"),
            )

        with results_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)

        duration = time.monotonic() - started
        report = render_ui_report(
            results,
            screenshots,
            start,
            duration,
            browser_version,
            infrastructure_error,
            results_filename=results_path.name,
            previous_run=previous_run,
            bootstrap_hashes=bootstrap_hashes,
            external_failures=failed_external_resources(log_path),
            current_version=args.version or "default",
        )
        report_path.write_text(report, encoding="utf-8")
        if not args.version:
            (REPORTS / "usability-report.md").write_text(
                render_usability_report(results), encoding="utf-8"
            )
            (REPORTS / "manual-test-plan.md").write_text(
                render_manual_plan(), encoding="utf-8"
            )
            (REPORTS / "ui-incidents.md").write_text(
                render_incidents(results), encoding="utf-8"
            )
        write_log(log, f"Finished: {datetime.now().astimezone().isoformat(timespec='seconds')}")
        write_log(log, f"Total duration: {duration:.1f}s")
        status_counts = Counter(row["status"] for row in results)
        write_log(
            log,
            f"Case outcomes: {dict(status_counts)}; planned records: {len(results)}",
        )
        write_log(
            log,
            f"Reports written: {report_path.relative_to(ROOT)}, "
            f"{results_path.relative_to(ROOT)}, {log_path.relative_to(ROOT)}",
        )

    totals = Counter(row["status"] for row in results)
    print(
        f"UI evaluation: {len(results)} cases; {totals['Aprobada']} passed, "
        f"{totals['Fallida']} failed, {totals['Error']} errors, {totals['Omitida']} omitted."
    )
    if infrastructure_error:
        return 1
    if totals["Fallida"] or totals["Error"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
