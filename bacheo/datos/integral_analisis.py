# Lectura de las mediciones y comprobación del volumen geométrico.
from decimal import Decimal, ROUND_HALF_UP

# Convertimos el resultado de una consulta a una lista de diccionarios.
def _filas(c, sql, *args):
    c.execute(sql, *args)
    nombres = []
    for columna in c.description:
        nombres.append(columna[0])
    resultados = []
    for fila in c.fetchall():
        resultados.append(dict(zip(nombres, fila)))
    return resultados

# Inspecciones disponibles para consultar sus mediciones.
def listar_inspecciones_integral():
    from .db import transaccion
    with transaccion() as con:
        return _filas(con.cursor(), '''SELECT o.id_observacion, o.fecha_hora,
            o.naturaleza, o.validacion, o.id_bache, v.nombre AS vialidad
            FROM dbo.observacion o JOIN dbo.bache b ON b.id_bache=o.id_bache
            JOIN dbo.tramo t ON t.id_tramo=b.id_tramo
            JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
            ORDER BY o.fecha_hora DESC,o.id_observacion DESC''')

# Recuperamos observación, secciones y cálculos en una misma transacción.
def detalle_integral(id_observacion):
    from .db import transaccion
    with transaccion() as con:
        c = con.cursor()
        # Una lectura consistente de las tres tablas, sin modificar registros.
        c.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        obs = _filas(c, '''SELECT o.id_observacion,o.id_bache,o.fecha_hora,
            o.naturaleza,o.validacion,o.tipo_deterioro,o.tipo_intervencion,
            o.largo_m,o.ancho_m,o.prof_media_m,o.prof_max_m,o.area_m2,
            v.nombre AS vialidad,f.tipo_fuente
            FROM dbo.observacion o JOIN dbo.bache b ON b.id_bache=o.id_bache
            JOIN dbo.tramo t ON t.id_tramo=b.id_tramo
            JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
            JOIN dbo.fuente f ON f.id_fuente=o.id_fuente
            WHERE o.id_observacion=?''', int(id_observacion))
        if not obs:
            raise ValueError('La inspección ya no está disponible.')
        secciones = _filas(c, '''SELECT posicion_m,area_m2,naturaleza
            FROM dbo.seccion_medida WHERE id_observacion=? ORDER BY posicion_m''', int(id_observacion))
        calculos = _filas(c, '''SELECT id_calculo,fecha_calculo,metodo,volumen_automatico_m3,
            volumen_tecnico_m3,diferencia_pct,naturaleza,validacion
            FROM dbo.calculo_volumen WHERE id_observacion=?
            ORDER BY fecha_calculo DESC,id_calculo DESC''', int(id_observacion))
    return obs[0], secciones, calculos

def integrar(secciones):
    # 1. Validar que las mediciones correspondan al mismo tipo de evidencia.
    if len(secciones) < 2:
        raise ValueError('Se requieren al menos dos secciones.')
    tipos = set()
    for seccion in secciones:
        tipos.add(seccion['naturaleza'])
    if len(tipos) != 1:
        raise ValueError('Las secciones tienen naturaleza mixta.')
    # 2. Convertir posición y área a Decimal para conservar la precisión.
    puntos = []
    for seccion in secciones:
        posicion = Decimal(str(seccion['posicion_m']))
        area = Decimal(str(seccion['area_m2']))
        puntos.append((posicion, area))
    for posicion, area in puntos:
        if not posicion.is_finite() or not area.is_finite() or posicion < 0 or area < 0:
            raise ValueError('Secciones no válidas.')
    if puntos[0][0] != 0:
        raise ValueError('Las posiciones deben iniciar en cero y aumentar.')
    for indice in range(1, len(puntos)):
        if puntos[indice][0] <= puntos[indice - 1][0]:
            raise ValueError('Las posiciones deben iniciar en cero y aumentar.')
    # 3. Aplicar la regla trapezoidal a cada par de secciones consecutivas.
    tramos = []
    for (x0, a0), (x1, a1) in zip(puntos, puntos[1:]):
        distancia = x1 - x0
        # Se conserva el orden de las operaciones de la fórmula original.
        volumen_parcial = (a0 + a1) * distancia / 2
        tramo = {
            'Inicio (m)': x0,
            'Fin (m)': x1,
            'A inicial (m²)': a0,
            'A final (m²)': a1,
            'Δx (m)': distancia,
            'Volumen parcial (m³)': volumen_parcial,
        }
        tramos.append(tramo)
    # 4. Acumular el volumen geométrico de los intervalos en m³.
    total = Decimal(0)
    for tramo in tramos:
        total += tramo['Volumen parcial (m³)']
    return tramos, total

# Contrastamos el volumen calculado con el valor guardado, cuando son comparables.
def comparar(total, calculo, naturaleza):
    if calculo['metodo'] != 'PROMEDIO_AREAS_EXTREMAS' or calculo['naturaleza'] != naturaleza:
        return None
    return total.quantize(Decimal('0.000001'), rounding=ROUND_HALF_UP) - Decimal(str(calculo['volumen_automatico_m3']))
