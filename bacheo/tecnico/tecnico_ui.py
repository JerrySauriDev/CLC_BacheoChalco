# Acceso técnico y gestión de reportes e intervenciones.
import logging
import os
import streamlit as st
import pandas as pd
from bacheo.cartografia.mapas_ui import crear_mapa, mapa_clic
from bacheo.utilidades.archivos import guardar_fotografia, obtener_foto_segura, borrar_foto
from bacheo.ui.fotografias import elegir_fotografia
from bacheo.ui.componentes import indicadores_modulo
from bacheo.datos.db import registrar_evidencia
from bacheo.tecnico.tecnico_logica import comprobar_clave, analizar_secciones, volumen_secciones, volumen_preliminar
from bacheo.utilidades.formularios import (HALLAZGOS_TECNICOS, CRITERIOS_PRIORIDAD, componer_criterio_inspeccion, componer_criterio_prioridad,)
from bacheo.datos import db_tecnico as tdb
from bacheo.utilidades.catalogo_sict import (CATALOGO_SICT, GUIA_BACHES, etiqueta_sict, validar_referencia_sict, descripcion_deterioro_sict, leer_manual_sict,)

log = logging.getLogger('bacheo_inteligente.tecnico')

# Control de acciones de la interfaz técnica.
def accion(nombre, fn):
    try:
        resultado = fn()
    except (ValueError, RuntimeError) as exc:
        st.warning(str(exc))
        return None
    except Exception:
        log.exception('Operación técnica: %s',nombre)
        st.error('SQL Server rechazó la operación. Revisa el mensaje detallado en la terminal.')
        return None
    else:
        st.success(f'{nombre} completado.')
        return resultado

# Validación de la sesión de acceso técnico.
def acceso():
    if st.session_state.get('acceso_tecnico'):
        encabezado, salida = st.columns([3, 1], vertical_alignment='center')
        encabezado.caption('Área técnica · Sesión iniciada · Prototipo académico')
        if salida.button('Cerrar sesión técnica', width='stretch'):
            st.session_state['acceso_tecnico']=False
            from bacheo.analitica.integracion import limpiar_analitica
            limpiar_analitica(st.session_state)
            st.rerun()
        return True
    st.divider()
    st.caption('Identifícate para gestionar reportes y consultar los análisis internos.')
    if not os.getenv('TECH_PASSWORD_HASH') or not os.getenv('TECH_USER_ID'):
        st.warning('Configura TECH_PASSWORD_HASH y TECH_USER_ID en .env antes de entrar.')
        return False
    entrada, alcance = st.columns([1, 1], gap='medium')
    with entrada:
        with st.form('entrada_tecnica'):
            st.markdown('**Iniciar sesión**')
            clave=st.text_input('Contraseña del panel técnico',type='password')
            aceptar=st.form_submit_button('Ingresar', type='primary', width='stretch')
    with alcance:
        st.markdown('**¿Qué encontrarás en este espacio?**')
        st.markdown('Gestión de reportes e inspecciones, análisis multidimensional, cálculo integral y seguimiento de mantenimiento y costos.')
        st.caption('Uso interno local. Los registros simulados no constituyen evidencia de campo ni gasto municipal.')
    if aceptar:
        if comprobar_clave(clave):
            st.session_state['acceso_tecnico']=True
            st.rerun()
        else:
            st.error('No se pudo iniciar la sesión técnica.')
    return False

# Interfaz de gestión técnica y formularios operativos.
def panel_tecnico():
    if not acceso():
        return
    from bacheo.analitica.integracion import seleccionar_modulo
    if not seleccionar_modulo(st):
        return
    st.caption('Las evaluaciones simuladas se guardan para ejercicios, pero no aparecen como semáforos públicos.')
    reportes = accion_carga(tdb.listar_reportes)
    if reportes is None:
        return
    if not reportes:
        st.info('Aún no hay reportes. Crea primero uno desde la sección ciudadana.')
        return
    # Diccionario de opciones: ID interno como clave, folio y referencia como etiqueta.
    nombres = {}
    for registro in reportes:
        referencia = (registro['ubicacion_referencia'] or 'Sin referencia')[:55]
        nombres[registro['id_reporte']] = f"{registro['folio']} · {registro['estado_atencion']} · {referencia}"
    id_r=st.selectbox('Reporte que deseas trabajar',list(nombres),format_func=lambda k:nombres[k])
    reporte=next(r for r in reportes if r['id_reporte']==id_r)
    st.caption(f"Validación: {reporte['validacion']} | Bache vinculado: {reporte['id_bache'] or 'pendiente'}")
    st.write('Descripción del reporte:',reporte['descripcion'] or 'Sin descripción')
    tabs=st.tabs(['Bandeja','Semáforo','Vialidad y bache','Inspección y medidas','Integral por secciones','Medidas registradas','Mantenimiento y cierre'])

    # Bandeja: datos del reporte y ubicación ciudadana.
    with tabs[0]:
        st.write('**Ubicación del reporte**')
        if reporte['latitud_reportada'] is not None and reporte['longitud_reportada'] is not None:
            pos=(float(reporte['latitud_reportada']),float(reporte['longitud_reportada']))
            mapa_clic(crear_mapa(centro=pos,zoom=17,seleccion=pos),f'mapa_tecnico_{id_r}',height=290)
            st.caption('La ubicación ciudadana es un punto reportado; el tramo oficial requiere verificación técnica.')
        else:
            st.info('Este reporte se recibió sin coordenadas. Se debe verificar su ubicación en campo.')
        st.write('**Reportes recientes**')
        st.dataframe([{'Folio':r['folio'],'Estado':r['estado_atencion'],
                       'Validación':r['validacion'],'Bache':r['id_bache'],
                       'Ubicación':r['ubicacion_referencia']} for r in reportes],hide_index=True,use_container_width=True)
        st.info('Un reporte sin inspección puede recibir una prioridad preliminar documentada; todavía no una severidad técnica.')
        fotos_ini=accion_carga(lambda:tdb.listar_fotos_reporte(id_r)) or []
        if fotos_ini:
            st.write('**Fotografía aportada con el reporte**')
            for f in fotos_ini[:4]:
                pfoto=obtener_foto_segura(f['archivo_sanitizado'])
                if pfoto:
                    st.image(str(pfoto), use_container_width=True)
                    st.caption('Evidencia ciudadana para revisión técnica; no publicada automáticamente.')

    # Semáforo: consulta y registro de la prioridad de atención.
    with tabs[1]:
        st.write('**Semáforo de atención**')
        etapa=st.selectbox('Etapa de la evaluación',['PRELIMINAR','TECNICA'])
        nivel=st.pills('Prioridad de atención', ['BAJA','MEDIA','ALTA'],
                        selection_mode='single', key=f'prioridad_nivel_elegido_{id_r}',
                        help='La prioridad la decide y justifica el encargado; no se calcula desde el reporte ciudadano.')
        prioridad_naturaleza=st.radio('Procedencia de la evaluación',['SIMULADO','OBSERVADO'],horizontal=True,
                    help='SIMULADO: solo para ejercicios académicos. OBSERVADO: exige evidencia y revisión reales.')
        observacion=None
        inspecciones=accion_carga(lambda:tdb.listar_inspecciones(id_r)) or []
        if etapa=='TECNICA':
            compatibles=[o for o in inspecciones if o['validacion']=='VALIDADO' and
                        (prioridad_naturaleza=='SIMULADO' or o['naturaleza']!='SIMULADO')]
            if compatibles:
                observacion=st.selectbox('Inspección compatible',[o['id_observacion'] for o in compatibles],
                        format_func=lambda k:next(f"Inspección {o['id_observacion']} · {o['naturaleza']}" for o in compatibles if o['id_observacion']==k))
            else:
                st.info('No hay inspecciones compatibles. Registra primero una en la pestaña Inspección.')
        motivos=st.multiselect('¿Qué criterios sustentan tu decisión?',
                                CRITERIOS_PRIORIDAD, key=f'prioridad_criterios_elegidos_{id_r}',
                                help='Elige únicamente los criterios que verificaste o documentaste.')
        detalle_prioridad=st.text_area('Aclaración adicional (opcional)', max_chars=500,
                            height=85, key=f'prioridad_nota_elegida_{id_r}',
                            placeholder='Añade una precisión solo cuando haga falta.')
        confirmacion=st.checkbox('Confirmo que NO es un ejercicio ficticio y que cuento con evidencia verificada',
                                    disabled=prioridad_naturaleza!='OBSERVADO',key=f'conf_prioridad_{id_r}')
        if st.button('Guardar evaluación de prioridad',disabled=etapa=='TECNICA' and observacion is None):
            try:
                criterio = componer_criterio_prioridad(nivel, motivos, detalle_prioridad)
            except ValueError as exc:
                st.warning(str(exc))
            else:
                if prioridad_naturaleza=='OBSERVADO' and not confirmacion:
                    st.warning('Para OBSERVADO debes confirmar la existencia de evidencia real.')
                else:
                    res=accion('Evaluación de prioridad',lambda:tdb.registrar_prioridad(id_r,etapa,nivel,criterio,
                                                                            prioridad_naturaleza,observacion))
                    if res is not None:
                        st.write('Identificador de evaluación:',res)
        st.write('**Historial**')
        historial=accion_carga(lambda:tdb.historial_prioridad(id_r))
        if historial:
            st.dataframe(historial,hide_index=True,use_container_width=True)

    # Vialidad y bache: vinculación del reporte a la referencia operativa.
    with tabs[2]:
        st.write('**Confirmación del daño físico**')
        if reporte['id_bache']:
            st.info('Este reporte ya está vinculado al bache '+str(reporte['id_bache']))
        else:
            baches=accion_carga(tdb.listar_baches) or []
            tipo=st.radio('Vincular con',['Bache existente','Crear bache verificado'],horizontal=True)
            if tipo=='Bache existente':
                if baches:
                    objetivo=st.selectbox('Bache confirmado',[b['id_bache'] for b in baches],
                                    format_func=lambda k:f"Bache {k} · tramo {next(b['id_tramo'] for b in baches if b['id_bache']==k)}")
                    if st.button('Vincular reporte con bache'):
                        if accion('Vinculación',lambda:tdb.vincular_reporte(id_r,id_bache=objetivo)) is not None:
                            st.rerun()
                else:
                    st.info('Todavía no existen baches verificados.')
            else:
                tramos=accion_carga(tdb.listar_tramos) or []
                if not tramos:
                    st.warning('Primero registra una vialidad y un tramo en el apartado inferior.')
                else:
                    tramo=st.selectbox('Tramo de vialidad',[tr['id_tramo'] for tr in tramos],
                            format_func=lambda k:next(f"{tr['vialidad']} · {tr['referencia_inicio']}–{tr['referencia_fin']}" for tr in tramos if tr['id_tramo']==k))
                    lat=st.number_input('Latitud verificada',value=float(reporte['latitud_reportada'] or 19.25),format='%.6f')
                    lon=st.number_input('Longitud verificada',value=float(reporte['longitud_reportada'] or -98.90),format='%.6f')
                    st.caption('Estas coordenadas deben comprobarse; no uses coordenadas ficticias como evidencia.')
                    if st.button('Crear bache y vincular'):
                        if accion('Creación y vinculación',lambda:tdb.vincular_reporte(id_r,id_tramo=tramo,lat=lat,lon=lon)) is not None:
                            st.rerun()
                with st.expander('Registrar vialidad y tramo (solo personal técnico)'):
                    sugerencia=accion_carga(lambda:tdb.sugerencia_vialidad_del_reporte(id_r))
                    if sugerencia and sugerencia.get('vialidad_sugerida'):
                        st.caption('La vialidad que identificó el mapa es solo una sugerencia; confirma en campo su nombre y tramo antes de guardarlos.')
                    nombre=st.text_input('Nombre de vialidad',value=str((sugerencia or {}).get('vialidad_sugerida') or ''))
                    inicio=st.text_input('Referencia de inicio')
                    fin=st.text_input('Referencia de fin')
                    if st.button('Guardar vialidad y tramo'):
                        if accion('Vialidad y tramo',lambda:tdb.crear_vialidad_tramo(nombre,inicio,fin)) is not None:
                            st.rerun()

    # Inspección: registro de observaciones y mediciones.
    with tabs[3]:
        st.write('**Diagnóstico técnico del pavimento**')
        if not reporte['id_bache']:
            st.info('Vincula primero el reporte con un bache verificado.')
        else:
            # Estos tres controles quedan fuera del formulario para actualizar en vivo
            # el subtipo disponible según el pavimento y daño ya seleccionados.
            pav=st.selectbox('Tipo de pavimento',
                ['NO_DETERMINADO','ASFALTICO','CONCRETO','OTRO'],
                format_func=lambda v:{'NO_DETERMINADO':'No determinado',
                    'ASFALTICO':'Asfalto','CONCRETO':'Concreto','OTRO':'Otro'}[v],
                key=f'tecnico_pavimento_{id_r}')
            det=st.pills('Daño confirmado',
                ['BACHE','FRACTURA','GRIETAS','HUNDIMIENTO','OTRO','NO_DETERMINADO'],
                selection_mode='single', key=f'tecnico_tipo_dano_{id_r}',
                format_func=lambda v:{'BACHE':'Bache','FRACTURA':'Fractura',
                    'GRIETAS':'Grietas','HUNDIMIENTO':'Hundimiento',
                    'OTRO':'Otro','NO_DETERMINADO':'No determinado'}[v])
            candidatos=[k for k,e in CATALOGO_SICT.items()
                if e['pavimento']==pav and e['tipo_bd']==det]
            if candidatos:
                tipo_sict=st.selectbox(
                    'Detalle del deterioro según SICT 2023 (opcional)',
                    ['SIN_CLASIFICAR',*candidatos],format_func=etiqueta_sict,
                    key=f'tecnico_sict_{id_r}_{pav}_{det}',
                    help='Solo se muestran los tipos compatibles con el pavimento y daño confirmado.')
            else:
                tipo_sict='SIN_CLASIFICAR'
                st.caption('Clasificación SICT específica por definir. Puedes continuar con la categoría general.')
            # La explicación cambia en cuanto se selecciona el subtipo SICT.
            ficha_visible = descripcion_deterioro_sict(tipo_sict)
            if ficha_visible:
                st.caption(f"**{ficha_visible['nombre']}:** {ficha_visible['descripcion']}")
                st.caption(f"Manual SICT 2023 · apartado {ficha_visible['seccion']} · p. {ficha_visible['pagina']}")
                if tipo_sict == 'F17':
                    with st.expander('Ver niveles de severidad para baches (Tabla 17)'):
                        for nivel_sict, descripcion_sict in GUIA_BACHES:
                            st.markdown(f'**{nivel_sict}:** {descripcion_sict}')
                        st.caption('Consulta el manual para casos fuera de estos rangos. La prioridad se valida por separado.')
            manual_local = leer_manual_sict()
            if manual_local:
                st.download_button(
                    'Descargar manual SICT 2023 (PDF)',
                    data=manual_local,
                    file_name='M-CSV-CAR-1-03-008-23.pdf',
                    mime='application/pdf',
                    key='descarga_manual_sict_2023',
                    type='tertiary')
            # Formulario reactivo: st.form no actualiza casillas condicionales hasta enviar.
            # Mantener las mediciones y la integral en la misma pantalla evita volver a capturarlas.
            sev=st.pills('Severidad técnica', ['BAJA','MEDIA','ALTA'],
                selection_mode='single', key=f'tecnico_severidad_{id_r}',
                help='No equivale a la percepción ciudadana ni a la prioridad pública.')
            interv=st.selectbox('Tratamiento previsto',
                ['POR_DEFINIR','SUPERFICIAL','PROFUNDA','REHABILITACION'],
                format_func=lambda v:{'POR_DEFINIR':'Por definir',
                    'SUPERFICIAL':'Bacheo superficial','PROFUNDA':'Bacheo profundo',
                    'REHABILITACION':'Rehabilitación localizada'}[v],
                key=f'tratamiento_ins_{id_r}')
            naturaleza=st.radio('Tipo de evidencia',['SIMULADO','OBSERVADO'],horizontal=True,
                key=f'naturaleza_ins_{id_r}',
                help='SIMULADO: laboratorio. OBSERVADO: inspección auténtica con comprobación en campo.')
            hallazgos=st.multiselect('Características observadas',HALLAZGOS_TECNICOS,
                help='Selecciona únicamente las condiciones documentadas.',
                key=f'tecnico_hallazgos_{id_r}')
            nota=st.text_area('Observación técnica (opcional)',max_chars=250,
                height=75,placeholder='Un detalle relevante, si lo hay.',
                key=f'tecnico_nota_{id_r}')

            st.caption('Volúmenes: con área y profundidad media se obtiene una estimación inicial; la integral requiere áreas transversales medidas.')
            captar=st.checkbox('Registrar medidas del daño',key=f'captar_medidas_{id_r}')
            medidas=None
            profundidad_confirmada=False
            puntos=None
            if captar:
                co1,co2=st.columns(2)
                with co1:
                    largo=st.number_input('Largo (m)',min_value=0.0,value=0.0,step=.1,format='%.3f',key=f'largo_{id_r}')
                    ancho=st.number_input('Ancho (m)',min_value=0.0,value=0.0,step=.1,format='%.3f',key=f'ancho_{id_r}')
                    area=st.number_input('Área delimitada (m²)',min_value=0.0,value=0.0,step=.01,format='%.4f',key=f'area_{id_r}',help='Si el área es irregular, mide o estima su superficie; no se supone igual a largo × ancho.')
                with co2:
                    prof_media=st.number_input('Profundidad media (m)',min_value=0.0,value=0.0,step=.005,format='%.4f',key=f'prof_med_{id_r}')
                    prof_max=st.number_input('Profundidad máxima (m)',min_value=0.0,value=0.0,step=.005,format='%.4f',key=f'prof_max_{id_r}')
                    metodo_med=st.text_input('Método de medición',max_chars=120,
                        placeholder='Ej. cinta métrica y perfil de secciones',key=f'metodo_{id_r}')
                medidas=(largo,ancho,prof_media,prof_max,area,metodo_med)
                advertencia=tdb.advertencia_profundidad(prof_max)
                if advertencia:
                    st.warning(advertencia)
                    profundidad_confirmada=st.checkbox('Revisé las unidades y confirmo esta profundidad',
                        key=f'revisar_prof_{id_r}_{prof_max:.4f}')
                if area>0 and prof_media>0:
                    aprox=volumen_preliminar(area,prof_media)
                    indicadores_modulo(st, [('Estimación inicial (no es integral)', f'{aprox:.6f} m³')], titulo='Estimación inicial')
                    st.caption('Es una aproximación geométrica. No equivale a la integral por secciones ni al material requerido.')
                else:
                    st.caption('Al introducir área y profundidad media positivas aparecerá el volumen preliminar.')

                captar_integral=st.checkbox('Tengo secciones transversales medidas (calcular integral)',
                    key=f'captar_integral_{id_r}')
                if captar_integral:
                    texto_secciones=st.text_area('Secciones: posición (m); área transversal (m²), una por línea',
                        value='',height=110,placeholder='0;0.030\n0.50;0.050\n1.00;0.040',
                        key=f'secciones_ins_{id_r}',
                        help='Los valores del ejemplo son simulados. Para un expediente real introduce medidas levantadas.')
                    if texto_secciones.strip():
                        try:
                            puntos=analizar_secciones(texto_secciones)
                            estimado_integral=volumen_secciones(puntos)
                        except ValueError as exc:
                            st.warning(f'Secciones por corregir: {exc}')
                        else:
                            indicadores_modulo(st, [('Integral por secciones · cálculo automático', f'{estimado_integral:.6f} m³')], titulo='Cálculo automático')
                            st.caption('El cálculo se guardará en SQL Server al guardar la inspección.')
                    else:
                        st.caption('Introduce al menos dos pares posición–área medidos. El cálculo es automático; la geometría no se inventa.')
            else:
                captar_integral=False
            # Opcional: registra prioridad validada en la misma operación, sin obligar a recorrer otra pestaña tras guardar la inspección.
            incluir_prioridad=st.checkbox('Asignar también prioridad al guardar',
                key=f'incluir_prioridad_{id_r}')
            prioridad_datos=None
            if incluir_prioridad:
                nivel_ins=st.pills('Prioridad de atención', ['BAJA','MEDIA','ALTA'],
                    selection_mode='single',key=f'nivel_ins_{id_r}')
                motivos_ins=st.multiselect('Criterios que respaldan la prioridad',
                    CRITERIOS_PRIORIDAD,key=f'motivos_ins_{id_r}')
                nota_prioridad_ins=st.text_area('Aclaración de prioridad (opcional)',
                    height=70,max_chars=400,key=f'nota_prior_ins_{id_r}')
                prioridad_datos=(nivel_ins,motivos_ins,nota_prioridad_ins)
            real_confirmado=st.checkbox('Confirmo que es una inspección real verificada (no simulada)',
                disabled=naturaleza!='OBSERVADO',key=f'real_confirmado_{id_r}')
            foto_inspeccion = elegir_fotografia(f'foto_nueva_inspeccion_{id_r}',
                titulo='Fotografía de inspección (opcional)')
            guardar=st.button('Guardar inspección y cálculos',key=f'guardar_ins_{id_r}',type='primary')
            if guardar:
                try:
                    if det is None:
                        raise ValueError('Selecciona el daño confirmado.')
                    referencia=validar_referencia_sict(tipo_sict,pav,det)
                    criterio=componer_criterio_inspeccion(sev,hallazgos,nota,referencia)
                    if captar and (min(largo,ancho,prof_max,area)<=0 or prof_media>prof_max or len(metodo_med.strip())<5):
                        raise ValueError('Completa medidas positivas y método; profundidad media no puede superar la máxima.')
                    if captar_integral and puntos is None:
                        raise ValueError('Para integrar, introduce al menos dos secciones válidas.')
                    if naturaleza=='OBSERVADO' and not real_confirmado:
                        raise ValueError('Confirma la inspección real antes de guardar como OBSERVADO.')
                    criterio_prioridad=None
                    nivel_ins=None
                    if incluir_prioridad:
                        nivel_ins,motivos_ins,nota_prioridad_ins=prioridad_datos
                        criterio_prioridad=componer_criterio_prioridad(nivel_ins,motivos_ins,nota_prioridad_ins)
                    resultado=tdb.registrar_inspeccion_guiada(
                        id_r,pav,det,interv,sev,criterio,naturaleza,nota,
                        medidas=medidas,puntos=puntos,
                        nivel_prioridad=nivel_ins,criterio_prioridad=criterio_prioridad,
                        profundidad_confirmada=profundidad_confirmada)
                except (ValueError,RuntimeError) as exc:
                    st.warning(str(exc))
                except Exception:
                    log.exception('No pudo completarse la inspección guiada')
                    st.error('No se pudo guardar. Revisa los detalles de SQL Server en la terminal.')
                else:
                    st.success('Inspección guardada correctamente, con las medidas y evaluaciones seleccionadas.')
                    st.write('Inspección:',resultado['id_observacion'])
                    if foto_inspeccion is not None:
                        ruta_foto = None
                        try:
                            ruta_foto = guardar_fotografia(foto_inspeccion)
                            registrar_evidencia(ruta_foto, id_observacion=resultado['id_observacion'])
                        except Exception:
                            log.exception('La inspección se guardó, pero falló su fotografía')
                            if ruta_foto:
                                borrar_foto(ruta_foto)
                            st.warning('La inspección se guardó, pero la fotografía no. Puedes agregarla a continuación.')
                        else:
                            st.success('Fotografía guardada para revisión, sin publicación automática.')
                    if resultado['volumen_integral_m3'] is not None:
                        indicadores_modulo(st, [('Volumen integral guardado', f"{resultado['volumen_integral_m3']:.6f} m³")], titulo='Resultado guardado')
                    if resultado['id_evaluacion'] is not None:
                        st.write('Prioridad guardada:',nivel_ins,'· Evaluación',resultado['id_evaluacion'])
                    st.caption('La prioridad SIMULADA no se publica como semáforo real.')

            # Las fotografías de una simulación también pueden guardarse para los ejercicios locales, pero NUNCA aprobarse para publicación pública.
            with st.expander('Fotografías de inspecciones guardadas', expanded=False):
                actuales = accion_carga(lambda: tdb.listar_inspecciones(id_r)) or []
                if not actuales:
                    st.caption('Registra una inspección para adjuntar o consultar fotografías.')
                else:
                    id_foto_obs = st.selectbox(
                        'Inspección', [o['id_observacion'] for o in actuales],
                        format_func=lambda k: next(
                            f"Inspección {o['id_observacion']} · {o['naturaleza']}"
                            for o in actuales if o['id_observacion'] == k),
                        key=f'foto_obs_{id_r}',
                    )
                    seleccionada = next(o for o in actuales if o['id_observacion'] == id_foto_obs)
                    foto_adicional = elegir_fotografia(
                        f'foto_existente_{id_r}_{id_foto_obs}',
                        titulo='Agregar fotografía a esta inspección (opcional)')
                    if st.button('Guardar foto en esta inspección',
                                    disabled=foto_adicional is None,
                                    key=f'guardar_foto_existente_{id_r}_{id_foto_obs}'):
                        ruta_adicional = None
                        try:
                            ruta_adicional = guardar_fotografia(foto_adicional)
                            registrar_evidencia(ruta_adicional, id_observacion=id_foto_obs)
                        except Exception:
                            log.exception('No se pudo adjuntar foto a la inspección existente')
                            if ruta_adicional:
                                borrar_foto(ruta_adicional)
                            st.error('No fue posible guardar esta fotografía.')
                        else:
                            st.success('Fotografía adjunta de forma privada, pendiente de revisión.')
                            st.rerun()
                    lista_fotos = accion_carga(lambda: tdb.listar_fotos_inspeccion(id_foto_obs)) or []
                    if not lista_fotos:
                        st.caption('Esta inspección todavía no tiene fotografías.')
                    for f in lista_fotos:
                        ruta = obtener_foto_segura(f['archivo_sanitizado'])
                        if ruta:
                            st.image(str(ruta), width=300)
                        st.caption(f"Evidencia {f['id_evidencia']} · {f['revision_privacidad']}")
                        puede_aprobar = (
                            seleccionada['naturaleza'] == 'OBSERVADO'
                            and seleccionada['validacion'] == 'VALIDADO'
                        )
                        if f['revision_privacidad'] == 'PENDIENTE' and ruta and puede_aprobar:
                            revisada = st.checkbox(
                                'Revisé la imagen y no muestra datos personales',
                                key=f"conf_ins_{f['id_evidencia']}")
                            if st.button('Aprobar foto de inspección',
                                            key=f"btn_ins_{f['id_evidencia']}",
                                            disabled=not revisada):
                                if accion('Revisión de evidencia',
                                    lambda: tdb.aprobar_foto_inspeccion(
                                        f['id_evidencia'], id_foto_obs)) is not None:
                                    st.rerun()
                        elif seleccionada['naturaleza'] == 'SIMULADO':
                            st.caption('Evidencia de ensayo: no se publica como inspección real.')

    # Integral: cálculo por secciones transversales.
    with tabs[4]:
        st.write('**Integral por secciones de inspecciones guardadas**')
        st.caption('Usa esta pestaña solo si faltó capturar secciones al guardar la inspección. No necesitas repetir el cálculo.')
        inspecciones=accion_carga(lambda:tdb.listar_inspecciones(id_r)) or []
        if not inspecciones:
            st.info('Registra primero una inspección técnica vinculada al reporte.')
        else:
            obs=st.selectbox('Inspección a calcular',[o['id_observacion'] for o in inspecciones],
                    format_func=lambda k:next(f"Inspección {k} · {o['naturaleza']}" for o in inspecciones if o['id_observacion']==k))
            st.latex(r'V\approx\sum_{i=0}^{n-1}\frac{A_i+A_{i+1}}{2}(x_{i+1}-x_i)')
            valores=st.text_area('Secciones: posición_m;área_m2 (una por línea)',
                    value='',height=115,placeholder='Ejemplo SIMULADO: 0;0.030\n0.50;0.050\n1.00;0.040',
                    help='Los datos precargados son SIMULADOS: cámbialos por mediciones reales solo cuando existan.')
            try:
                puntos=analizar_secciones(valores)
                volumen=volumen_secciones(puntos)
                indicadores_modulo(st, [('Volumen geométrico estimado', f'{volumen:.6f} m³')], titulo='Volumen geométrico')
                st.line_chart(pd.DataFrame({'Posición (m)':[float(x) for x,_ in puntos], 'Área (m²)':[float(a) for _,a in puntos]}), x='Posición (m)',y='Área (m²)')
                listo=True
            except ValueError as exc:
                st.warning(str(exc))
                listo=False
                puntos=[]
            referente=st.number_input('Estimación independiente del técnico (m³); 0 = no disponible',
                                        min_value=0.0,value=0.0,step=0.001,format='%.6f')
            confirmacion=st.checkbox('Confirmo que las secciones registradas corresponden a la inspección seleccionada',key='conf_secs')
            if st.button('Guardar secciones y calcular en SQL Server',disabled=not listo or not confirmacion):
                r=accion('Cálculo integral',lambda:tdb.calcular_y_guardar(obs,puntos,referente or None))
                if r is not None:
                    st.json({k:str(v) if v is not None else None for k,v in r.items()})
                    st.caption('El volumen de excavación no necesariamente equivale al material colocado. La geometría se estima a partir de secciones.')

    # Medidas registradas: consulta del historial de la inspección.
    with tabs[5]:
        st.write('**Mediciones ya registradas en SQL Server**')
        insp=accion_carga(lambda:tdb.listar_inspecciones(id_r)) or []
        if not insp:
            st.info('Primero registra una inspección técnica.')
        else:
            id_obs=st.selectbox('Inspección', [o['id_observacion'] for o in insp],key='obs_medidas_tab')
            medidas=accion_carga(lambda:tdb.consultar_mediciones(id_obs))
            if medidas:
                st.dataframe(pd.DataFrame([medidas]).astype(str),use_container_width=True,hide_index=True)
                if medidas.get('largo_m') is None:
                    st.caption('Esta inspección aún no contiene medidas. Regístralas aquí sin reemplazar la inspección.')
                    a1,a2,a3=st.columns(3)
                    with a1:
                        largo2=st.number_input('Largo (m)',min_value=0.0,value=0.0,step=.1,format='%.3f',key='l2')
                        ancho2=st.number_input('Ancho (m)',min_value=0.0,value=0.0,step=.1,format='%.3f',key='a2')
                    with a2:
                        media2=st.number_input('Profundidad media (m)',min_value=0.0,value=0.0,step=.01,format='%.4f',key='pm2')
                        max2=st.number_input('Profundidad máxima (m)',min_value=0.0,value=0.0,step=.01,format='%.4f',key='px2')
                    with a3:
                        area2=st.number_input('Área delimitada (m²)',min_value=0.0,value=0.0,step=.01,format='%.4f',key='ar2')
                    metodo2=st.text_input('Método de medición',key='met2')
                    confirmar_med2=False
                    advertencia2=tdb.advertencia_profundidad(max2)
                    if advertencia2:
                        st.warning(advertencia2)
                        confirmar_med2=st.checkbox('Revisé las unidades y confirmo esta profundidad',
                            key=f'revisar_med_{id_obs}_{max2:.4f}')
                    if st.button('Guardar mediciones verificadas'):
                        if accion('Mediciones',lambda:tdb.guardar_mediciones(id_obs,largo2,ancho2,media2,max2,area2,metodo2,profundidad_confirmada=confirmar_med2)) is not None:
                            st.rerun()
                else:
                    st.info('Las mediciones anteriores se preservan. Para levantar medidas nuevas, realiza otra inspección.')

    # Mantenimiento: planificación, ejecución y cierre.
    with tabs[6]:
        st.write('**Planificación y cierre de mantenimiento**')
        if not reporte.get('id_bache'):
            st.info('Confirma y vincula primero el daño a un bache registrado.')
        else:
            st.caption('Si ya existe una intervención activa para el mismo daño, finalidad, tratamiento, fecha y procedencia, se evita un nuevo registro. Revisa las intervenciones vinculadas.')
            with st.expander('Programar una intervención',expanded=True):
                with st.form('programar_mantenimiento'):
                    fin=st.radio('Finalidad',['CORRECTIVO','PREVENTIVO'],horizontal=True)
                    tratamiento=st.selectbox('Tratamiento',[
                        'BACHEO SUPERFICIAL','BACHEO PROFUNDO','SELLADO DE GRIETAS',
                        'REHABILITACION LOCALIZADA','OTRO (INDICAR EN JUSTIFICACION)'])
                    naturaleza_m=st.radio('Naturaleza',['SIMULADO','OBSERVADO'],horizontal=True,key='nat_mant')
                    fecha_prog=st.date_input('Fecha programada')
                    costo_estimado=st.number_input('Costo estimado de la intervención (MXN, si existe)',min_value=0.0,step=100.0)
                    motivo=st.text_area('Justificación técnica de la intervención',max_chars=600)
                    confirma_m=st.checkbox('Confirmo que OBSERVADO proviene de una planificación real documentada')
                    submit_m=st.form_submit_button('Programar mantenimiento')
                if submit_m:
                    if naturaleza_m=='OBSERVADO' and not confirma_m:
                        st.warning('No clasifiques un escenario de prueba como OBSERVADO.')
                    else:
                        r=accion('Planificación de mantenimiento',lambda:tdb.planificar_mantenimiento(
                            id_r,tratamiento,fin,motivo,fecha_prog,naturaleza_m,
                            costo_estimado if costo_estimado>0 else None))
                        if r is not None: st.write('Mantenimiento:',r)
            mantenimientos=accion_carga(lambda:tdb.listar_mantenimientos(id_r)) or []
            if mantenimientos:
                st.write('**Intervenciones vinculadas**')
                st.dataframe(pd.DataFrame(mantenimientos).astype(str),hide_index=True,use_container_width=True)
                candidatos=[m for m in mantenimientos if m['estado']=='PLANIFICADO']
                if candidatos:
                    st.markdown('**Registrar ejecución y cantidades reales**')
                    id_m=st.selectbox('Mantenimiento planificado',[m['id_mantenimiento'] for m in candidatos],key='mant_fin')
                    elegido_m=next(x for x in candidatos if x['id_mantenimiento']==id_m)
                    st.caption('Una intervención SIMULADA no finaliza reportes ciudadanos. Una PREVENTIVA no cierra por sí sola un reporte correctivo.')
                    with st.form('finalizar_mantenimiento'):
                        fecha_fin=st.date_input('Fecha de ejecución')
                        resultado=st.text_area('Qué se realizó y cómo quedó el pavimento',max_chars=800)
                        costo_real=st.number_input('Costo real registrado (MXN; 0 si no disponible)',min_value=0.0,step=100.0,key='costoreal')
                        catalogo=accion_carga(tdb.listar_catalogo_materiales) or []
                        matop=[None]+[m['id_material'] for m in catalogo]
                        id_material=st.selectbox('Material registrado (opcional)',matop,
                            format_func=lambda v:'No registrar material' if v is None else next(f"{m['nombre']} ({m['unidad']})" for m in catalogo if m['id_material']==v))
                        cantidad=st.number_input('Cantidad realmente utilizada (en la unidad del catálogo)',min_value=0.0,step=.001,format='%.4f')
                        confirm_final=st.checkbox('Confirmo que la ejecución indicada es correcta y está respaldada por evidencia')
                        fin_sub=st.form_submit_button('Guardar ejecución')
                    if fin_sub:
                        if not confirm_final:
                            st.warning('Debes verificar el cierre antes de guardar.')
                        else:
                            rv=accion('Ejecución registrada',lambda:tdb.finalizar_mantenimiento(
                                id_r,id_m,fecha_fin,resultado,costo_real if costo_real>0 else None,
                                id_material,cantidad if cantidad>0 else None))
                            if rv is not None:
                                if rv['cierre_publico']:
                                    st.success('La operación correctiva observada puede cerrar el folio conforme al procedimiento de cierre de reportes.')
                                else:
                                    st.info('Se conserva como registro técnico. No se marca el reporte público como reparado.')
                with st.expander('Añadir un material al catálogo interno'):
                    nom_mat=st.text_input('Nombre del material')
                    unidad_mat=st.selectbox('Unidad',['m3','kg','L','m2','pza','t'])
                    if st.button('Añadir material'):
                        accion('Material',lambda:tdb.agregar_material_catalogo(nom_mat,unidad_mat))
                st.markdown('**Fotografía de la intervención terminada**')
                ejec=[m for m in mantenimientos if m['estado']=='EJECUTADO']
                if ejec:
                    id_ej=st.selectbox('Intervención ejecutada',[x['id_mantenimiento'] for x in ejec],key='mfoto')
                    foto=elegir_fotografia(f'foto_final_{id_r}_{id_ej}',
                        titulo='Fotografía posterior (opcional)')
                    if st.button('Guardar fotografía para revisión',disabled=foto is None):
                        ruta=None
                        try:
                            ruta=guardar_fotografia(foto)
                            registrar_evidencia(ruta,id_mantenimiento=id_ej)
                        except Exception:
                            log.exception('Error guardando evidencia final')
                            if ruta: borrar_foto(ruta)
                            st.error('No se pudo registrar la fotografía.')
                        else: st.success('Fotografía guardada como PENDIENTE de revisión, no publicada.')
                    fotos=accion_carga(lambda:tdb.listar_fotos_tecnicas(id_ej)) or []
                    for f in fotos:
                        st.write(f"Evidencia {f['id_evidencia']} · {f['revision_privacidad']}")
                        img=obtener_foto_segura(f['archivo_sanitizado'])
                        if img:
                            st.image(str(img),width=350)
                        if f['revision_privacidad']=='PENDIENTE' and img:
                            confirma=st.checkbox('Revisé la foto y oculté datos personales identificables',key=f"apf_{f['id_evidencia']}")
                            if st.button('Aprobar evidencia final',key=f"btn_apf_{f['id_evidencia']}",disabled=not confirma):
                                if accion('Aprobación de evidencia',lambda:tdb.aprobar_foto_final(f['id_evidencia'],id_ej)):
                                    st.rerun()
            else:
                st.info('Todavía no hay intervenciones vinculadas a este daño.')

# Carga de los datos necesarios para la actividad seleccionada.
def accion_carga(fn):
    try:
        return fn()
    except Exception:
        log.exception('Error leyendo datos técnicos')
        st.error('No se pudieron cargar los datos técnicos. Revisa la terminal y la configuración.')
        return None
