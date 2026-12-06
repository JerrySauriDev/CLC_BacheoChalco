# Lectura de la copia pública y búsqueda de folios.
from __future__ import annotations
import json
from pathlib import Path
from bacheo.utilidades.folios import folio_clc_desde_bi, alias_folio

ARCHIVO_PUBLICO = Path(__file__).resolve().parents[2] / 'datos_publicos' / 'expedientes_publicos.json'

# Lectura y validación del JSON antes de mostrar sus registros.
def leer_copia_publica() -> dict:
    """Devuelve estructura sin registros si aún no se ha publicado una copia."""
    if not ARCHIVO_PUBLICO.is_file():
        return {'generado_utc': None, 'registros': []}
    try:
        with ARCHIVO_PUBLICO.open(encoding='utf-8') as archivo:
            datos = json.load(archivo)
        if not isinstance(datos, dict) or datos.get('version') != 1:
            raise ValueError('Versión de copia pública desconocida')
        filas = datos.get('registros')
        if not isinstance(filas, list) or len(filas) > 350:
            raise ValueError('Cantidad de registros no válida')
        # Se descartan filas inválidas sin alterar el archivo original.
        validos = []
        for item in filas:
            if (not isinstance(item, dict) or not item.get('folio')
                    or item.get('lat') is None or item.get('lon') is None):
                continue
            try:
                lat, lon = float(item['lat']), float(item['lon'])
                if not (18 < lat < 21 and -101 < lon < -97):
                    continue
            except (TypeError, ValueError):
                continue
            validos.append({**item, 'folio': folio_clc_desde_bi(item['folio'], item.get('fecha')),
                            'lat': lat, 'lon': lon})
        return {'generado_utc': datos.get('generado_utc'), 'registros': validos}
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return {'generado_utc': None, 'registros': []}

# Búsqueda por folio actual o equivalente histórico.
def buscar_folio_en_copia(folio: str) -> dict | None:
    for item in leer_copia_publica()['registros']:
        if str(folio).strip().upper() in alias_folio(item.get('folio'), item.get('fecha')):
            return item
    return None
