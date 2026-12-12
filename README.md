# Cuando la calle cuesta

**La ciencia de datos en el impacto social**

Bacheo Inteligente es un prototipo universitario para apoyar la gestión del mantenimiento vial en Chalco, Estado de México. Integra reportes ciudadanos, inspecciones técnicas, cálculo de volúmenes, análisis económico y una propuesta de atención priorizada.

**Universidad Nacional Rosario Castellanos · Licenciatura en Ciencias de Datos para Negocios · Unidad Académica Chalco**

[Consultar aplicación en línea](https://clcbacheochalco.streamlit.app/)

## Funcionamiento

El ciudadano registra un reporte mediante su ubicación, descripción y fotografía opcional. Recibe un folio CLC para consultar su seguimiento. El personal técnico puede revisar el reporte, registrar las condiciones del daño, estimar su volumen, documentar la prioridad y dar seguimiento al mantenimiento.

El centro de gestión vial reúne cuatro módulos:

| Módulo | Función |
| --- | --- |
| Gestión operativa | Reportes, inspecciones, evaluaciones e intervenciones. |
| Inteligencia de negocios | Indicadores, orden de atención y contexto territorial. |
| Inspección técnica | Mediciones y cálculo integral por secciones transversales. |
| Análisis económico | Mantenimiento preventivo y correctivo, costos y recursos. |

El orden de atención considera la prioridad técnica registrada y la antigüedad del reporte como criterio de desempate. Los casos pendientes de evaluación y las intervenciones en seguimiento se presentan por separado. Los antecedentes de accidentes y centros educativos complementan la evaluación; su cercanía no determina por sí sola una probabilidad de siniestro.

## Tecnologías

Python, Streamlit, SQL Server, Pandas, Altair, Folium, Shapely y PyODBC. El modelo dimensional de SQL Server organiza los registros para su análisis mediante dimensiones y tablas de hechos.

## Ejecución

La aplicación funciona en dos entornos:

- **Local (Windows):** conexión a SQL Server, registro persistente y gestión técnica autenticada. Los módulos analíticos requieren la dirección local `127.0.0.1`.
- **Demostración (Linux, macOS y Streamlit Cloud):** recorrido interactivo con reportes simulados y fuentes territoriales reales. Los datos de práctica permanecen en la sesión y no se guardan en SQL Server.

### 1. Instalar dependencias

En Windows, desde CMD y en la carpeta del repositorio:

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

En Linux o macOS, para la demostración:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Preparar SQL Server (solo en Windows)

Para una instalación nueva, se requiere SQL Server, SQL Server Management Studio (SSMS), Microsoft ODBC Driver for SQL Server y acceso integrado de Windows a la instancia.

Ejecutar los scripts de `sql/` en este orden, sobre una instancia preparada para la instalación:

| Archivo | Función |
| --- | --- |
| `Database Chalco.sql` | Crea `BacheoChalco`, sus tablas, relaciones, fuentes y usuario técnico. |
| `Procedimientos y vistas.sql` | Crea las operaciones y consultas de la aplicación. |
| `Reportes municipales.sql` | Incorpora los 75 reportes municipales. |
| `Contexto territorial.sql` | Crea y carga los catálogos de accidentes, centros educativos y comunidades. |
| `Data Warehouse Chalco.sql` | Crea `DW_BacheoChalco`, las dimensiones, hechos y vistas de extracción. |
| `Consultas de verificacion.sql` | Consulta los datos operativos y analíticos. |

En los dos scripts de carga, `@Aplicar = 0` permite revisar los registros; cambiar a `1` y ejecutar el archivo completo para realizar la carga. El almacén de datos requiere un proceso ETL independiente para poblar sus tablas; los paneles de la aplicación consultan la base operativa. No se incluyen paquetes SSIS en este repositorio.

Si ya existe una instalación funcional, no es necesario recrear las bases ni ejecutar los scripts de creación. Respalda los datos antes de realizar cambios en SQL Server.

Copia la configuración de ejemplo:

```bat
copy .env.example .env
```

Edita `.env` con los datos de tu instancia:

```dotenv
SQL_SERVER=DESKTOP-TU_EQUIPO\SQLEXPRESS
SQL_DATABASE=BacheoChalco
SQL_DRIVER=ODBC Driver 17 for SQL Server
TECH_USER_ID=
TECH_PASSWORD_HASH=
```

Asigna a `TECH_USER_ID` el identificador del usuario técnico obtenido en `Database Chalco.sql` o consultado en `dbo.usuario_interno`. Genera la contraseña de acceso técnico con:

```bat
python herramientas/generar_clave.py
```

Copia el hash generado en `.env`. Este archivo es privado y no debe publicarse.

### 3. Iniciar la aplicación

```bat
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Abre [http://127.0.0.1:8501](http://127.0.0.1:8501). Desde **Acerca de** puedes ingresar al centro de gestión vial. En el entorno de demostración no se necesita configurar SQL Server ni una contraseña técnica.

## Datos de referencia

| Fuente | Registros y utilidad |
| --- | --- |
| [Gobierno de Chalco — Reportes de bacheo](https://datosabiertos.chalco.gob.mx/repositorio/reportes-de-bacheo/) | 75 registros administrativos del corte del 2 de junio de 2026. |
| [INEGI — ATUS](https://www.inegi.org.mx/programas/accidentes/) | 1,255 accidentes georreferenciados de 2025. |
| [Gobierno de Chalco — Catálogo de escuelas](https://datosabiertos.chalco.gob.mx/repositorio/catalogo-de-escuelas-de-chalco/) | 473 registros educativos. |
| [Gobierno de Chalco — Comunidades Bando 2026](https://datosabiertos.chalco.gob.mx/repositorio/comunidades-bando-2026/) | 55 registros territoriales. |
| [INEGI — Red Nacional de Caminos](https://www.inegi.org.mx/programas/rnc/) | Capa vial local de referencia. Mapa base: OpenStreetMap. |
| [SICT — Manual de deterioros superficiales](https://normas.imt.mx/storage/normativa/M-CSV-CAR-1-03-008-23.pdf) | Criterios de clasificación técnica. |

Se conservan los archivos originales de las fuentes territoriales y los CSV preparados para la demostración. Los reportes municipales son registros administrativos; no equivalen a inspecciones verificadas. No se suman con los registros de demostración ni se interpretan como un inventario de daños únicos.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `app.py` | Inicio de la aplicación. |
| `bacheo/` | Portal, cartografía, datos, gestión técnica, análisis y demostración. |
| `datos_publicos/` | Fuentes oficiales, contexto territorial y copia de seguimiento. |
| `datos_locales/` | Capa vial, GeoPackage de referencia y metadatos. |
| `datos_privados/` | Directorio local para evidencias; no incluye archivos personales. |
| `sql/` | Modelo relacional, operaciones, cargas y modelo dimensional. |
| `herramientas/` | Generación de claves, preparación cartográfica y exportación pública. |
| `docs/` | Manual SICT y diccionario de datos ATUS. |
| `.streamlit/` | Configuración visual de Streamlit. |
| `requirements.txt` | Dependencias de la aplicación. |

La capa vial ya está preparada. Si necesitas regenerarla, instala `requirements-cartografia.txt` y ejecuta `python herramientas/crear_capa_local.py --archivo datos_locales/red_vial_chalco.gpkg`.

Para generar una copia pública de seguimiento desde SQL Server, utiliza `python herramientas/exportar_publico.py`. Revisa y autoriza los registros antes de publicar el JSON. La copia es de solo lectura y no se sincroniza en tiempo real.

## Alcance

Este prototipo es académico; no es un servicio municipal oficial. El cálculo integral aproxima el volumen geométrico a partir de las mediciones ingresadas, y la prioridad es una decisión técnica documentada. Las mediciones e intervenciones simuladas no representan obras ejecutadas ni costos reales. No publicar configuraciones privadas, credenciales ni evidencias personales.
