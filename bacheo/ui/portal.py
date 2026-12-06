# Navegación, reportes ciudadanos y consulta de seguimiento.

"""Portal público con gestión técnica aislada por ruta.
Streamlit + SQL Server + complemento geográfico.
Mantiene las operaciones existentes; se cambia presentación y navegación.
"""
import logging
import os
import altair as alt
import pandas as pd
from decimal import Decimal
from pathlib import Path

import streamlit as st
from streamlit_geolocation import streamlit_geolocation

from bacheo.utilidades.archivos import guardar_fotografia, obtener_foto_segura, borrar_foto
from bacheo.ui.fotografias import elegir_fotografia
from bacheo.datos.db import (comprobar_conexion, registrar_reporte, consultar_folio, listar_expedientes_mapa,
                guardar_georreferencia, registrar_evidencia, localizacion_por_folio,
                foto_final_publicada)
from bacheo.cartografia.geo_servicios import CHALCO_CENTRO, consultar_vialidades_cercanas, capa_local_disponible
from bacheo.cartografia.mapas_ui import crear_mapa, mapa_clic
from bacheo.cartografia.gps_utiles import normalizar_lectura_gps
from bacheo.datos.datos_municipales import leer_reportes_municipales
from bacheo.datos.publicacion import leer_copia_publica, buscar_folio_en_copia
from bacheo.datos.analisis_reportes import (
    normalizar_prototipo, normalizar_municipal, filtrar_registros,
    conteos_por_categoria, serie_mensual, resumen,
)
from bacheo.ui.componentes import indicadores_compactos, ranking_compacto, etiqueta_zona, semaforo_prioridades
from bacheo.tecnico.tecnico_ui import panel_tecnico
from bacheo.utilidades.validaciones import validar_reporte, validar_folio
from bacheo.utilidades.formularios import (
    TIPOS_CIUDADANOS, GRADOS_CIUDADANOS, componer_descripcion_ciudadana,
)
from bacheo.utilidades.catalogo_sict import (
    descripcion_ciudadana, descripcion_percepcion,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger('bacheo_inteligente')

# Consulta de vialidades cercanas para apoyar la captura del reporte.
def sugerir_calle_cache(lat_5,lon_5):
    return consultar_vialidades_cercanas(lat_5,lon_5)

def semaforo(nivel):
    # La prioridad se muestra tal como fue registrada, sin calcular riesgo.
    n = (nivel or 'PENDIENTE').upper()
    if n == 'ALTA':
        st.error('🔴 Prioridad alta · requiere atención preferente')
    elif n == 'MEDIA':
        st.warning('🟡 Prioridad media · seguimiento programable')
    elif n == 'BAJA':
        st.success('🟢 Prioridad baja · atención según programación')
    else:
        st.info('⚪ Pendiente de evaluación; no hay prioridad confirmada')

# Elegimos la fuente de los expedientes según el entorno disponible.
def pines_disponibles():
    if os.name != 'nt':
        copia = leer_copia_publica()
        st.session_state['mapa_fuente_copia'] = copia['generado_utc']
        return copia['registros']
    try:
        st.session_state['mapa_fuente_copia'] = None
        return listar_expedientes_mapa()
    except Exception:
        log.warning('Sin conexión SQL pública; usando copia de solo lectura si existe', exc_info=True)
        copia = leer_copia_publica()
        st.session_state['mapa_fuente_copia'] = copia['generado_utc']
        return copia['registros']

def encabezado(texto, subtitulo):
    st.header(texto)
    st.caption(subtitulo)

# Página de inicio e indicadores de referencia.
def pagina_inicio():
    """Portada y dashboard ciudadano para navegación solo en el menú global."""
    st.markdown('''<div class="bi-identity"><div class="bi-emblem">🛣️</div>
        <div><div class="bi-brand">Bacheo Inteligente</div>
        <div class="bi-claim">Chalco, Estado de México</div></div></div>''', unsafe_allow_html=True)
    st.markdown('''<section class="bi-hero bi-hero--landing">
        <div class="bi-kicker">CIENCIA DE DATOS · PARTICIPACIÓN CIUDADANA</div>
        <h1>Cuando la calle cuesta</h1>
        <p>Conocer el estado de nuestras calles es el primer paso para mejorar su mantenimiento.</p>
    </section>''', unsafe_allow_html=True)
    st.caption('Prototipo universitario · No es un servicio municipal oficial')
    if os.name != 'nt':
        from bacheo.demo.vistas import mostrar_contexto_demo
        mostrar_contexto_demo()
    from bacheo.ui.dashboard_publico import mostrar_dashboard_publico
    mostrar_dashboard_publico()
    if os.name != 'nt':
        from bacheo.demo.vistas import mostrar_resumen_ciudadano
        mostrar_resumen_ciudadano()
    with st.expander('Del aviso al mantenimiento'):
        if os.name != 'nt':
            st.write('Crea un aviso de práctica, conserva el folio DEMO y prueba la inspección, la prioridad y el mantenimiento desde Acerca de.')
        else:
            st.write('Reporta el daño con GPS o mapa, conserva tu folio y consulta su seguimiento. El personal técnico realiza las mediciones, evalúa prioridades y documenta intervenciones preventivas o correctivas.')

# Funciones de presentación de los resultados filtrados.
def _grafica_categorias(registros, *, campo, etiqueta, maximas=7, altura=240):
    """Barras horizontales compactas; alimentadas por los registros filtrados."""
    conteos = conteos_por_categoria(registros, campo, limite=maximas)
    if not conteos:
        st.info('Todavía no hay registros para graficar con estos filtros.')
        return
    if campo == 'zona':
        conteos = [(etiqueta_zona(nombre), cantidad) for nombre, cantidad in conteos]
    df = pd.DataFrame(conteos, columns=[etiqueta, 'Reportes'])
    orden = df[etiqueta].tolist()
    graf = (alt.Chart(df)
            .mark_bar(cornerRadiusEnd=4, color='#A94D61')
            .encode(x=alt.X('Reportes:Q', title='Reportes', axis=alt.Axis(tickMinStep=1)),
                    y=alt.Y(f'{etiqueta}:N', sort=orden, title=None,
                            axis=alt.Axis(labelLimit=175)),
                    tooltip=[alt.Tooltip(f'{etiqueta}:N', title=etiqueta),
                             alt.Tooltip('Reportes:Q', format='.0f')])
            .properties(height=altura))
    st.altair_chart(graf, use_container_width=True)

def _grafica_tendencia(registros):
    mensual = serie_mensual(registros)
    if not mensual:
        st.info('No hay fechas disponibles para elaborar una tendencia con estos filtros.')
        return
    df = pd.DataFrame(mensual, columns=['Mes', 'Reportes'])
    graf = (alt.Chart(df).mark_line(point=True, strokeWidth=2.5, color='#A94D61')
            .encode(x=alt.X('Mes:N', title='Mes de recepción', sort=df['Mes'].tolist()),
                    y=alt.Y('Reportes:Q', title='Reportes', axis=alt.Axis(tickMinStep=1)),
                    tooltip=['Mes:N', alt.Tooltip('Reportes:Q', format='.0f')])
            .properties(height=240))
    st.altair_chart(graf, use_container_width=True)
    st.caption('Frecuencia de registros recibidos por mes; no representa aparición de baches nuevos ni accidentes.')


def _panel_analisis(registros_prototipo, registros_municipales, mostrar_municipio):
    """Panel inferior derecho, no desplaza ni encoge el mapa superior."""
    st.markdown('#### Gráficas de reportes')
    fuentes = ['Prototipo'] + (['Archivo municipal'] if mostrar_municipio else [])
    if st.session_state.get('analisis_fuente') not in fuentes:
        st.session_state['analisis_fuente'] = 'Prototipo'
    origen = st.radio('Fuente para las gráficas', fuentes, horizontal=True,
                        key='analisis_fuente', label_visibility='visible')
    # No se combinan conteos de fuentes con distinta procedencia.
    if origen == 'Prototipo':
        seleccion = registros_prototipo
    else:
        seleccion = registros_municipales
    stats = resumen(seleccion)
    st.markdown(indicadores_compactos([
        ('Visibles', stats['total']),
        ('Finalizados', stats['finalizados']),
        ('Zonas', stats['zonas']),
    ], titulo=f'Indicadores del {origen.lower()} filtrados'), unsafe_allow_html=True)
    tabs = st.tabs(['Por zona', 'Seguimiento', 'Por fecha'])
    with tabs[0]:
        _grafica_categorias(seleccion, campo='zona', etiqueta='Zona', maximas=7, altura=245)
    with tabs[1]:
        _grafica_categorias(seleccion, campo='estado', etiqueta='Estado', maximas=8, altura=195)
        if origen == 'Archivo municipal':
            st.caption('El CSV municipal no incluye prioridades técnicas. No se asignan valores ficticios.')
    with tabs[2]:
        _grafica_tendencia(seleccion)
    st.caption('Las zonas del CSV son comunidades; en el prototipo se usan vialidades sugeridas. No son divisiones territoriales equivalentes. '
               'Cada fuente se cuenta por separado, sin sumar ni duplicar sus registros.')
    if origen == 'Archivo municipal':
        st.caption('Archivo abierto de Chalco, copia local: se analizan solo los registros con coordenadas publicadas. '
                   'Su estado refleja el archivo, no el seguimiento de esta aplicación.')
    else:
        st.caption('Datos del prototipo local, no obras oficiales. '
                   'La calle sugerida no equivale a una colonia confirmada.')

# Mapa de expedientes, semáforo y filtros de consulta.
def pagina_mapa():
    """Mapa principal arriba; al desplazarse se ven las gráficas a la derecha."""
    st.header('Mapa de reportes')
    st.caption('Selecciona un marcador para consultar su expediente. El archivo municipal histórico es una capa independiente.')
    if os.name != 'nt':
        from bacheo.demo.mapa_ui import mostrar_mapa_sesion
        mostrar_mapa_sesion()
    pines = pines_disponibles()
    if st.session_state.get('mapa_fuente_copia'):
        st.caption('Consulta pública en modo copia de solo lectura, última exportación: '
                   + str(st.session_state['mapa_fuente_copia'])
                   + '. No se actualiza en tiempo real; los reportes se registran mediante el entorno conectado a SQL Server.')
    prototipo = normalizar_prototipo(pines)
    mapa_col, panel_col = st.columns([2.05, 1], gap='medium')
    with panel_col:
        # Se reserva la primera posición: los conteos se conocen después de los filtros.
        # st.empty() permite mostrarlos aquí, sobre Ubicados y Finalizados, sin duplicar.
        espacio_semaforo = st.empty()
        st.markdown(indicadores_compactos([
            ('Ubicados', len(pines)),
            ('Finalizados', sum(x.get('estado') == 'FINALIZADO' for x in pines)),
        ], titulo='Reportes registrados en el prototipo'), unsafe_allow_html=True)
        st.caption('Indicadores del prototipo local; no son cifras de obras oficiales.')
        st.markdown('**Consulta el mapa**')
        busqueda = st.text_input('Folio (opcional)', placeholder='CLC-26-001', key='mapa_folio_filtro').strip().upper()
        mostrar_municipio = st.checkbox('Mostrar archivo municipal histórico',
                                        value=False, key='mapa_csv')
        municipio = []
        if mostrar_municipio:
            try:
                municipio = leer_reportes_municipales()
            except Exception:
                log.exception('No se pudo cargar el CSV municipal')
                st.warning('No se pudo cargar el archivo histórico municipal.')
        historicos = normalizar_municipal(municipio)
        todos = prototipo + historicos
        estados = st.multiselect(
            'Estado', options=sorted({r['estado'] for r in todos}),
            placeholder='Todos los estados', key='mapa_estados_filtro')
        prioridades = st.multiselect(
            'Prioridad', options=sorted({r['prioridad'] for r in prototipo if r['prioridad']}),
            placeholder='Todas las prioridades', key='mapa_prioridades_filtro')

        # únicamente existe, en algunos casos, una vialidad sugerida desde la capa local.
        with st.expander('Más filtros: comunidad, vialidad y fechas'):
            zonas = st.multiselect(
                'Comunidad municipal o vialidad sugerida',
                options=sorted({r['zona'] for r in todos}),
                placeholder='Todas las zonas', key='mapa_zonas_filtro')
            filtrar_fechas = st.checkbox('Limitar por fechas de recepción',
                                        value=False, key='mapa_activar_fechas')
            desde = hasta = None
            if filtrar_fechas:
                fechas = [r['fecha'] for r in todos if r['fecha'] is not None]
                if fechas:
                    min_fecha, max_fecha = min(fechas), max(fechas)
                    f1, f2 = st.columns(2, wrap=True)
                    with f1:
                        desde = st.date_input('Desde', value=min_fecha,
                                              key='mapa_fecha_desde')
                    with f2:
                        hasta = st.date_input('Hasta', value=max_fecha,
                                              key='mapa_fecha_hasta')
                    if desde > hasta:
                        st.warning('La fecha inicial no debe ser posterior a la final.')
                else:
                    st.info('No hay fechas registradas en la fuente visible.')
            st.caption('La base del prototipo no conserva todavía la colonia validada; '
                       'las vialidades son sugerencias cartográficas. El CSV sí incluye comunidad.')
        filtro = dict(folio=busqueda, estados=estados, prioridades=prioridades,
                      zonas=zonas, desde=desde, hasta=hasta)
        proto_visibles = filtrar_registros(prototipo, **filtro)
        muni_visibles = filtrar_registros(historicos, **filtro)
        visibles = [r['original'] for r in proto_visibles]
        muni_mapa = [r['original'] for r in muni_visibles]
        st.caption(f'Marcadores visibles: prototipo {len(visibles)} · archivo municipal {len(muni_mapa)}')
        cantidades = {nivel: sum(str(r.get('prioridad') or 'PENDIENTE').upper() == nivel
                                 for r in visibles)
                      for nivel in ('ALTA', 'MEDIA', 'BAJA')}
        cantidades['PENDIENTE'] = len(visibles) - sum(cantidades.values())
        # Se rellena la tarjeta reservada arriba de los indicadores.
        with espacio_semaforo.container():
            st.markdown(semaforo_prioridades(cantidades), unsafe_allow_html=True)
        st.page_link(PAG_REPORTAR, label='Reportar un daño', use_container_width=True)
        st.page_link(PAG_SEGUIMIENTO, label='Consultar mi folio', use_container_width=True)
        with st.expander('Acerca de los datos'):
            st.caption('Los marcadores morados proceden del archivo municipal histórico. '
                       'Esa fuente no proporciona prioridad de atención. '
                       'El estado de cada reporte del prototipo puede consultarse en su ficha.')

    with mapa_col:
        st.caption('Pulsa un marcador para ver el estado del reporte y los datos aprobados.')
        mapa_clic(
            crear_mapa(centro=CHALCO_CENTRO, zoom=13, marcadores=visibles, municipales=muni_mapa),
            key='mapa_reportes_v36', height=605,
        )

    st.divider()
    st.markdown('### Del reporte al análisis')
    izquierda, derecha = st.columns([1.05, 1], gap='medium')
    with izquierda:
        with st.expander('¿Cómo funciona Bacheo Inteligente?', expanded=True):
            st.markdown('**1. Reporta**')
            st.write('Ubica el daño con GPS o mapa, descríbelo y conserva tu folio para consultar el estado.')
            st.markdown('**2. Se evalúa**')
            st.write('El personal técnico verifica el pavimento, registra medidas y determina la atención.')
            st.markdown('**3. Consulta el resultado**')
            st.write('Revisa el seguimiento y los datos de reparación que hayan sido validados.')
        elegido = st.session_state.get('analisis_fuente', 'Prototipo')
        titulo_zonas = ('Comunidades con más reportes' if elegido == 'Archivo municipal' and mostrar_municipio
                        else 'Vialidades con más reportes')
        st.markdown(f'#### {titulo_zonas}')
        base_zonas = (muni_visibles if elegido == 'Archivo municipal' and mostrar_municipio
                        else proto_visibles)
        conteos = conteos_por_categoria(base_zonas, 'zona', limite=5)
        if conteos:
            st.markdown(ranking_compacto(conteos), unsafe_allow_html=True)
        else:
            st.caption('No hay reportes en la selección actual.')
        st.caption('Los resultados se actualizan con los mismos filtros del mapa. '
                   'No indican por sí mismos la gravedad ni el riesgo de accidente.')
    with derecha:
        _panel_analisis(proto_visibles, muni_visibles, mostrar_municipio)

# Registro ciudadano: ubicación, descripción y evidencia opcional.
def pagina_reportar():
    if os.name != 'nt':
        from bacheo.demo.vistas import mostrar_reporte_demo
        mostrar_reporte_demo()
        st.page_link(PAG_TECNICA, label='Practicar como personal técnico')
        return
    encabezado('Reportar un desperfecto vial','Ubícalo con tu dispositivo o selecciónalo en el mapa. No necesitas medirlo.')
    st.subheader('1. Ubica el desperfecto')
    st.caption('Si estás junto al daño, pulsa el botón de ubicación para que tu teléfono o navegador coloque el marcador. Debes autorizar el permiso. Si reportas desde otro lugar, selecciona directamente la calle en el mapa y proporciona detalles adicionales.')
    with st.container(border=True):
        st.markdown('**📍 Usar mi ubicación actual (opcional)**')
        st.caption('El navegador puede utilizar GPS, Wi-Fi u otras señales. Nunca registra tu posición automáticamente.')
        lectura_gps = streamlit_geolocation()
        gps = normalizar_lectura_gps(lectura_gps)
        if gps is not None:
            lat_gps, lon_gps, precision_gps = gps
            huella_gps = (lat_gps, lon_gps, precision_gps)
            if st.session_state.get('ultima_lectura_gps') != huella_gps:
                st.session_state['ultima_lectura_gps'] = huella_gps
                st.session_state['punto_reporte'] = (lat_gps, lon_gps)
                st.session_state['punto_reporte_origen'] = 'DISPOSITIVO'
                st.session_state['precision_gps_m'] = precision_gps
                st.session_state['sugerencias_via'] = []
                st.session_state['calle_reporte'] = ''
                st.session_state['ultimo_nombre_calle'] = ''
                st.rerun()
        elif isinstance(lectura_gps, dict) and lectura_gps.get('error'):
            st.info('No se pudo obtener la ubicación del navegador. Revisa el permiso o selecciona el punto manualmente.')
        if st.session_state.get('punto_reporte_origen') == 'DISPOSITIVO':
            prec = st.session_state.get('precision_gps_m')
            st.success('Ubicación del dispositivo aplicada al marcador. Puedes moverla sobre el mapa antes de guardar.')
            if prec is not None:
                st.caption(f'Precisión estimada por el navegador: ±{prec:.0f} m (no es exactitud garantizada).')
                if prec > 100:
                    st.warning('La ubicación es aproximada. Revisa y ajusta el marcador antes de guardar el reporte.')
    st.write('**O selecciona el punto en el mapa**')
    if 'punto_reporte' not in st.session_state:
        st.session_state.punto_reporte=None
    punto=st.session_state.punto_reporte
    a,b=st.columns([1.8,1],gap='medium')
    with a:
        retorno=mapa_clic(crear_mapa(centro=punto or CHALCO_CENTRO,zoom=15,
                                     seleccion=punto), 'mapa_seleccion_reporte',480)
        if retorno and retorno.get('last_clicked'):
            xy=retorno['last_clicked']
            nuevo=(round(xy['lat'],6),round(xy['lng'],6))
            if st.session_state.punto_reporte!=nuevo:
                st.session_state.punto_reporte=nuevo
                st.session_state['punto_reporte_origen']='MAPA'
                st.session_state['sugerencias_via']=[]
                st.session_state['calle_reporte']=''
                st.session_state['ultimo_nombre_calle']=''
                st.rerun()
        st.caption('Mapa centrado en Chalco. La selección exacta se registra por coordenadas; el mapa no valida por sí solo los límites municipales.')
    with b:
        if not punto:
            st.info('Haz clic en el mapa para seleccionar un punto. También puedes introducir coordenadas manualmente.')
        else:
            st.success('📍 Punto seleccionado')
            st.code(f'{punto[0]:.6f}, {punto[1]:.6f}',language=None)
        with st.expander('Ingresar coordenadas manualmente'):
            lat_manual=st.number_input('Latitud',value=float(punto[0] if punto else CHALCO_CENTRO[0]),format='%.6f')
            lon_manual=st.number_input('Longitud',value=float(punto[1] if punto else CHALCO_CENTRO[1]),format='%.6f')
            if st.button('Usar estas coordenadas'):
                st.session_state.punto_reporte=(round(lat_manual,6),round(lon_manual,6))
                st.session_state['punto_reporte_origen']='MANUAL'
                st.session_state['sugerencias_via']=[]
                st.session_state['calle_reporte']=''
                st.rerun()
        st.subheader('2. Identifica la vialidad')
        # La búsqueda de calle se hace automáticamente cuando cambia el punto.
        # Ya NO depende de un servidor cartográfico externo.
        if punto is not None and capa_local_disponible():
            llave_punto=(round(punto[0], 5), round(punto[1], 5))
            if st.session_state.get('consulta_vial_punto') != llave_punto:
                try:
                    with st.spinner('Identificando vialidades cercanas en la capa local...'):
                        opciones=sugerir_calle_cache(*llave_punto)
                    st.session_state['sugerencias_via']=opciones
                    st.session_state['calle_reporte']=opciones[0]['nombre'] if opciones else ''
                    st.session_state['ultimo_nombre_calle']=None
                    st.session_state.pop('idx_via_sugerida', None)
                    st.session_state['confirmar_calle']=False
                    st.session_state['consulta_vial_punto']=llave_punto
                    if not opciones:
                        st.info('La capa local no tiene una vía con nombre a menos de 100 m. Puedes escribirla manualmente.')
                except Exception:
                    log.exception('No se pudo consultar la capa local')
                    st.warning('La capa local no pudo leerse. Comprueba el GeoJSON generado.')
        if not capa_local_disponible():
            st.info('Para sugerir calles sin Internet, carga primero la capa vial local de INEGI con el importador incluido. Mientras tanto puedes escribir la calle manualmente.')
        if st.button('Revisar sugerencias de la capa local',disabled=punto is None or not capa_local_disponible()):
            try:
                with st.spinner('Buscando vialidades en la capa local de Chalco...'):
                    hallazgos=sugerir_calle_cache(round(punto[0],5),round(punto[1],5))
                st.session_state['sugerencias_via']=hallazgos
                st.session_state['ultimo_nombre_calle']=''
                if hallazgos:
                    st.session_state['calle_reporte']=hallazgos[0]['nombre']
                else:
                    st.warning('No se encontró una vialidad con nombre cercana. Escríbela manualmente.')
            except Exception:
                log.exception('Error al consultar vialidades locales')
                st.warning('No se pudo leer la capa local de vialidades; comprueba que el archivo GeoJSON sea válido.')
        hallazgos=st.session_state.get('sugerencias_via',[])
        if hallazgos:
            etiquetas=[f"{x['nombre']} · ≈{x['distancia_m']} m" for x in hallazgos]
            elegido=st.selectbox('Calles próximas detectadas',range(len(hallazgos)),
                                 format_func=lambda i: etiquetas[i],key='idx_via_sugerida')
            if st.session_state.get('ultimo_nombre_calle')!=elegido:
                st.session_state['calle_reporte']=hallazgos[elegido]['nombre']
                st.session_state['ultimo_nombre_calle']=elegido
            st.caption('Sugerencia basada en la Red Nacional de Caminos local (INEGI). Confirma la vialidad; la proximidad no prueba por sí sola qué calle corresponde al bache.')
        if 'calle_reporte' not in st.session_state:
            st.session_state['calle_reporte']=''
        calle=st.text_input('Calle o avenida (puedes corregirla)',key='calle_reporte',max_chars=150)
        confirme_calle=st.checkbox('Confirmo que esta calle corresponde a la ubicación del reporte',key='confirmar_calle')
    st.divider()
    st.subheader('3. Indica qué observaste')
    # Estos selectores están FUERA de st.form: Streamlit vuelve a ejecutar la página al elegir una opción y muestra su descripción inmediatamente.
    tipo = st.pills(
        '¿Qué tipo de daño observaste?', TIPOS_CIUDADANOS,
        selection_mode='single', key='ciudadano_tipo_dano',
        help='Elige lo que ves; no necesitas diagnóstico técnico.')
    if tipo:
        st.caption(f'**{tipo}:** {descripcion_ciudadana(tipo)}')
    grado = st.pills(
        '¿Cómo se ve el daño?', GRADOS_CIUDADANOS,
        selection_mode='single', key='ciudadano_grado_dano',
        help='Es tu impresión, no la severidad técnica del daño.')
    if grado:
        st.caption(f'**{grado}:** {descripcion_percepcion(grado)}')
    observacion = st.text_area(
        'Observación adicional (opcional)', max_chars=700, height=85,
        placeholder='Ej. Se acumula agua cuando llueve.', key='ciudadano_observacion')
    referencia = st.text_input(
        'Colonia, esquina o punto de referencia (opcional)', max_chars=145,
        placeholder='Ej. frente a la escuela o junto a la esquina', key='ciudadano_referencia')
    foto = elegir_fotografia('ciudadano_reporte', titulo='Fotografía del daño (opcional)')
    with st.form('crear_reporte',clear_on_submit=False):
        acepta = st.checkbox(
            'Entiendo que este es un prototipo académico, no un canal oficial de atención.')
        guardar = st.form_submit_button(
            'Registrar y generar folio', type='primary', disabled=punto is None)
    if guardar:
        if not acepta:
            st.warning('Confirma que comprendes el alcance de la prueba.')
        else:
            try:
                descripcion = componer_descripcion_ciudadana(tipo, grado, observacion)
                ubicacion=' · '.join(t for t in (calle.strip(),referencia.strip()) if t)
                datos=validar_reporte({'ubicacion':ubicacion,'descripcion':descripcion,
                                       'latitud':f'{punto[0]:.6f}','longitud':f'{punto[1]:.6f}'})
                folio=registrar_reporte(datos)
                st.session_state['folio_creado']=folio
                # La georreferencia es complementaria: el folio ya está confirmado.
                elegido_osm=None
                if hallazgos and confirme_calle:
                    candidato=hallazgos[st.session_state.get('idx_via_sugerida',0)]
                    if calle.strip().casefold()==candidato['nombre'].casefold():
                        elegido_osm=candidato
                try:
                    guardar_georreferencia(folio,calle or None,
                        (elegido_osm or {}).get('osm_way_id'),(elegido_osm or {}).get('distancia_m'),
                        confirme_calle)
                except Exception:
                    log.exception('Folio creado pero falta guardar ficha cartográfica')
                    st.warning('El reporte se guardó, aunque no se registró la sugerencia cartográfica. Revisa la migración SQL V3.3.')
                if foto:
                    ruta=None
                    try:
                        ruta=guardar_fotografia(foto)
                        registrar_evidencia(ruta,folio=folio)
                    except Exception:
                        log.exception('No se pudo registrar fotografía')
                        if ruta: borrar_foto(ruta)
                        st.warning('El folio existe, pero la fotografía no quedó guardada. Puedes continuar con el seguimiento.')
                st.success('Reporte registrado en SQL Server')
                st.code(folio,language=None)
                st.caption('Conserva este folio para revisar el semáforo, el estado y el resultado final.')
            except ValueError as exc:
                st.warning(str(exc))
            except Exception:
                log.exception('No se pudo guardar el reporte')
                st.error('No se pudo completar el registro. Revisa la terminal de VS Code y tu SQL Server.')

# Consulta de folios y resultados autorizados.
def pagina_seguimiento():
    if os.name != 'nt':
        from bacheo.demo.vistas import mostrar_seguimiento_demo
        mostrar_seguimiento_demo()
        st.divider()
        st.caption('La siguiente consulta es independiente: folios CLC o BI anteriores de la copia pública, no folios DEMO.')
    encabezado('Consulta el estado de tu reporte','Estado, semáforo y resultado de la intervención, cuando estén disponibles.')
    with st.form('buscar_folio'):
        folio_txt=st.text_input('Folio',value=st.session_state.get('folio_creado',''),
                                 placeholder='CLC-26-001')
        buscar=st.form_submit_button('Consultar',type='primary')
    if buscar:
        try:
            folio=validar_folio(folio_txt)
            usar_copia = os.name != 'nt'
            if not usar_copia:
                try:
                    res=consultar_folio(folio)
                    ubicacion=localizacion_por_folio(folio) if res else None
                    fotografia=foto_final_publicada(folio) if res and res.get('estado_atencion')=='FINALIZADO' else None
                    st.session_state['folio_fuente_copia'] = None
                except Exception:
                    log.warning('Consulta SQL no disponible; comprobando copia pública', exc_info=True)
                    usar_copia = True
            if usar_copia:
                copia = leer_copia_publica()
                item = buscar_folio_en_copia(folio)
                res = ({'folio': item['folio'],
                        'estado_atencion': item.get('estado'),
                        'prioridad_semaforo': item.get('prioridad'),
                        'severidad_tecnica': item.get('severidad'),
                        'finalidad_mantenimiento': item.get('finalidad_mantenimiento'),
                        'tratamiento_ejecutado': item.get('tipo_intervencion'),
                        'fecha_reparacion': item.get('fecha_reparacion')}
                       if item else None)
                ubicacion = ({'lat': item['lat'], 'lon': item['lon'],
                              'referencia': None, 'vialidad_sugerida': item.get('calle')}
                             if item else None)
                fotografia = None
                st.session_state['folio_fuente_copia'] = copia['generado_utc']
            st.session_state['resultado_folio_v3']=(res,ubicacion,fotografia)
        except ValueError as exc: st.warning(str(exc))
        except Exception:
            log.exception('Error consultando folio')
            st.error('No se pudo consultar el seguimiento. Comprueba la conexión SQL o la copia pública.')
    if 'resultado_folio_v3' in st.session_state:
        res,ubicacion,fotografia=st.session_state.resultado_folio_v3
        if not res:
            if st.session_state.get('folio_fuente_copia'):
                st.info('Ese folio no aparece en la última copia pública disponible. Puede haberse registrado después de la exportación.')
            else:
                st.info('No existe un registro publicable con ese folio.')
        else:
            if st.session_state.get('folio_fuente_copia'):
                st.caption('Consulta basada en copia publicada: '
                           + str(st.session_state['folio_fuente_copia'])
                           + '. No representa seguimiento en tiempo real.')
            st.success(f"Reporte {res['folio']}")
            uno,dos=st.columns(2, wrap=True)
            with uno:
                st.markdown(indicadores_compactos([
                    ('Estado del reporte', (res.get('estado_atencion') or 'SIN REGISTRO').replace('_', ' ').capitalize()),
                ], titulo='Estado del reporte'), unsafe_allow_html=True)
                semaforo(res.get('prioridad_semaforo'))
                if res.get('severidad_tecnica'):
                    st.write('Severidad técnica:',res['severidad_tecnica'])
                if res.get('finalidad_mantenimiento'):
                    st.write('Mantenimiento:',res['finalidad_mantenimiento'])
                if res.get('tratamiento_ejecutado'):
                    st.write('Tratamiento ejecutado:',res['tratamiento_ejecutado'])
                if res.get('fecha_reparacion'):
                    st.write('Fecha de atención:',res['fecha_reparacion'])
                st.caption('El semáforo es prioridad de atención, no probabilidad de sufrir un accidente.')
            with dos:
                if ubicacion and ubicacion['lat'] is not None:
                    pos=(ubicacion['lat'],ubicacion['lon'])
                    mapa_clic(crear_mapa(centro=pos,zoom=17,seleccion=pos),'mapa_consulta_folio',360)
                    if ubicacion.get('referencia'): st.write('Ubicación:',ubicacion['referencia'])
                    if ubicacion.get('vialidad_sugerida'):
                        st.caption('Calle asociada al registro (por confirmar técnicamente): '+str(ubicacion['vialidad_sugerida']))
                else: st.info('El reporte no tiene coordenadas cartográficas registradas.')
            if fotografia:
                p=obtener_foto_segura(fotografia)
                if p:
                    st.subheader('Evidencia final aprobada')
                    st.image(str(p), use_container_width=True)
            st.caption('Solo se publican mediciones técnicas validadas y fotografías aprobadas en las fichas del mapa. No se muestran costos ni datos simulados.')

# Información académica y entrada al centro técnico.
def pagina_acerca():
    encabezado('Acerca de Bacheo Inteligente','Investigación universitaria y prototipo de reportes al mantenimiento vial en Chalco.')
    st.write('El proyecto busca facilitar reportes ciudadanos y documentar la evaluación y atención de daños en el pavimento, distinguiendo la información reportada de las verificaciones realizadas por el personal encargado.')
    a,b=st.columns(2,gap='medium')
    with a:
        with st.container(border=True, key='bi_acerca_ciudadania'):
            st.subheader('Para la ciudadanía')
            st.write('Un mapa de vialidades, registro por ubicación, folio y seguimiento visual. La persona que reporta **no necesita medir el bache**.')
            st.subheader('Sobre el semáforo')
            st.write('Baja, media y alta representan **prioridad de atención documentada**, no probabilidades individuales de accidente. Sin evaluación validada, el estado permanece pendiente.')
    with b:
        with st.container(border=True, key='bi_acerca_tecnica'):
            st.subheader('Para el personal técnico')
            st.write('Inspecciones, mediciones, clasificación, cálculos integrales de volumen por secciones y registro de intervenciones preventivas o correctivas. La gestión se realiza en una ruta separada y protegida.')
            st.subheader('Alcance actual')
            st.write('Se trata de un **prototipo local de carácter académico**. La cartografía procede de OpenStreetMap y los registros municipales visibles son una copia histórica de datos abiertos. No existe integración oficial con el Ayuntamiento.')
    st.info('La identificación automática de una vialidad es una sugerencia cartográfica; el técnico debe verificar el tramo y la intervención.')
    st.divider()
    if os.name != 'nt':
        st.markdown('**Demostración técnica interactiva**')
        st.caption('Prueba el papel técnico con datos ficticios e independientes, sin contraseña real.')
    else:
        st.markdown('**Acceso para personal autorizado**')
    st.page_link(PAG_TECNICA, label='Ingresar a gestión técnica')

# Separación entre el entorno de práctica y la gestión local.
def pagina_gestion_tecnica():
    if os.name != 'nt':
        from bacheo.demo.vistas import mostrar_centro_demo
        mostrar_centro_demo()
        return
    if not st.session_state.get('acceso_tecnico'):
        st.markdown('''<div class="bi-hero"><div class="bi-kicker">ÁREA INTERNA</div><h1>Acceso técnico</h1><p>De los reportes ciudadanos al análisis y seguimiento del mantenimiento vial.</p></div>''', unsafe_allow_html=True)
    panel_tecnico()  # Esta función comprueba la contraseña ANTES de consultar o modificar datos técnicos.
    if st.session_state.get('acceso_tecnico'):
        with st.expander('Herramientas internas · diagnóstico SQL Server'):
            if st.button('Verificar conexión y objetos SQL'):
                try:
                    comprobar_conexion()
                    st.success('La conexión y los objetos principales están disponibles.')
                except Exception:
                    log.exception('Error diagnóstico SQL')
                    st.error('No se pudo completar la comprobación. Revisa la terminal y el archivo .env.')

# Organización de las páginas y navegación principal.
def iniciar_portal():
    """Router único de la navegación pública y técnica."""
    global PAG_INICIO, PAG_MAPA, PAG_REPORTAR, PAG_SEGUIMIENTO, PAG_ACERCA, PAG_TECNICA
    PAG_INICIO = st.Page(pagina_inicio, title='Inicio', icon='🏠', url_path='inicio', default=True)
    PAG_MAPA = st.Page(pagina_mapa, title='Mapa de reportes', icon='🗺️', url_path='mapa')
    PAG_REPORTAR = st.Page(pagina_reportar, title='Reportar daño', icon='📍', url_path='reportar')
    PAG_SEGUIMIENTO = st.Page(pagina_seguimiento, title='Consultar folio', icon='🔎', url_path='seguimiento')
    PAG_ACERCA = st.Page(pagina_acerca, title='Acerca de', icon='ℹ️', url_path='acerca')
    PAG_TECNICA = st.Page(pagina_gestion_tecnica, title='Gestión técnica', icon='🔐',
                          url_path='gestion-tecnica', visibility='hidden')

    # Se usa la barra superior Nativa: no es un "sticky" simulado con CSS.
    seleccion = st.navigation([PAG_INICIO, PAG_MAPA, PAG_REPORTAR, PAG_SEGUIMIENTO, PAG_ACERCA, PAG_TECNICA], position='top',)
    seleccion.run()
    st.divider()
    st.caption('Bacheo Inteligente · Investigación universitaria · Chalco, Estado de México · Mapas © OpenStreetMap contributors.')
    if os.name != 'nt':
        st.caption('No es un servicio oficial. Las pruebas DEMO permanecen únicamente en la sesión temporal del navegador.')
    else:
        st.caption('No es un servicio oficial; los reportes permanecen en esta instalación local.')
