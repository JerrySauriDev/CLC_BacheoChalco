# Contexto territorial: antecedentes oficiales de accidentes, escuelas y comunidades.
import csv
import math
import unicodedata
from pathlib import Path

RUTA_CONTEXTO = Path(__file__).resolve().parents[2] / 'datos_publicos' / 'contexto'
TABLAS = ('accidente', 'centro_educativo', 'comunidad')
CAUSAS = {1: 'Conductor', 2: 'Peatón o pasajero', 3: 'Falla del vehículo',
          4: 'Mala condición del camino', 5: 'Otra'}


# Lectura de las copias públicas; la demostración no escribe en SQL Server.
def cargar_contexto_demo():
    datos = {}
    for tabla in TABLAS:
        ruta = RUTA_CONTEXTO / (tabla + '.csv')
        with ruta.open(encoding='utf-8', newline='') as archivo:
            datos[tabla] = list(csv.DictReader(archivo))
    return datos


# Los datos locales se consultan en las tablas de referencia, no en el DW.
def cargar_contexto_sql():
    from .db import transaccion
    from .resumen_sql import _filas

    datos = {}
    with transaccion() as con:
        cursor = con.cursor()
        cursor.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        for tabla in TABLAS:
            # Los nombres pertenecen a un catálogo fijo del programa.
            datos[tabla] = _filas(cursor, 'SELECT * FROM dbo.' + tabla)
    return datos


# Se aplica un rango geográfico preliminar, no una frontera municipal oficial.
def punto_utilizable(latitud, longitud):
    try:
        latitud = float(latitud)
        longitud = float(longitud)
    except (ValueError, TypeError, OverflowError):
        return False
    return (math.isfinite(latitud) and math.isfinite(longitud)
            and 19.1 <= latitud <= 19.4 and -99.05 <= longitud <= -98.7)


# Distancia geográfica aproximada mediante la fórmula de Haversine.
def distancia_metros(lat1, lon1, lat2, lon2):
    lat1 = math.radians(float(lat1))
    lat2 = math.radians(float(lat2))
    diferencia_lat = lat2 - lat1
    diferencia_lon = math.radians(float(lon2) - float(lon1))
    a = math.sin(diferencia_lat / 2) ** 2
    a += math.cos(lat1) * math.cos(lat2) * math.sin(diferencia_lon / 2) ** 2
    a = min(1.0, max(0.0, a))
    return 6371000 * 2 * math.asin(math.sqrt(a))


def _entero(valor):
    try:
        return int(valor)
    except (ValueError, TypeError, OverflowError):
        return None


def _normalizar(valor):
    texto = unicodedata.normalize('NFKD', str(valor or '').upper())
    texto = ''.join(letra for letra in texto if not unicodedata.combining(letra))
    return ' '.join(texto.split())


# No se asigna una comunidad por proximidad ni por una coincidencia parcial.
def comunidades_coincidentes(datos, referencia):
    coincidencias = []
    nombre = _normalizar(referencia)
    if nombre:
        for comunidad in datos['comunidad']:
            if _normalizar(comunidad['nombre']) == nombre:
                coincidencias.append(comunidad)
    return coincidencias


# Las cantidades describen registros de las fuentes, no edificios ni daños únicos.
def resumen_contexto(datos):
    claves = set()
    mala_condicion = 0
    for escuela in datos['centro_educativo']:
        if escuela['cct']:
            claves.add(escuela['cct'])
    for accidente in datos['accidente']:
        if _entero(accidente['CAUSAACCI']) == 4:
            mala_condicion += 1
    return {'accidentes': len(datos['accidente']), 'mala_condicion': mala_condicion,
            'escuelas': len(datos['centro_educativo']), 'cct': len(claves),
            'comunidades': len(datos['comunidad'])}


# El contexto no modifica la prioridad técnica ni el orden de atención.
def contexto_cercano(datos, latitud, longitud, radio=250):
    if radio not in (100, 250):
        raise ValueError('Selecciona un radio de 100 o 250 metros.')
    if not punto_utilizable(latitud, longitud):
        return None

    accidentes = []
    escuelas = []
    claves = set()
    mala_condicion = 0
    for accidente in datos['accidente']:
        lat = accidente['LATITUD']
        lon = accidente['LONGITUD']
        if not punto_utilizable(lat, lon):
            continue
        distancia = distancia_metros(latitud, longitud, lat, lon)
        if distancia <= radio:
            registro = dict(accidente)
            registro['distancia_m'] = distancia
            registro['causa'] = CAUSAS.get(_entero(accidente['CAUSAACCI']), 'Sin clasificación')
            accidentes.append(registro)
            if _entero(accidente['CAUSAACCI']) == 4:
                mala_condicion += 1

    for escuela in datos['centro_educativo']:
        if _entero(escuela['ubicacion_utilizable']) != 1:
            continue
        lat = escuela['latitud']
        lon = escuela['longitud']
        if not punto_utilizable(lat, lon):
            continue
        distancia = distancia_metros(latitud, longitud, lat, lon)
        if distancia <= radio:
            registro = dict(escuela)
            registro['distancia_m'] = distancia
            escuelas.append(registro)
            if escuela['cct']:
                claves.add(escuela['cct'])

    accidentes.sort(key=lambda registro: registro['distancia_m'])
    escuelas.sort(key=lambda registro: registro['distancia_m'])
    return {'accidentes': accidentes, 'mala_condicion': mala_condicion,
            'escuelas': escuelas, 'cct': len(claves), 'radio': radio}
