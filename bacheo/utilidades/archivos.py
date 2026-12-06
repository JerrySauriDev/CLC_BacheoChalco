# Almacenamiento y recuperación segura de evidencias locales.
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps, UnidentifiedImageError
import io

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / 'datos_privados' / 'evidencias'
MAX_BYTES = 6 * 1024 * 1024

# Validamos el contenido antes de guardar una imagen en el directorio privado.
def guardar_fotografia(archivo):
    contenido = archivo.getvalue()
    if len(contenido) > MAX_BYTES:
        raise ValueError('La fotografía supera 6 MB.')
    try:
        img = Image.open(io.BytesIO(contenido))
        img.verify()
        img = Image.open(io.BytesIO(contenido))
        img = ImageOps.exif_transpose(img).convert('RGB')
        if img.width * img.height > 35_000_000:
            raise ValueError('La imagen tiene una resolución excesiva.')
        img.thumbnail((1600,1600), Image.Resampling.LANCZOS)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError('El archivo no contiene una imagen válida.') from exc
    CARPETA.mkdir(parents=True, exist_ok=True)
    destino = CARPETA / (uuid4().hex + '.jpg')
    img.save(destino, format='JPEG', quality=83, optimize=True)
    return str(destino.relative_to(RAIZ)).replace('\\', '/')

# Comprobamos la ruta antes de permitir la lectura de una evidencia.
def obtener_foto_segura(ruta):
    """Solo devuelve fotos del directorio privado y presentes en la instalación."""
    if not ruta:
        return None
    try:
        resolved = (RAIZ / str(ruta)).resolve(strict=True)
        resolved.relative_to(CARPETA.resolve())
        if resolved.suffix.lower() != '.jpg' or not resolved.is_file():
            return None
        return resolved
    except (ValueError, OSError, FileNotFoundError):
        return None

# Eliminación de una evidencia local cuya ruta ya fue validada.
def borrar_foto(ruta):
    p = obtener_foto_segura(ruta)
    if p:
        p.unlink(missing_ok=True)
