# Formularios y resultados de la demostración interactiva.
# Interfaz de práctica. Solo recibe y modifica el estado de la sesión actual.
from datetime import date
from decimal import Decimal
import streamlit as st
import pandas as pd
import altair as alt
from bacheo.demo import modelo as m
from bacheo.demo.mapa_ui import capturar_ubicacion, mostrar_ubicacion_reporte
from bacheo.ui.fotografias import elegir_fotografia
from bacheo.datos.integral_analisis import integrar
from bacheo.ui.componentes import indicadores_compactos, semaforo_prioridades, encabezado_modulo, indicadores_modulo
from bacheo.datos.priorizacion import priorizacion_demo
from bacheo.analitica.priorizacion_ui import mostrar_orden
from bacheo.analitica.contexto_ui import mostrar_contexto_demo as mostrar_contexto_territorial_demo
from bacheo.utilidades.catalogo_sict import descripcion_ciudadana, descripcion_percepcion

P = m.PREFIJO
CONTEXTO_DEMO = ('Esta demostración interactiva es un espacio de práctica para explorar el flujo técnico de gestión vial. '
                    'Los registros de práctica se guardan únicamente en la sesión actual. '
                    'No se envía información a SQL Server ni al archivo municipal. '
                    'Los folios de práctica son ficticios y no constituyen solicitudes oficiales. ')

# Acceso al estado de la sesión de práctica.
def _estado():
    return m.estado_sesion(st.session_state)

# Indicaciones de uso y separación de datos ficticios.
def mostrar_contexto_demo():
    """Explicación general en Inicio; las operaciones conservan etiquetas de práctica."""
    st.write(CONTEXTO_DEMO)

# Funciones de presentación reutilizadas por las vistas del ejercicio.
def _kpis(pares, titulo):
    st.markdown(indicadores_compactos(pares, titulo=titulo), unsafe_allow_html=True)

def _tabla(filas):
    if not filas:
        st.caption('Todavía no hay registros de práctica.')
        return
    # Preparar cada fila sin modificar los registros originales del ejercicio.
    datos_tabla = []
    for fila in filas:
        datos = {}
        for campo, valor in fila.items():
            if valor is None:
                datos[campo] = 'Sin dato'
            elif isinstance(valor, Decimal):
                datos[campo] = str(valor)
            else:
                datos[campo] = valor
        datos_tabla.append(datos)
    tabla = pd.DataFrame(datos_tabla)
    st.dataframe(tabla, hide_index=True, width='stretch')

def _seleccionar(e, clave, filtro=lambda r: True):
    opciones = []
    for registro in e['reportes']:
        if filtro(registro):
            opciones.append(registro['folio'])
    if not opciones:
        st.caption('No hay folios disponibles para esta operación. Crea un reporte de práctica o revisa su estado.')
        return None
    return st.selectbox('Folio de práctica', opciones, key=P+clave,
                        format_func=lambda f: f'{f} · {m.reporte(e,f)["via"]}')

def mostrar_resumen_ciudadano():
    # Sin inicializar ejercicios de visitantes que solo consultan el histórico.
    e = st.session_state.get(m.CLAVE)
    if not e or not e['reportes']:
        return
    with st.container(border=True):
        st.subheader('Tu ejercicio de demostración')
        st.caption('Reportes de práctica de esta sesión; no se mezclan con el archivo municipal ni el extracto público.')
        _kpis([('Reportes de práctica',len(e['reportes'])), ('Finalizados de prueba',sum(r['estado']=='FINALIZADO' for r in e['reportes']))], 'Tu sesión de práctica')
        conteos = {n:sum(r['prioridad']==n for r in e['reportes']) for n in (*m.NIVELES,'PENDIENTE')}
        st.markdown(semaforo_prioridades(conteos), unsafe_allow_html=True)
        st.caption('Prioridades simuladas del ejercicio, no semáforos públicos.')

# Formulario ciudadano de práctica.
def mostrar_reporte_demo():
    e = _estado()
    st.header('Reportar un desperfecto · práctica')
    st.caption('Ubica un desperfecto de práctica; no se envía una solicitud oficial.')
    punto, origen, via, confirmar_via = capturar_ubicacion()
    st.subheader('3. Indica qué observaste')
    a,b = st.columns(2, gap='small')
    with a:
        tipo = st.pills('¿Qué tipo de daño observaste?',m.TIPOS_CIUDADANOS,selection_mode='single',key=P+'tipo')
        if tipo: st.caption(f'**{tipo}:** {descripcion_ciudadana(tipo)}')
    with b: 
        grado = st.pills('¿Cómo se ve el daño?',m.GRADOS_CIUDADANOS,selection_mode='single',key=P+'grado')
        if grado: st.caption(f'**{grado}:** {descripcion_percepcion(grado)}')
    observacion=st.text_area('Observación adicional (opcional)',max_chars=700,key=P+'observacion')
    st.caption('Fotografía temporal: evita rostros, placas y datos personales. La imagen se carga al servidor de práctica, no se publica.')
    foto=elegir_fotografia(P+'foto_ciudadana',titulo='Fotografía del daño (opcional)')
    with st.form(P+'reporte_form'):
        fecha = st.date_input('Fecha del reporte de práctica',value=date.today(),max_value=date.today(),key=P+'fecha_reporte')
        acepta = st.checkbox('Entiendo que este reporte es ficticio y no constituye una solicitud oficial.',key=P+'acepta')
        guardar = st.form_submit_button('Registrar reporte de práctica',type='primary')
    if guardar:
        try:
            if not acepta: raise ValueError('Confirma el carácter demostrativo del reporte.')
            if punto is None: raise ValueError('Selecciona el daño en el mapa antes de registrar.')
            f, nuevo = m.crear_reporte(e,None,via,tipo,grado,fecha,punto=punto,origen=origen,
                                        confirmar_via=confirmar_via,observacion=observacion,
                                        foto=foto.getvalue() if foto is not None else None)
            if nuevo:
                st.success('Reporte de práctica registrado: '+f)
            else:
                st.warning('El reporte ya existe en tu sesión: '+f)
        except ValueError as exc: st.warning(str(exc))
    if e['ultimo']:
        st.caption('Tu último folio de prueba (consérvalo mientras la sesión esté abierta):')
        st.code(e['ultimo'],language=None)
    st.caption('Ve a Consultar folio para el seguimiento o a Acerca de → Ingresar a gestión técnica para probar el papel técnico.')

def _estado_folio(r):
    # Reutiliza las tarjetas del sitio, con tamaños específicos para palabras.
    # Si no caben dos tarjetas, el grid pasa a una columna sin partir el estado.
    tarjetas = indicadores_compactos([
        ('Estado de prueba', r['estado'].replace('_', ' ').capitalize()),
        ('Prioridad simulada', r['prioridad'].capitalize()),
    ], titulo='Resultado del folio de práctica')
    st.markdown(
        '<style>'
        '.bi-demo-folio .bi-mini-kpi-grid {'
        'grid-template-columns:repeat(auto-fit,minmax(min(100%,9.5rem),1fr));gap:8px;}'
        '.bi-demo-folio .bi-mini-kpi-value {'
        'font-size:clamp(1.05rem,2.2vw,1.4rem);line-height:1.25;'
        'color:var(--st-primary-color,#A94D61);overflow-wrap:normal;word-break:normal;}'
        '</style><div class="bi-demo-folio">'+tarjetas+'</div>',
        unsafe_allow_html=True,
    )

# Consulta y seguimiento del reporte ficticio.
def mostrar_seguimiento_demo():
    e = _estado()
    st.subheader('Seguimiento de tu ejercicio')
    if not e['reportes']:
        st.caption('Todavía no tienes reportes de práctica. Puedes crear uno en Reportar daño.')
        return
    with st.form(P+'buscar_form'):
        f = st.text_input('Folio DEMO',value=e['ultimo'],max_chars=40,key=P+'buscar_folio')
        buscar = st.form_submit_button('Consultar folio de práctica',type='primary')
    if buscar:
        st.session_state[P+'folio_consulta'] = f.strip().upper()
    f = st.session_state.get(P+'folio_consulta')
    if f:
        r = m.reporte(e,f)
        if not r:
            st.warning('Ese folio no existe en tu sesión de práctica.')
        else:
            st.caption(r['folio']+' · '+r['zona']+' / '+r['via'])
            _estado_folio(r)
            st.write(r['descripcion'])
            mostrar_ubicacion_reporte(r,clave='seguimiento')
            st.caption('La prioridad se toma por una decisión con criterios, no un diagnóstico ni una probabilidad de accidente.')

# Formulario de mediciones, severidad y prioridad.
def _inspeccion(e):
    st.subheader('Inspección y cálculo integral')
    folio = _seleccionar(e,'folio_inspeccion',lambda r:r['estado']!='FINALIZADO')
    if not folio: return
    r=m.reporte(e,folio)
    st.caption(r['descripcion'])
    mostrar_ubicacion_reporte(r,clave='inspeccion',mapa=False)
    with st.form(P+'inspeccion_form'):
        texto = st.text_area('Secciones transversales: posición (m); área (m²)',value='0;0.030\n0.5;0.050\n1;0.040',max_chars=4000,key=P+'secciones')
        st.caption('Ejemplo ficticio editable. Primera posición 0; las posiciones deben aumentar. Usa punto decimal.')
        a,b = st.columns(2)
        with a: sev = st.selectbox('Severidad técnica simulada',m.NIVELES,index=1,key=P+'sev')
        with b: pri = st.selectbox('Prioridad de atención simulada',m.NIVELES,index=1,key=P+'pri')
        criterio = st.text_area('Justificación de prioridad (mínimo 20 caracteres)',max_chars=800,key=P+'criterio_ins')
        fecha=st.date_input('Fecha de inspección de práctica',value=date.today(),max_value=date.today(),key=P+'fecha_ins')
        guardar=st.form_submit_button('Calcular y guardar inspección de prueba',type='primary')
    if guardar:
        try:
            i,nuevo=m.inspeccionar(e,folio,texto,sev,pri,criterio,fecha)
            mensaje = f" · volumen {i['volumen']:.6f} m³."
            if nuevo:
                st.success('Inspección guardada'+mensaje)
            else:
                st.warning('Inspección ya registrada'+mensaje)
        except ValueError as exc: st.warning(str(exc))

# Detalle de las secciones y de la aproximación trapezoidal.
def _integral(e):
    encabezado_modulo(st, 'Inspección técnica', 'Mediciones y cálculo integral', demo=True)
    st.latex(r'V=\int_a^b A(x)\,dx\approx\sum_{i=0}^{n-1}\frac{A_i+A_{i+1}}{2}(x_{i+1}-x_i)')
    st.caption('A(x) es área transversal, no área superficial. El volumen geométrico no equivale al material consumido.')
    if not e['inspecciones']:
        st.caption('Guarda una inspección en Gestión operativa para visualizar la integral.')
        return
    i=st.selectbox('Inspección de práctica', [i['id'] for i in e['inspecciones']],index=len(e['inspecciones'])-1,key=P+'integral_id')
    i=next(x for x in e['inspecciones'] if x['id']==i)
    st.caption(i['folio']+' · '+i['fecha']+' · SIMULADO')
    tramos,total=integrar(i['secciones'])
    indicadores_modulo(st, [('Volumen integral (m³)',f'{total:.6f}'),('Secciones',len(i['secciones'])),('Prioridad simulada',i['prioridad'])], titulo='Integral de práctica')
    df=pd.DataFrame([{'Posición (m)':float(s['posicion_m']),'Área (m²)':float(s['area_m2'])} for s in i['secciones']])
    chart=alt.Chart(df).mark_area(line=True,point=True,color='#A94D61',opacity=.45).encode(x='Posición (m):Q',y='Área (m²):Q',tooltip=['Posición (m):Q','Área (m²):Q']).properties(height=210)
    st.altair_chart(chart,width='stretch')
    _tabla(tramos)
    st.caption('Estimación de volumen mediante integración trapezoidal con secciones ficticias. No es una validación física.')

# Planificación de mantenimiento.
def _plan(e):
    st.subheader('Planificar mantenimiento de práctica')
    folio=_seleccionar(e,'folio_plan',lambda r:r['estado']!='FINALIZADO' and any(i['folio']==r['folio'] for i in e['inspecciones']))
    if not folio: return
    finalidad=st.radio('Finalidad',tuple(m.TRATAMIENTOS),horizontal=True,key=P+'finalidad')
    tratamiento=st.selectbox('Tratamiento hipotético',m.TRATAMIENTOS[finalidad],key=P+'tratamiento_'+finalidad)
    with st.form(P+'plan_form'):
        fecha=st.date_input('Fecha programada de práctica',value=date.today(),key=P+'fecha_plan')
        tiene=st.checkbox('Registrar costo estimado hipotético',value=True,key=P+'tiene_estimado')
        monto=st.number_input('Estimación (MXN; si se seleccionó arriba)',min_value=0.0,max_value=10000000.0,value=1000.0,step=50.0,format='%.2f',key=P+'estimado')
        criterio=st.text_area('Justificación de la intervención (mínimo 20 caracteres)',max_chars=800,key=P+'criterio_plan')
        guardar=st.form_submit_button('Programar intervención de prueba',type='primary')
    if guardar:
        try:
            x,nuevo=m.planificar(e,folio,finalidad,tratamiento,fecha,monto if tiene else None,criterio)
            mensaje = f" · ID {x['id']}."
            if nuevo:
                st.success('Intervención de prueba programada'+mensaje)
            else:
                st.warning('Ya existe una intervención activa coincidente'+mensaje)
        except ValueError as exc: st.warning(str(exc))

# Registro de la ejecución de práctica.
def _ejecucion(e):
    st.subheader('Simular ejecución')
    pendientes=[x for x in e['intervenciones'] if x['estado']=='PLANIFICADO' and m.reporte(e,x['folio'])['estado']!='FINALIZADO']
    if not pendientes:
        st.caption('No hay intervenciones de práctica pendientes.')
        return
    id_m=st.selectbox('Intervención de prueba', [x['id'] for x in pendientes],key=P+'ejec_id',format_func=lambda n: next(f"{x['id']} · {x['finalidad']} · {x['folio']}" for x in pendientes if x['id']==n))
    with st.form(P+'ejec_form'):
        fecha=st.date_input('Fecha de ejecución ficticia',value=date.today(),max_value=date.today(),key=P+'fecha_ejec')
        tiene=st.checkbox('Registrar importe de ejecución hipotético',value=True,key=P+'tiene_ejec')
        importe=st.number_input('Importe del ejercicio (MXN; si se seleccionó arriba)',min_value=0.0,max_value=10000000.0,value=900.0,step=50.0,format='%.2f',key=P+'importe')
        acepta=st.checkbox('Confirmo que solo simulo la ejecución; no existe obra ni gasto real.',key=P+'conf_ejec')
        guardar=st.form_submit_button('Guardar ejecución ficticia',type='primary')
    if guardar:
        try:
            if not acepta: raise ValueError('Confirma el carácter simulado de la ejecución.')
            x = m.ejecutar(e,id_m,fecha,importe if tiene else None)
            estado = m.reporte(e,x['folio'])['estado'].replace('_', ' ').capitalize()
            st.success(f"Ejecución de práctica registrada · ID {id_m}. Estado del folio: {estado}.")
        except ValueError as exc: st.warning(str(exc))

# Navegación entre actividades operativas.
def _operativa(e):
    encabezado_modulo(st, 'Gestión operativa', 'Reportes e intervenciones', demo=True)
    # Reserva el espacio superior; se llena después de procesar el formulario.
    # Así el listado queda actualizado en la misma ejecución, sin st.rerun().
    listado = st.empty()
    accion=st.selectbox('Actividad',('Inspeccionar y priorizar','Planificar mantenimiento','Simular ejecución'),key=P+'accion')
    {'Inspeccionar y priorizar':_inspeccion,'Planificar mantenimiento':_plan,'Simular ejecución':_ejecucion}[accion](e)
    with listado.container():
        indicadores_modulo(st, m.resumen(e), titulo='Actividad operativa')
        _tabla([{'Folio':r['folio'],'Vialidad de práctica':r['via'],'Estado':r['estado'],'Prioridad simulada':r['prioridad']} for r in e['reportes']])

# Indicadores y desglose del ejercicio.
def _resumen(e):
    encabezado_modulo(st, 'Inteligencia de negocios', 'Indicadores y resultados', demo=True)
    st.caption('Indicadores de práctica calculados en Python, independientes de SQL Server.')
    # El orden se vuelve a calcular a partir de la información de esta sesión.
    resultado = priorizacion_demo(e)
    mostrar_orden(resultado, demo=True)
    mostrar_contexto_territorial_demo(resultado)
    st.divider()
    st.subheader('Resumen operativo')
    indicadores_modulo(st, m.resumen(e), titulo='Actividad del ejercicio')
    conteos={n:sum(r['prioridad']==n for r in e['reportes']) for n in (*m.NIVELES,'PENDIENTE')}
    st.markdown(semaforo_prioridades(conteos),unsafe_allow_html=True)
    if e['reportes']:
        df=pd.DataFrame([{'Estado':k,'Reportes':sum(r['estado']==k for r in e['reportes'])} for k in ('NUEVO','INSPECCIONADO','PLANIFICADO','FINALIZADO')])
        graf = alt.Chart(df).mark_bar(color='#A94D61',cornerRadiusEnd=4).encode(
            x=alt.X('Reportes:Q',axis=alt.Axis(tickMinStep=1)),
            y=alt.Y('Estado:N',sort=['NUEVO','INSPECCIONADO','PLANIFICADO','FINALIZADO'],
                    title=None,axis=alt.Axis(labelLimit=150)),
            tooltip=['Estado:N','Reportes:Q']).properties(height=145)
        st.altair_chart(graf,width='stretch')

    with st.expander('Desglose por tiempo y territorio'):
        _explorar(e)

def _explorar(e):
    st.subheader('Desglose temporal y territorial · ejercicio')
    st.caption('Agrupaciones de los registros de práctica en Python.')
    medida=st.selectbox('Medida',m.MEDIDAS,key=P+'medida')
    a,b=st.columns(2)
    with a: t=st.selectbox('Nivel temporal',('Sin filtro','Año','Trimestre','Mes','Fecha'),key=P+'tiempo')
    with b: z=st.selectbox('Nivel territorial de práctica',('Sin filtro','Sector','Vialidad'),key=P+'territorio')
    filas=m.explorar(e,medida,t,z)
    _tabla(filas)
    indicadores_modulo(st, [('Registros en el desglose',sum(f[medida] for f in filas))], titulo='Total de práctica')
    st.caption('Son conteos de registros, no baches únicos. Para mostrar el total general usa ambos niveles Sin filtro.')

# Análisis de los importes hipotéticos registrados.
def _economico(e):
    encabezado_modulo(st, 'Análisis económico', 'Mantenimiento y recursos', demo=True)
    st.caption('Importes hipotéticos, no gasto municipal ni ahorro comprobado.')
    indicadores_modulo(st, [('Intervenciones', len(e['intervenciones']))], titulo='Actividad económica')
    st.subheader('Resumen económico')
    _tabla(m.economia(e))
    st.subheader('Detalle de intervenciones')
    _tabla([{'ID':x['id'],'Folio':x['folio'],'Finalidad':x['finalidad'],'Estado':x['estado'],'Programada':x['fecha'],'Estimado (MXN)':x['estimado'],'Importe de ejercicio (MXN)':x['importe_ejercicio'],'Variación (MXN)':x['importe_ejercicio']-x['estimado'] if x['importe_ejercicio'] is not None and x['estimado'] is not None else None} for x in e['intervenciones']])
    st.caption('La variación compara dos importes hipotéticos de una misma intervención ejecutada; no prueba un ahorro.')

TARJETAS = (
    ('Gestión operativa','Reportes e intervenciones',':material/assignment:',_operativa),
    ('Inteligencia de negocios','Indicadores y resultados',':material/monitoring:',_resumen),
    ('Inspección técnica','Mediciones y cálculo integral',':material/straighten:',_integral),
    ('Análisis económico','Mantenimiento y recursos',':material/account_balance_wallet:',_economico),
)

def _ir(indice):
    st.session_state[P+'modulo'] = indice

def _tarjeta(indice, ancho='stretch'):
    titulo, descripcion, icono, _ = TARJETAS[indice]
    with st.container(border=True, key=f'bi_tarjeta_demo_{indice}', width=ancho,
                        horizontal=True, horizontal_alignment='distribute',
                        vertical_alignment='center', gap='small'):
        with st.container(key=f'bi_modulo_texto_demo_{indice}', width='content',gap='xxsmall'):
            st.markdown(f'{icono}  **{titulo}**')
            st.caption(descripcion)
        st.button('Abrir módulo',icon=':material/arrow_forward:',width='content',
                    key=P+f'abrir_{indice}',on_click=_ir,args=(indice,),help=f'Abrir {titulo}')

# Acceso a los cuatro módulos del centro demostrativo.
def mostrar_centro_demo():
    e=_estado()
    if not st.session_state.get(P+'rol_tecnico'):
        st.markdown('<div class="bi-hero"><div class="bi-kicker">MODO DEMOSTRATIVO · SESIÓN INDEPENDIENTE</div><h1>Centro de gestión vial</h1><p>Explora el flujo técnico con registros ficticios, desde cualquier dispositivo.</p></div>',unsafe_allow_html=True)
        st.caption('Acceso de práctica sin contraseña · Datos ficticios')
        if st.button('Entrar como técnico de demostración',type='primary',key=P+'entrar'):
            st.session_state[P+'rol_tecnico']=True
            st.rerun()
        return
    actual=st.session_state.get(P+'modulo')
    # Los índices de tarjetas cambiaron respecto de V5.5.18; no reutilizar navegación antigua.
    if st.session_state.get(P+'edicion') != 6:
        st.session_state[P+'edicion'] = 6
        st.session_state.pop(P+'modulo',None)
        actual = None
    st.caption('Área técnica · Demostración · Sesión independiente')
    if actual in range(len(TARJETAS)):
        if st.button('Volver al panel de trabajo',icon=':material/arrow_back:',key=P+'volver',on_click=_ir,args=(None,)):
            return
        TARJETAS[actual][3](e)
        return
    with st.container(horizontal=True,horizontal_alignment='right',gap='small'):
        if st.button('Salir del papel técnico',key=P+'salir'):
            st.session_state[P+'rol_tecnico']=False
            st.session_state.pop(P+'modulo',None)
            st.rerun()
        if st.button('Reiniciar mi demostración',key=P+'reset'):
            st.session_state[P+'confirmar_reset']=True
    if st.session_state.get(P+'confirmar_reset'):
        st.warning('Se borrarán únicamente los reportes, inspecciones y costos ficticios de esta sesión.')
        c,d=st.columns(2)
        with c:
            if st.button('Confirmar reinicio',type='primary',key=P+'confirmar'):
                m.reiniciar(st.session_state)
                st.rerun()
        with d:
            if st.button('Cancelar',key=P+'cancelar'):
                st.session_state.pop(P+'confirmar_reset',None)
                st.rerun()
    with st.container(key='bi_panel_titulo'):
        st.markdown('## Centro de gestión vial')
        st.markdown('Espacio técnico · Demostración interactiva')
    if not e['reportes']:
        st.caption('Empieza con Reportar daño en el menú o crea un ejemplo ficticio aquí.')
        if st.button('Crear reporte de ejemplo',key=P+'ejemplo'):
            try:
                f,nuevo=m.crear_reporte(e,m.ZONAS[0],m.VIAS[0],'Bache','Moderado',date.today())
                if nuevo:
                    st.success('Reporte ficticio listo: '+f)
                else:
                    st.warning('El reporte ya existe en tu sesión: '+f)
            except ValueError as exc:
                st.warning(str(exc))
    for inicio in (0,2):
        for indice,col in enumerate(st.columns(2,gap='small'),start=inicio):
            with col: _tarjeta(indice)
    with st.container(border=True):
        st.subheader('Resumen de actividad de tu ejercicio')
        indicadores_modulo(st, m.resumen(e), titulo='Actividad de práctica')
        st.caption('Se actualiza al registrar cambios de esta sesión; no consulta SQL Server.')
