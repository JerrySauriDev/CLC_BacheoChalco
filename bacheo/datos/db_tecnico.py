# Consultas y procedimientos de gestión técnica del mantenimiento vial.

"""Operaciones técnicas sobre el SQL Server.
Solo para laboratorio local y con autorización del responsable del proyecto.
Cada escritura es transaccional; las consultas son parametrizadas.
"""
import os
import math
from bacheo.datos.db import transaccion
from bacheo.tecnico.tecnico_logica import validar_criterio, volumen_secciones

FUENTE_TECNICA = 'Bacheo Inteligente - inspeccion tecnica'
# Umbral interno de revisión de captura; no es una norma ni una severidad.
UMBRAL_REVISION_PROFUNDIDAD_M = 0.30

# Validación de mediciones que requieren revisión expresa.
def advertencia_profundidad(profundidad_maxima):
    valor = float(profundidad_maxima)
    if valor > UMBRAL_REVISION_PROFUNDIDAD_M:
        return (f'Profundidad máxima de {valor:.4f} m ({valor*100:.2f} cm). '
                'Supera el umbral interno de revisión de 30 cm. '
                'Comprueba las unidades y la medición antes de continuar.')
    return None

def revisar_profundidad(profundidad_maxima, confirmada=False):
    advertencia = advertencia_profundidad(profundidad_maxima)
    if advertencia and not confirmada:
        raise ValueError(advertencia + ' Confirma expresamente la revisión.')

def _validar_importe(valor, etiqueta):
    if valor is not None and (not math.isfinite(float(valor)) or float(valor) < 0):
        raise ValueError(f'{etiqueta}: introduce un valor finito y no negativo.')

# Comprobación de intervenciones activas para evitar guardados duplicados.
def _comprobar_mantenimiento_repetido(c, id_bache, finalidad, tratamiento, fecha_programada, naturaleza):
    # Todos los guardados por esta función serializan sobre el mismo bache.
    c.execute('SELECT id_bache FROM dbo.bache WITH (UPDLOCK, HOLDLOCK) WHERE id_bache=?', id_bache)
    if c.fetchone() is None:
        raise ValueError('El bache vinculado ya no existe.')
    c.execute("""SELECT TOP (1) m.id_mantenimiento
                 FROM dbo.mantenimiento m
                 JOIN dbo.mantenimiento_bache mb ON mb.id_mantenimiento=m.id_mantenimiento
                 JOIN dbo.fuente f ON f.id_fuente=m.id_fuente
                 WHERE mb.id_bache=? AND m.finalidad=? AND m.tratamiento=?
                   AND m.fecha_programada=? AND m.estado IN (N'PLANIFICADO',N'EN_PROCESO')
                   AND ((?=N'SIMULADO' AND f.tipo_fuente=N'SIMULACION')
                     OR (?=N'OBSERVADO' AND f.tipo_fuente<>N'SIMULACION'))
                 ORDER BY m.id_mantenimiento""",
              id_bache, finalidad, tratamiento, fecha_programada, naturaleza, naturaleza)
    anterior = c.fetchone()
    if anterior is not None:
        raise ValueError(f'Ya existe una intervención activa coincidente (ID {anterior[0]}). '
                        'Revisa las intervenciones vinculadas. No se guardó otra intervención ni costo.')

# Convertimos las filas SQL a diccionarios usando los nombres de columna.
def filas(cursor):
    resultados = []
    for fila in cursor.fetchall():
        nombres = []
        for columna in cursor.description:
            nombres.append(columna[0])
        resultados.append(dict(zip(nombres, fila)))
    return resultados

# Identificamos al usuario y a la fuente técnica autorizados.
def seleccionar_tecnico(cursor):
    """Identidad vinculada a la configuración, nunca seleccionable por ciudadano."""
    valor = os.getenv('TECH_USER_ID', '').strip()
    if not valor.isdigit():
        raise RuntimeError('Configura TECH_USER_ID con el ID de un usuario técnico activo.')
    cursor.execute('SELECT id_usuario,rol FROM dbo.usuario_interno WHERE id_usuario=? AND activo=1', int(valor))
    row = cursor.fetchone()
    if not row or row.rol not in ('TECNICO','ADMINISTRADOR'):
        raise RuntimeError('TECH_USER_ID debe corresponder a un técnico o administrador activo.')
    return int(row.id_usuario)

def seleccionar_fuente(cursor):
    cursor.execute('SELECT TOP(1) id_fuente FROM dbo.fuente WHERE nombre=? AND tipo_fuente=N\'INSPECCION\'', FUENTE_TECNICA)
    row=cursor.fetchone()
    if not row:
        raise RuntimeError('Ejecuta sql/01_configuracion_tecnica.sql para registrar la fuente INSPECCION.')
    return int(row[0])

# Consultas operativas: reportes, tramos y baches disponibles.
def listar_reportes():
    with transaccion() as con:
        cur=con.cursor()
        cur.execute('''SELECT TOP (100) r.id_reporte,r.folio_clc AS folio,r.fecha_recepcion,r.descripcion,
                 r.ubicacion_referencia,r.latitud_reportada,r.longitud_reportada,
                 r.estado_atencion,r.validacion,r.id_bache
                 FROM dbo.reporte r
                 JOIN dbo.fuente f ON f.id_fuente=r.id_fuente
                 WHERE f.tipo_fuente<>N'SIMULACION' AND r.validacion<>N'RECHAZADO'
                 ORDER BY r.fecha_recepcion DESC,r.id_reporte DESC''')
        return filas(cur)

def listar_tramos():
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT t.id_tramo,v.nombre AS vialidad,t.referencia_inicio,t.referencia_fin
                     FROM dbo.tramo t JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
                     ORDER BY v.nombre,t.id_tramo''')
        return filas(c)

def listar_baches():
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT TOP (300) b.id_bache,b.id_tramo,b.estado_fisico,b.latitud,b.longitud
                     FROM dbo.bache b ORDER BY b.id_bache DESC''')
        return filas(c)

# Registro de la referencia territorial y vinculación del reporte.
def crear_vialidad_tramo(nombre, inicio, fin):
    nombre,inicio,fin = [str(x).strip() for x in (nombre,inicio,fin)]
    if not all([nombre,inicio,fin]) or any(len(v)>150 for v in (nombre,inicio,fin)):
        raise ValueError('Nombre, inicio y fin son obligatorios (máximo 150 caracteres).')
    with transaccion() as con:
        c=con.cursor()
        seleccionar_tecnico(c)
        c.execute('SELECT TOP(1) id_vialidad FROM dbo.vialidad WHERE nombre=? AND municipio=N\'Chalco\' ORDER BY id_vialidad',nombre)
        existente=c.fetchone()
        if existente:
            id_v=int(existente[0])
        else:
            c.execute('INSERT dbo.vialidad(nombre,municipio) OUTPUT inserted.id_vialidad VALUES (?,N\'Chalco\')',nombre)
            id_v=int(c.fetchone()[0])
        c.execute('''SELECT TOP(1) id_tramo FROM dbo.tramo
                     WHERE id_vialidad=? AND referencia_inicio=? AND referencia_fin=?''',id_v,inicio,fin)
        tramo_exist=c.fetchone()
        if tramo_exist:
            return int(tramo_exist[0])
        c.execute('INSERT dbo.tramo(id_vialidad,referencia_inicio,referencia_fin) OUTPUT inserted.id_tramo VALUES(?,?,?)',id_v,inicio,fin)
        return int(c.fetchone()[0])

def vincular_reporte(id_reporte, *, id_bache=None, id_tramo=None, lat=None, lon=None):
    with transaccion() as con:
        c=con.cursor()
        seleccionar_tecnico(c)
        if id_bache is None:
            if not id_tramo or lat is None or lon is None:
                raise ValueError('Para crear un daño verificado se requieren tramo y coordenadas.')
            if not (-90<=float(lat)<=90 and -180<=float(lon)<=180):
                raise ValueError('Coordenadas fuera de rango.')
            c.execute('''INSERT dbo.bache(id_tramo,latitud,longitud)
                         OUTPUT inserted.id_bache VALUES(?,?,?)''',int(id_tramo),lat,lon)
            id_bache=int(c.fetchone()[0])
        c.execute('EXEC dbo.sp_vincular_reporte_bache @id_reporte=?,@id_bache=?',int(id_reporte),int(id_bache))
        return int(id_bache)

# Registro de observaciones técnicas y evaluación de prioridad.
def registrar_inspeccion(id_reporte, pavimento, deterioro, intervencion, severidad, criterio, naturaleza, nota):
    if naturaleza not in ('SIMULADO','OBSERVADO'):
        raise ValueError('Naturaleza no válida.')
    criterio=validar_criterio(criterio)
    with transaccion() as con:
        c=con.cursor()
        tecnico=seleccionar_tecnico(c)
        fuente=seleccionar_fuente(c)
        c.execute('SELECT id_bache FROM dbo.reporte WHERE id_reporte=? AND validacion=N\'VALIDADO\'',int(id_reporte))
        r=c.fetchone()
        if not r or r[0] is None:
            raise ValueError('Primero hay que vincular el reporte con un bache verificado.')
        c.execute('''INSERT dbo.observacion(id_bache,id_fuente,id_usuario,estado,tipo_pavimento,
                      tipo_deterioro,tipo_intervencion,naturaleza,validacion,nota_tecnica,
                      severidad_tecnica,criterio_severidad)
                      OUTPUT inserted.id_observacion
                      VALUES(?,?,?,N'ABIERTO',?,?,?,?,N'VALIDADO',?,?,?)''',
                      int(r[0]),fuente,tecnico,pavimento,deterioro,intervencion,naturaleza,
                      (nota or '')[:800],severidad,criterio)
        id_obs = int(c.fetchone()[0])
        if naturaleza == 'OBSERVADO':
            c.execute("EXEC sys.sp_set_session_context @key=N'id_usuario',@value=?", tecnico)
            c.execute("UPDATE dbo.reporte SET estado_atencion=N'INSPECCIONADO' WHERE id_reporte=? AND estado_atencion IN (N'RECIBIDO',N'EN_REVISION')", int(id_reporte))
        return id_obs

def listar_inspecciones(id_reporte):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT o.id_observacion,o.fecha_hora,o.naturaleza,o.validacion,
                            o.tipo_deterioro,o.severidad_tecnica,o.id_bache
                     FROM dbo.observacion o JOIN dbo.reporte r ON r.id_bache=o.id_bache
                     WHERE r.id_reporte=? ORDER BY o.fecha_hora DESC,o.id_observacion DESC''',int(id_reporte))
        return filas(c)

def registrar_prioridad(id_reporte, etapa, nivel, criterio, naturaleza, id_observacion=None):
    criterio=validar_criterio(criterio)
    if etapa not in ('PRELIMINAR','TECNICA') or nivel not in ('BAJA','MEDIA','ALTA'):
        raise ValueError('Nivel o etapa no válido.')
    if naturaleza not in ('OBSERVADO','SIMULADO'):
        raise ValueError('Naturaleza no válida.')
    with transaccion() as con:
        c=con.cursor()
        tecnico=seleccionar_tecnico(c)
        fuente=seleccionar_fuente(c)
        c.execute('''EXEC dbo.sp_registrar_prioridad @id_reporte=?,@id_usuario=?,@id_fuente=?,
                     @etapa=?,@nivel=?,@criterio=?,@naturaleza=?,@id_observacion=?,@validacion=N'VALIDADO' ''',
                  int(id_reporte),tecnico,fuente,etapa,nivel,criterio,naturaleza,
                  int(id_observacion) if id_observacion is not None else None)
        while c.description is None:
            if not c.nextset():
                raise RuntimeError('SQL Server no devolvió el registro de prioridad.')
        res=c.fetchone()
        return int(res.id_evaluacion)

def historial_prioridad(id_reporte):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT fecha_evaluacion,etapa,nivel,criterio,naturaleza,validacion
                      FROM dbo.v_historial_prioridades_v31 WHERE id_reporte=?
                      ORDER BY fecha_evaluacion DESC,id_evaluacion DESC''',int(id_reporte))
        return filas(c)

# Guardado del cálculo y de las mediciones que lo sustentan.
def calcular_y_guardar(id_observacion, puntos, volumen_tecnico=None):
    volumen = volumen_secciones(puntos)
    if volumen > 99999999:
        raise ValueError('Volumen fuera de rango.')
    with transaccion() as con:
        c=con.cursor()
        seleccionar_tecnico(c)
        c.execute('SELECT naturaleza,validacion FROM dbo.observacion WHERE id_observacion=?',int(id_observacion))
        observacion=c.fetchone()
        if not observacion or observacion.validacion=='RECHAZADO':
            raise ValueError('Inspección inexistente o rechazada.')
        c.execute('SELECT COUNT(*) FROM dbo.seccion_medida WHERE id_observacion=?',int(id_observacion))
        if c.fetchone()[0]:
            raise ValueError('Esta inspección ya tiene secciones. No se sobrescriben: realiza una nueva inspección.')
        for x,a in puntos:
            c.execute('''INSERT dbo.seccion_medida(id_observacion,posicion_m,area_m2,naturaleza)
                         VALUES(?,?,?,?)''',int(id_observacion),x,a,observacion.naturaleza)
        c.execute('''EXEC dbo.sp_calcular_volumen_secciones
                     @id_observacion=?,@volumen_tecnico_m3=?,@nota=?''',
                  int(id_observacion),volumen_tecnico,'Resultado por promedio de áreas extremas')
        while c.description is None:
            if not c.nextset():
                raise RuntimeError('El procedimiento de cálculo no devolvió resultados.')
        r=c.fetchone()
        return {'id_calculo':int(r.id_calculo),'volumen_automatico_m3':r.volumen_automatico_m3,
                'volumen_tecnico_m3':r.volumen_tecnico_m3,'diferencia_pct':r.diferencia_pct}

def guardar_mediciones(id_observacion, largo, ancho, profundidad_media, profundidad_maxima, area, metodo, *, profundidad_confirmada=False):
    """Medidas de inspección sobre columnas YA EXISTENTES en observacion.

    No sustituye mediciones históricas; para corregir una inspección, se registra otra.
    """
    vals = [float(largo), float(ancho), float(profundidad_media), float(profundidad_maxima),float(area)]
    if not (0 < vals[0] <= 9999 and 0 < vals[1] <= 9999 and 0 < vals[3] <= 10 and
            0 <= vals[2] <= vals[3] and 0 < vals[4] <= 999999):
        raise ValueError('Revisa dimensiones: largo, ancho, área y profundidad máxima positivos; profundidad media menor o igual a máxima.')
    revisar_profundidad(vals[3], profundidad_confirmada)
    if not 5 <= len(str(metodo or '').strip()) <= 120:
        raise ValueError('Indica un método de medición (5 a 120 caracteres).')
    with transaccion() as con:
        c=con.cursor(); seleccionar_tecnico(c)
        c.execute('''UPDATE dbo.observacion SET largo_m=?,ancho_m=?,prof_media_m=?,prof_max_m=?,
                   area_m2=?,metodo_medicion=? WHERE id_observacion=? AND largo_m IS NULL
                   AND ancho_m IS NULL AND prof_max_m IS NULL''',
                  *vals,str(metodo).strip(),int(id_observacion))
        if c.rowcount != 1:
            raise ValueError('La inspección ya tiene medidas o no existe. Crea una nueva inspección para conservar el historial.')
    return True

def consultar_mediciones(id_observacion):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT id_observacion,fecha_hora,largo_m,ancho_m,prof_media_m,prof_max_m,
                    area_m2,metodo_medicion,tipo_intervencion,severidad_tecnica,naturaleza
                    FROM dbo.observacion WHERE id_observacion=?''',int(id_observacion))
        r=c.fetchone()
        return dict(zip([x[0] for x in c.description],r)) if r else None

# Identificamos la procedencia de la intervención antes de guardar.
def _fuente_para_intervencion(cur,naturaleza):
    if naturaleza=='SIMULADO':
        cur.execute("SELECT TOP 1 id_fuente FROM dbo.fuente WHERE tipo_fuente=N'SIMULACION' AND nombre=N'Bacheo Inteligente - simulaciones de mantenimiento'")
        row=cur.fetchone()
        if row is None: raise RuntimeError('Ejecuta sql/02_habilitar_mapa_v33.sql para habilitar simulaciones separadas.')
        return int(row[0])
    return seleccionar_fuente(cur)

# Consultas de mantenimiento y catálogo de materiales.
def listar_mantenimientos(id_reporte):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT m.id_mantenimiento,m.estado,m.finalidad,m.tratamiento,m.fecha_programada,
                    m.fecha_ejecucion,m.descripcion_resultado,f.tipo_fuente AS fuente_tipo
                    FROM dbo.mantenimiento m
                    JOIN dbo.mantenimiento_bache mb ON mb.id_mantenimiento=m.id_mantenimiento
                    JOIN dbo.reporte r ON r.id_bache=mb.id_bache
                    JOIN dbo.fuente f ON f.id_fuente=m.id_fuente
                    WHERE r.id_reporte=? ORDER BY m.id_mantenimiento DESC''',int(id_reporte))
        return filas(c)

def listar_catalogo_materiales():
    with transaccion() as con:
        c=con.cursor(); c.execute('SELECT id_material,nombre,unidad FROM dbo.material ORDER BY nombre')
        return filas(c)

def agregar_material_catalogo(nombre,unidad):
    if not str(nombre).strip() or not str(unidad).strip():
        raise ValueError('Nombre y unidad son obligatorios.')
    with transaccion() as con:
        c=con.cursor(); seleccionar_tecnico(c)
        c.execute('INSERT dbo.material(nombre,unidad) OUTPUT inserted.id_material VALUES(?,?)',str(nombre).strip()[:100],str(unidad).strip()[:10])
        return int(c.fetchone()[0])

# Planificación de una intervención con sus datos y costos asociados.
def planificar_mantenimiento(id_reporte,tratamiento,finalidad,motivo,fecha_programada,
                              naturaleza='SIMULADO',costo_estimado=None):
    if finalidad not in ('PREVENTIVO','CORRECTIVO') or naturaleza not in ('SIMULADO','OBSERVADO'):
        raise ValueError('Finalidad o naturaleza inválidas.')
    if len(str(motivo or '').strip()) < 20:
        raise ValueError('Justifica la intervención con al menos 20 caracteres.')
    if not str(tratamiento).strip(): raise ValueError('Indica el tratamiento previsto.')
    _validar_importe(costo_estimado, 'Costo estimado')
    tratamiento = str(tratamiento).strip()[:80]
    with transaccion() as con:
        c=con.cursor()
        tecnico=seleccionar_tecnico(c)
        fuente=_fuente_para_intervencion(c,naturaleza)
        c.execute('''SELECT id_bache FROM dbo.reporte WHERE id_reporte=? AND validacion=N'VALIDADO' ''',int(id_reporte))
        rr=c.fetchone()
        if not rr or not rr[0]: raise ValueError('Vincula el reporte con un daño verificado antes de programar.')
        id_bache=int(rr[0])
        _comprobar_mantenimiento_repetido(c, id_bache, finalidad, tratamiento, fecha_programada, naturaleza)
        c.execute('''INSERT dbo.mantenimiento(fecha_programada,tratamiento,estado,id_fuente,id_responsable,
                   finalidad,justificacion_finalidad)
                   OUTPUT inserted.id_mantenimiento VALUES(?,?,N'PLANIFICADO',?,?,?,?)''',
                  fecha_programada,str(tratamiento).strip()[:80],fuente,tecnico,finalidad,str(motivo).strip()[:600])
        id_m=int(c.fetchone()[0])
        c.execute('INSERT dbo.mantenimiento_bache(id_mantenimiento,id_bache,nota) VALUES(?,?,?)',
                  id_m,id_bache,'Registrado desde el prototipo Streamlit v3')
        if costo_estimado is not None and float(costo_estimado)>0:
            c.execute('''INSERT dbo.mantenimiento_costo(id_mantenimiento,naturaleza,monto_mxn,id_fuente,nota)
                         VALUES(?,N'ESTIMADO',?,?,N'Escenario de planeación')''',id_m,float(costo_estimado),fuente)
        return id_m

# Registro de ejecución, validaciones y datos de cierre.
def finalizar_mantenimiento(id_reporte,id_mantenimiento,fecha_ejecucion,resultado,
                              costo_real=None,id_material=None,cantidad_real=None):
    if len(str(resultado or '').strip()) < 20:
        raise ValueError('Describe el resultado de la intervención con al menos 20 caracteres.')
    _validar_importe(costo_real, 'Costo real')
    _validar_importe(cantidad_real, 'Cantidad de material')
    if cantidad_real is not None and float(cantidad_real)>0 and id_material is None:
        raise ValueError('Selecciona un material para registrar cantidad utilizada.')
    with transaccion() as con:
        c=con.cursor(); seleccionar_tecnico(c)
        c.execute('''SELECT m.estado,m.finalidad,m.id_fuente,mb.id_bache,f.tipo_fuente
                     FROM dbo.mantenimiento m JOIN dbo.mantenimiento_bache mb
                      ON mb.id_mantenimiento=m.id_mantenimiento
                     JOIN dbo.reporte r ON r.id_bache=mb.id_bache
                     JOIN dbo.fuente f ON f.id_fuente=m.id_fuente
                     WHERE m.id_mantenimiento=? AND r.id_reporte=?''',int(id_mantenimiento),int(id_reporte))
        row=c.fetchone()
        if not row: raise ValueError('Mantenimiento no asociado con ese reporte.')
        if row.estado!='PLANIFICADO': raise ValueError('Solo se pueden finalizar intervenciones planificadas.')
        c.execute('''UPDATE dbo.mantenimiento SET estado=N'EJECUTADO',fecha_ejecucion=?,
                     descripcion_resultado=? WHERE id_mantenimiento=? AND estado=N'PLANIFICADO' ''',
                  fecha_ejecucion,str(resultado).strip()[:800],int(id_mantenimiento))
        if c.rowcount != 1:
            raise ValueError('La intervención ya cambió de estado. Actualiza la consulta antes de continuar.')
        if costo_real is not None and float(costo_real)>0:
            c.execute('''INSERT dbo.mantenimiento_costo(id_mantenimiento,naturaleza,monto_mxn,id_fuente,nota)
                         VALUES(?,N'REAL',?,?,N'Costo registrado después de la intervención')''',
                      int(id_mantenimiento),float(costo_real),int(row.id_fuente))
        if cantidad_real is not None and float(cantidad_real)>0:
            c.execute('''INSERT dbo.cantidad_material(id_mantenimiento,id_bache,id_material,
                      naturaleza,cantidad,metodo_cantidad,id_fuente)
                      VALUES(?,?,?,N'REAL',?,N'Registro del personal encargado',?)''',
                      int(id_mantenimiento),int(row.id_bache),int(id_material),float(cantidad_real),int(row.id_fuente))
        # No cerrar un bache ciudadano a partir de pruebas simuladas.
        # Un mantenimiento preventivo tampoco cierra automáticamente un reporte de bache.
        if row.finalidad=='CORRECTIVO' and row.tipo_fuente!='SIMULACION':
            c.execute('EXEC dbo.sp_cerrar_reportes_por_mantenimiento @id_mantenimiento=?',int(id_mantenimiento))
            while c.nextset(): pass
        return {'estado':'EJECUTADO','cierre_publico':row.finalidad=='CORRECTIVO' and row.tipo_fuente!='SIMULACION'}

# Consultas y aprobación de evidencias según el tipo de registro.
def listar_fotos_tecnicas(id_mantenimiento):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT id_evidencia,archivo_sanitizado,revision_privacidad
                     FROM dbo.evidencia WHERE id_mantenimiento=? ORDER BY id_evidencia DESC''',int(id_mantenimiento))
        return filas(c)

def aprobar_foto_final(id_evidencia,id_mantenimiento):
    with transaccion() as con:
        c=con.cursor(); seleccionar_tecnico(c)
        c.execute('''UPDATE dbo.evidencia SET revision_privacidad=N'APROBADA'
                    WHERE id_evidencia=? AND id_mantenimiento=? AND revision_privacidad=N'PENDIENTE' ''',
                  int(id_evidencia),int(id_mantenimiento))
        if c.rowcount != 1: raise ValueError('Fotografía inexistente, ya aprobada o no relacionada.')
        return True

def listar_fotos_reporte(id_reporte):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT id_evidencia,archivo_sanitizado,revision_privacidad
                     FROM dbo.evidencia WHERE id_reporte=? ORDER BY id_evidencia DESC''',int(id_reporte))
        return filas(c)

def sugerencia_vialidad_del_reporte(id_reporte):
    with transaccion() as con:
        c=con.cursor()
        c.execute("""SELECT gr.vialidad_sugerida,gr.distancia_m,gr.confirmado_ciudadano
                     FROM dbo.georreferencia_reporte_v33 gr
                     WHERE gr.id_reporte=?""",int(id_reporte))
        row=c.fetchone()
        return dict(zip([x[0] for x in c.description],row)) if row else None

def listar_fotos_inspeccion(id_observacion):
    """Fotos del técnico: por defecto privadas hasta su revisión."""
    with transaccion() as con:
        c = con.cursor()
        c.execute('''SELECT e.id_evidencia,e.archivo_sanitizado,e.revision_privacidad
                     FROM dbo.evidencia AS e
                     WHERE e.id_observacion=? ORDER BY e.id_evidencia DESC''', int(id_observacion))
        return filas(c)

def aprobar_foto_inspeccion(id_evidencia,id_observacion):
    """Autoriza la foto técnica inicial solo si inspección observada y validada."""
    with transaccion() as con:
        c = con.cursor()
        seleccionar_tecnico(c)
        c.execute('''UPDATE e SET revision_privacidad=N'APROBADA'
            FROM dbo.evidencia AS e JOIN dbo.observacion AS o
                 ON o.id_observacion=e.id_observacion
            JOIN dbo.fuente AS fo ON fo.id_fuente=o.id_fuente
            WHERE e.id_evidencia=? AND e.id_observacion=?
              AND e.revision_privacidad=N'PENDIENTE'
              AND o.naturaleza=N'OBSERVADO' AND o.validacion=N'VALIDADO'
              AND fo.tipo_fuente<>N'SIMULACION' ''', int(id_evidencia),int(id_observacion))
        if c.rowcount != 1:
            raise ValueError('La evidencia no es válida para publicación o ya fue revisada.')
    return True

# Flujo de inspección guiada con los datos del formulario técnico.
def registrar_inspeccion_guiada(id_reporte,pavimento,deterioro,intervencion,severidad,
                                  criterio,naturaleza,nota,*,medidas=None,puntos=None,
                                  nivel_prioridad=None,criterio_prioridad=None,profundidad_confirmada=False):
    """Guardar inspección, medidas, integral y prioridad en una sola transacción.

    No se calculan secciones a partir de largo/ancho: son mediciones independientes.
    SIMULADO queda explícitamente marcado y no equivale a evidencia de campo.
    """
    from bacheo.tecnico.tecnico_logica import validar_criterio as validar
    if naturaleza not in ('SIMULADO','OBSERVADO'):
        raise ValueError('Procedencia de inspección inválida.')
    criterio=validar(criterio)
    if len(criterio)>600:
        raise ValueError('La justificación de severidad no puede superar 600 caracteres.')
    if (nivel_prioridad is None)!=(criterio_prioridad is None):
        raise ValueError('Para asignar prioridad deben proporcionarse nivel y criterios.')
    if nivel_prioridad is not None:
        if nivel_prioridad not in ('BAJA','MEDIA','ALTA'):
            raise ValueError('Prioridad inválida.')
        criterio_prioridad=validar(criterio_prioridad)
    vals=None
    metodo=None
    if medidas is not None:
        if len(medidas)!=6:
            raise ValueError('Las medidas no están completas.')
        largo,ancho,prof_media,prof_max,area,metodo=medidas
        vals=[float(largo),float(ancho),float(prof_media),float(prof_max),float(area)]
        if not (0<vals[0]<=9999 and 0<vals[1]<=9999 and 0<vals[3]<=10 and
                0<=vals[2]<=vals[3] and 0<vals[4]<=999999):
            raise ValueError('Revisa largo, ancho, profundidad y área.')
        revisar_profundidad(vals[3], profundidad_confirmada)
        metodo=str(metodo or '').strip()
        if not 5<=len(metodo)<=120:
            raise ValueError('Indica el método de medición (5 a 120 caracteres).')
    volumen=None
    if puntos is not None:
        if vals is None:
            raise ValueError('Registra las medidas antes de añadir secciones.')
        volumen=volumen_secciones(puntos)
        if volumen>99999999:
            raise ValueError('Volumen fuera de rango.')
    with transaccion() as con:
        c=con.cursor()
        tecnico=seleccionar_tecnico(c)
        fuente=seleccionar_fuente(c)
        c.execute("SELECT id_bache FROM dbo.reporte WHERE id_reporte=? AND validacion=N'VALIDADO'",int(id_reporte))
        r=c.fetchone()
        if not r or r[0] is None:
            raise ValueError('Vincula primero el reporte con un bache.')
        id_bache=int(r[0])
        c.execute("""INSERT dbo.observacion(id_bache,id_fuente,id_usuario,estado,tipo_pavimento,
                    tipo_deterioro,tipo_intervencion,naturaleza,validacion,nota_tecnica,
                    severidad_tecnica,criterio_severidad)
                    OUTPUT inserted.id_observacion VALUES(?,?,?,N'ABIERTO',?,?,?,?,N'VALIDADO',?,?,?)""",
                  id_bache,fuente,tecnico,pavimento,deterioro,intervencion,naturaleza,
                  (nota or '')[:800],severidad,criterio)
        obs=int(c.fetchone()[0])
        if naturaleza=='OBSERVADO':
            c.execute("EXEC sys.sp_set_session_context @key=N'id_usuario',@value=?",tecnico)
            c.execute("UPDATE dbo.reporte SET estado_atencion=N'INSPECCIONADO' WHERE id_reporte=? AND estado_atencion IN (N'RECIBIDO',N'EN_REVISION')",int(id_reporte))
        if vals is not None:
            c.execute('''UPDATE dbo.observacion SET largo_m=?,ancho_m=?,prof_media_m=?,prof_max_m=?,
                      area_m2=?,metodo_medicion=? WHERE id_observacion=?''',*vals,metodo,obs)
        volumen_guardado=None
        if puntos is not None:
            for x,a in puntos:
                c.execute('''INSERT dbo.seccion_medida(id_observacion,posicion_m,area_m2,naturaleza)
                             VALUES(?,?,?,?)''',obs,x,a,naturaleza)
            c.execute('''EXEC dbo.sp_calcular_volumen_secciones
                         @id_observacion=?,@volumen_tecnico_m3=?,@nota=?''',
                      obs,None,'Integración automática a partir de las secciones medidas')
            while c.description is None:
                if not c.nextset():
                    raise RuntimeError('SQL Server no devolvió el cálculo integral.')
            fila=c.fetchone()
            if fila is None:
                raise RuntimeError('SQL Server no devolvió resultados del cálculo.')
            volumen_guardado=float(fila.volumen_automatico_m3)
            # Limpiar posibles resultados adicionales del SP antes de otro comando.
            while c.nextset():
                pass
        id_eval=None
        if nivel_prioridad is not None:
            c.execute('''EXEC dbo.sp_registrar_prioridad @id_reporte=?,@id_usuario=?,@id_fuente=?,
                       @etapa=?,@nivel=?,@criterio=?,@naturaleza=?,@id_observacion=?,@validacion=N'VALIDADO' ''',
                      int(id_reporte),tecnico,fuente,'TECNICA',nivel_prioridad,
                      criterio_prioridad,naturaleza,obs)
            while c.description is None:
                if not c.nextset():
                    raise RuntimeError('SQL Server no devolvió el ID de prioridad.')
            f=c.fetchone()
            if f is None:
                raise RuntimeError('SQL Server no devolvió la evaluación.')
            id_eval=int(f.id_evaluacion)
        return {'id_observacion':obs,'volumen_integral_m3':volumen_guardado,
                'id_evaluacion':id_eval}