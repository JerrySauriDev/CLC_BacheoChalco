# Indicadores municipales y del prototipo en el inicio.
import logging
import altair as alt
import pandas as pd
import streamlit as st
from bacheo.datos.datos_municipales import leer_archivo_municipal, resumen_archivo
from bacheo.datos.analisis_reportes import normalizar_prototipo, resumen
from bacheo.datos.publicacion import leer_copia_publica
from bacheo.ui.componentes import indicadores_compactos, semaforo_prioridades

LOG = logging.getLogger(__name__)
VINO = '#A94D61'

# Función auxiliar para construir gráficas de conteos.
def _barras(pares, etiqueta, altura=180):
    if not pares:
        st.caption('Sin registros para esta visualización.')
        return
    tabla = pd.DataFrame(pares, columns=[etiqueta, 'Registros'])
    graf = alt.Chart(tabla).mark_bar(color=VINO, cornerRadiusEnd=4).encode(
        x=alt.X('Registros:Q', axis=alt.Axis(tickMinStep=1)),
        y=alt.Y(f'{etiqueta}:N', sort=tabla[etiqueta].tolist(), title=None, axis=alt.Axis(labelLimit=180)),
        tooltip=[f'{etiqueta}:N', 'Registros:Q']).properties(height=altura)
    st.altair_chart(graf, use_container_width=True)

# Presentamos por separado los datos municipales y la copia pública del prototipo.
def mostrar_dashboard_publico():
    st.header('¿Qué está pasando en nuestras calles?')
    st.caption('Dos fuentes independientes. Los datos históricos no son resultados obtenidos por el prototipo.')
    try:
        datos = resumen_archivo(leer_archivo_municipal())
    except (OSError, ValueError, UnicodeError):
        LOG.exception('Archivo histórico no disponible')
        datos = None
    # 1. Indicadores del archivo de datos abiertos, independientes de la aplicación.
    with st.container(border=True, key='bi_publico_municipal'):
        st.subheader('Resultados de referencia municipal')
        st.caption('Archivo histórico de datos abiertos · Chalco')
        if datos is None:
            st.warning('El archivo histórico no está disponible. No se muestran cifras de sustitución.')
        elif not datos['total']:
            st.info('El archivo histórico no contiene registros.')
        else:
            st.markdown(indicadores_compactos([('Registros históricos', datos['total']),
                ('Con coordenadas', datos['ubicados']), ('Sin coordenadas válidas', datos['sin_coordenadas'])]), unsafe_allow_html=True)
            p = datos['porcentaje']
            st.markdown('**Disponibilidad de información geográfica**')
            st.markdown(f'<div class="bi-progress-label"><strong>{p:.1f}%</strong><span>con coordenadas numéricamente válidas</span></div><div class="bi-progress" role="progressbar" aria-label="Registros con coordenadas" aria-valuenow="{p:.2f}" aria-valuemin="0" aria-valuemax="100"><span style="width:{p:.4f}%"></span></div>', unsafe_allow_html=True)
            st.caption('No implica verificación en campo ni cobertura de todo el municipio.')
            a, b = st.columns(2, gap='small')
            with a:
                st.markdown('**Estado de atención registrado**')
                _barras(datos['estados'], 'Estado')
                finalizados = sum(c for n,c in datos['estados'] if n in ('FINALIZADO', 'FINALIZADOS'))
                st.caption(f'{finalizados} registros finalizados ({100*finalizados/datos["total"]:.2f}%). Estado informado por la fuente histórica, no comprobación de obras por el prototipo.')
            with b:
                st.markdown('**Comunidades con más registros**')
                _barras([(n.removeprefix('Comunidad · '), c) for n,c in datos['comunidades'][:7]], 'Comunidad', 180)
                st.caption('Primeras siete categorías por conteo; no es un ranking de riesgo.')
            st.markdown('**Registros por mes de recepción**')
            if datos['meses']:
                df = pd.DataFrame(datos['meses'], columns=['Mes','Registros'])
                st.altair_chart(alt.Chart(df).mark_bar(color=VINO, cornerRadiusEnd=3).encode(
                    x=alt.X('Mes:N', sort=df['Mes'].tolist(), title='Mes registrado', axis=alt.Axis(labelAngle=-45)),
                    y=alt.Y('Registros:Q', axis=alt.Axis(tickMinStep=1)), tooltip=['Mes:N','Registros:Q']).properties(height=175), use_container_width=True)
                st.caption(f"{datos['con_fecha']} de {datos['total']} registros tienen fecha interpretable. Solo meses presentes en el archivo; no se rellenan ausencias.")
            else:
                st.caption('Sin fechas interpretables.')
        st.caption('Fuente: Reportes-Bacheo_2025-2026.csv · copia histórica local; no es una consulta en tiempo real.')
        st.markdown('[Consultar la fuente municipal](https://datosabiertos.chalco.gob.mx/repositorio/reportes-de-bacheo/)')
    # 2. Indicadores del extracto publicable del prototipo.
    with st.container(border=True, key='bi_publico_prototipo'):
        st.subheader('Resultados del prototipo')
        copia = leer_copia_publica()
        registros = normalizar_prototipo(copia['registros'])
        if not copia['generado_utc']:
            st.info('No hay una copia pública disponible. Los resultados internos no se exponen aquí.')
        else:
            st.caption(f"Última exportación pública: {copia['generado_utc']} · no es tiempo real.")
            if not registros:
                st.info('La copia pública todavía no contiene expedientes. No se muestran registros técnicos de prueba.')
            else:
                stats = resumen(registros)
                st.markdown(indicadores_compactos([('Expedientes publicados', stats['total']), ('Finalizados', stats['finalizados'])]), unsafe_allow_html=True)
                niveles = {n: sum(r['prioridad']==n for r in registros) for n in ('ALTA','MEDIA','BAJA')}
                niveles['PENDIENTE'] = len(registros)-sum(niveles.values())
                st.markdown(semaforo_prioridades(niveles), unsafe_allow_html=True)
                st.caption('Solo el extracto público revisado; no equivale al total de la base operativa.')
        st.caption('No se consultan inspecciones, evaluaciones ni costos internos. La copia debe revisarse antes de publicar para excluir reportes ciudadanos de prueba.')
