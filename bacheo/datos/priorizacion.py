# Orden de atención: prioridad técnica, antigüedad y seguimiento.

"""Reglas de lectura compartidas entre el entorno local y el ejercicio DEMO."""

ORDEN_PRIORIDAD = {'ALTA': 1, 'MEDIA': 2, 'BAJA': 3}


def clave_atencion(fila):
    # La fecha únicamente desempata dos daños con el mismo nivel técnico.
    nivel = ORDEN_PRIORIDAD[fila['prioridad']]
    return nivel, fila['fecha'], fila['folio']


# Separación de las atenciones, verificaciones y trabajos programados.
def ordenar_atencion(filas):
    """Clasifica unidades pendientes sin alterar los registros originales."""
    atencion = []
    verificar = []
    seguimiento = []

    for registro in filas:
        fila = dict(registro)
        if fila['programada']:
            seguimiento.append(fila)
        elif fila['prioridad'] in ORDEN_PRIORIDAD and str(fila['criterio'] or '').strip():
            atencion.append(fila)
        else:
            verificar.append(fila)

    atencion.sort(key=clave_atencion)
    verificar.sort(key=lambda fila: (fila['fecha'], fila['folio']))
    seguimiento.sort(key=lambda fila: (fila['fecha'], fila['folio']))

    for posicion, fila in enumerate(atencion, start=1):
        fila['orden'] = posicion

    return {'atencion': atencion, 'verificar': verificar, 'seguimiento': seguimiento}


# Recuperación de la última inspección registrada en el ejercicio.
def priorizacion_demo(estado):
    # En DEMO la unidad es el folio ficticio. No se infiere identidad física por GPS.
    filas = []
    for reporte in estado['reportes']:
        if reporte['estado'] == 'FINALIZADO':
            continue

        ultima = None
        for inspeccion in estado['inspecciones']:
            if inspeccion['folio'] == reporte['folio']:
                if ultima is None or (inspeccion['fecha'], inspeccion['id']) > (ultima['fecha'], ultima['id']):
                    ultima = inspeccion

        programada = False
        for intervencion in estado['intervenciones']:
            if intervencion['folio'] == reporte['folio'] and intervencion['estado'] == 'PLANIFICADO':
                programada = True
                break

        fila = dict(folio=reporte['folio'], vialidad=reporte['via'], fecha=reporte['fecha'],
                    prioridad='PENDIENTE', criterio='', programada=programada,
                    motivo='Requiere inspección de práctica', folio_evaluado=None, reportes=1)
        # Coordenadas del ejercicio, si se registraron en el mapa.
        punto = reporte.get('punto')
        if punto is not None:
            fila['latitud'], fila['longitud'] = punto
        if ultima is not None:
            fila['prioridad'] = ultima['prioridad']
            fila['criterio'] = ultima['criterio']
            fila['folio_evaluado'] = reporte['folio']
            fila['motivo'] = 'Evaluación técnica simulada'
        filas.append(fila)
    return ordenar_atencion(filas)
