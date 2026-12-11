"""Textos estructurados para formularios guiados, sin diagnósticos automáticos.
No ejecuta SQL ni modifica el semáforo: compone los datos que el usuario
selecciona conscientemente para los campos ya existentes en BacheoChalco.
"""
from bacheo.utilidades.catalogo_sict import OPCIONES_CIUDADANAS

TIPOS_CIUDADANOS = OPCIONES_CIUDADANAS
GRADOS_CIUDADANOS = ('Leve', 'Moderado', 'Grave', 'No estoy seguro')

HALLAZGOS_TECNICOS = (
    'Pérdida de material en la superficie',
    'Desnivel o deformación del pavimento',
    'Grietas visibles',
    'Acumulación de agua',
    'Afectación del área de circulación',
    'Desprendimiento en los bordes',
)
CRITERIOS_PRIORIDAD = (
    'Condición física documentada',
    'Interferencia con la circulación',
    'Presencia de paso peatonal',
    'Necesidad de intervención preventiva',
    'Seguimiento de deterioro previamente registrado',
)

def _limpiar(texto):
    """Reúne los espacios para un registro compacto y sin saltos accidentales."""
    return ' '.join(str(texto or '').split())

# Construimos la descripción del reporte a partir de las opciones seleccionadas.
def componer_descripcion_ciudadana(tipo, grado, observacion=''):
    """Descripción original del reporte, no clasificación de ingeniería.

    La estructura se almacena en dbo.reporte.descripcion existente; no necesita
    una migración SQL, y queda identificada como percepción ciudadana.
    """
    if tipo not in TIPOS_CIUDADANOS:
        raise ValueError('Selecciona qué tipo de daño observaste.')
    if grado not in GRADOS_CIUDADANOS:
        raise ValueError('Selecciona cómo se ve el daño.')
    nota = _limpiar(observacion)
    if len(nota) > 700:
        raise ValueError('La observación debe tener como máximo 700 caracteres.')
    resultado = (f'Reporte ciudadano · Tipo observado: {tipo}. '
                    f'Estado percibido: {grado}.')
    if nota:
        resultado += f' Observación: {nota}'
    if len(resultado) > 1000:
        raise ValueError('El texto del reporte supera los 1000 caracteres.')
    return resultado

# Comprobación de las opciones de catálogo sin duplicados.
def _validar_elegidos(elegidos, catalogo, texto_error):
    seleccion = list(elegidos or [])
    if not seleccion:
        return []
    if len(set(seleccion)) != len(seleccion) or any(x not in catalogo for x in seleccion):
        raise ValueError(texto_error)
    return seleccion

# Justificación de la severidad elegida por el encargado.
def componer_criterio_inspeccion(severidad, hallazgos, detalle='', referencia_sict=''):
    """Justificación escrita A PARTIR de observaciones declaradas por el técnico.

    No asigna ni predice severidad. El técnico debe elegirla y tener al menos una
    característica comprobada o un detalle propio suficiente.
    """
    if severidad not in ('BAJA', 'MEDIA', 'ALTA'):
        raise ValueError('Selecciona la severidad técnica antes de guardar.')
    datos = _validar_elegidos(hallazgos, HALLAZGOS_TECNICOS, 'Revisa las características seleccionadas.')
    nota = _limpiar(detalle)
    if not datos and len(nota) < 20:
        raise ValueError('Señala alguna característica verificada o agrega una nota de al menos 20 caracteres.')
    partes = [f'Severidad técnica asignada por el encargado: {severidad}.']
    if referencia_sict:
        partes.append(referencia_sict)
    if datos:
        partes.append('Características registradas: ' + '; '.join(datos) + '.')
    if nota:
        partes.append('Detalle del encargado: ' + nota)
    texto = ' '.join(partes)
    if len(texto) > 600:
        raise ValueError('El fundamento técnico supera los 600 caracteres. Reduce las selecciones o la nota.')
    return texto

# Justificación independiente de la prioridad de atención.
def componer_criterio_prioridad(nivel, criterios, detalle=''):
    """No calcula prioridad: documenta la decisión humana y sus motivos."""
    if nivel not in ('BAJA', 'MEDIA', 'ALTA'):
        raise ValueError('Selecciona la prioridad de atención.')
    motivos = _validar_elegidos(criterios, CRITERIOS_PRIORIDAD, 'Revisa los criterios de prioridad seleccionados.')
    nota = _limpiar(detalle)
    if not motivos and len(nota) < 20:
        raise ValueError('Selecciona un criterio comprobado o describe el motivo en al menos 20 caracteres.')
    partes = [f'Prioridad {nivel} asignada por el encargado.']
    if motivos:
        partes.append('Criterios considerados: ' + '; '.join(motivos) + '.')
    if nota:
        partes.append('Fundamento adicional: ' + nota)
    texto = ' '.join(partes)
    if len(texto) > 800:
        raise ValueError('La justificación de prioridad supera los 800 caracteres.')
    return texto
