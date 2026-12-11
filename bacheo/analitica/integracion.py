# Centro de gestión: navegación entre módulos y consulta de actividad.
# Selección de vistas analíticas internas; no ejecuta ETL ni escribe datos.
import os
import logging
from importlib import import_module

LOG = logging.getLogger(__name__) # Para registrar eventos y errores en el módulo de integración analítica
GESTION = 'Gestión de reportes e intervenciones'
VISTAS = {
    'Resumen operativo': ('panel_sql', 'mostrar_panel_sql'),
    'Inspecciones y cálculo integral': ('integral_ui', 'mostrar_integral'),
    'Mantenimiento y costos': ('mantenimiento_ui', 'mostrar_mantenimiento'),
}
PREFIJOS = ('olap_', 'exp_', 'nav_', 'integral_', 'mant_', 'mant_olap_', 'bi_modulo_interno', 'bi_sql_')

# Comprobamos si el entorno permite abrir la gestión local.
def habilitado_local(direccion):
    """Indica si la analítica interna está habilitada en la ejecución local, para evitar exponerla en despliegues públicos."""
    return os.name == 'nt' and direccion == '127.0.0.1'

def limpiar_analitica(estado):
    for clave in list(estado):
        if isinstance(clave, str) and clave.startswith(PREFIJOS):
            estado.pop(clave, None)

INICIO = 'Panel de trabajo'
CLAVE = 'bi_modulo_interno'
TARJETAS = (
    (GESTION, 'Gestión operativa', 'Reportes e intervenciones', ':material/assignment:'),
    ('Resumen operativo', 'Inteligencia de negocios', 'Indicadores y resultados', ':material/monitoring:'),
    ('Inspecciones y cálculo integral', 'Inspección técnica', 'Mediciones y cálculo integral', ':material/straighten:'),
    ('Mantenimiento y costos', 'Análisis económico', 'Mantenimiento y recursos', ':material/account_balance_wallet:'),
)

# Navegación interna: la vista seleccionada se guarda en el estado de sesión.
def _ir(st, vista):
    st.session_state[CLAVE] = vista

# Consulta del resumen de actividad cuando el técnico lo solicita.
def _actividad(st):
    """Consulta solo por petición y conserva el corte de la última lectura."""
    from datetime import datetime
    clave = 'bi_sql_inicio_actividad'
    with st.container(border=True, key='bi_actividad'):
        st.subheader('Resumen de actividad')
        st.caption('Registros operativos SQL Server, incluidas simulaciones. No son estadísticas municipales.')
        if st.button('Consultar actividad', key='bi_sql_inicio_actualizar', icon=':material/refresh:'):
            st.session_state.pop(clave, None)
            try:
                from bacheo.datos.resumen_sql import cargar_actividad
                with st.spinner('Consultando SQL Server…'):
                    fila = cargar_actividad()
                st.session_state[clave] = (fila, datetime.now().astimezone().isoformat(timespec='seconds'))
            except Exception:
                LOG.exception('No se pudo consultar la actividad')
                st.warning('No se pudo recuperar la actividad. Puedes abrir los módulos igualmente.')
        datos = st.session_state.get(clave)
        if datos is None:
            st.caption('Consulta SQL Server para mostrar los indicadores actuales.')
            return
        fila, hora = datos
        from bacheo.datos.resumen_sql import ACTIVIDAD
        from bacheo.ui.componentes import indicadores_modulo
        # Preparar las tarjetas sin confundir un dato ausente con un conteo cero.
        valores = []
        for etiqueta, k in ACTIVIDAD:
            if fila.get(k) is None:
                valor = 'Sin dato'
            else:
                valor = fila[k]
            valores.append((etiqueta, valor))
        indicadores_modulo(st, valores, titulo='Actividad interna')
        st.caption(f'Hora de consulta: {hora}. Fuente: base operativa; no es el corte del DW.')

# Tarjetas de acceso a los cuatro módulos del centro técnico.
def _tarjeta_modulo(st, indice, *, ancho='stretch'):
    vista, titulo, descripcion, icono = TARJETAS[indice]
    with st.container(border=True, key=f'bi_tarjeta_{indice}', width=ancho,
                        horizontal=True, horizontal_alignment='distribute',
                        vertical_alignment='center', gap='small'):
        with st.container(key=f'bi_modulo_texto_{indice}', width='content', gap='xxsmall'):
            st.markdown(f'{icono}  **{titulo}**')
            st.caption(descripcion)
        st.button('Abrir módulo', icon=':material/arrow_forward:', width='content',
                    key=f'bi_modulo_interno_abrir_{vista}', on_click=_ir, args=(st,vista),
                    help=f'Abrir {titulo}')

def _panel(st):
    with st.container(key='bi_panel_titulo'):
        st.markdown('## Centro de gestión vial')
        st.markdown('Espacio técnico · Entorno local')
    for inicio in (0, 2):
        columnas = st.columns(2, gap='small')
        for indice, col in enumerate(columnas, start=inicio):
            with col:
                _tarjeta_modulo(st, indice)
    _actividad(st)

# Seleccionamos la vista y cargamos únicamente el módulo solicitado.
def seleccionar_modulo(st):
    """True exclusivamente para la gestión habitual; las vistas se cargan bajo demanda."""
    if not st.session_state.get('acceso_tecnico'):
        return False
    if not habilitado_local(st.get_option('server.address')):
        st.caption('Análisis interno disponible únicamente en la ejecución local habilitada.')
        return True
    vista = st.session_state.get(CLAVE, INICIO)
    if vista not in (INICIO, GESTION, *VISTAS):
        st.session_state[CLAVE] = INICIO
        vista = INICIO
    if vista == INICIO:
        _panel(st)
        return False
    st.button('Volver al panel de trabajo', icon=':material/arrow_back:', key='bi_modulo_interno_volver', on_click=_ir, args=(st,INICIO))
    if vista == GESTION:
        from bacheo.ui.componentes import encabezado_modulo
        encabezado_modulo(st, 'Gestión operativa', 'Reportes e intervenciones')
        return True
    modulo, funcion = VISTAS[vista]
    try:
        render = getattr(import_module(f'bacheo.analitica.{modulo}'), funcion)
        render()
    except Exception:
        LOG.exception('Error en módulo analítico interno: %s', modulo)
        st.error('No se pudo mostrar el módulo. Revisa la terminal local.')
    return False
