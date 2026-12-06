# Lectura del archivo histórico municipal y cálculo de sus indicadores. Copia histórica municipal
import csv
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parents[2] / 'datos_publicos' / 'Reportes-Bacheo_2025-2026.csv'
COLUMNAS = {'FOLIO', 'LATITUD', 'LONGITUD', 'ESTATUS', 'COMUNIDAD DEL SERVICIO', 'FECHA ALTA'}

# Lectura de todas las filas, incluidas las que no pueden ubicarse.
def leer_archivo_municipal(archivo=None):
    """Incluye filas sin coordenadas; no deduplica ni corrige datos de origen."""
    filas = []
    # Se puede utilizar otro CSV para pruebas sin alterar el archivo municipal.
    if archivo is None:
        archivo = ARCHIVO
    ruta = Path(archivo)
    with ruta.open(encoding='utf-8-sig', newline='') as fh:
        lector = csv.DictReader(fh)
        if not COLUMNAS.issubset(lector.fieldnames or []):
            raise ValueError('El archivo municipal no contiene las columnas esperadas.')
        for row in lector:
            lat = lon = None
            try:
                a, b = float(row['LATITUD']), float(row['LONGITUD'])
                if -90 <= a <= 90 and -180 <= b <= 180:
                    lat, lon = a, b
            except (ValueError, TypeError):
                pass
            filas.append({'lat': lat, 'lon': lon, 'folio': (row.get('FOLIO') or '')[:40],
                            'estado': (row.get('ESTATUS') or 'NO INDICADO')[:30],
                            'comunidad': (row.get('COMUNIDAD DEL SERVICIO') or '')[:120],
                            'fecha': (row.get('FECHA ALTA') or '').strip()})
    return filas

# Subconjunto de registros que sí se pueden representar en el mapa.
def leer_reportes_municipales():
    """Contrato del mapa anterior: solo pares de coordenadas numéricamente válidos."""
    if not ARCHIVO.is_file():
        return []
    # El mapa solo utiliza registros con ambos valores de coordenadas disponibles.
    ubicados = []
    for registro in leer_archivo_municipal():
        if registro['lat'] is not None and registro['lon'] is not None:
            ubicados.append(registro)
    return ubicados

# Resumen estadístico del universo completo del CSV.
def resumen_archivo(filas):
    from bacheo.datos.analisis_reportes import normalizar_municipal, conteos_por_categoria, serie_mensual, resumen
    normal = normalizar_municipal(filas)
    total = len(filas)
    ubicados = 0
    for registro in filas:
        if registro['lat'] is not None and registro['lon'] is not None:
            ubicados += 1

    # Sin registros no existe una proporción que pueda interpretarse.
    porcentaje = None
    if total:
        porcentaje = 100 * ubicados / total
    return dict(total=total, ubicados=ubicados, sin_coordenadas=total-ubicados,
                porcentaje=porcentaje,
                estados=conteos_por_categoria(normal, 'estado'),
                comunidades=conteos_por_categoria(normal, 'zona'),
                meses=serie_mensual(normal), con_fecha=resumen(normal)['con_fecha'])


