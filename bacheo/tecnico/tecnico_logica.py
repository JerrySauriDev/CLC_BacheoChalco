# Validaciones y cálculo de las mediciones técnicas.
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
import os

# Comprobación de la clave sin almacenar ni comparar texto plano.
def comprobar_clave(clave: str, configuracion: str | None = None) -> bool:
    """PBKDF2-SHA256: formato pbkdf2_sha256$iteraciones$salt_hex$hash_hex."""
    conf = configuracion if configuracion is not None else os.getenv('TECH_PASSWORD_HASH', '')
    try:
        algoritmo, iteraciones, sal, esperado = conf.split('$')
        if algoritmo != 'pbkdf2_sha256' or not 150_000 <= int(iteraciones) <= 2_000_000:
            return False
        sal_bytes = bytes.fromhex(sal)
        hash_bytes = bytes.fromhex(esperado)
        if len(sal_bytes) < 16 or len(hash_bytes) != 32:
            return False
        actual = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), sal_bytes, int(iteraciones))
        return hmac.compare_digest(actual, hash_bytes)
    except (ValueError, TypeError):
        return False

# Leemos las mediciones introducidas como posición y área.
def analizar_secciones(texto: str):
    """Filas: posición_m;área_m2 (punto decimal). Devuelve Decimals ordenados.

    El volumen se estima por interpolación lineal, no se infiere una forma de bache.
    """
    # Cada línea representa una sección medida, no una dimensión obtenida de la fotografía.
    puntos = []
    for numero, linea in enumerate((texto or '').splitlines(), 1):
        if not linea.strip():
            continue
        partes = [p.strip() for p in linea.split(';')]
        if len(partes) != 2:
            raise ValueError(f'Fila {numero}: introduce posición;área (ejemplo 0.50;0.050).')
        try:
            x, area = (Decimal(p) for p in partes)
        except InvalidOperation as exc:
            raise ValueError(f'Fila {numero}: utiliza números con punto decimal.') from exc
        if not x.is_finite() or not area.is_finite() or x < 0 or area < 0:
            raise ValueError(f'Fila {numero}: posición y área deben ser finitas y no negativas.')
        if x.as_tuple().exponent < -4 or area.as_tuple().exponent < -6:
            raise ValueError(f'Fila {numero}: precisión máxima: 4 decimales para posición y 6 para área.')
        if x > Decimal('999999') or area > Decimal('999999'):
            raise ValueError(f'Fila {numero}: medidas fuera de rango.')
        puntos.append((x, area))
    if not 2 <= len(puntos) <= 100:
        raise ValueError('Introduce entre 2 y 100 secciones.')
    if puntos[0][0] != 0:
        raise ValueError('La primera sección debe estar en la posición 0 m.')
    # Las secciones deben llegar en orden longitudinal, sin posiciones repetidas.
    for indice in range(1, len(puntos)):
        if puntos[indice][0] <= puntos[indice - 1][0]:
            raise ValueError('Las posiciones deben aumentar sin repetirse.')
    return puntos

def volumen_secciones(puntos):
    if len(puntos) < 2:
        raise ValueError('Se necesitan al menos dos secciones.')

    # Se recorren las secciones por parejas y se acumula el volumen de cada trapecio.
    volumenes = []
    for (x0, a0), (x1, a1) in zip(puntos, puntos[1:]):
        area_promedio = (a0 + a1) / 2
        distancia = x1 - x0
        volumen_parcial = area_promedio * distancia
        volumenes.append(volumen_parcial)
    volumen_total = sum(volumenes)
    return volumen_total

# La evaluación requiere una justificación escrita de longitud válida.
def validar_criterio(criterio: str):
    valor = (criterio or '').strip()
    if len(valor) < 20 or len(valor) > 800:
        raise ValueError('Explica el criterio técnico en 20 a 800 caracteres.')
    return valor

def volumen_preliminar(area_m2,profundidad_media_m):
    """Estimación geométrica, distinta de la integral por secciones."""
    try:
        area=Decimal(str(area_m2))
        profundidad=Decimal(str(profundidad_media_m))
    except (InvalidOperation,TypeError) as exc:
        raise ValueError('Área y profundidad deben ser números válidos.') from exc
    if not area.is_finite() or not profundidad.is_finite() or area<0 or profundidad<0:
        raise ValueError('Área y profundidad deben ser finitas y no negativas.')
    return area*profundidad
