"""Componentes HTML compactos para pantallas pequeñas y grandes.
El HTML solo muestra datos que ya se encuentran en los filtros
"""
from __future__ import annotations
from html import escape

# Construimos las tarjetas de resultados con los valores recibidos.
def indicadores_compactos(valores, *, titulo="Resumen de reportes") -> str:
    """Tarjetas que mantienen indicadores alineados, incluso a 320 px."""
    tarjetas = []
    for etiqueta, valor in valores:
        etiqueta_segura = escape(str(etiqueta), quote=True)
        valor_seguro = escape(str(valor), quote=True)
        tarjetas.append(
            '<div class="bi-mini-kpi">'
            f'<div class="bi-mini-kpi-label">{etiqueta_segura}</div>'
            f'<div class="bi-mini-kpi-value">{valor_seguro}</div>'
            '</div>'
        )
    return (
        f'<div class="bi-mini-kpi-grid" style="--bi-kpi-cols:{min(len(tarjetas), 3)}" '
        f'role="group" aria-label="{escape(titulo, quote=True)}">'
        + ''.join(tarjetas) + '</div>'
    )

def etiqueta_zona(zona: str) -> str:
    """Evita repetir Comunidad/Vialidad en cada fila de una fuente identificada."""
    texto = str(zona or 'Sin información')
    for prefijo in ('Comunidad · ', 'Vialidad sugerida · '):
        if texto.startswith(prefijo):
            return texto[len(prefijo):]
    return texto

# Representación compacta de categorías y conteos.
def ranking_compacto(conteos) -> str:
    """Ranking con cantidad a la derecha; no coloca cada número en otra fila."""
    filas = []
    for indice, (zona, total) in enumerate(conteos, start=1):
        nombre = escape(etiqueta_zona(zona), quote=True)
        nombre_completo = escape(str(zona), quote=True)
        cantidad = escape(str(total), quote=True)
        filas.append(
            '<div class="bi-rank-row" role="listitem">'
            f'<span class="bi-rank-num" aria-hidden="true">{indice:02d}</span>'
            f'<span class="bi-rank-zone" title="{nombre_completo}">{nombre}</span>'
            f'<strong class="bi-rank-value" aria-label="{cantidad} reportes">{cantidad}</strong>'
            '</div>'
        )
    return '<div class="bi-rank-list" role="list">' + ''.join(filas) + '</div>'

# Presentación de los niveles de prioridad sin inferir riesgos.
def semaforo_prioridades(conteos: dict) -> str:
    """Semáforo público compacto: solamente nombre, color y conteo filtrado."""
    niveles = (
        ('ALTA', 'Alta', 'alta'),
        ('MEDIA', 'Media', 'media'),
        ('BAJA', 'Baja', 'baja'),
        ('PENDIENTE', 'Pendiente', 'pendiente'),
    )
    filas = []
    for clave, nombre, clase in niveles:
        cantidad = max(0, int(conteos.get(clave, 0)))
        filas.append(
            '<div class="bi-traffic-row" role="listitem">'
            f'<span class="bi-traffic-dot bi-traffic-dot--{clase}" aria-hidden="true"></span>'
            f'<span class="bi-traffic-name">{escape(nombre)}</span>'
            f'<strong class="bi-traffic-count" aria-label="{cantidad} reportes">{cantidad}</strong>'
            '</div>'
        )
    return (
        '<section class="bi-traffic-card" aria-label="Semáforo de prioridad">'
        '<h3 class="bi-traffic-title">Semáforo de prioridad</h3>'
        '<div class="bi-traffic-list" role="list">'
        + ''.join(filas) + '</div>'
        '</section>'
    )
