# Validación y equivalencia de folios del prototipo.
import re
from datetime import date, datetime

BI_RE = re.compile(r"BI-([0-9]{10})")
CLC_RE = re.compile(r"CLC-([0-9]{2})-([0-9]{3,10})")
MAX_ID = 2147483647  # dbo.reporte.id_reporte INT

# Validación de formato y rango del identificador.
def validar_codigo(valor):
    codigo = (valor or '').strip().upper()
    bi, clc = BI_RE.fullmatch(codigo), CLC_RE.fullmatch(codigo)
    if bi and 1 <= int(bi[1]) <= MAX_ID:
        return codigo
    if clc and 1 <= int(clc[2]) <= MAX_ID and clc[2] == f'{int(clc[2]):03d}':
        return codigo
    raise ValueError('Escribe un folio CLC-26-001 o un folio BI anterior completo.')

# Conversión de folios históricos a partir de su fecha registrada.
def folio_clc_desde_bi(codigo, fecha):
    """Solo adapta extractos antiguos si existe una fecha de recepción válida."""
    bi = BI_RE.fullmatch(str(codigo or '').upper())
    if not bi or not 1 <= int(bi[1]) <= MAX_ID:
        return codigo
    try:
        if isinstance(fecha, (datetime, date)):
            anio = fecha.year
        else:
            anio = date.fromisoformat(str(fecha)[:10]).year
    except (TypeError, ValueError):
        return codigo
    return f'CLC-{anio % 100:02d}-{int(bi[1]):03d}'

def alias_folio(codigo, fecha=None):
    """Ambos códigos identifican una misma fila; nunca crea registros."""
    codigo = str(codigo or '').strip().upper()
    clc = CLC_RE.fullmatch(codigo)
    if clc and 1 <= int(clc[2]) <= MAX_ID and clc[2] == f'{int(clc[2]):03d}':
        return (codigo, f'BI-{int(clc[2]):010d}')
    clc = folio_clc_desde_bi(codigo, fecha)
    if clc != codigo:
        return (codigo, clc)
    return (codigo,)
