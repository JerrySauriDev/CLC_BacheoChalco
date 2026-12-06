# Análisis de costos por finalidad y procedencia de los registros.
from decimal import Decimal

# Convertimos las columnas y filas devueltas por SQL Server en diccionarios.
def _filas(c, sql, *args):
    c.execute(sql, *args)
    resultados = []
    for fila in c.fetchall():
        nombres = []
        for columna in c.description:
            nombres.append(columna[0])
        resultados.append(dict(zip(nombres, fila)))
    return resultados

# Lectura de intervenciones, costos, materiales y daños relacionados.
def cargar_mantenimiento():
    from .db import transaccion
    with transaccion() as con:
        c = con.cursor()
        c.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        intervenciones = _filas(c, '''SELECT m.id_mantenimiento,m.finalidad,m.tratamiento,m.estado,
            m.fecha_programada,m.fecha_ejecucion,m.justificacion_finalidad,m.descripcion_resultado,
            f.tipo_fuente AS fuente_mantenimiento FROM dbo.mantenimiento m
            JOIN dbo.fuente f ON f.id_fuente=m.id_fuente ORDER BY m.id_mantenimiento DESC''')
        costos = _filas(c, '''SELECT c.id_costo,c.id_mantenimiento,c.naturaleza,c.monto_mxn,c.nota,
            f.tipo_fuente AS fuente_costo FROM dbo.mantenimiento_costo c
            JOIN dbo.fuente f ON f.id_fuente=c.id_fuente ORDER BY c.id_mantenimiento,c.id_costo''')
        materiales = _filas(c, '''SELECT c.id_mantenimiento,c.id_bache,c.id_cantidad,m.nombre,m.unidad,
            c.naturaleza,c.cantidad,c.metodo_cantidad,f.tipo_fuente AS fuente_material
            FROM dbo.cantidad_material c JOIN dbo.material m ON m.id_material=c.id_material
            JOIN dbo.fuente f ON f.id_fuente=c.id_fuente ORDER BY c.id_mantenimiento,c.id_cantidad''')
        baches = _filas(c, '''SELECT mb.id_mantenimiento,mb.id_bache,v.nombre AS vialidad,t.id_tramo
            FROM dbo.mantenimiento_bache mb JOIN dbo.bache b ON b.id_bache=mb.id_bache
            JOIN dbo.tramo t ON t.id_tramo=b.id_tramo JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
            ORDER BY mb.id_mantenimiento,mb.id_bache''')
    return intervenciones,costos,materiales,baches

# Separamos simulaciones de los registros que no tienen esa procedencia.
def procedencia(m, fuente=None):
    if 'SIMULACION' in (m['fuente_mantenimiento'], fuente):
        return 'SIMULADO'
    return 'NO_SIMULACION'

def sumar_nullable(valores):
    # Un importe ausente no es cero. Solo se acumulan importes registrados.
    importes = []
    for valor in valores:
        if valor is not None:
            importes.append(Decimal(str(valor)))
    if not importes:
        return None
    total = sum(importes, Decimal(0))
    return total

def resumen(intervenciones, costos):
    # Diccionario para localizar una intervención a partir de su identificador.
    por_id = {}
    for mantenimiento in intervenciones:
        por_id[mantenimiento['id_mantenimiento']] = mantenimiento
    salida = []
    for finalidad in ('PREVENTIVO','CORRECTIVO','SIN_CLASIFICAR'):
        # Agrupar por finalidad sin mezclar los registros de distinta procedencia.
        grupo = []
        ids = set()
        for mantenimiento in intervenciones:
            if (mantenimiento['finalidad'] or 'SIN_CLASIFICAR') == finalidad:
                grupo.append(mantenimiento)
                ids.add(mantenimiento['id_mantenimiento'])
        for origen in ('NO_SIMULACION','SIMULADO'):
            montos = []
            for costo in costos:
                id_mantenimiento = costo['id_mantenimiento']
                if id_mantenimiento in ids:
                    if procedencia(por_id[id_mantenimiento], costo['fuente_costo']) == origen:
                        montos.append(costo)
            ms = []
            for mantenimiento in grupo:
                if procedencia(mantenimiento) == origen:
                    ms.append(mantenimiento)
            salida.append({'Finalidad':finalidad,'Procedencia':origen,'Intervenciones':len(ms),
                'Ejecutadas':sum(m['estado']=='EJECUTADO' and m['fecha_ejecucion'] is not None for m in ms),
                'Registros de costo':len(montos),
                'Estimado (MXN)':sumar_nullable(c['monto_mxn'] for c in montos if c['naturaleza']=='ESTIMADO'),
                'Real registrado (MXN)':sumar_nullable(c['monto_mxn'] for c in montos if c['naturaleza']=='REAL')})
    return salida

# Comparación de importes de una misma intervención ejecutada.
def comparar_costos(m, costos):
    """Solo pares de la misma intervención y procedencia; no estima ahorro."""
    pares = {}
    for c in costos:
        if c['id_mantenimiento'] != m['id_mantenimiento']:
            continue
        k = c['naturaleza']
        if k in pares:
            raise ValueError('Más de un costo de la misma naturaleza.')
        pares[k] = c
    e,r = pares.get('ESTIMADO'),pares.get('REAL')
    if e is None or r is None or procedencia(m,e['fuente_costo']) != procedencia(m,r['fuente_costo']):
        return None,None
    if m['estado'] != 'EJECUTADO' or m['fecha_ejecucion'] is None:
        return None,None
    estimado,real = Decimal(str(e['monto_mxn'])),Decimal(str(r['monto_mxn']))
    diferencia = real-estimado
    # El porcentaje solo se define cuando el costo estimado no es cero.
    porcentaje = None
    if estimado:
        porcentaje = diferencia / estimado * 100
    return diferencia, porcentaje

