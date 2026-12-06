# Comprobación de los datos recibidos del formulario ciudadano.
from decimal import Decimal, InvalidOperation
import re
from bacheo.utilidades.folios import validar_codigo

def validar_folio(valor):
    return validar_codigo(valor)

# Validación de texto, coordenadas y referencia antes del guardado.
def validar_reporte(form):
    referencia = (form.get("ubicacion") or "").strip()
    descripcion = (form.get("descripcion") or "").strip()
    lat_txt = (form.get("latitud") or "").strip()
    lon_txt = (form.get("longitud") or "").strip()
    if len(referencia) > 300:
        raise ValueError("La referencia de ubicación es demasiado larga (máximo 300 caracteres).")
    if len(descripcion) > 1000:
        raise ValueError("La descripción supera los 1000 caracteres.")
    if not descripcion:
        raise ValueError("Describe brevemente el problema observado.")
    if bool(lat_txt) != bool(lon_txt):
        raise ValueError("Indica ambas coordenadas o deja ambas vacías.")
    lat = lon = None
    if lat_txt:
        try:
            lat, lon = Decimal(lat_txt), Decimal(lon_txt)
        except InvalidOperation:
            raise ValueError("Las coordenadas deben ser números decimales.")
        if not (lat.is_finite() and lon.is_finite() and -90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Las coordenadas están fuera del rango permitido.")
        # La BD tiene DECIMAL(9,6); evitar redondeos no advertidos.
        if abs(lat.as_tuple().exponent) > 6 or abs(lon.as_tuple().exponent) > 6:
            raise ValueError("Utiliza como máximo seis decimales en las coordenadas.")
    if not referencia and lat is None:
        raise ValueError("Proporciona una referencia de ubicación o ambas coordenadas.")
    return {"ubicacion": referencia or None, "descripcion": descripcion,
            "latitud": lat, "longitud": lon}
