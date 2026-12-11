# Inteligencia de negocios: indicadores del entorno operativo.
# Panel interno de lectura de SQL Server. No modifica datos.
import logging
from datetime import datetime
import altair as alt
import pandas as pd
import streamlit as st
from bacheo.datos.resumen_sql import cargar_resumen
from bacheo.ui.componentes import encabezado_modulo, indicadores_modulo
from bacheo.analitica.priorizacion_ui import mostrar_orden_local

LOG = logging.getLogger(__name__)
# Funciones auxiliares para presentar los valores de las consultas.
def medida(fila, nombre):
    return fila[nombre]

def formato(valor, decimales=0, unidad=''):
    if valor is None:
        return 'Sin dato'
    return f'{valor:,.{decimales}f}{unidad}'

def porcentaje(valor):
    if valor is None:
        return 'Sin dato'
    return f'{valor:.2%}'

# Lectura de indicadores, comprobación de consistencia y presentación de resultados.
def mostrar_panel_sql():
    encabezado_modulo(st, 'Inteligencia de negocios', 'Indicadores y resultados')
    st.info('Los indicadores incluyen registros de prueba. No equivalen a estadísticas municipales ni a impacto social demostrado.')
    # El orden de atención utiliza las evaluaciones técnicas vigentes.
    mostrar_orden_local()
    st.divider()
    clave = 'bi_sql_resultados'
    if st.button('Consultar / actualizar indicadores'):
        st.session_state.pop(clave, None)
        try:
            with st.spinner('Consultando SQL Server…'):
                datos = cargar_resumen()
            st.session_state[clave] = (datos, datetime.now().astimezone().isoformat(timespec='seconds'))
        except Exception:
            LOG.exception('Error al consultar SQL Server')
            st.error('No se pudieron recuperar los indicadores. Revisa la conexión local y la terminal.')
            return
    if clave not in st.session_state:
        st.caption('Pulsa el botón para consultar SQL Server.')
        return
    datos, hora = st.session_state[clave]
    st.caption(f'Hora de consulta: {hora} · Fuente: base operativa, no es el corte del Data Warehouse.')
    try:
        resumen = datos['resumen']
        integral = datos['integral']
        calidad = datos['calidad']
        naturaleza = datos['naturaleza']
        st.subheader('Resumen operativo')
        indicadores = (
            ('Reportes', 'Cantidad Reportes'),
            ('Inspecciones', 'Cantidad Inspecciones'),
            ('Cálculos', 'Cantidad Calculos'),
            ('Evaluaciones de prioridad', 'Cantidad Evaluaciones'),
            ('Intervenciones', 'Total Intervenciones'),
        )
        indicadores_modulo(st, [
            (etiqueta, formato(medida(resumen, nombre)))
            for etiqueta, nombre in indicadores
        ], titulo='Resumen operativo')
        st.subheader('Naturaleza de las inspecciones')
        if naturaleza:
            tabla = pd.DataFrame(naturaleza)
            st.dataframe(tabla, hide_index=True)
            total = medida(resumen, 'Cantidad Inspecciones')
            cantidades = tabla['Inspecciones']
            if total is not None and cantidades.notna().all() and cantidades.sum() == total:
                if len(tabla) == 1:
                    st.caption('Una sola categoría con registros: la tabla es suficiente para mostrar la distribución.')
                else:
                    grafico = alt.Chart(tabla).mark_bar(size=24, color='#A94D61').encode(
                        x=alt.X('Inspecciones:Q', scale=alt.Scale(zero=True, domainMin=0), axis=alt.Axis(tickMinStep=1)),
                        y=alt.Y('Naturaleza:N', sort='-x'),
                        tooltip=['Naturaleza:N', 'Inspecciones:Q', 'Observadas y validadas:Q'],
                    ).properties(height=max(100, 42 * len(tabla)))
                    st.altair_chart(grafico, width='stretch')
            else:
                st.warning('No se muestra el gráfico: el detalle no coincide con el total o contiene datos ausentes.')
        else:
            st.caption('No hay categorías con resultados.')
        st.caption('La distribución describe registros de inspección, no el número de baches distintos.')
        st.subheader('Estimaciones mediante cálculo integral')
        indicadores_modulo(st, [
            ('Suma histórica de estimaciones', formato(medida(integral, 'Volumen Automatico m3'), 6, ' m³')),
            ('Promedio por cálculo', formato(medida(integral, 'Volumen Promedio por Calculo'), 6, ' m³')),
            ('Volumen técnico agregado', formato(medida(integral, 'Volumen Tecnico m3'), 6, ' m³')),
        ], titulo='Estimaciones mediante cálculo integral')
        st.caption('La suma de cálculos puede incluir varias mediciones del mismo bache. No representa material utilizado ni volumen físico único.')
        st.subheader('Calidad de evidencia')
        indicadores_modulo(st, [
            ('Inspecciones observadas y validadas', porcentaje(calidad['inspecciones'])),
            ('Cálculos observados y validados', porcentaje(calidad['calculos'])),
        ], titulo='Calidad de evidencia')
        st.caption('Los porcentajes expresan proporciones de registros observados y validados respecto al total. No miden exactitud matemática ni cobertura territorial. Sin registros, la proporción no está definida.')
        with st.expander('Desglose por tiempo y territorio'):
            st.caption('Reportes por mes, vialidad vinculada y fuente. No equivalen a daños únicos.')
            if datos['desglose']:
                st.dataframe(pd.DataFrame(datos['desglose']), hide_index=True, width='stretch')
            else:
                st.caption('Sin registros disponibles.')
    except (KeyError, ValueError, TypeError):
        LOG.exception('Respuesta SQL incompatible')
        st.session_state.pop(clave, None)
        st.error('La respuesta de SQL no coincide con el esquema esperado. Revisa los nombres de columnas.')
