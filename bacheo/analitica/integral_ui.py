# Inspecciones y visualización del cálculo integral por secciones.
# Vista local de inspecciones; no guarda ni valida datos.
import logging
import altair as alt
import pandas as pd
import streamlit as st
from bacheo.datos.integral_analisis import listar_inspecciones_integral, detalle_integral, integrar, comparar
from bacheo.ui.componentes import indicadores_compactos

LOG = logging.getLogger(__name__)

# Formato de las mediciones sin sustituir datos faltantes por cero.
def fmt(v, n=6):
    return 'Sin dato' if v is None else f'{v:.{n}f}'

# Consulta del expediente técnico y representación de las áreas y volúmenes.
def mostrar_integral():
    st.header('Inspecciones y cálculo integral')
    st.caption('Detalle operacional SQL Server. Puede diferir del almacén de datos hasta su siguiente carga. Uso interno local.')
    try:
        opciones = listar_inspecciones_integral()
        if not opciones:
            st.info('No hay inspecciones registradas.')
            return
        # El identificador permite recuperar la inspección seleccionada.
        registros = {}
        for registro in opciones:
            registros[registro['id_observacion']] = registro
        def etiqueta(i):
            r = registros[i]
            return f"Inspección {i} · {r['vialidad']} · {r['naturaleza']} · {r['validacion']}"
        i = st.selectbox('Inspección', list(registros), format_func=etiqueta, key='integral_obs')
        if st.button('Consultar / actualizar inspección', key='integral_actualizar'):
            pass  # Streamlit reejecuta el script y las lecturas siguientes.
        o, s, c = detalle_integral(i)
    except Exception:
        LOG.exception('Error de lectura del detalle integral')
        st.error('No se pudo consultar SQL Server. Revisa la terminal local.')
        return
    st.write(f"Bache operacional {o['id_bache']} · {o['vialidad']} · {o['fecha_hora']}")
    st.write(f"Inspección: {o['naturaleza']} / {o['validacion']} · Fuente: {o['tipo_fuente']}")
    st.write(f"Deterioro: {o['tipo_deterioro']} · Intervención técnica: {o['tipo_intervencion'] or 'Sin dato'}")
    if o['naturaleza'] != 'OBSERVADO' or o['validacion'] != 'VALIDADO' or o['tipo_fuente'] == 'SIMULACION':
        st.warning('Inspección no acreditada como evidencia observada y validada de campo.')
    st.markdown(indicadores_compactos([
        ('Largo (m)', fmt(o['largo_m'], 3)),
        ('Área superficial (m²)', fmt(o['area_m2'], 4)),
        ('Profundidad máxima (m)', fmt(o['prof_max_m'], 4)),
    ], titulo='Mediciones de la inspección'), unsafe_allow_html=True)
    st.latex(r'V=\int_a^b A(x)\,dx\approx\sum_{i=0}^{n-1}\frac{A_i+A_{i+1}}{2}(x_{i+1}-x_i)')
    st.caption('A(x): área transversal en m²; x: posición longitudinal en m. No confundir con área superficial.')
    st.subheader('Secciones transversales actuales')
    if s:
        st.dataframe(pd.DataFrame(s), hide_index=True)
    total = None
    try:
        tramos,total = integrar(s)
        if s[0]['naturaleza'] != o['naturaleza']:
            st.warning('La naturaleza de las secciones difiere de la inspección.')
        if o['largo_m'] is not None and s[-1]['posicion_m'] != o['largo_m']:
            st.warning('El intervalo medido no coincide con el largo registrado; no extrapolamos.')
        # Convertimos a float únicamente para graficar; la integral usa Decimal.
        puntos_grafica = []
        for seccion in s:
            posicion = float(seccion['posicion_m'])
            area = float(seccion['area_m2'])
            puntos_grafica.append({'x': posicion, 'A': area})
        df = pd.DataFrame(puntos_grafica)
        base = alt.Chart(df).encode(x=alt.X('x:Q',title='Posición longitudinal (m)',scale=alt.Scale(zero=True)),y=alt.Y('A:Q',title='Área transversal (m²)',scale=alt.Scale(zero=True)))
        chart = base.mark_area(opacity=.22,interpolate='linear',color='#A94D61') + base.mark_line(point=True,color='#A94D61').encode(tooltip=['x:Q','A:Q'])
        st.altair_chart(chart, width="stretch")
        st.caption('Área bajo la interpolación lineal de las secciones; representa una estimación geométrica en m³.')
        st.dataframe(pd.DataFrame(tramos),hide_index=True)
        st.markdown(indicadores_compactos([
            ('Integral recalculada (m³)', fmt(total, 8)),
        ], titulo='Resultado de la integral'), unsafe_allow_html=True)
    except ValueError as e:
        st.info(str(e))
    st.subheader('Comparación con cálculos almacenados')
    if not c:
        st.info('No existe un cálculo almacenado para esta inspección.')
    else:
        por_id = {r['id_calculo']:r for r in c}
        cid = st.selectbox('Cálculo registrado',list(por_id),format_func=lambda k:f"Cálculo {k} · {por_id[k]['fecha_calculo']}",key=f'integral_calculo_{i}')
        r = por_id[cid]
        st.write(f"{r['metodo']} · {r['naturaleza']} / {r['validacion']}")
        st.markdown(indicadores_compactos([
            ('Automático SQL (m³)', fmt(r['volumen_automatico_m3'])),
            ('Técnico (m³)', fmt(r['volumen_tecnico_m3'])),
            ('Diferencia registrada (%)', fmt(r['diferencia_pct'], 4)),
        ], titulo='Comparación de volúmenes'), unsafe_allow_html=True)
        if total is not None:
            delta = comparar(total,r,s[0]['naturaleza'])
            if delta is None:
                st.info('Método o naturaleza incompatibles: no se compara.')
            elif delta == 0:
                st.success('Coincidencia numérica a seis decimales con las secciones actuales.')
            else:
                st.warning(f'Diferencia Python − SQL: {delta} m³. Revisar secciones e historial; no se modifica el registro.')
        st.caption('No hay versión histórica de secciones por cálculo en el esquema consultado. Coincidencia numérica no acredita precisión física ni valida el registro.')
    st.info('El volumen geométrico ayuda a estudiar una intervención delimitada. No equivale a mezcla suministrada, pérdida temporal de asfalto, costo real ni ahorro preventivo demostrado. La selección del tratamiento corresponde al técnico.')
