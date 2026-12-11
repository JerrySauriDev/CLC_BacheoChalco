# Lectura del orden de atención sobre la base operativa.

from .priorizacion import ordenar_atencion
from .resumen_sql import _filas

# Un daño vinculado se cuenta una sola vez; un reporte sin vínculo se revisa por separado.
# La evaluación debe ser observada, validada y corresponder a la última inspección
# no simulada del mismo daño. Una inspección posterior obliga a revisar la prioridad.
SQL_PRIORIZACION = '''WITH activos AS (
    SELECT r.id_reporte, r.id_bache, r.folio_clc, r.fecha_recepcion,
           r.validacion, r.ubicacion_referencia, r.latitud_reportada, r.longitud_reportada,
           ROW_NUMBER() OVER (
               PARTITION BY r.id_bache, CASE WHEN r.id_bache IS NULL THEN r.id_reporte ELSE 0 END
               ORDER BY r.fecha_recepcion, r.id_reporte
           ) AS fila,
           COUNT(*) OVER (
               PARTITION BY r.id_bache, CASE WHEN r.id_bache IS NULL THEN r.id_reporte ELSE 0 END
           ) AS reportes
    FROM dbo.reporte r JOIN dbo.fuente f ON f.id_fuente=r.id_fuente
    WHERE r.validacion<>N'RECHAZADO' AND f.tipo_fuente<>N'SIMULACION'
      AND r.estado_atencion NOT IN (N'FINALIZADO',N'DESCARTADO')
)
SELECT a.folio_clc AS folio, a.fecha_recepcion AS fecha, a.reportes,
       a.id_bache, b.estado_fisico, a.ubicacion_referencia,
       COALESCE(b.latitud, a.latitud_reportada) AS latitud,
       COALESCE(b.longitud, a.longitud_reportada) AS longitud,
       COALESCE(v.nombre, a.ubicacion_referencia, N'Sin vialidad confirmada') AS vialidad,
       o.id_observacion, o.naturaleza AS naturaleza_obs, o.validacion AS validacion_obs,
       o.estado AS estado_obs,
       e.id_observacion AS observacion_evaluada, e.nivel, e.criterio,
       e.validacion AS validacion_eval, e.naturaleza AS naturaleza_eval,
       e.folio_evaluado,
       CASE WHEN EXISTS (
           SELECT 1 FROM dbo.mantenimiento_bache mb
           JOIN dbo.mantenimiento m ON m.id_mantenimiento=mb.id_mantenimiento
           JOIN dbo.fuente fm ON fm.id_fuente=m.id_fuente
           WHERE mb.id_bache=a.id_bache AND m.estado IN (N'PLANIFICADO',N'EN_PROCESO')
             AND fm.tipo_fuente<>N'SIMULACION'
       ) THEN 1 ELSE 0 END AS programada
FROM activos a
LEFT JOIN dbo.bache b ON b.id_bache=a.id_bache
LEFT JOIN dbo.tramo t ON t.id_tramo=b.id_tramo
LEFT JOIN dbo.vialidad v ON v.id_vialidad=t.id_vialidad
OUTER APPLY (
    SELECT TOP (1) ob.id_observacion, ob.naturaleza, ob.validacion, ob.estado
    FROM dbo.observacion ob JOIN dbo.fuente fo ON fo.id_fuente=ob.id_fuente
    WHERE ob.id_bache=a.id_bache AND ob.naturaleza<>N'SIMULADO'
      AND fo.tipo_fuente<>N'SIMULACION'
    ORDER BY ob.fecha_hora DESC, ob.id_observacion DESC
) o
OUTER APPLY (
    SELECT TOP (1) ep.id_observacion, ep.nivel, ep.criterio, ep.validacion,
           ep.naturaleza, ar.folio_clc AS folio_evaluado
    FROM activos ar JOIN dbo.evaluacion_prioridad ep ON ep.id_reporte=ar.id_reporte
    JOIN dbo.fuente fe ON fe.id_fuente=ep.id_fuente
    WHERE ar.id_bache=a.id_bache AND ar.validacion=N'VALIDADO'
      AND ep.etapa=N'TECNICA' AND ep.naturaleza<>N'SIMULADO'
      AND fe.tipo_fuente<>N'SIMULACION'
    ORDER BY ep.fecha_evaluacion DESC, ep.id_evaluacion DESC
) e
WHERE a.fila=1'''


# Comprobación de la evidencia antes de sugerir una atención.
def preparar_filas(registros):
    filas = []
    for registro in registros:
        fila = dict(registro)
        fila['prioridad'] = 'PENDIENTE'
        if fila['id_bache'] is None:
            motivo = 'Vincular y verificar el daño'
        elif fila['estado_fisico'] not in ('ABIERTO', 'REABIERTO'):
            motivo = 'Revisar el estado físico del daño'
        elif (fila['id_observacion'] is None or fila['naturaleza_obs'] != 'OBSERVADO'
              or fila['validacion_obs'] != 'VALIDADO' or fila['estado_obs'] not in ('ABIERTO', 'REABIERTO')):
            motivo = 'Requiere inspección observada y validada'
        elif (fila['observacion_evaluada'] != fila['id_observacion']
              or fila['validacion_eval'] != 'VALIDADO' or fila['naturaleza_eval'] != 'OBSERVADO'
              or fila['nivel'] not in ('ALTA', 'MEDIA', 'BAJA') or not str(fila['criterio'] or '').strip()):
            motivo = 'Requiere prioridad técnica vigente y justificada'
        else:
            fila['prioridad'] = fila['nivel']
            motivo = 'Evaluación técnica vigente'
        fila['motivo'] = motivo
        if fila['prioridad'] == 'PENDIENTE':
            fila['criterio'] = ''
        filas.append(fila)
    return ordenar_atencion(filas)


# Lectura consistente de los datos sin modificar la base operativa.
def cargar_priorizacion():
    from .db import transaccion
    with transaccion() as con:
        cursor = con.cursor()
        cursor.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
        registros = _filas(cursor, SQL_PRIORIZACION)
    return preparar_filas(registros)
