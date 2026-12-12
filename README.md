# Cuando la calle cuesta

## Ciencia de datos en el impacto social

Aplicación universitaria desarrollada con **Streamlit** para documentar el recorrido de reportes de baches en Chalco, Estado de México: ubicación ciudadana, seguimiento por folio, inspección técnica, cálculo integral de secciones, priorización y mantenimiento.

El proyecto combina un portal ciudadano, cartografía local, análisis estadístico, SQL Server y una demostración por sesión. Es un prototipo académico: no es un servicio municipal oficial, no acredita la existencia de obras ni sustituye una inspección profesional.

## Estado de la aplicación

La aplicación selecciona su modo según el sistema operativo:

| Entorno | Comportamiento | Persistencia |
|---|---|---|
| Windows | Intenta conectar el portal y el centro técnico con SQL Server mediante la configuración de `.env`. | Reportes y operaciones registradas en la base configurada. |
| Otro sistema operativo | Activa el recorrido de demostración con datos ficticios. | Datos temporales en `st.session_state`; se pierden al reiniciar o cambiar de sesión. |

En Windows local, el acceso técnico es un módulo separado del portal público y solo está habilitado al ejecutar Streamlit en `127.0.0.1`.

## Funcionalidades

- Captura de ubicación mediante mapa, coordenadas o geolocalización.
- Sugerencia aproximada de vialidad a partir de la capa cartográfica local.
- Registro de observaciones ciudadanas y fotografías temporales.
- Consulta pública de seguimiento por folio.
- Gestión técnica de reportes, validación, severidad y prioridad.
- Clasificación orientativa con referencias del catálogo SICT.
- Estimación de volumen mediante integración trapezoidal con secciones transversales.
- Programación y seguimiento de intervenciones de mantenimiento.
- Indicadores operativos, costos hipotéticos y análisis territorial y temporal.
- Vista separada de la copia histórica municipal en formato CSV.

La prioridad es una decisión documentada y no una probabilidad de accidente. Las imágenes, mediciones y registros simulados no deben presentarse como evidencia física aprobada.

## Tecnologías

- Python y Streamlit.
- Pandas y Altair para análisis y visualización.
- Folium y Streamlit-Folium para mapas.
- Shapely y Pyproj para la preparación geoespacial.
- PyODBC y Microsoft SQL Server para el modo local.
- Python-dotenv para la configuración local.

## Requisitos

### Demostración en otro sistema operativo

- Python compatible con las dependencias de `requirements.txt`.
- Una ejecución local de Streamlit.
- No se requiere SQL Server ni archivo `.env`.

### Modo local en Windows

- Windows.
- Python compatible con las dependencias del proyecto.
- Microsoft SQL Server con una base preparada.
- Microsoft ODBC Driver for SQL Server instalado.
- Acceso de Windows integrado a la instancia y base configuradas.
- Archivos SQL de configuración y objetos requeridos por el esquema existente.

Esta carpeta no contiene un instalador automático de una base vacía. Los scripts SQL deben aplicarse y revisarse sobre una base administrada.

## Instalación

Desde la carpeta del repositorio, abre una terminal de PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env` con los datos de tu equipo:

```dotenv
SQL_SERVER=DESKTOP-TU_EQUIPO\SQLEXPRESS
SQL_DATABASE=BacheoChalco
SQL_DRIVER=ODBC Driver 17 for SQL Server
TECH_USER_ID=
TECH_PASSWORD_HASH=
```

`SQL_SERVER`, `SQL_DATABASE` y `SQL_DRIVER` son utilizados por la conexión a SQL Server.

Para crear el hash de una contraseña técnica:

```powershell
python herramientas\generar_clave.py
```

La herramienta solicita la contraseña y genera una línea que debe asignarse a `TECH_PASSWORD_HASH`. `TECH_USER_ID` debe corresponder a un usuario técnico o administrador registrado en la base.

## Ejecución

Inicia la aplicación:

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Abre:

[http://127.0.0.1:8501](http://127.0.0.1:8501)

### Ejecutar la demostración

En Windows, instala las dependencias y inicia la aplicación normalmente. Para el recorrido ficticio sin SQL Server, ejecútala desde un sistema operativo distinto de Windows:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

En demostración aparecen folios con prefijo `DEMO-CLC`. Los reportes, inspecciones, prioridades e intervenciones se conservan únicamente durante la sesión actual.

## Base de datos

Los archivos SQL se encuentran en `sql/`:

- `Database Chalco.sql`: creación o preparación del modelo principal.
- `Procedimientos y vistas.sql`: procedimientos y vistas operativas.
- `Reportes municipales.sql`: referencias de reportes municipales.
- `Contexto territorial.sql`: contexto territorial y tablas relacionadas.
- `Data Warehouse Chalco.sql`: esquema analítico opcional.
- `Consultas de verificacion.sql`: verificaciones de la configuración.

Estos archivos no forman una migración automática y pueden depender unos de otros. Confirma su versión y ejecuta únicamente los objetos que correspondan a tu entorno, contando con un respaldo y con autorización del administrador.

La aplicación comprueba que existan, al menos:

- `dbo.sp_registrar_reporte`.
- `dbo.v_seguimiento_ciudadano_v31`.
- Las tablas y procedimientos técnicos y analíticos requeridos por los módulos abiertos.

No publiques `server.address = 0.0.0.0` ni cambies la dirección local si deseas mantener aislada la gestión técnica.

## Preparación cartográfica

El repositorio ya incluye una copia de la red vial en `datos_locales/vialidades_chalco.geojson`.

Para regenerarla desde un GeoPackage recortado:

```powershell
python -m pip install -r requirements-cartografia.txt
python herramientas\crear_capa_local.py --archivo datos_locales\red_vial_chalco.gpkg
```

El comando puede aceptar `--capa` para seleccionar una de las capas lineales del GeoPackage y `--salida` para cambiar el archivo de destino.

## Copia pública

Para generar `datos_publicos/expedientes_publicos.json` desde una base operativa:

```powershell
python herramientas\exportar_publico.py
```

El exportador usa una lista blanca de campos y excluye descripciones, datos de contacto, rutas privadas y fotografías. Antes de compartir el JSON debes revisar manualmente su contenido y confirmar que los registros son publicables.

La copia pública es de solo lectura. Su fecha `generado_utc` indica cuándo se creó; no representa una actualización en tiempo real.

## Verificación básica

Comprueba la sintaxis de Python:

```powershell
python -m compileall app.py bacheo herramientas
```

El repositorio no incluye actualmente un manifiesto `requirements-dev.txt` ni una suite de pruebas automatizadas configurada. Usa la aplicación y los flujos principales como verificación manual hasta incorporar una suite formal.

## Arquitectura

```mermaid
flowchart LR
    C[Ciudadanía] --> P[Portal Streamlit]
    T[Técnico local] --> G[Centro de gestión]
    P -->|Windows| S[(SQL Server)]
    G --> S
    P -->|Otro sistema operativo| D[Estado ficticio por sesión]
    L[GeoJSON local] --> P
    CSV[CSV histórico municipal] --> P
    S --> J[Exportación pública JSON]
```

Las fuentes municipal histórica, prototipo operativo y demostración permanecen separadas. Los indicadores no deben compararse ni sumarse como si representaran el mismo universo de registros.

## Cálculo integral

Para mediciones con posición longitudinal `x` y área transversal `A`, el volumen se aproxima con la regla del trapecio:

```text
V = Σ [(Aᵢ + Aᵢ₊₁) / 2] × (xᵢ₊₁ − xᵢ)
```

El resultado es una estimación geométrica basada en las secciones ingresadas. No certifica material utilizado ni volumen físico de un bache.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `app.py` | Configuración principal y arranque de Streamlit. |
| `bacheo/ui/` | Portal, navegación, componentes, estilos y fotografías. |
| `bacheo/cartografia/` | Mapas, GPS y servicios de vialidades. |
| `bacheo/datos/` | SQL Server, publicaciones, reportes históricos y análisis. |
| `bacheo/tecnico/` | Acceso técnico y lógica de gestión e inspección. |
| `bacheo/analitica/` | Paneles SQL, integral y mantenimiento. |
| `bacheo/demo/` | Recorrido ficticio con estado temporal por sesión. |
| `bacheo/utilidades/` | Folios, formularios, validaciones y catálogo SICT. |
| `datos_publicos/` | CSV histórico y datos preparados para publicación. |
| `datos_locales/` | Capa vial y metadatos locales. |
| `sql/` | Scripts SQL del modelo operativo y analítico. |
| `herramientas/` | Generación de claves, preparación cartográfica y migración/exportación. |
| `docs/` | Referencias y documentación auxiliar. |

## Datos, seguridad y límites

- `.env` contiene configuración local y no debe compartirse ni versionarse.
- No publiques contraseñas, hashes técnicos, fotografías privadas ni cadenas de conexión.
- El CSV municipal es una copia histórica; no representa el seguimiento en tiempo real.
- La capa vial ofrece una sugerencia geográfica que debe confirmarse.
- Los registros observados pueden separarse de los simulados según su procedencia y validación.
- Los indicadores no acreditan por sí mismos cobertura municipal, ahorro, reducción de accidentes o ejecución de obras.
- La aplicación requiere controles institucionales de acceso, respaldo, privacidad y auditoría para un despliegue real.

## Referencias

- Microsoft. (2026). *SET TRANSACTION ISOLATION LEVEL (Transact-SQL)*. Microsoft Learn. https://learn.microsoft.com/en-us/sql/t-sql/statements/set-transaction-isolation-level-transact-sql
- OpenStax. (s. f.). *3.6 Numerical integration*. *Calculus Volume 2*. https://openstax.org/books/calculus-volume-2/pages/3-6-numerical-integration
- Secretaría de Infraestructura, Comunicaciones y Transportes. (2023). *Manual M-CSV-CAR-1-03-008/23*.
- Streamlit. (s. f.). *Session state*. https://docs.streamlit.io/develop/concepts/architecture/session-state
