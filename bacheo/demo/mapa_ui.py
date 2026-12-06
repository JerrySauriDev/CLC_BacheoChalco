# Mapa, ubicación y marcadores del ejercicio de práctica.
import streamlit as st
from streamlit_geolocation import streamlit_geolocation
from streamlit_folium import st_folium
import folium
from bacheo.cartografia.gps_utiles import normalizar_lectura_gps
from bacheo.cartografia.geo_servicios import CHALCO_CENTRO, capa_local_disponible, consultar_vialidades_cercanas
from bacheo.cartografia.mapas_ui import crear_mapa, mapa_clic
from bacheo.demo.ubicacion import validar_punto
from bacheo.demo import modelo as m

P=m.PREFIJO

# Actualización de la ubicación elegida en el estado de la sesión.
def _aplicar(punto, origen):
    s=st.session_state
    punto=validar_punto(punto)
    if s.get(P+'punto') != punto:
        s[P+'punto']=punto
        s[P+'origen']=origen
        s[P+'revision_mapa']=s.get(P+'revision_mapa',0)+1
        for k in ('via_geo','confirmar_via','candidatos','sugerida'):
            s.pop(P+k,None)

# Opciones de captura de ubicación para un reporte de práctica.
def capturar_ubicacion():
    s=st.session_state
    st.subheader('1. Ubica el desperfecto')
    st.caption('Elige un punto de práctica en el mapa. Usa GPS solo en un lugar público, con tu permiso; la ubicación se recibe en esta sesión en línea.')
    with st.container(border=True):
        st.markdown('**Usar mi ubicación actual (opcional)**')
        if st.checkbox('Habilitar ubicación del dispositivo',key=P+'permitir_gps'):
            lectura=streamlit_geolocation()
            gps=normalizar_lectura_gps(lectura)
            if gps and s.get(P+'huella_gps')!=gps:
                s[P+'huella_gps']=gps
                _aplicar(gps[:2],'DISPOSITIVO')
            elif isinstance(lectura,dict) and lectura.get('error'):
                st.caption('No se obtuvo la ubicación. Revisa el permiso o selecciona el punto en el mapa.')
            if gps and s.get(P+'origen')=='DISPOSITIVO' and gps[2] is not None:
                st.caption(f'Precisión estimada: ±{gps[2]:.0f} m. Revisa el marcador.')
    a,b=st.columns([1.8,1],gap='medium',wrap=True)
    with a:
        punto=s.get(P+'punto')
        retorno=mapa_clic(crear_mapa(centro=punto or CHALCO_CENTRO,zoom=15,seleccion=punto),
                            P+'mapa_'+str(s.get(P+'revision_mapa',0)),height=380)
        if retorno and retorno.get('last_clicked'):
            xy=retorno['last_clicked']
            try:
                nuevo=validar_punto((xy['lat'],xy['lng']))
                if nuevo!=punto:
                    _aplicar(nuevo,'MAPA')
                    st.rerun()
            except (KeyError,ValueError):
                st.warning('No se pudo aplicar el punto seleccionado.')
    with b:
        punto=s.get(P+'punto')
        if punto:
            st.caption(f'Punto seleccionado: {punto[0]:.6f}, {punto[1]:.6f}')
        else:
            st.caption('Selecciona el daño en el mapa.')
        with st.expander('Ingresar coordenadas manualmente'):
            lat=st.number_input('Latitud',min_value=-90.0,max_value=90.0,value=float((punto or CHALCO_CENTRO)[0]),format='%.6f',key=P+'lat_manual_'+str(s.get(P+'revision_mapa',0)))
            lon=st.number_input('Longitud',min_value=-180.0,max_value=180.0,value=float((punto or CHALCO_CENTRO)[1]),format='%.6f',key=P+'lon_manual_'+str(s.get(P+'revision_mapa',0)))
            if st.button('Usar estas coordenadas',key=P+'aplicar_manual'):
                try:
                    _aplicar((lat,lon),'MANUAL')
                    st.rerun()
                except ValueError as exc: st.warning(str(exc))
        st.subheader('2. Identifica la vialidad')
        if punto and P+'candidatos' not in s:
            try:
                opciones=consultar_vialidades_cercanas(*punto) if capa_local_disponible() else []
            except Exception:
                opciones=[]
            s[P+'candidatos']=opciones
            s[P+'via_geo']=opciones[0]['nombre'] if opciones else ''
        opciones=s.get(P+'candidatos',[])
        if opciones:
            nombres=list(dict.fromkeys(x['nombre'] for x in opciones))
            def elegir():
                s[P+'via_geo']=s[P+'sugerida']; s[P+'confirmar_via']=False
            st.selectbox('Vialidades cercanas',nombres,key=P+'sugerida',on_change=elegir)
            st.caption('Sugerencia de la capa local INEGI; confirma la calle.')
        elif punto:
            st.caption('Sin sugerencia local disponible. Escribe la vialidad.')
        calle=st.text_input('Calle o avenida (puedes corregirla)',key=P+'via_geo',max_chars=150,
                            on_change=lambda: s.__setitem__(P+'confirmar_via',False))
        confirma=st.checkbox('Confirmo la vialidad de práctica',key=P+'confirmar_via')
    return punto,s.get(P+'origen'),calle,confirma

def mostrar_ubicacion_reporte(r, *, clave, mapa=True):
    if mapa and r.get('punto'):
        st_folium(crear_mapa(centro=r['punto'],zoom=17,seleccion=r['punto']),
                    key=P+'mapa_ficha_'+clave,height=260,use_container_width=True,returned_objects=[])
    if r.get('foto'):
        st.image(r['foto'],width=260,caption='Fotografía de práctica · solo tu sesión')

# Mapa de reportes del ejercicio actual.
def mostrar_mapa_sesion():
    e=st.session_state.get(m.CLAVE)
    filas=[r for r in (e or {}).get('reportes',[]) if r.get('punto')]
    if not filas: return
    with st.expander('Mapa de mi ejercicio',expanded=False):
        st.caption('Únicamente tus avisos de práctica; no forman parte del mapa público.')
        mapa=folium.Map(location=filas[-1]['punto'],zoom_start=15,control_scale=True)
        colores={'ALTA':'red','MEDIA':'orange','BAJA':'green','PENDIENTE':'blue'}
        for r in filas:
            folium.Marker(r['punto'],tooltip=r['folio'],icon=folium.Icon(color=colores.get(r['prioridad'],'blue'))).add_to(mapa)
        if len(filas)>1: mapa.fit_bounds([r['punto'] for r in filas])
        st_folium(mapa,key=P+'mapa_sesion',height=350,use_container_width=True,returned_objects=[])
