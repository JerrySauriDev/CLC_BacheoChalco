-- Operaciones y consultas que utiliza la aplicación CLC.
USE [BacheoChalco];
GO
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
-- Registra el estado inicial y los cambios de cada reporte.
CREATE OR ALTER TRIGGER dbo.tr_reporte_historial ON dbo.reporte
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO dbo.historial_reporte(id_reporte, estado_anterior, estado_nuevo, id_usuario)
    SELECT i.id_reporte, d.estado_atencion, i.estado_atencion,
           TRY_CONVERT(INT, SESSION_CONTEXT(N'id_usuario'))
    FROM inserted AS i
    LEFT JOIN deleted AS d ON d.id_reporte = i.id_reporte
    WHERE d.id_reporte IS NULL OR d.estado_atencion <> i.estado_atencion;
END;
GO

-- Registra el reporte ciudadano y devuelve su folio CLC.
CREATE OR ALTER PROCEDURE dbo.sp_registrar_reporte
    @id_fuente INT,
    @canal NVARCHAR(25),
    @descripcion NVARCHAR(1000) = NULL,
    @latitud DECIMAL(9,6) = NULL,
    @longitud DECIMAL(9,6) = NULL,
    @ubicacion NVARCHAR(300) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    INSERT dbo.reporte(id_fuente,canal,descripcion,latitud_reportada,longitud_reportada,ubicacion_referencia)
    VALUES(@id_fuente,@canal,@descripcion,@latitud,@longitud,@ubicacion);
    SELECT id_reporte,folio,estado_atencion FROM dbo.reporte WHERE id_reporte=CONVERT(INT,SCOPE_IDENTITY());
END;
GO

-- Relaciona un reporte con un bache confirmado.
CREATE OR ALTER PROCEDURE dbo.sp_vincular_reporte_bache
    @id_reporte INT,@id_bache INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF NOT EXISTS(SELECT 1 FROM dbo.bache WHERE id_bache=@id_bache)
        THROW 60102,N'El bache no existe.',1;
    IF NOT EXISTS(SELECT 1 FROM dbo.reporte WHERE id_reporte=@id_reporte
                  AND validacion<>N'RECHAZADO' AND id_bache IS NULL)
        THROW 60103,N'Reporte inexistente, rechazado o ya vinculado.',1;
    UPDATE dbo.reporte
       SET id_bache=@id_bache,
           validacion=N'VALIDADO',
           estado_atencion=CASE WHEN estado_atencion IN (N'RECIBIDO',N'EN_REVISION')
                               THEN N'EN_REVISION' ELSE estado_atencion END
    WHERE id_reporte=@id_reporte AND id_bache IS NULL;
END;
GO

-- Calcula el volumen por promedio de áreas extremas.
CREATE OR ALTER PROCEDURE dbo.sp_calcular_volumen_secciones
    @id_observacion INT,
    @volumen_tecnico_m3 DECIMAL(14,6) = NULL,
    @nota NVARCHAR(500) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @n INT,@tipos INT,@vol DECIMAL(14,6),@naturaleza NVARCHAR(20),@diferencia DECIMAL(12,4);
    BEGIN TRANSACTION;
    IF NOT EXISTS(SELECT 1 FROM dbo.observacion WHERE id_observacion=@id_observacion AND validacion<>N'RECHAZADO')
        THROW 51010,N'Inspección inexistente o rechazada.',1;
    SELECT @n=COUNT(*), @tipos=COUNT(DISTINCT naturaleza), @naturaleza=MIN(naturaleza)
    FROM dbo.seccion_medida WITH (UPDLOCK,HOLDLOCK) WHERE id_observacion=@id_observacion;
    IF @n<2 OR @tipos<>1
        THROW 51011,N'Se requieren al menos dos secciones de la misma naturaleza.',1;
    ;WITH medidas AS (
        SELECT posicion_m,area_m2,
               LAG(posicion_m) OVER(ORDER BY posicion_m) AS posicion_anterior,
               LAG(area_m2) OVER(ORDER BY posicion_m) AS area_anterior
        FROM dbo.seccion_medida WHERE id_observacion=@id_observacion
    )
    SELECT @vol=CONVERT(DECIMAL(14,6),SUM((area_m2+area_anterior)/2*(posicion_m-posicion_anterior)))
    FROM medidas WHERE posicion_anterior IS NOT NULL;
    SET @diferencia=CASE WHEN @volumen_tecnico_m3 IS NULL THEN NULL
                  ELSE CONVERT(DECIMAL(12,4),ABS(@vol-@volumen_tecnico_m3)*100/@volumen_tecnico_m3) END;
    INSERT dbo.calculo_volumen(id_observacion,metodo,volumen_automatico_m3,
                              volumen_tecnico_m3,diferencia_pct,naturaleza,nota)
    VALUES(@id_observacion,N'PROMEDIO_AREAS_EXTREMAS',@vol,@volumen_tecnico_m3,@diferencia,@naturaleza,@nota);
    COMMIT TRANSACTION;
    SELECT id_calculo,id_observacion,metodo,volumen_automatico_m3,
           volumen_tecnico_m3,diferencia_pct,naturaleza
    FROM dbo.calculo_volumen WHERE id_calculo=CONVERT(INT,SCOPE_IDENTITY());
END;
GO

-- Registra la prioridad técnica y su justificación.
CREATE OR ALTER PROCEDURE dbo.sp_registrar_prioridad
 @id_reporte INT,
 @id_usuario INT,
 @id_fuente INT,
 @etapa NVARCHAR(12),
 @nivel NVARCHAR(6),
 @criterio NVARCHAR(800),
 @naturaleza NVARCHAR(12),
 @id_observacion INT=NULL,
 @validacion NVARCHAR(10)=N'PENDIENTE'
AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 IF NOT EXISTS(SELECT 1 FROM dbo.reporte WHERE id_reporte=@id_reporte AND validacion<>N'RECHAZADO')
    THROW 53101,N'Reporte inexistente o rechazado.',1;
 IF NOT EXISTS(SELECT 1 FROM dbo.usuario_interno WHERE id_usuario=@id_usuario AND activo=1)
    THROW 53102,N'Evaluador inexistente o inactivo.',1;
 IF @etapa NOT IN(N'PRELIMINAR',N'TECNICA') OR @nivel NOT IN(N'BAJA',N'MEDIA',N'ALTA')
    THROW 53103,N'Etapa o nivel incorrecto.',1;
 IF @naturaleza NOT IN(N'OBSERVADO',N'ESTIMADO',N'SIMULADO') OR @validacion NOT IN(N'PENDIENTE',N'VALIDADO',N'RECHAZADO')
    THROW 53104,N'Naturaleza o validacion incorrecta.',1;
 IF NULLIF(LTRIM(RTRIM(@criterio)),N'') IS NULL
    THROW 53105,N'Debe justificarse el nivel asignado.',1;
 IF @etapa=N'PRELIMINAR' AND @id_observacion IS NOT NULL
    THROW 53106,N'La evaluacion preliminar no requiere observacion tecnica.',1;
 IF @etapa=N'TECNICA'
 BEGIN
    IF @id_observacion IS NULL OR NOT EXISTS(
      SELECT 1 FROM dbo.observacion o JOIN dbo.reporte r ON r.id_reporte=@id_reporte
      WHERE o.id_observacion=@id_observacion AND o.id_bache=r.id_bache
       AND (@naturaleza=N'SIMULADO' OR (o.validacion=N'VALIDADO' AND o.naturaleza<>N'SIMULADO')))
       THROW 53107,N'Evaluacion tecnica sin inspeccion compatible y validada.',1;
 END;
 INSERT dbo.evaluacion_prioridad(id_reporte,id_observacion,id_usuario,id_fuente,etapa,nivel,criterio,naturaleza,validacion)
 VALUES(@id_reporte,@id_observacion,@id_usuario,@id_fuente,@etapa,@nivel,@criterio,@naturaleza,@validacion);
 SELECT id_evaluacion,id_reporte,etapa,nivel,validacion,naturaleza
 FROM dbo.evaluacion_prioridad WHERE id_evaluacion=CONVERT(BIGINT,SCOPE_IDENTITY());
END;
GO

-- Cierra reportes después de una reparación correctiva ejecutada.
CREATE OR ALTER PROCEDURE dbo.sp_cerrar_reportes_por_mantenimiento
 @id_mantenimiento INT
AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 BEGIN TRY
  BEGIN TRANSACTION;
  IF NOT EXISTS(SELECT 1 FROM dbo.mantenimiento WHERE id_mantenimiento=@id_mantenimiento
       AND estado=N'EJECUTADO' AND fecha_ejecucion IS NOT NULL
       AND finalidad=N'CORRECTIVO' AND NULLIF(LTRIM(RTRIM(descripcion_resultado)),N'') IS NOT NULL)
       THROW 53130,N'Para cerrar reportes se requiere reparacion correctiva ejecutada, fechada y documentada.',1;
  IF NOT EXISTS(SELECT 1 FROM dbo.mantenimiento_bache WHERE id_mantenimiento=@id_mantenimiento)
       THROW 53131,N'La intervencion no tiene baches asociados.',1;
  UPDATE b SET estado_fisico=N'REPARADO' FROM dbo.bache b
    INNER JOIN dbo.mantenimiento_bache mb ON mb.id_bache=b.id_bache
    WHERE mb.id_mantenimiento=@id_mantenimiento AND b.estado_fisico<>N'REPARADO';
  UPDATE r SET estado_atencion=N'FINALIZADO'
    FROM dbo.reporte r JOIN dbo.mantenimiento_bache mb ON mb.id_bache=r.id_bache
    WHERE mb.id_mantenimiento=@id_mantenimiento
     AND r.validacion=N'VALIDADO'
     AND r.estado_atencion NOT IN(N'FINALIZADO',N'DESCARTADO');
  COMMIT TRANSACTION;
  SELECT id_mantenimiento,estado,fecha_ejecucion,finalidad FROM dbo.mantenimiento
  WHERE id_mantenimiento=@id_mantenimiento;
 END TRY
 BEGIN CATCH
  IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
  THROW;
 END CATCH;
END;
GO

-- Consulta pública sin información simulada ni datos personales.
CREATE OR ALTER VIEW dbo.v_seguimiento_ciudadano_v31 AS
SELECT r.folio,r.fecha_recepcion,r.estado_atencion,
       COALESCE(p.nivel,N'PENDIENTE') AS prioridad_semaforo,
       p.etapa AS etapa_prioridad,
       o.severidad_tecnica,
       CASE WHEN m.id_mantenimiento IS NULL THEN NULL ELSE m.finalidad END AS finalidad_mantenimiento,
       CASE WHEN m.id_mantenimiento IS NULL THEN NULL ELSE m.tratamiento END AS tratamiento_ejecutado,
       m.fecha_ejecucion AS fecha_reparacion
FROM dbo.reporte r
JOIN dbo.fuente f ON f.id_fuente=r.id_fuente
OUTER APPLY (
  SELECT TOP(1) ep.nivel,ep.etapa
  FROM dbo.evaluacion_prioridad ep
  JOIN dbo.fuente fe ON fe.id_fuente=ep.id_fuente
  WHERE ep.id_reporte=r.id_reporte AND ep.validacion=N'VALIDADO'
    AND ep.naturaleza<>N'SIMULADO' AND fe.tipo_fuente<>N'SIMULACION'
  ORDER BY ep.fecha_evaluacion DESC,ep.id_evaluacion DESC
) p
OUTER APPLY (
  SELECT TOP(1) ob.severidad_tecnica
  FROM dbo.observacion ob
  JOIN dbo.fuente fo ON fo.id_fuente=ob.id_fuente
  WHERE ob.id_bache=r.id_bache AND ob.validacion=N'VALIDADO'
    AND ob.naturaleza<>N'SIMULADO' AND fo.tipo_fuente<>N'SIMULACION'
  ORDER BY ob.fecha_hora DESC,ob.id_observacion DESC
) o
OUTER APPLY (
  SELECT TOP(1) mi.id_mantenimiento,mi.finalidad,mi.tratamiento,mi.fecha_ejecucion
  FROM dbo.mantenimiento_bache mb JOIN dbo.mantenimiento mi ON mi.id_mantenimiento=mb.id_mantenimiento
  JOIN dbo.fuente fm ON fm.id_fuente=mi.id_fuente
  WHERE mb.id_bache=r.id_bache AND mi.estado=N'EJECUTADO'
   AND mi.fecha_ejecucion IS NOT NULL AND fm.tipo_fuente<>N'SIMULACION'
  ORDER BY mi.fecha_ejecucion DESC,mi.id_mantenimiento DESC
) m
WHERE r.validacion<>N'RECHAZADO' AND f.tipo_fuente<>N'SIMULACION';
GO

-- Consulta técnica del historial de prioridades.
CREATE OR ALTER VIEW dbo.v_historial_prioridades_v31 AS
SELECT ep.id_evaluacion,ep.id_reporte,r.folio,ep.fecha_evaluacion,ep.etapa,ep.nivel,
 ep.criterio,ep.naturaleza,ep.validacion,ep.id_usuario,ep.id_observacion
FROM dbo.evaluacion_prioridad ep JOIN dbo.reporte r ON r.id_reporte=ep.id_reporte;
GO
