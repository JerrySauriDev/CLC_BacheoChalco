# Preparación de la capa de vialidades para consulta local.
from __future__ import annotations
import argparse
import json
import sqlite3
import struct
from pathlib import Path

INVALIDOS = {"", "n/a", "n/d", "na", "sin nombre", "no disponible", "indeterminado", "none"}

# Lectura de la geometría almacenada en el GeoPackage.
def geom_gpkg_a_wkb(blob):
    """Devuelve WKB de un blob GeoPackage (GP), quitando su cabecera geométrica."""
    if blob is None:
        return None
    blob = bytes(blob)
    if len(blob) < 9 or blob[:2] != b"GP":
        raise ValueError("Se encontró una geometría que no es GeoPackage válida.")
    flags = blob[3]
    sobre = (flags >> 1) & 7
    longitud_sobre = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}.get(sobre)
    if longitud_sobre is None:
        raise ValueError("Cabecera GeoPackage con tipo de envolvente desconocido.")
    inicio = 8 + longitud_sobre
    if len(blob) <= inicio:
        return None
    return blob[inicio:]

def identificador_sql(nombre):
    return '"' + str(nombre).replace('"', '""') + '"'

def campo_disponible(columnas, opciones):
    mapa = {nombre.lower(): nombre for nombre in columnas}
    for opc in opciones:
        if opc.lower() in mapa:
            return mapa[opc.lower()]
    return None

# Exportación de la capa cartográfica de referencia.
def exportar_gpkg(archivo, salida, *, capa=None):
    from shapely import from_wkb
    from shapely.geometry import mapping
    from shapely.ops import transform
    from pyproj import Transformer
    archivo, salida = Path(archivo), Path(salida)
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encuentra este archivo: {archivo.resolve()}")
    conexion = sqlite3.connect(str(archivo))
    conexion.row_factory = sqlite3.Row
    try:
        catalogo = conexion.execute(
            "SELECT table_name, column_name, srs_id, geometry_type_name "
            "FROM gpkg_geometry_columns"
        ).fetchall()
        if not catalogo:
            raise ValueError("El archivo no contiene capas vectoriales GeoPackage.")
        lineales = [r for r in catalogo if 'LINE' in str(r['geometry_type_name']).upper()]
        if not lineales:
            raise ValueError("No se encontraron capas de líneas en el GeoPackage.")
        if capa:
            elegida = next((r for r in lineales if r['table_name'].casefold() == capa.casefold()), None)
            if elegida is None:
                raise ValueError('Capa no encontrada. Disponibles: ' + ', '.join(r['table_name'] for r in lineales))
        else:
            elegida = next((r for r in lineales if r['table_name'].lower() in
                            ('red_vial_chalco', 'red_vial', 'redvial', 'vialidades')), lineales[0])
        tabla, geometria, srid = elegida['table_name'], elegida['column_name'], int(elegida['srs_id'])
        columnas = [r['name'] for r in conexion.execute('PRAGMA table_info(' + identificador_sql(tabla) + ')')]
        nombre_col = campo_disponible(columnas, ('NOMBRE', 'Nombre', 'nom_via', 'NOM_VIA', 'name'))
        tipo_col = campo_disponible(columnas, ('TIPO_VIAL', 'Tipo_Vial', 'tipo_vial'))
        id_col = campo_disponible(columnas, ('ID_RED', 'Id_Red', 'id_red', 'fid'))
        if nombre_col is None:
            raise ValueError('No existe el campo NOMBRE en la capa seleccionada.')
        total = int(conexion.execute('SELECT COUNT(*) FROM ' + identificador_sql(tabla)).fetchone()[0])
        if total > 250_000:
            raise ValueError(
                f'La capa contiene {total:,} registros. Primero recorta a Chalco en QGIS para no procesar toda la red nacional.'
            )
        print(f'Capa: {tabla} | Elementos: {total} | CRS: EPSG:{srid}', flush=True)
        
        # EPSG:6365 es geográfico, pero se convierte correctamente a WGS84 (EPSG:4326).
        transformer = Transformer.from_crs(f'EPSG:{srid}', 'EPSG:4326', always_xy=True)
        nombres = [geometria, nombre_col] + ([tipo_col] if tipo_col else []) + ([id_col] if id_col else [])
        consulta = 'SELECT ' + ', '.join(identificador_sql(c) for c in nombres) + ' FROM ' + identificador_sql(tabla)
        elementos, sin_nombre, invalidas = [], 0, 0
        for index, registro in enumerate(conexion.execute(consulta), 1):
            nombre = str(registro[nombre_col] or '').strip()
            if nombre.casefold() in INVALIDOS:
                sin_nombre += 1
                continue
            blob = registro[geometria]
            if not blob:
                invalidas += 1
                continue
            try:
                wkb = geom_gpkg_a_wkb(blob)
                if wkb is None:
                    invalidas += 1
                    continue
                forma = from_wkb(wkb)
                if forma.is_empty or forma.geom_type not in ('LineString', 'MultiLineString'):
                    invalidas += 1
                    continue
                forma = transform(transformer.transform, forma)
                # No se generan geometrías: se conservan exclusivamente segmentos del recorte de QGIS.
                elementos.append({'type': 'Feature', 'properties': {
                    'nombre': nombre[:150],
                    'tipo': str(registro[tipo_col] or '')[:50] if tipo_col else '',
                    'id_origen': str(registro[id_col]) if id_col else str(index),
                    'fuente': 'INEGI RNC 2025 - recorte QGIS Chalco'
                }, 'geometry': mapping(forma)})
            except Exception as exc:
                invalidas += 1
                if invalidas <= 3:
                    print(f'Advertencia: geometría {index} omitida: {exc}', flush=True)
        if not elementos:
            raise ValueError('No quedaron calles con nombre. Comprueba la capa y sus atributos.')
        salida.parent.mkdir(parents=True, exist_ok=True)
        contenido = {
            'type': 'FeatureCollection',
            'name': 'Vialidades Chalco - recorte QGIS',
            'metadata': {'fuente': 'INEGI RNC 2025', 'crs': 'EPSG:4326',
                            'archivo_origen': archivo.name, 'capa_origen': tabla,
                            'nota': 'Fuente previamente recortada en QGIS; identificación de calle aproximada'},
            'features': elementos,
        }
        salida.write_text(json.dumps(contenido, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        resumen = {'capa': tabla, 'total_registros': total, 'vialidades_con_nombre': len(elementos),
                    'sin_nombre': sin_nombre, 'geometrias_omitidas': invalidas,
                    'archivo_generado': str(salida), 'segmentos_con_nombre': len(elementos),
                    'recorte_municipal_con_poligono': True}
        salida.with_name('metadatos_capa_local.json').write_text(
            json.dumps(resumen, ensure_ascii=False, indent=2), encoding='utf-8')
        print('\nCAPA LOCAL GENERADA CORRECTAMENTE\n' + json.dumps(resumen, ensure_ascii=False, indent=2))
        return resumen
    finally:
        conexion.close()

# Compatibilidad con la interfaz de preparación y pruebas anteriores.
BBOX_ESTUDIO = (-99.04, 19.13, -98.73, 19.39)

# Flujo de preparación de los archivos locales.
def ejecutar(archivo, salida, *, capa=None, bbox=BBOX_ESTUDIO, limite=None, fuente='INEGI RNC 2025'):
    """Prepara GPKG recortado o GeoJSON sin requerir Fiona/GDAL."""
    from shapely.geometry import shape, mapping, box
    archivo = Path(archivo)
    salida = Path(salida)
    if archivo.suffix.lower() == '.gpkg':
        # Ya es el recorte municipal guardado por QGIS: no aplicar una bbox
        # rectangular que eliminaría partes al oriente de Chalco.
        return exportar_gpkg(archivo, salida, capa=capa)
    if archivo.suffix.lower() not in ('.geojson', '.json'):
        raise ValueError('Usa GeoPackage (.gpkg) o GeoJSON (.geojson).')
    if not archivo.is_file():
        raise FileNotFoundError(str(archivo))
    if bbox is None and limite is None:
        raise ValueError('Para una fuente GeoJSON sin recortar se necesita bbox o límite.')
    zona = box(*bbox) if bbox is not None else None
    if limite:
        data_lim = json.loads(Path(limite).read_text(encoding='utf-8'))
        geom_lim = [shape(feat['geometry']) for feat in data_lim.get('features', []) if feat.get('geometry')]
        if not geom_lim and data_lim.get('type') in ('Polygon','MultiPolygon'):
            geom_lim = [shape(data_lim)]
        if not geom_lim:
            raise ValueError('El límite no tiene geometría válida.')
        from shapely.ops import unary_union
        pol = unary_union(geom_lim)
        zona = pol if zona is None else zona.intersection(pol)
    datos = json.loads(archivo.read_text(encoding='utf-8'))
    elementos = []
    for index, feat in enumerate(datos.get('features', []),1):
        if not feat.get('geometry'): continue
        attrs = feat.get('properties') or {}
        nombre = next((str(v).strip() for k,v in attrs.items()
                        if k.casefold() in ('nombre','nom_via','name') and v), '')
        if nombre.casefold() in INVALIDOS: continue
        geom = shape(feat['geometry'])
        if geom.geom_type not in ('LineString','MultiLineString') or not geom.intersects(zona): continue
        geom = geom.intersection(zona)
        if geom.is_empty or geom.geom_type not in ('LineString','MultiLineString'): continue
        tipo = next((str(v) for k,v in attrs.items() if k.casefold() in ('tipo_vial','tipo') and v), '')
        iid = next((str(v) for k,v in attrs.items() if k.casefold() in ('id_red','fid') and v), str(index))
        elementos.append({'type':'Feature','properties':{
            'nombre':nombre[:150], 'tipo':tipo[:50], 'id_origen':iid,
            'fuente': fuente}, 'geometry':mapping(geom)})
    salida.parent.mkdir(parents=True,exist_ok=True)
    salida.write_text(json.dumps({'type':'FeatureCollection','features':elementos},ensure_ascii=False),encoding='utf-8')
    result = {'segmentos_con_nombre':len(elementos),
                'recorte_municipal_con_poligono':bool(limite), 'archivo_generado':str(salida)}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return result

def main():
    p = argparse.ArgumentParser(description='Convierte GeoPackage recortado de QGIS sin Fiona ni GDAL.')
    p.add_argument('--archivo', required=True, help='Archivo .gpkg recortado de Chalco')
    p.add_argument('--capa', help='Nombre de capa opcional, si el GPKG tiene varias')
    p.add_argument('--salida', default=str(Path(__file__).resolve().parent.parent / 'datos_locales' / 'vialidades_chalco.geojson'))
    args = p.parse_args()
    ejecutar(args.archivo, args.salida, capa=args.capa)

if __name__ == '__main__':
    main()
