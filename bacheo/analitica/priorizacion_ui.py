# Salida analítica: recomendación y lista de atención.

import logging
from datetime import datetime
import pandas as pd
import streamlit as st
from bacheo.ui.componentes import indicadores_modulo

LOG = logging.getLogger(__name__)


# Organización de los casos antes de presentar la tabla.
def _tabla(filas, con_orden=False):
    datos = []
    for fila in filas:
        registro = {}
        if con_orden:
            registro['Orden'] = fila['orden']
        registro['Folio de referencia'] = fila['folio']
        registro['Vialidad'] = fila['vialidad']
        registro['Fecha del reporte'] = str(fila['fecha'])
        registro['Reportes agrupados'] = fila['reportes']
        registro['Prioridad'] = fila['prioridad']
        registro['Justificación'] = fila['criterio'] or fila['motivo']
        if con_orden:
            registro['Folio evaluado'] = fila['folio_evaluado']
        datos.append(registro)
    if datos:
        st.dataframe(pd.DataFrame(datos), hide_index=True, width='stretch')
    else:
        st.caption('Sin registros en esta categoría.')


# Presentación de la primera atención sugerida y de los casos pendientes.
def mostrar_orden(resultado, *, demo=False):
    st.subheader('¿Qué atender primero?')
    if demo:
        st.caption('Propuesta de práctica por folio ficticio; no corresponde a obras ni diagnósticos reales.')
    else:
        st.caption('Propuesta por daño vinculado, con datos técnicos observados y validados. Los reportes sin vínculo se revisan individualmente.')
    st.caption('Orden: alta → media → baja. A igual prioridad, primero el reporte activo más antiguo; el folio desempata coincidencias de fecha.')
    atencion = resultado['atencion']
    verificar = resultado['verificar']
    seguimiento = resultado['seguimiento']
    indicadores_modulo(st, [('Por atender', len(atencion)), ('Por verificar', len(verificar)),
                            ('En seguimiento', len(seguimiento))], titulo='Orden de atención', breve=True)
    if atencion:
        primero = atencion[0]
        with st.container(border=True, key='clc_primera_atencion'):
            st.markdown('**Primera atención sugerida entre los daños evaluados**' if not demo else '**Primera atención sugerida en el ejercicio**')
            st.markdown(f"**{primero['folio']} · Prioridad {primero['prioridad'].lower()}**")
            st.write(primero['vialidad'])
            st.write('Justificación:', primero['criterio'])
            st.caption(f"Fecha del reporte de referencia: {primero['fecha']}. Folio de la evaluación: {primero['folio_evaluado']}.")
        _tabla(atencion, con_orden=True)
    else:
        st.caption('No hay casos con prioridad técnica vigente disponibles para ordenar.')
    if verificar:
        st.warning('Hay reportes por verificar. Su riesgo no se conoce; revisar si requieren atención urgente antes de autorizar obras.')
    with st.expander(f'Por verificar ({len(verificar)})', expanded=bool(verificar)):
        _tabla(verificar)
    with st.expander(f'Intervenciones en seguimiento ({len(seguimiento)})'):
        st.caption('Casos con intervención planificada o en proceso. Revisar su avance y si necesitan atención adicional.')
        _tabla(seguimiento)
    st.caption('Orden orientativo, sujeto a supervisión técnica, presupuesto y disponibilidad de cuadrillas. No calcula una probabilidad de siniestro ni optimiza recorridos.')


# Consulta manual de las evaluaciones en SQL Server.
def mostrar_orden_local():
    from bacheo.datos.priorizacion_sql import cargar_priorizacion
    clave = 'bi_sql_priorizacion'
    if st.button('Consultar orden de atención', key='bi_sql_actualizar_priorizacion'):
        st.session_state.pop(clave, None)
        try:
            with st.spinner('Consultando evaluaciones técnicas…'):
                resultado = cargar_priorizacion()
            hora = datetime.now().astimezone().isoformat(timespec='seconds')
            st.session_state[clave] = (resultado, hora)
        except Exception:
            LOG.exception('No se pudo consultar el orden de atención')
            st.error('No se pudo recuperar el orden de atención. Revisa la conexión local y la terminal.')
    if clave in st.session_state:
        resultado, hora = st.session_state[clave]
        st.caption(f'Corte de consulta: {hora}. Actualiza después de registrar cambios.')
        mostrar_orden(resultado)
        from bacheo.analitica.contexto_ui import mostrar_contexto_local
        mostrar_contexto_local(resultado)
    else:
        st.caption('Consulta el orden de atención para ver la primera recomendación.')
