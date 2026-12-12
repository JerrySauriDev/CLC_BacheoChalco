# Presentación de intervenciones, materiales e importes por finalidad.
# Análisis económico interno; no registra ni cierra intervenciones.
import logging
import pandas as pd
import streamlit as st
from bacheo.ui.componentes import encabezado_modulo, indicadores_modulo
from bacheo.datos.mantenimiento_analisis import (cargar_mantenimiento, resumen, comparar_costos,
    procedencia)
LOG = logging.getLogger(__name__)

# Preparación de tablas para el análisis económico.
def tabla(rows):
    if rows:
        st.dataframe(pd.DataFrame(rows).apply(lambda col: col.map(lambda x: str(x) if x is not None and not pd.isna(x) else 'Sin dato')), hide_index=True, width="stretch")
    else:
        st.caption('Sin registros disponibles.')

def dinero(v):
    return 'Sin dato' if v is None else f'${v:,.2f} MXN'

# Consulta de mantenimiento y presentación de costos y cantidades registradas.
def mostrar_mantenimiento():
    encabezado_modulo(st, 'Análisis económico', 'Mantenimiento y recursos')
    st.caption('Vista interna local · SQL Server operacional.')
    st.info('Los registros simulados no acreditan trabajos realizados ni gasto municipal. No se calcula ahorro ni provisión contable.')
    if st.button('Consultar / actualizar mantenimiento') or 'mant_resultados' not in st.session_state:
        try:
            st.session_state['mant_resultados'] = cargar_mantenimiento()
        except Exception:
            LOG.exception('Error al leer mantenimiento operacional')
            st.session_state.pop('mant_resultados',None)
            st.error('No fue posible consultar SQL Server. Revisa la terminal local.')
    if 'mant_resultados' in st.session_state:
        ms,cs,materiales,baches = st.session_state['mant_resultados']
        st.subheader('Intervenciones y recursos — SQL Server')
        indicadores_modulo(st, [('Intervenciones registradas (incluye simulaciones)', len(ms))], titulo='Actividad económica')
        st.caption('Las ejecutadas simuladas son estados de prueba. La procedencia de costos considera tanto la fuente de la intervención como la del importe. No simulación no equivale a auditoría financiera.')
        tabla(resumen(ms,cs))
        if ms:
            elegido = st.selectbox('Intervención',ms,format_func=lambda m:f"{m['id_mantenimiento']} · {m['finalidad'] or 'Sin clasificar'} · {m['estado']} · {procedencia(m)}")
            ident=elegido['id_mantenimiento']
            st.write(f"Tratamiento: {elegido['tratamiento']} · Fuente: {elegido['fuente_mantenimiento']}")
            st.write('Justificación:',elegido['justificacion_finalidad'] or 'Sin dato')
            st.write('Programada:',elegido['fecha_programada'] or 'Sin dato',' · Ejecutada:',elegido['fecha_ejecucion'] or 'Sin dato')
            st.write('Resultado registrado:',elegido['descripcion_resultado'] or 'Sin dato')
            st.markdown('**Baches vinculados**'); tabla([b for b in baches if b['id_mantenimiento']==ident])
            costos=[dict(c,procedencia=procedencia(elegido,c['fuente_costo'])) for c in cs if c['id_mantenimiento']==ident]
            st.markdown('**Costos por intervención (MXN)**'); tabla(costos)
            try:
                delta,pct=comparar_costos(elegido,costos)
                indicadores_modulo(st, [('Variación real registrado − estimado', dinero(delta))], titulo='Variación de costos')
                st.caption('Variación porcentual: '+('Sin dato' if pct is None else f'{pct:.2f}%')+' · No representa ahorro preventivo.')
            except ValueError as e:
                st.warning(str(e))
            st.markdown('**Materiales por bache, naturaleza y unidad**')
            tabla([dict(c,procedencia=procedencia(elegido,c['fuente_material'])) for c in materiales if c['id_mantenimiento']==ident])
            st.caption('No se suman kg, litros y m³ ni cantidades estimadas con reales. El volumen geométrico no equivale a material consumido.')
        else:
            st.info('Todavía no hay intervenciones. Los importes permanecen sin dato; no se generan registros de relleno.')
