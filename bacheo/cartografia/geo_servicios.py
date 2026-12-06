# Consulta de vialidades cercanas usando la capa local de referencia.
from __future__ import annotations
import math
from pathlib import Path
import json
import functools

CHALCO_CENTRO = (19.2636, -98.8983)  # Centro aproximado de visualización, no límite municipal
OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
TIPOS_NO_VIALES = {'footway', 'path', 'steps', 'cycleway', 'pedestrian', 'track', 'bridleway', 'construction'}

# Calculamos la distancia de un punto al segmento de una vialidad.
def distancia_segmento_m(lat, lon, lat1, lon1, lat2, lon2):
    """Distancia aproximada entre punto y segmento; proyección local en metros."""
    r = 111_320.0
    cx = math.cos(math.radians(lat))
    x1, y1 = (lon1-lon)*r*cx, (lat1-lat)*r
    x2, y2 = (lon2-lon)*r*cx, (lat2-lat)*r
    dx, dy = x2-x1, y2-y1
    denom = dx*dx + dy*dy
    t = max(0.0, min(1.0, -(x1*dx+y1*dy)/denom)) if denom else 0.0
    return math.hypot(x1 + t*dx, y1 + t*dy)

# Construcción de las sugerencias a partir del servicio de consulta.
def sugerencias_de_respuesta(lat, lon, elementos, limite_m=100):
    """Clasifica vías OSM cercanas por distancia geométrica a su trazo, no por etiquetas."""
    hallazgos = []
    for e in elementos:
        tags = e.get('tags', {})
        nombre = (tags.get('name') or '').strip()
        tipo = (tags.get('highway') or '').strip()
        puntos = e.get('geometry') or []
        if not nombre or tipo in TIPOS_NO_VIALES or len(puntos) < 2:
            continue
        distancia = min(distancia_segmento_m(lat, lon, p['lat'], p['lon'], q['lat'], q['lon'])
                        for p, q in zip(puntos, puntos[1:]))
        if distancia <= limite_m:
            hallazgos.append({'nombre': nombre[:150], 'osm_way_id': e.get('id'), 'distancia_m': round(distancia, 1), 'tipo': tipo})
    hallazgos.sort(key=lambda r: r['distancia_m'])
    unicas, seen = [], set()
    for item in hallazgos:
        if item['nombre'].lower() in seen:
            continue
        seen.add(item['nombre'].lower()); unicas.append(item)
        if len(unicas) >= 5:
            break
    return unicas

CAPA_LOCAL_PREDETERMINADA = Path(__file__).resolve().parents[2] / 'datos_locales' / 'vialidades_chalco.geojson'

def capa_local_disponible(archivo=None):
    ruta = Path(archivo) if archivo else CAPA_LOCAL_PREDETERMINADA
    return ruta.is_file() and ruta.stat().st_size > 100

# Cargamos las geometrías de referencia desde el archivo local.
@functools.lru_cache(maxsize=3)
def _cargar_geometrias(ruta_str, mtime_ns, tam):
    # Índice espacial: se crea una sola vez por versión de archivo.
    from shapely.geometry import shape
    from shapely.ops import transform
    from shapely.strtree import STRtree
    ruta = Path(ruta_str)
    contenido = json.loads(ruta.read_text(encoding='utf-8'))
    if contenido.get('type') != 'FeatureCollection':
        raise ValueError('La capa local debe ser un GeoJSON FeatureCollection.')
    # Aproximación equirectangular local, suficiente para comparar distancias <100 m.
    escala_lon = 111_320.0 * math.cos(math.radians(CHALCO_CENTRO[0]))
    escala_lat = 111_320.0
    def a_metros(x, y, z=None):
        return ((x - CHALCO_CENTRO[1]) * escala_lon,
                (y - CHALCO_CENTRO[0]) * escala_lat)
    shapes, props = [], []
    for feat in contenido.get('features', []):
        if not isinstance(feat, dict) or not feat.get('geometry'):
            continue
        pr = feat.get('properties') or {}
        nombre = str(pr.get('nombre') or '').strip()
        if not nombre or nombre.casefold() in {'n/d','n/a','indeterminado','sin nombre','no disponible'}:
            continue
        geom = shape(feat['geometry'])
        if geom.geom_type not in ('LineString', 'MultiLineString') or geom.is_empty:
            continue
        shapes.append(transform(a_metros, geom))
        props.append(pr)
    return (STRtree(shapes) if shapes else None, shapes, props, a_metros)

# Buscamos vialidades próximas; la selección definitiva corresponde al usuario.
def consultar_vialidades_cercanas(lat, lon, archivo=None, limite_m=100, max_resultados=5):
    """Sugiere hasta 5 calles a <=limite_m; no devuelve calles sin trazado cercano.

    Datos únicamente de una capa GeoJSON creada por el importador local.
    No invoca ningún servicio externo, ni atribuye formalmente la vialidad.
    """
    from shapely.geometry import Point
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError('Coordenadas geográficas fuera de rango.')
    ruta = Path(archivo) if archivo else CAPA_LOCAL_PREDETERMINADA
    if not capa_local_disponible(ruta):
        raise FileNotFoundError('No existe la capa local. Ejecuta herramientas/crear_capa_local.py con la RNC recortada en QGIS.')
    st = ruta.stat()
    indice, geoms, props, convert = _cargar_geometrias(str(ruta.resolve()), st.st_mtime_ns, st.st_size)
    if indice is None: return []
    x, y = convert(lon, lat)
    punto = Point(x, y)
    candidatos = indice.query(punto.buffer(float(limite_m)))
    resultados = []
    for idx in candidatos:
        i = int(idx)
        distancia = punto.distance(geoms[i])
        if distancia > limite_m: continue
        p=props[i]
        nombre = str(p.get('nombre', '')).strip()
        resultados.append({
            'nombre': nombre[:150],
            'distancia_m': round(distancia, 1),
            'tipo': str(p.get('tipo') or ''),
            'origen_id': str(p.get('id_origen') or ''),
            'fuente': str(p.get('fuente') or 'Capa vial local'),
            # No se usa un Id_Red de INEGI como si fuese un ID de OSM.
            'osm_way_id': None,
        })
    resultados.sort(key=lambda i: i['distancia_m'])
    vistos, unicos = set(), []
    for r in resultados:
        k=r['nombre'].casefold()
        if k in vistos: continue
        vistos.add(k)
        unicos.append(r)
        if len(unicos) >= max_resultados: break
    return unicos
