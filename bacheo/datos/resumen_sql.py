# Consultas de indicadores sobre la base operativa.
from decimal import Decimal

ACTIVIDAD = (('Reportes', 'Cantidad Reportes'), ('Inspecciones', 'Cantidad Inspecciones'),
            ('Cálculos', 'Cantidad Calculos'), ('Evaluaciones', 'Cantidad Evaluaciones'),
            ('Intervenciones', 'Total Intervenciones'), ('Ejecutadas no simuladas', 'Ejecutadas No Simuladas'))

SQL_ACTIVIDAD = '''SELECT
    (SELECT COUNT_BIG(*) FROM dbo.reporte) AS [Cantidad Reportes],
    (SELECT COUNT_BIG(*) FROM dbo.observacion) AS [Cantidad Inspecciones],
    (SELECT COUNT_BIG(*) FROM dbo.calculo_volumen) AS [Cantidad Calculos],
    (SELECT COUNT_BIG(*) FROM dbo.evaluacion_prioridad) AS [Cantidad Evaluaciones],
    (SELECT COUNT_BIG(*) FROM dbo.mantenimiento) AS [Total Intervenciones],
    (SELECT COUNT_BIG(*) FROM dbo.mantenimiento m JOIN dbo.fuente f ON f.id_fuente=m.id_fuente
       WHERE m.estado=N'EJECUTADO' AND m.fecha_ejecucion IS NOT NULL AND f.tipo_fuente<>N'SIMULACION') AS [Ejecutadas No Simuladas]'''

SQL_NATURALEZA = '''SELECT o.naturaleza AS Naturaleza, COUNT_BIG(*) AS Inspecciones,
    COUNT_BIG(CASE WHEN o.naturaleza=N'OBSERVADO' AND o.validacion=N'VALIDADO'
      AND f.tipo_fuente<>N'SIMULACION' THEN 1 END) AS [Observadas y validadas]
    FROM dbo.observacion o JOIN dbo.fuente f ON f.id_fuente=o.id_fuente
    GROUP BY o.naturaleza ORDER BY o.naturaleza'''

SQL_INTEGRAL = '''SELECT SUM(c.volumen_automatico_m3) AS [Volumen Automatico m3],
    AVG(c.volumen_automatico_m3) AS [Volumen Promedio por Calculo],
    SUM(c.volumen_tecnico_m3) AS [Volumen Tecnico m3],
    COUNT_BIG(CASE WHEN c.naturaleza=N'OBSERVADO' AND c.validacion=N'VALIDADO'
      AND o.naturaleza=N'OBSERVADO' AND o.validacion=N'VALIDADO'
      AND f.tipo_fuente<>N'SIMULACION' THEN 1 END) AS [Calculos Observados Validados]
    FROM dbo.calculo_volumen c JOIN dbo.observacion o ON o.id_observacion=c.id_observacion
    JOIN dbo.fuente f ON f.id_fuente=o.id_fuente'''

SQL_DESGLOSE = '''SELECT CONVERT(char(7),r.fecha_recepcion,120) AS Periodo,
    COALESCE(v.nombre,N'Sin vialidad confirmada') AS Vialidad,
    f.tipo_fuente AS Fuente, COUNT_BIG(*) AS Reportes
    FROM dbo.reporte r JOIN dbo.fuente f ON f.id_fuente=r.id_fuente
    LEFT JOIN dbo.bache b ON b.id_bache=r.id_bache
    LEFT JOIN dbo.tramo t ON t.id_tramo=b.id_tramo
    LEFT JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
    GROUP BY CONVERT(char(7),r.fecha_recepcion,120), v.nombre, f.tipo_fuente
    ORDER BY Periodo, Vialidad, Fuente'''

# Convertimos las consultas de indicadores en listas de diccionarios.
def _filas(cursor, consulta):
    cursor.execute(consulta)
    nombres = []
    for columna in cursor.description:
        nombres.append(columna[0])
    resultados = []
    for fila in cursor.fetchall():
        resultados.append(dict(zip(nombres, fila)))
    return resultados

def _unica(cursor, consulta):
    filas = _filas(cursor, consulta)
    if len(filas) != 1:
        raise ValueError('Se esperaba una fila de indicadores.')
    return filas[0]

# Validamos numerador y denominador antes de calcular una proporción.
def proporcion(numerador, denominador):
    """Cero registros no permite definir una proporción; no sustituir por 0%."""
    if numerador is None or not denominador:
        return None
    if not 0 <= numerador <= denominador:
        raise ValueError('Conteos de calidad incompatibles.')
    return Decimal(numerador) / Decimal(denominador)

# Consulta del resumen breve de actividad del centro de gestión.
def cargar_actividad():
    from .db import transaccion
    with transaccion() as con:
        c = con.cursor()
        c.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        return _unica(c, SQL_ACTIVIDAD)

# Lectura consistente del resumen, cálculos, naturaleza y desglose.
def cargar_resumen():
    from .db import transaccion
    with transaccion() as con:
        c = con.cursor()
        c.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        resumen = _unica(c, SQL_ACTIVIDAD)
        naturaleza = _filas(c, SQL_NATURALEZA)
        integral = _unica(c, SQL_INTEGRAL)
        desglose = _filas(c, SQL_DESGLOSE)
    if sum(f['Inspecciones'] for f in naturaleza) != resumen['Cantidad Inspecciones']:
        raise ValueError('El detalle de inspecciones no coincide con el total.')
    if sum(f['Reportes'] for f in desglose) != resumen['Cantidad Reportes']:
        raise ValueError('El desglose de reportes no coincide con el total.')
    # Calculamos la calidad de evidencia sin sustituir proporciones indefinidas por cero.
    calidad = {
        'inspecciones': proporcion(sum(f['Observadas y validadas'] for f in naturaleza), resumen['Cantidad Inspecciones']),
        'calculos': proporcion(integral['Calculos Observados Validados'], resumen['Cantidad Calculos']),
    }
    return dict(resumen=resumen, naturaleza=naturaleza, integral=integral, calidad=calidad, desglose=desglose)
