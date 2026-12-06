# Validación de ubicación y fotografías del ejercicio temporal.
import math
from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError

# Validación de coordenadas de práctica.
def validar_punto(punto):
    try:
        lat, lon = map(float, punto)
    except (ValueError, TypeError, OverflowError):
        raise ValueError('Selecciona un punto válido en el mapa.') from None
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180) or (lat,lon)==(0,0):
        raise ValueError('Coordenadas no válidas.')
    return round(lat,6), round(lon,6)

# Comprobación de imagen sin escribir archivos en el servidor.
def foto_temporal(contenido):
    """Recomprime en memoria, elimina metadatos; no guarda archivos."""
    if contenido is None:
        return None
    if not isinstance(contenido, bytes) or not 0 < len(contenido) <= 6*1024*1024:
        raise ValueError('La fotografía debe ser válida y no superar 6 MB.')
    try:
        with Image.open(BytesIO(contenido)) as img:
            if img.format not in ('JPEG','PNG','WEBP') or img.width*img.height > 35_000_000:
                raise ValueError('Formato o resolución de fotografía no admitidos.')
            img = ImageOps.exif_transpose(img).convert('RGB')
            img.thumbnail((1200,1200), Image.Resampling.LANCZOS)
            limpia = Image.new('RGB',img.size)
            limpia.paste(img)
            salida = BytesIO()
            limpia.save(salida,format='JPEG',quality=80,optimize=True)
            return salida.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError('No se pudo leer la fotografía.') from exc
