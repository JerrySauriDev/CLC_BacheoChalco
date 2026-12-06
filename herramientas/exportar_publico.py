# Exportación de expedientes autorizados para el portal en línea.
from __future__ import annotations
import json
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from bacheo.datos.db import listar_expedientes_mapa
from bacheo.datos.publicacion import ARCHIVO_PUBLICO

# Exportación por lista blanca: no se publican descripciones, contactos, rutas
# de archivos ni fotografías privadas; SQL ya filtra evaluaciones simuladas.
CAMPOS = (
    'folio', 'estado', 'prioridad', 'severidad', 'tipo_intervencion',
    'fecha', 'fecha_reparacion', 'finalidad_mantenimiento',
    'lat', 'lon', 'calle', 'inspeccion_publica',
    'largo_m', 'ancho_m', 'prof_max_m', 'area_m2',
)

# Convertimos los valores SQL a tipos compatibles con JSON.
def _publicable(dato):
    if isinstance(dato, Decimal):
        return float(dato)
    if isinstance(dato, (date, datetime)):
        return dato.isoformat()
    if isinstance(dato, (bool, int, float, str)) or dato is None:
        return dato
    return str(dato)

# Lectura de expedientes, selección de campos y escritura de la copia pública.
def exportar():
    expedientes = listar_expedientes_mapa(maximos=350)
    salida = []
    for exp in expedientes:
        if not exp.get('folio'):
            continue
        # Copiar exclusivamente los campos permitidos para la consulta pública.
        publico = {}
        for clave in CAMPOS:
            publico[clave] = _publicable(exp.get(clave))
        if publico['prioridad'] not in ('ALTA', 'MEDIA', 'BAJA'):
            publico['prioridad'] = 'PENDIENTE'
        salida.append(publico)
    datos = {
        'version': 1,
        'generado_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'origen': 'SQL Server / vista pública v_seguimiento_ciudadano_v31',
        'nota': 'Prototipo universitario; copia de solo lectura, no datos municipales oficiales ni tiempo real',
        'registros': salida,
    }
    ARCHIVO_PUBLICO.parent.mkdir(parents=True, exist_ok=True)
    temporal = ARCHIVO_PUBLICO.with_suffix('.json.tmp')
    temporal.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding='utf-8')
    temporal.replace(ARCHIVO_PUBLICO)
    niveles = {nivel: sum(x['prioridad'] == nivel for x in salida)
                for nivel in ('ALTA', 'MEDIA', 'BAJA', 'PENDIENTE')}
    print('Copia pública generada:', ARCHIVO_PUBLICO)
    print('Registros:', len(salida), '| Semáforo:', niveles)
    print('Sube este JSON a GitHub solo después de revisar que los datos son publicables.')

if __name__ == '__main__':
    exportar()
