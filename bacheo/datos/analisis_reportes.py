# Normalización, filtros y agrupación de los registros públicos.

"""Análisis público del mapa. Nunca combina totales de fuentes distintas.
Los reportes históricos georreferenciados proceden del CSV municipal, mientras
los registros del prototipo se consultan desde la base operativa SQL Server.
La vialidad sugerida en la capa local NO equivale a una colonia confirmada.
"""
from __future__ import annotations
from collections import Counter
from datetime import date, datetime
from typing import Iterable
from bacheo.utilidades.folios import alias_folio, BI_RE, CLC_RE

# Interpretación de las fechas sin completar valores ausentes.
def interpretar_fecha(valor):
    """Devuelve fecha calendario o None, sin inventar una fecha no registrada."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if not valor:
        return None
    valor = str(valor).strip()
    for formato in ('%d/%m/%Y %H:%M', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S',
                    '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(valor[:19], formato).date()
        except ValueError:
            continue
    return None

def _texto(v, predeterminado=''):
    if v is not None and str(v).strip():
        return str(v).strip()
    return predeterminado

# Unificamos los campos del prototipo para aplicar los filtros del mapa.
def normalizar_prototipo(registros: Iterable[dict]):
    datos = []
    for reg in registros:
        calle = _texto(reg.get('calle'))
        # La base actual no tiene una colonia validada. No inferirla a partir
        # de la dirección libre ni de las coordenadas sin georreferenciación.
        zona = f'Vialidad sugerida · {calle}' if calle else 'Sin vialidad confirmada'
        datos.append({
            'origen': 'Prototipo', 'folio': _texto(reg.get('folio')),
            'estado': _texto(reg.get('estado'), 'SIN ESTADO').upper(),
            'prioridad': _texto(reg.get('prioridad'), 'PENDIENTE').upper(),
            'zona': zona,
            'fecha': interpretar_fecha(reg.get('fecha')),
            'original': reg,
        })
    return datos

# Adaptamos los campos municipales sin asignar prioridades que no existen.
def normalizar_municipal(registros: Iterable[dict]):
    datos = []
    for reg in registros:
        comunidad = _texto(reg.get('comunidad'), 'Sin comunidad indicada')
        datos.append({
            'origen': 'Archivo municipal', 'folio': _texto(reg.get('folio')),
            'estado': _texto(reg.get('estado'), 'NO INDICADO').upper(),
            'prioridad': None,  # La fuente oficial NO aporta prioridad.
            'zona': f'Comunidad · {comunidad}',
            'fecha': interpretar_fecha(reg.get('fecha')),
            'original': reg,
        })
    return datos

# Selección de registros por folio, estado, prioridad, zona y fechas.
def filtrar_registros(registros, *, folio='', estados=None, prioridades=None, zonas=None, desde=None, hasta=None):
    """Filtros idénticos para mapa e indicadores, con orígenes preservados."""
    folio = _texto(folio).upper()
    estados = set(estados or [])
    prioridades = set(prioridades or [])
    zonas = set(zonas or [])
    salida = []
    for r in registros:
        # Solo los folios del prototipo tienen equivalencias CLC y BI.
        if r['origen'] == 'Prototipo':
            codigos = alias_folio(r['folio'], r.get('fecha'))
        else:
            codigos = (r['folio'].upper(),)
        if folio:
            completo = r['origen'] == 'Prototipo' and (BI_RE.fullmatch(folio) or CLC_RE.fullmatch(folio))
            if completo:
                coincide = folio in codigos
            else:
                coincide = False
                for codigo in codigos:
                    if folio in codigo:
                        coincide = True
                        break
            if not coincide:
                continue
        # Se descartan los registros que no cumplen los filtros activos.
        if estados and r['estado'] not in estados:
            continue
        if prioridades and r['prioridad'] not in prioridades:
            continue
        if zonas and r['zona'] not in zonas:
            continue
        if desde is not None and (r['fecha'] is None or r['fecha'] < desde):
            continue
        if hasta is not None and (r['fecha'] is None or r['fecha'] > hasta):
            continue
        salida.append(r)
    return salida

# Agrupación y orden de categorías para tablas y gráficas.
def conteos_por_categoria(registros, campo, limite=None):
    c = Counter(r.get(campo) or 'No disponible' for r in registros)
    items = sorted(c.items(), key=lambda item: (-item[1], item[0]))
    return items[:limite] if limite is not None else items

def serie_mensual(registros):
    """Conteos por mes real registrado; sin inventar meses ni denominadores."""
    c = Counter(r['fecha'].strftime('%Y-%m') for r in registros if r.get('fecha'))
    return sorted(c.items())

def resumen(registros):
    # Contadores independientes: los avisos no equivalen a daños físicos únicos.
    total = len(registros)
    finalizados = 0
    alta = 0
    con_fecha = 0
    zonas = set()
    for registro in registros:
        if registro['estado'] in {'FINALIZADO', 'FINALIZADOS'}:
            finalizados += 1
        if registro['prioridad'] == 'ALTA':
            alta += 1
        if registro.get('fecha') is not None:
            con_fecha += 1
        if not registro['zona'].startswith('Sin '):
            zonas.add(registro['zona'])
    return {
        'total': total,
        'finalizados': finalizados,
        'alta': alta,
        'con_fecha': con_fecha,
        'zonas': len(zonas),
    }
