# Validación de folios del prototipo.
import re

CLC_RE = re.compile(r"CLC-([0-9]{2})-([0-9]{3,10})")
MAX_ID = 2147483647  # dbo.reporte.id_reporte INT

# Validación de formato y rango del identificador.
def validar_codigo(valor):
    codigo = (valor or '').strip().upper()
    clc = CLC_RE.fullmatch(codigo)
    if clc:
        identificador = int(clc[2])
        if 1 <= identificador <= MAX_ID and clc[2] == f'{identificador:03d}':
            return codigo
    raise ValueError('Escribe un folio CLC completo, por ejemplo CLC-26-001.')
