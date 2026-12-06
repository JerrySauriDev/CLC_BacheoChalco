# Construcción del mapa y de sus capas independientes.
# Mapa de Chalco con capas separadas y fichas desplegables por marcador.
from __future__ import annotations
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
from bacheo.utilidades.archivos import obtener_foto_segura
from bacheo.cartografia.geo_servicios import CHALCO_CENTRO
from bacheo.cartografia.mapa_expedientes import ficha_municipal_html, ficha_reporte_html

def color_semaforo_publico(prioridad):
    """Color de prioridad publicada; no usa estado del reporte como sustituto."""
    return {'ALTA': 'red', 'MEDIA': 'orange', 'BAJA': 'green'}.get(
        str(prioridad or '').strip().upper(), 'blue'
    )

# El mapa conserva dos fuentes separadas: prototipo e histórico municipal.
def crear_mapa(centro=None, zoom=13, marcadores=None, seleccion=None, municipales=None):
    m = folium.Map(
        location=centro or CHALCO_CENTRO, zoom_start=zoom,
        tiles='OpenStreetMap', control_scale=True, prefer_canvas=False,
    )
    # Un solo mapa base de calles legible en ambos temas de la interfaz.
    locales = folium.FeatureGroup(name='Reportes del prototipo', show=True)
    # Sin agrupar los reportes del prototipo: así sus colores de prioridad
    # son visibles al abrir el mapa, también en un teléfono.
    for reg in marcadores or []:
        lat, lon = reg.get('lat'), reg.get('lon')
        if lat is None or lon is None:
            continue
        estado = str(reg.get('estado') or 'RECIBIDO').upper()
        prioridad = str(reg.get('prioridad') or 'PENDIENTE').upper()
        color = color_semaforo_publico(prioridad)
        popup = folium.Popup(ficha_reporte_html(reg, obtener_foto_segura), max_width=310)
        folium.Marker(
            location=(float(lat), float(lon)),
            tooltip=f"{reg.get('folio', 'Reporte')} · Prioridad {prioridad} · {estado}",
            popup=popup,
            icon=folium.Icon(color=color, icon='info-sign'),
        ).add_to(locales)
    locales.add_to(m)

    if municipales:
        origen = folium.FeatureGroup(name='Archivo abierto municipal · histórico', show=True)
        grupo_mun = MarkerCluster(name='Reportes municipales agrupados', options={'disableClusteringAtZoom': 17})
        for item in municipales:
            if item.get('lat') is None or item.get('lon') is None:
                continue
            folium.Marker(
                (float(item['lat']), float(item['lon'])),
                tooltip=f"CSV municipal · {item.get('folio', '')}",
                popup=folium.Popup(ficha_municipal_html(item), max_width=305),
                icon=folium.Icon(color='purple', icon='info-sign'),
            ).add_to(grupo_mun)
        grupo_mun.add_to(origen)
        origen.add_to(m)

    if seleccion:
        folium.Marker(seleccion, tooltip='Ubicación seleccionada', icon=folium.Icon(color='red', icon='map-marker')).add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    return m

# Recuperamos únicamente el último punto seleccionado en el mapa.
def mapa_clic(mapa, key, height=460):
    return st_folium(
        mapa, height=height, use_container_width=True, key=key,
        returned_objects=['last_clicked'],
    )
