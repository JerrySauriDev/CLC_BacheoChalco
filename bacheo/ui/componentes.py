"""Componentes HTML compactos para pantallas pequeñas y grandes.
El HTML solo muestra datos que ya se encuentran en los filtros
"""
from __future__ import annotations
from html import escape

# Construimos las tarjetas de resultados con los valores recibidos.
def indicadores_compactos(valores, *, titulo="Resumen de reportes", modulo=False, breve=False) -> str:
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
    clases = "bi-mini-kpi-grid"
    if modulo:
        clases += " clc-kpi-grid"
    if modulo and breve:
        clases += " clc-kpi-grid--breve"
    return (
        f'<div class="{clases}" style="--bi-kpi-cols:{max(1, min(len(tarjetas), 3))}" '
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


# Encabezado común para las vistas técnicas; el entorno permanece visible.
def encabezado_modulo(st, titulo, descripcion, *, demo=False):
    entorno = 'Demostración · Sesión independiente' if demo else 'Espacio técnico · Entorno local'
    titulo_seguro = escape(titulo, quote=True)
    descripcion_segura = escape(descripcion, quote=True)
    st.markdown(
        '<section class="clc-modulo-cabecera">'
        f'<div class="clc-modulo-entorno">{entorno}</div>'
        f'<h2>{titulo_seguro}</h2>'
        f'<p>{descripcion_segura}</p></section>',
        unsafe_allow_html=True,
    )


# Indicadores técnicos con la misma tarjeta en SQL Server y en la demostración.
def indicadores_modulo(st, valores, *, titulo, breve=False):
    tarjetas = indicadores_compactos(valores, titulo=titulo, modulo=True, breve=breve)
    st.markdown(tarjetas, unsafe_allow_html=True)
