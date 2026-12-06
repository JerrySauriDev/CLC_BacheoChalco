# Preparación de fichas HTML para los marcadores del mapa.

"""Fichas HTML públicas de reportes viales, renderizadas dentro de los pines.
No se publica una imagen salvo que SQL la declare APROBADA y la ruta local
pase la comprobación de archivos.get_foto_segura.
"""
from __future__ import annotations

from base64 import b64encode
from datetime import date, datetime
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any
from PIL import Image, ImageOps

# Funciones auxiliares para mostrar valores y fechas en las fichas.
def _texto(valor: Any, defecto='No disponible') -> str:
    if valor is None or str(valor).strip() == '':
        return defecto
    return escape(str(valor).strip(), quote=True)

def _fecha(valor: Any) -> str:
    if isinstance(valor, (datetime, date)):
        return valor.strftime('%d/%m/%Y')
    if not valor:
        return 'No disponible'
    cadena = str(valor)
    # Fecha ISO de SQL o CSV; el calendario permanece intacto.
    if len(cadena) >= 10 and cadena[4:5]=='-' and cadena[7:8]=='-':
        return _texto(f'{cadena[8:10]}/{cadena[5:7]}/{cadena[0:4]}')
    return _texto(cadena[:10] if len(cadena)>=10 else cadena)

def _num(valor: Any, sufijo: str, decimales=2) -> str:
    if valor is None:
        return 'Sin medición validada'
    try:
        n = float(valor)
    except (ValueError, TypeError):
        return 'Sin medición validada'
    if n < 0 or n != n or abs(n) == float('inf'):
        return 'Sin medición validada'
    return f'{n:.{decimales}f} {sufijo}'

def _fila(etiqueta, valor) -> str:
    return ('<div style="display:grid;grid-template-columns:42% 58%;padding:6px 0;'
            'border-bottom:1px solid #e6eef2;font-size:12px;">'
            f'<span style="color:#526578">{escape(etiqueta)}</span>'
            f'<span style="font-weight:650;color:#193344;overflow-wrap:anywhere">{valor}</span></div>')

# Solo se prepara una imagen cuando la evidencia autorizada está disponible.
def _foto_aprobada_en_html(ruta, obtener_foto_segura):
    """Devuelve un thumbnail embebido; sin acceso a rutas arbitrarias."""
    if not ruta or not obtener_foto_segura:
        return None
    foto = obtener_foto_segura(ruta)
    if foto is None:
        return None
    try:
        with Image.open(Path(foto)) as img:
            img = ImageOps.exif_transpose(img).convert('RGB')
            img.thumbnail((330, 220))
            buffer = BytesIO()
            img.save(buffer, 'JPEG', quality=66, optimize=True)
            return 'data:image/jpeg;base64,' + b64encode(buffer.getvalue()).decode('ascii')
    except (OSError, ValueError):
        return None

def _seccion_fotos(reg, obtener_foto_segura):
    imagenes = []
    for campo, titulo in [('foto_antes', 'Antes'), ('foto_despues', 'Después')]:
        uri = _foto_aprobada_en_html(reg.get(campo), obtener_foto_segura)
        if uri:
            imagenes.append('<div style="flex:1;min-width:130px;">'
                f'<div style="font-size:11px;font-weight:700;color:#526578;margin:0 0 5px;">{titulo}</div>'
                f'<img src="{uri}" alt="Fotografía aprobada: {titulo}" '
                'style="width:100%;height:105px;object-fit:cover;border-radius:8px" /></div>')
    if not imagenes:
        return '<p style="font-size:11px;color:#6b7c8c;margin:8px 0 0">No hay fotografías aprobadas para publicación.</p>'
    return '<div style="display:flex;gap:8px;margin-top:9px;flex-wrap:wrap">' + ''.join(imagenes) + '</div>'

# Ficha de seguimiento del prototipo.
def ficha_reporte_html(reg: dict, obtener_foto_segura=None) -> str:
    """Folio, prioridad y datos técnicos *observados y validados*, nada simulado."""
    estado = (reg.get('estado') or 'RECIBIDO').upper()
    prioridad = (reg.get('prioridad') or 'PENDIENTE').upper()
    color = {'FINALIZADO': '#15803d', 'INSPECCIONADO': '#d97706', 'EN_REVISION': '#d97706'}.get(estado, '#2563eb')
    color_p = {'ALTA': '#b91c1c', 'MEDIA': '#92400e', 'BAJA': '#15803d'}.get(prioridad, '#596b7c')
    calle = reg.get('calle') or 'Pendiente de confirmar'
    filas = ''.join([
        _fila('Folio', _texto(reg.get('folio'))),
        _fila('Estado', f'<span style="color:{color}">{_texto(estado)}</span>'),
        _fila('Semáforo de prioridad', f'<span style="color:{color_p};font-weight:800">● {_texto(prioridad)}</span>'),
        _fila('Calle', _texto(calle)),
        _fila('Recepción', _fecha(reg.get('fecha'))),
        _fila('Severidad', _texto(reg.get('severidad'), 'Pendiente de evaluación técnica')),
        _fila('Intervención', _texto(reg.get('tipo_intervencion'), 'No determinada')),
        _fila('Mantenimiento', _texto(reg.get('finalidad_mantenimiento'), 'Sin intervención registrada')),
    ])
    # Las medidas provienen exclusivamente de observaciones OBSERVADAS + VALIDADAS;
    # si hay datos parciales, se comunica la ausencia en vez de estimar valores.
    if reg.get('inspeccion_publica'):
        filas += '<div style="font-size:12px;font-weight:750;margin:12px 0 2px;color:#153a55">Mediciones verificadas</div>'
        filas += ''.join([
            _fila('Largo', _num(reg.get('largo_m'), 'm')),
            _fila('Ancho', _num(reg.get('ancho_m'), 'm')),
            _fila('Prof. máxima', _num(reg.get('prof_max_m'), 'm', 3)),
            _fila('Área', _num(reg.get('area_m2'), 'm²')),
        ])
    else:
        filas += '<p style="font-size:11px;color:#596b7c;margin:8px 0 0">Todavía no se publican medidas técnicas verificadas.</p>'
    if estado == 'FINALIZADO' and reg.get('fecha_reparacion'):
        filas += _fila('Reparación', _fecha(reg.get('fecha_reparacion')))
    fotos = _seccion_fotos(reg, obtener_foto_segura)
    return (
        '<div style="font-family:Arial,sans-serif;width:310px;max-width:100%;'
        'background:#fff;color:#193344;padding:4px 4px 2px;">'
        '<div style="font-size:15px;font-weight:800;padding:0 0 5px">Expediente del reporte</div>'
        '<div style="font-size:11px;color:#64748b;padding:0 0 6px">Bacheo Inteligente · Prototipo local</div>'
        + filas + fotos + '</div>'
    )

# Ficha independiente del registro histórico municipal.
def ficha_municipal_html(reg: dict) -> str:
    """El CSV municipal no contiene medidas, fotos ni detalles de obra."""
    return ('<div style="font-family:Arial,sans-serif;width:290px;padding:5px;color:#193344">'
            '<div style="font-weight:800;font-size:15px;margin-bottom:5px">Reporte municipal histórico</div>'
            + _fila('Folio', _texto(reg.get('folio')))
            + _fila('Estado del CSV', _texto(reg.get('estado')))
            + _fila('Comunidad', _texto(reg.get('comunidad')))
            + '<p style="font-size:11px;color:#64748b;margin-top:9px">Fuente: archivo abierto de Chalco (copia local). '
            'Sin medidas ni fotografías en los campos disponibles; no es un reporte de esta aplicación.</p>'
            '</div>')
