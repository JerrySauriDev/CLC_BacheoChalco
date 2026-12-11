# Cuando la calle cuesta: la ciencia de datos en el impacto social

Es un prototipo universitario para explorar cómo se puede documentar el camino de un reporte ciudadano: desde ubicar un desperfecto vial hasta registrar su inspección, prioridad y posible mantenimiento. La aplicación combina una interfaz web, cartografía, análisis de datos y, en su ejecución local para Windows, una base de datos SQL Server.

> **Importante:** no es un servicio municipal oficial ni sustituye una inspección profesional. Los reportes, prioridades, mediciones y costos del prototipo no demuestran obras realizadas ni impacto social. La prioridad es una decisión documentada de atención; no es una probabilidad de accidente.

## Dos formas de usar el proyecto

El comportamiento depende del sistema operativo:

| Entorno | Qué ofrece | Dónde quedan los datos |
|---|---|---|
| **Windows local** | Portal ciudadano, mapa, reportes con folio CLC, seguimiento y centro técnico conectado a SQL Server. | Los registros operativos se guardan en la base SQL Server configurada. |
| **No Windows** | Recorrido de demostración para practicar reportes, inspecciones, cálculos e intervenciones. | Datos ficticios en la sesión actual; no se guardan en SQL Server ni en disco. Los folios llevan el prefijo `DEMO-CLC`. |

El panel público y el mapa pueden mostrar por separado una copia histórica de datos municipales y una exportación pública del prototipo. Son fuentes independientes, no una consulta en tiempo real de la base operativa.

## Cómo funciona el flujo

### 1. La ciudadanía registra un reporte

La persona ubica el desperfecto en el mapa, usa opcionalmente el GPS o introduce coordenadas. Puede revisar una sugerencia de vialidad cercana, corregirla y confirmarla; la cercanía del punto no comprueba por sí sola cuál calle es la correcta. Después describe lo que observa y, si lo desea, adjunta una fotografía.

En Windows, el reporte se envía a SQL Server y la aplicación muestra el folio CLC que devuelve la base. En la demostración, se genera un folio DEMO-CLC y el reporte solo existe en esa sesión. La descripción ciudadana representa una observación, no un diagnóstico técnico.

### 2. El personal técnico revisa el reporte

En el entorno local, el acceso técnico está separado del portal ciudadano. El flujo permite revisar reportes, asociarlos con un bache o tramo, registrar una inspección y documentar una prioridad. La interfaz también contempla mediciones, evidencia fotográfica, materiales e intervenciones preventivas o correctivas.

La severidad del daño y la prioridad de atención son conceptos distintos. Las referencias abreviadas del catálogo SICT ayudan a documentar la clasificación del deterioro, pero el catálogo no diagnostica el pavimento ni asigna automáticamente una prioridad. Algunas claves internas del prototipo tampoco son códigos normativos publicados por la SICT (Secretaría de Infraestructura, Comunicaciones y Transportes [SICT], 2023).

### 3. Se estiman volúmenes por secciones

Cuando se registran áreas de secciones transversales a lo largo de una distancia, el módulo estima el volumen sumando prismas trapezoidales:

`V = Σ [(Aᵢ + Aᵢ₊₁) / 2] × (xᵢ₊₁ − xᵢ)`

Aquí, `A` es el área de cada sección y `x` su posición longitudinal. Es una aproximación numérica de la integral definida mediante trapecios (OpenStax, s. f.). El resultado es una estimación basada en las mediciones ingresadas: no certifica el volumen real de material utilizado. Si hay varias mediciones de un mismo bache, sumarlas tampoco equivale necesariamente a contar volumen físico único.

### 4. Se consulta el seguimiento y los indicadores

El portal permite consultar un folio y mostrar los datos autorizados disponibles. La publicación distingue registros operativos de evidencia observada, validada y aprobada; una foto o una medición pendiente de revisión no se presenta como evidencia aprobada.

El centro de gestión local incluye cuatro áreas: gestión de reportes e intervenciones, inteligencia de negocios, inspección y cálculo integral, y análisis de mantenimiento y costos. Los indicadores SQL se consultan cuando la persona los solicita. En Inteligencia de negocios, el orden de atención reúne los daños con prioridad técnica vigente, primero alta, después media y baja; la antigüedad del reporte desempata. Se distinguen los casos por verificar y los trabajos programados. En la demostración se aplica el mismo orden únicamente a los registros ficticios de la sesión. Las lecturas relacionadas usan una transacción con aislamiento `SERIALIZABLE` para procurar un corte consistente durante la consulta; ese nivel controla el comportamiento de lectura y bloqueo de SQL Server (Microsoft, 2026).

El resumen cuenta cada tabla por separado. Sus conteos no deben sumarse como si tuvieran la misma granularidad. Las proporciones de calidad se calculan sobre registros observados y validados; si no hay denominador, se muestran como no disponibles, no como 0 %. El Data Warehouse se mantiene aparte de la interfaz: no se requiere SSAS, OLAP ni MDX para iniciar la aplicación.

## Arquitectura, en breve

```mermaid
flowchart LR
    U[Portal ciudadano] --> P[Aplicación Streamlit]
    P -->|Windows local| S[(SQL Server operativo)]
    S --> T[Gestión técnica e indicadores]
    P -->|No Windows| D[Demostración por sesión]
    D --> D1[Estado temporal y ficticio]
    M[CSV histórico y copia pública JSON] --> P
    G[GeoJSON y GeoPackage local] --> P
    S -. ETL y Data Warehouse existentes, independientes .-> W[(Data Warehouse)]
```

Streamlit vuelve a ejecutar el script cuando hay interacciones; la aplicación usa el estado de sesión para conservar selecciones y datos temporales entre esas ejecuciones (Streamlit, s. f.). En particular, el ejercicio de demostración mantiene sus registros separados por sesión y no los convierte en reportes reales.

## Requisitos para el modo local

- Windows y Python compatible con las dependencias del proyecto (el código requiere Python 3.10 o posterior).
- SQL Server con la base operativa del proyecto ya configurada y las versiones de esquema que requieren sus módulos. Esta carpeta **no es un instalador de una base vacía**.
- Un controlador ODBC de Microsoft para SQL Server instalado en Windows; el nombre del controlador debe coincidir con `SQL_DRIVER`.
- Acceso de Windows a la instancia y base configuradas. La conexión del código usa autenticación integrada de Windows.

La aplicación inicia en `127.0.0.1`, es decir, en la computadora local. La gestión analítica local está condicionada a esa ejecución en Windows; no publiques el servidor ni cambies su dirección para exponer el área técnica.

## Instalación y ejecución en Windows

Abre en VS Code la carpeta que contiene `app.py`. En PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env` con el nombre de tu instancia y base, además del controlador ODBC instalado:

```dotenv
SQL_SERVER=MI_EQUIPO\SQLEXPRESS
SQL_DATABASE=BacheoChalco
SQL_DRIVER=ODBC Driver 17 for SQL Server
TECH_USER_ID=
TECH_PASSWORD_HASH=
```

Los valores anteriores son ejemplos: usa los de tu instalación. Para crear el hash de la contraseña técnica, ejecuta `python herramientas\generar_clave.py` y pega en `.env` únicamente la línea `TECH_PASSWORD_HASH` que imprime la herramienta. El identificador técnico se obtiene al preparar la configuración SQL correspondiente.

Inicia la aplicación:

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Después abre [http://127.0.0.1:8501](http://127.0.0.1:8501).

### Antes de conectar una base

Los scripts de `sql/` preparan objetos o funciones concretos sobre una base existente; no constituyen una migración automática desde cero. Por ejemplo, `sql/00_configuracion_inicial.sql` presupone tablas y objetos anteriores, y la configuración técnica también comprueba requisitos de esquema. Los archivos de `sql/historico/` y los scripts del Data Warehouse son referencias de versiones previas, no pasos que deban ejecutarse a ciegas.

Confirma primero la versión y el estado de tu base con quien la administre. No ejecutes scripts históricos, DDL del Data Warehouse ni reinicios de identidad sobre una base en uso sin revisar su contenido y contar con un respaldo.

### Ejecutar la demostración

La demostración no requiere SQL Server ni configurar `.env`. Puede iniciarse en Windows o en otro sistema operativo compatible con las dependencias:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

La aplicación detecta `os.name` y activa automáticamente el recorrido temporal con datos ficticios. Los reportes, inspecciones y cambios de esta sesión no se guardan en SQL Server ni en disco.

### Dependencias opcionales

Para regenerar la capa local desde un GeoPackage:

```powershell
python -m pip install -r requirements-cartografia.txt
python herramientas\crear_capa_local.py --archivo datos_locales\red_vial_chalco.gpkg
```

Para preparar una copia pública desde una base operativa:

```powershell
python herramientas\exportar_publico.py
```

Revisa manualmente `datos_publicos/expedientes_publicos.json` antes de compartirlo: el exportador aplica una lista blanca de campos, pero los datos deben seguir una revisión institucional.

## Verificación básica

Instala las dependencias de desarrollo y cartografía:

```powershell
python -m pip install -r requirements-dev.txt
```

Comprueba que los archivos Python tengan una sintaxis válida:

```powershell
python -m compileall app.py bacheo herramientas
```

Si el repositorio incorpora una suite de pruebas, puede ejecutarse con:

```powershell
python -m pytest
```

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `app.py` | Configura la página y abre el portal. |
| `bacheo/ui/` | Navegación, portal ciudadano, formularios, componentes y estilos. |
| `bacheo/cartografia/` | Mapas, utilidades GPS y lectura de geometrías viales. |
| `bacheo/datos/` | Conexión SQL Server, consultas, publicación y análisis. |
| `bacheo/tecnico/` | Reglas y pantallas de inspección y gestión técnica. |
| `bacheo/analitica/` | Paneles de indicadores, integral y mantenimiento. |
| `bacheo/demo/` | Ejercicio de demostración con estado temporal por sesión. |
| `bacheo/utilidades/` | Validaciones, folios, formularios y referencias de clasificación. |
| `datos_publicos/` | CSV histórico, datos de referencia y copia JSON destinada a publicación. |
| `datos_locales/` | Capa geográfica y metadatos de vialidades. |
| `sql/` | Scripts de configuración, lecturas del Data Warehouse y referencias históricas. |
| `herramientas/` | Utilidades locales de configuración y migración de archivos. |

## Datos, seguridad y límites

- `.env` contiene configuración local y está excluido del repositorio. No publiques credenciales, hashes, fotografías privadas ni datos de conexión. `.env.example` solo sirve de plantilla.
- El modo de demostración es ficticio y temporal. No uses sus resultados como datos de campo.
- El CSV municipal es una copia histórica, no una conexión en vivo. Sus cifras y comunidades se analizan aparte de los registros operativos.
- El mapa puede combinar capas visuales, pero eso no convierte fuentes distintas en un único conjunto comparable. La capa de vialidades ofrece sugerencias geográficas; la persona usuaria debe confirmarlas.
- Los indicadores describen registros disponibles en la base configurada. No acreditan por sí mismos cobertura municipal, exactitud de cálculos, ahorro, reducción de accidentes ni ejecución de obras.
- Las consultas de la interfaz no sustituyen el control de acceso, respaldo, revisión de cambios ni políticas de privacidad que requiere un despliegue institucional.

## Referencias

Microsoft. (2026, 2 de noviembre). *SET TRANSACTION ISOLATION LEVEL (Transact-SQL)*. Microsoft Learn. https://learn.microsoft.com/en-us/sql/t-sql/statements/set-transaction-isolation-level-transact-sql

OpenStax. (s. f.). *3.6 Numerical integration*. En *Calculus volume 2*. Rice University. https://openstax.org/books/calculus-volume-2/pages/3-6-numerical-integration

Secretaría de Infraestructura, Comunicaciones y Transportes. (2023, 6 de diciembre). *Manual M-CSV-CAR-1-03-008/23* [Referencia de catálogo de deterioros de pavimentos usada por el prototipo].

Streamlit. (s. f.). *Session state*. Streamlit documentation. https://docs.streamlit.io/develop/concepts/architecture/session-state
