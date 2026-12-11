# Consulta de antecedentes territoriales en Inteligencia de negocios.
import logging
import pandas as pd
import streamlit as st
from bacheo.datos.contexto_territorial import (cargar_contexto_demo, cargar_contexto_sql,
    resumen_contexto, contexto_cercano, comunidades_coincidentes)

LOG = logging.getLogger(__name__)


# Se muestran las fuentes separadas de las actividades operativas.
def mostrar_contexto(datos, resultado, *, demo=False):
    st.subheader('Contexto territorial')
    st.caption('ATUS 2025 (INEGI) · Catálogo de escuelas de Chalco 2026 (SEP / municipio) · Comunidades Bando 2026.')
    if demo:
        st.caption('Fuentes de referencia reales; los reportes del ejercicio son simulados.')
    resumen = resumen_contexto(datos)
    st.write(f"**{resumen['accidentes']:,}** accidentes registrados · **{resumen['mala_condicion']}** con causa presunta de mala condición del camino.")
    st.write(f"**{resumen['escuelas']}** registros educativos · **{resumen['cct']}** claves de centros de trabajo · **{resumen['comunidades']}** comunidades.")
    with st.expander('Consultar catálogo de comunidades'):
        filas = []
        for comunidad in datos['comunidad']:
            filas.append({'Clave UT': comunidad['clave_ut'], 'Comunidad': comunidad['nombre'], 'Tipo': comunidad['tipo']})
        if filas:
            st.dataframe(pd.DataFrame(filas), hide_index=True, width='stretch')
        else:
            st.caption('Sin registros en el catálogo.')
        st.caption('Se conservan las claves de origen; una clave repetida no identifica por sí sola una comunidad.')

    # Se conserva el orden técnico; únicamente se elige el reporte a consultar.
    casos = []
    for categoria in ('atencion', 'verificar', 'seguimiento'):
        for fila in resultado[categoria]:
            casos.append(fila)
    if not casos:
        st.caption('Cuando existan reportes activos, podrás consultar su contexto territorial.')
        return

    por_folio = {}
    for fila in casos:
        por_folio[fila['folio']] = fila
    prefijo = 'contexto_demo_' if demo else 'contexto_sql_'
    folio = st.selectbox('Reporte para consultar antecedentes', list(por_folio), key=prefijo+'folio')
    fila = por_folio[folio]
    radio = st.radio('Radio de consulta (m)', (100, 250), index=1, horizontal=True, key=prefijo+'radio')
    coincidencias = comunidades_coincidentes(datos, fila.get('ubicacion_referencia'))
    for comunidad in coincidencias:
        st.caption(f"Coincidencia de nombre en el catálogo: {comunidad['nombre']} · {comunidad['clave_ut']}. No confirma límites territoriales.")
    cercano = contexto_cercano(datos, fila.get('latitud'), fila.get('longitud'), radio)
    if cercano is None:
        st.caption('No hay coordenadas utilizables para este reporte dentro del rango geográfico preliminar de Chalco.')
        return

    st.write(f"**{len(cercano['accidentes'])}** accidentes de 2025 a {radio} m o menos · **{cercano['mala_condicion']}** con causa presunta de mala condición del camino.")
    st.write(f"**{cercano['cct']}** claves de centros educativos cercanas ({len(cercano['escuelas'])} registros).")
    with st.expander('Detalle de accidentes cercanos'):
        filas = []
        for registro in cercano['accidentes']:
            filas.append({'ID ATUS': registro['ID'], 'Mes': registro['MES'], 'Vialidad': registro['CALLE1'] or registro['CARRETERA'],
                          'Causa presunta': registro['causa'], 'Distancia (m)': round(registro['distancia_m'], 1)})
        if filas:
            st.dataframe(pd.DataFrame(filas), hide_index=True, width='stretch')
        else:
            st.caption('Sin accidentes registrados en este radio.')
    with st.expander('Detalle de centros educativos cercanos'):
        filas = []
        for registro in cercano['escuelas']:
            filas.append({'CCT': registro['cct'], 'Centro educativo': registro['nombre'], 'Turno': registro['nombre_turno'],
                          'Nivel': registro['nivel'], 'Distancia (m)': round(registro['distancia_m'], 1)})
        if filas:
            st.dataframe(pd.DataFrame(filas), hide_index=True, width='stretch')
        else:
            st.caption('Sin centros educativos registrados en este radio.')
    st.caption('Distancia geográfica en línea directa. La cercanía no prueba causalidad, coincidencia de tramo ni probabilidad de siniestro. El contexto no altera el orden técnico de atención.')


# Las tablas complementarias son opcionales hasta completar su carga en SSMS.
def mostrar_contexto_local(resultado):
    try:
        datos = cargar_contexto_sql()
    except Exception:
        LOG.exception('No se pudo consultar el contexto territorial')
        st.caption('Contexto territorial no disponible. Revisa la conexión o ejecuta sql/08_cargar_contexto_territorial.sql en SSMS.')
        return
    mostrar_contexto(datos, resultado)


def mostrar_contexto_demo(resultado):
    try:
        datos = cargar_contexto_demo()
    except (OSError, ValueError):
        LOG.exception('No se pudo leer el contexto territorial')
        st.caption('No se encontraron las copias de referencia en datos_publicos/contexto.')
        return
    mostrar_contexto(datos, resultado, demo=True)
