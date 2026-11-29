# Incidencias de interfaz y revisión de evidencia

No se implementaron correcciones funcionales ni de presentación. Las incidencias permanecen pendientes.

## INC-005 — Rendimiento y consistencia de contadores Locust

- **Funcionalidad afectada:** medición del flujo de consulta de disponibilidad bajo carga.
- **Descripción:** las últimas tablas de consola de Locust y el CSV histórico no coinciden en los contadores de solicitudes.
- **Resultado esperado:** conteos finales del endpoint y agregados consistentes entre la salida de consola y CSV.
- **Resultado obtenido:** diferencia acumulada de +14 solicitudes objetivo y +18 solicitudes agregadas en consola respecto del CSV. PR06 registró p95 histórico de 3.100 ms frente al criterio propuesto de 3.000 ms.
- **Posible causa:** posible desfase entre el último vaciado de estadísticas y la escritura del CSV; no demostrable con los artefactos actuales.
- **Propuesta:** realizar nuevas ejecuciones instrumentadas y comparar la tabla terminal, CSV y percentiles; no cambiar el código funcional.
- **Estado:** pendiente de confirmación mediante nuevas mediciones. No se modifica la evidencia histórica.

### Detalle reconciliado

| Escenario | Consola endpoint | CSV endpoint | Delta | Consola agregado | CSV agregado | Delta |
|---|---:|---:|---:|---:|---:|---:|
| PR01 | 46 | 45 | +1 | 184 | 181 | +3 |
| PR02 | 47 | 46 | +1 | 49 | 48 | +1 |
| PR03 | 55 | 53 | +2 | 112 | 108 | +4 |
| PR04 | 361 | 358 | +3 | 381 | 378 | +3 |
| PR05 | 488 | 487 | +1 | 538 | 537 | +1 |
| PR06 | 504 | 498 | +6 | 604 | 598 | +6 |

Los seis conteos finales de errores técnicos en consola y CSV son 0. Los archivos `performance-run.log`, `performance-results.csv` y `performance-report.md` se conservan sin modificación; esta tabla es el addendum de reconciliación. No se reescriben los percentiles ni se presenta la diferencia como defecto funcional confirmado.

El caso histórico E2-10 de concurrencia continúa aprobado; INC-005 se reserva aquí para rendimiento.

## Hallazgos de interfaz de esta ejecución

No se observaron casos de interfaz fallidos ni errores de automatización en los resultados registrados.
## Limitación técnica LIM-UI-CDN — Recursos Bootstrap no disponibles

- **Funcionalidad afectada:** estilos responsive de Bootstrap en los cuatro viewports y operación del menú colapsado en tablet/móvil.
- **Resultado esperado:** el navegador carga Bootstrap CSS desde el CDN en todas las resoluciones y Bootstrap JavaScript para el menú colapsado.
- **Resultado obtenido:** el entorno no resuelve `cdn.jsdelivr.net`; el navegador no cargó Bootstrap CSS/JavaScript. La limitación se reproduce con solicitudes de red y con ausencia de `window.bootstrap`/hoja Bootstrap en el navegador.
- **Impacto:** 24 checks responsive marcados como omitidos, no como fallidos.
- **Propuesta:** repetir en una red controlada con acceso a los recursos esperados o preparar recursos de Bootstrap en el entorno de pruebas, sin modificar la aplicación.
- **Estado:** limitación técnica pendiente de repetir; no se atribuye como defecto funcional confirmado.

- **RSP-desktop-MENU:** Omitida: Bootstrap CSS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-desktop-NAVIGATION:** Omitida: Bootstrap CSS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-desktop-OVERLAP:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-desktop-TEXT:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-desktop-FORMS-TABLES:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-desktop-CONSISTENCY:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-notebook-MENU:** Omitida: Bootstrap CSS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-notebook-NAVIGATION:** Omitida: Bootstrap CSS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-notebook-OVERLAP:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-notebook-TEXT:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-notebook-FORMS-TABLES:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-notebook-CONSISTENCY:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-tablet-MENU:** Omitida: Bootstrap CSS no cargó y Bootstrap JS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-tablet-NAVIGATION:** Omitida: Bootstrap CSS no cargó y Bootstrap JS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-tablet-OVERLAP:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-tablet-TEXT:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-tablet-FORMS-TABLES:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-tablet-CONSISTENCY:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-mobile-MENU:** Omitida: Bootstrap CSS no cargó y Bootstrap JS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-mobile-NAVIGATION:** Omitida: Bootstrap CSS no cargó y Bootstrap JS no cargó porque el entorno no resuelve cdn.jsdelivr.net.
- **RSP-mobile-OVERLAP:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-mobile-TEXT:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-mobile-FORMS-TABLES:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
- **RSP-mobile-CONSISTENCY:** Omitida: no cargó la hoja Bootstrap CDN; las métricas de presentación y geometría no representan el estilo previsto.
