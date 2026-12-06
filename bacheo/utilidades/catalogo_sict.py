"""Catálogo SICT DET 2023, selección abreviada para inspección de pavimentos y describir el deterioro vial.
Fuente primaria: Manual M-CSV-CAR-1-03-008/23, 06/12/2023.
"""
MANUAL_ID = 'M·CSV·CAR·1·03·008/23'

# Clave INTERNA (figura del manual), denominación SICT, pavimento, categoría general
# en dbo.observacion.tipo_deterioro, unidad de medición y página del manual.
_DETERIOROS = (
    ('F01', 1, 'Agrietamiento por fatiga', 'ASFALTICO', 'GRIETAS', 'm²', 2),
    ('F03', 3, 'Grietas aisladas', 'ASFALTICO', 'GRIETAS', 'm', 6),
    ('F04', 4, 'Grieta de borde', 'ASFALTICO', 'GRIETAS', 'm', 8),
    ('F09', 9, 'Desprendimiento de agregados', 'ASFALTICO', 'OTRO', 'm²', 17),
    ('F10', 10, 'Intemperismo', 'ASFALTICO', 'OTRO', 'm²', 19),
    ('F11', 11, 'Asentamientos', 'ASFALTICO', 'HUNDIMIENTO', 'm²', 21),
    ('F12', 12, 'Hundimiento transversal', 'ASFALTICO', 'HUNDIMIENTO', 'm²', 23),
    ('F16', 16, 'Roderas', 'ASFALTICO', 'OTRO', 'm²', 31),
    ('F17', 17, 'Baches', 'ASFALTICO', 'BACHE', 'm²', 33),
    ('F18', 18, 'Baches reparados', 'ASFALTICO', 'OTRO', 'm²', 35),
    ('R20', 20, 'Grieta de esquina', 'CONCRETO', 'GRIETAS', 'losa', 39),
    ('R21', 21, 'Losa dividida', 'CONCRETO', 'FRACTURA', 'losa', 41),
    ('R23', 23, 'Grietas lineales', 'CONCRETO', 'GRIETAS', 'm', 45),
    ('R26', 26, 'Desprendimientos', 'CONCRETO', 'OTRO', 'losa', 49),
    ('R32', 32, 'Escalonamiento', 'CONCRETO', 'OTRO', 'losa', 60),
    ('R33', 33, 'Bache reparado', 'CONCRETO', 'OTRO', 'losa', 62),
)

CATALOGO_SICT = {
    clave: {
        'codigo': codigo, 'nombre': nombre, 'pavimento': pavimento,
        'tipo_bd': tipo_bd, 'unidad': unidad, 'pagina': pagina,
    }
    for clave, codigo, nombre, pavimento, tipo_bd, unidad, pagina in _DETERIOROS
}

OPCIONES_CIUDADANAS = (
    'Bache', 'Grieta', 'Hundimiento', 'Superficie desgastada',
    'Reparación deteriorada', 'Otro', 'No estoy seguro',
)

AYUDA_CIUDADANA = (
    ('Bache', 'Hueco o cavidad en el pavimento donde se perdió parte del material.'),
    ('Grieta', 'Abertura o línea en el pavimento; puede aparecer sola o en forma de red.'),
    ('Hundimiento', 'Zona más baja o deformada que el pavimento de alrededor; a veces acumula agua.'),
    ('Superficie desgastada', 'La superficie pierde material fino, asfalto o pequeñas piedras.'),
    ('Reparación deteriorada', 'Una parte reparada anteriormente presenta deformaciones, grietas o pérdida de material.'),
)

def etiqueta_sict(clave):
    if clave == 'SIN_CLASIFICAR':
        return 'Por definir / no se identifica el subtipo'
    e = CATALOGO_SICT[clave]
    pav = 'Asfalto' if e['pavimento'] == 'ASFALTICO' else 'Concreto'
    return f"{pav} · {e['nombre']}"

def validar_referencia_sict(clave, pavimento, deterioro):
    """Devuelve un rótulo breve o rechaza cruces incoherentes sin grabar SQL."""
    if clave in (None, '', 'SIN_CLASIFICAR'):
        return ''
    e = CATALOGO_SICT.get(clave)
    if not e:
        raise ValueError('La clasificación SICT seleccionada no existe.')
    if pavimento != e['pavimento']:
        raise ValueError('La clasificación SICT no coincide con el tipo de pavimento. Corrige la selección o déjala por definir.')
    if deterioro != e['tipo_bd']:
        raise ValueError('La clasificación SICT no coincide con el daño confirmado. Selecciona la categoría general correspondiente.')
    return f"SICT 2023: {e['seccion']} {e['nombre']} (p. {e['pagina']}; {e['unidad']})."

# Transcripción de umbrales de la Tabla 17 (página impresa 34).
# El usuario/técnico deberá medir y verificar; NO se usa como semáforo.
GUIA_BACHES = (
    ('Bajo', 'Prof. 13–25 mm, diámetro 10–45 cm; o prof. >25–50 mm, diámetro 10–20 cm.'),
    ('Medio', 'Prof. 13–25 mm, diámetro 45–75 cm; >25–50 mm, diámetro 20–45 cm; o >50 mm, diámetro 10–45 cm.'),
    ('Alto', 'Prof. >25–50 mm, diámetro 45–75 cm; o >50 mm, diámetro 45–75 cm.'),
)

# Apartado, descripción BREVE adaptada del Manual SICT 2023. Las descripciones
# se ofrecen bajo la selección, sin confundir diagnóstico con autodeclaración.
FICHAS_DETERIOROS = {
    'F01': ('D.1.1', 'Red de grietas interconectadas, parecida a la piel de cocodrilo, frecuente en las huellas de rodamiento.'),
    'F03': ('D.1.3', 'Grieta individual sobre el asfalto, longitudinal, transversal o diagonal, sin formar una red de grietas.'),
    'F04': ('D.1.4', 'Grieta aproximadamente paralela al borde exterior de la calzada, a poca distancia de él.'),
    'F09': ('D.2.3', 'Pérdida de partículas de agregado grueso en la superficie del asfalto; deja zonas irregulares.'),
    'F10': ('D.2.4', 'Desgaste superficial por pérdida de ligante asfáltico y del agregado fino.'),
    'F11': ('D.3.1', 'Depresión localizada del pavimento, más baja que la zona circundante; puede acumular agua.'),
    'F12': ('D.3.2', 'Desnivel transversal, perpendicular a la vía, que forma una irregularidad abrupta en la superficie.'),
    'F16': ('D.3.6', 'Surcos o depresiones longitudinales que aparecen en las huellas de las ruedas.'),
    'F17': ('D.4.1', 'Cavidad cóncava con pérdida del material del pavimento, generalmente con bordes definidos.'),
    'F18': ('D.4.2', 'Zona de asfalto reparada anteriormente; se evalúa el estado de la reparación y sus deterioros.'),
    'R20': ('E.1.1', 'Grieta que corta dos juntas cerca de la esquina de una losa de concreto.'),
    'R21': ('E.1.2', 'Losa de concreto fragmentada por grietas en cuatro o más piezas.'),
    'R23': ('E.1.4', 'Grieta que atraviesa el espesor de la losa de concreto y la divide en dos o tres piezas.'),
    'R26': ('E.2.2', 'Pequeño desprendimiento de concreto que deja una cavidad en la superficie de la losa.'),
    'R32': ('E.4.2', 'Desnivel de altura entre dos losas de concreto contiguas, a través de una junta.'),
    'R33': ('E.4.3', 'Porción de una losa de concreto sustituida con material nuevo; su deterioro también debe evaluarse.'),
}

for _clave, (_seccion, _descripcion) in FICHAS_DETERIOROS.items():
    CATALOGO_SICT[_clave]['seccion'] = _seccion
    CATALOGO_SICT[_clave]['descripcion'] = _descripcion

# Las opciones sin daño identificable son instrucciones de interfaz, NO definiciones normativas atribuidas a la SICT.
DESCRIPCIONES_CIUDADANAS = dict(AYUDA_CIUDADANA)
DESCRIPCIONES_CIUDADANAS.update({
    'Otro': 'Es un daño diferente a los anteriores; puedes describirlo brevemente en la observación.',
    'No estoy seguro': 'No necesitas identificar el daño: el personal encargado podrá revisarlo después.',
})

# Estos mensajes orientan la percepción ciudadana; no corresponden a una tabla de severidad ni a una evaluación técnica del Manual.
DESCRIPCIONES_PERCEPCION = {
    'Leve': 'El daño te parece pequeño o poco visible.',
    'Moderado': 'El daño se nota claramente, aunque no sabes su alcance técnico.',
    'Grave': 'El daño te parece importante o dificulta el paso.',
    'No estoy seguro': 'No es necesario estimar la gravedad para enviar tu reporte.',
}

def descripcion_ciudadana(tipo):
    return DESCRIPCIONES_CIUDADANAS.get(tipo, '')

def descripcion_percepcion(grado):
    return DESCRIPCIONES_PERCEPCION.get(grado, '')

def descripcion_deterioro_sict(clave):
    """Devuelve descripción y referencia del subtipo realmente elegido."""
    ficha = CATALOGO_SICT.get(clave)
    if not ficha:
        return None
    return {'nombre': ficha['nombre'], 'descripcion': ficha['descripcion'],
            'seccion': ficha['seccion'], 'pagina': ficha['pagina']}

def leer_manual_sict():
    """PDF local aportado por el usuario; evita enlaces externos que fallen."""
    from functools import lru_cache
    from pathlib import Path
    ruta = Path(__file__).resolve().parents[2] / 'referencias' / 'M-CSV-CAR-1-03-008-23.pdf'
    if not ruta.is_file():
        return None
    return _leer_bytes(ruta)

from functools import lru_cache

@lru_cache(maxsize=1)
def _leer_bytes(ruta):
    return ruta.read_bytes()
