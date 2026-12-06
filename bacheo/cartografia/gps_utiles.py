# Comprobación de coordenadas y precisión de la lectura GPS.
# Validación de lectura de geolocalización del navegador.
# No se transmite ni persiste la lectura hasta que el usuario registra el reporte.
from __future__ import annotations
import math

def normalizar_lectura_gps(lectura):
    """Retorna (latitud, longitud, precisión_m) o None si no hay lectura válida.
    La precisión es un radio estimado, no una garantía de ubicación exacta.
    """
    if not isinstance(lectura, dict):
        return None
    try:
        lat = float(lectura.get('latitude'))
        lon = float(lectura.get('longitude'))
        prec_val = lectura.get('accuracy')
        prec = None
        if prec_val is not None:
            prec = float(prec_val)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if lat == 0 and lon == 0:
        return None
    if prec is not None and (not math.isfinite(prec) or prec < 0):
        prec = None
    return round(lat, 6), round(lon, 6), prec
