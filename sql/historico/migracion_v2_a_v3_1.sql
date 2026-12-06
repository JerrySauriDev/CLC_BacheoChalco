/* BACHEO INTELIGENTE V3.1 | MIGRACION NO DESTRUCTIVA SOBRE BacheoChalco_V2
   Ejecutar UNA VEZ, despues de respaldar la BD, en SSMS sobre una copia de pruebas.
   Las sentencias IF hacen que la estructura pueda revisarse/re-ejecutarse sin duplicar columnas.
   NO carga datos reales, NO modifica reportes existentes, NO asigna semaforos inventados.
   SQL Server 2017 o posterior. Las separaciones GO son necesarias en SSMS.
*/
-- IMPORTANTE: cambia el nombre de USE por tu BD real si difiere (p. ej. BacheoChalco).
USE BacheoChalco_V2;
GO
SET XACT_ABORT ON;
GO
IF OBJECT_ID(N'dbo.reporte',N'U') IS NULL
 OR OBJECT_ID(N'dbo.observacion',N'U') IS NULL
 OR OBJECT_ID(N'dbo.mantenimiento',N'U') IS NULL
 THROW 53100,N'La base activa no contiene las tablas principales del modelo V2. Verifica USE.',1;
GO
/* 1) Severidad TECNICA: no se deduce del largo ni equivale a tipo de bacheo. */
IF COL_LENGTH(N'dbo.observacion',N'severidad_tecnica') IS NULL
    ALTER TABLE dbo.observacion ADD severidad_tecnica NVARCHAR(12) NULL;
IF COL_LENGTH(N'dbo.observacion',N'criterio_severidad') IS NULL
    ALTER TABLE dbo.observacion ADD criterio_severidad NVARCHAR(600) NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name=N'CK_obs_severidad_v31')
    ALTER TABLE dbo.observacion ADD CONSTRAINT CK_obs_severidad_v31
       CHECK (severidad_tecnica IS NULL OR severidad_tecnica IN (N'BAJA',N'MEDIA',N'ALTA'));
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name=N'CK_obs_criterio_v31')
    ALTER TABLE dbo.observacion ADD CONSTRAINT CK_obs_criterio_v31
       CHECK (severidad_tecnica IS NULL OR NULLIF(LTRIM(RTRIM(criterio_severidad)),N'') IS NOT NULL);
GO
/* 2) FINALIDAD del mantenimiento: distinta al tratamiento superficial/profundo.
   NULL en filas V2 = PENDIENTE DE CLASIFICACION; no reescribir su significado. */
IF COL_LENGTH(N'dbo.mantenimiento',N'finalidad') IS NULL
    ALTER TABLE dbo.mantenimiento ADD finalidad NVARCHAR(12) NULL;
IF COL_LENGTH(N'dbo.mantenimiento',N'justificacion_finalidad') IS NULL
    ALTER TABLE dbo.mantenimiento ADD justificacion_finalidad NVARCHAR(600) NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name=N'CK_mant_finalidad_v31')
    ALTER TABLE dbo.mantenimiento ADD CONSTRAINT CK_mant_finalidad_v31
       CHECK (finalidad IS NULL OR finalidad IN (N'PREVENTIVO',N'CORRECTIVO'));
GO
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE name=N'CK_mant_motivo_v31')
    ALTER TABLE dbo.mantenimiento ADD CONSTRAINT CK_mant_motivo_v31
       CHECK (finalidad IS NULL OR NULLIF(LTRIM(RTRIM(justificacion_finalidad)),N'') IS NOT NULL);
GO
/* 3) PRIORIDAD HISTORICA: no es severidad ni nivel de accidente.
   La ausencia de evaluacion publica = PENDIENTE; niveles no tienen umbrales arbitrarios.
   Etapas: PRELIMINAR/TECNICA. Solo se PUBLICA lo validado y no simulado. */
IF OBJECT_ID(N'dbo.evaluacion_prioridad',N'U') IS NULL
BEGIN
    CREATE TABLE dbo.evaluacion_prioridad (
      id_evaluacion BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_evaluacion_prioridad PRIMARY KEY,
      id_reporte INT NOT NULL,
      id_observacion INT NULL,
      id_usuario INT NOT NULL,
      id_fuente INT NOT NULL,
      fecha_evaluacion DATETIME2(0) NOT NULL CONSTRAINT DF_evaluacion_fecha DEFAULT SYSDATETIME(),
      etapa NVARCHAR(12) NOT NULL,
      nivel NVARCHAR(6) NOT NULL,
      criterio NVARCHAR(800) NOT NULL,
      naturaleza NVARCHAR(12) NOT NULL,
      validacion NVARCHAR(10) NOT NULL CONSTRAINT DF_evaluacion_val DEFAULT N'PENDIENTE',
      CONSTRAINT FK_eval_reporte FOREIGN KEY(id_reporte) REFERENCES dbo.reporte(id_reporte),
      CONSTRAINT FK_eval_observacion FOREIGN KEY(id_observacion) REFERENCES dbo.observacion(id_observacion),
      CONSTRAINT FK_eval_usuario FOREIGN KEY(id_usuario) REFERENCES dbo.usuario_interno(id_usuario),
      CONSTRAINT FK_eval_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
      CONSTRAINT CK_eval_etapa CHECK(etapa IN(N'PRELIMINAR',N'TECNICA')),
      CONSTRAINT CK_eval_nivel CHECK(nivel IN(N'BAJA',N'MEDIA',N'ALTA')),
      CONSTRAINT CK_eval_naturaleza CHECK(naturaleza IN(N'OBSERVADO',N'ESTIMADO',N'SIMULADO')),
      CONSTRAINT CK_eval_validacion CHECK(validacion IN(N'PENDIENTE',N'VALIDADO',N'RECHAZADO')),
      CONSTRAINT CK_eval_criterio CHECK(NULLIF(LTRIM(RTRIM(criterio)),N'') IS NOT NULL),
      CONSTRAINT CK_eval_obs_etapa CHECK(etapa=N'TECNICA' OR id_observacion IS NULL)
    );
END;
GO
IF NOT EXISTS(SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.evaluacion_prioridad') AND name=N'IX_eval_reporte_fecha')
    CREATE INDEX IX_eval_reporte_fecha ON dbo.evaluacion_prioridad(id_reporte,fecha_evaluacion DESC,id_evaluacion DESC);
GO
/* 4) PROCEDIMIENTO: evaluacion manual documentada; algoritmo ponderado aun no implantado.
   Para TECNICA real, exige observacion VALIDADA del mismo bache y no simulada.
   Para evaluaciones SIMULADAS, permite demostrar el flujo sin contaminar la vista publica. */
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
/* 5) Clasificar la finalidad de una intervencion concreta: conservar tratamiento y costos. */
CREATE OR ALTER PROCEDURE dbo.sp_clasificar_mantenimiento
 @id_mantenimiento INT,@finalidad NVARCHAR(12),@justificacion NVARCHAR(600)
AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 IF @finalidad NOT IN(N'PREVENTIVO',N'CORRECTIVO') OR NULLIF(LTRIM(RTRIM(@justificacion)),N'') IS NULL
     THROW 53120,N'Finalidad y justificacion obligatorias.',1;
 UPDATE dbo.mantenimiento SET finalidad=@finalidad, justificacion_finalidad=@justificacion
 WHERE id_mantenimiento=@id_mantenimiento;
 IF @@ROWCOUNT=0 THROW 53121,N'Intervencion inexistente.',1;
 SELECT id_mantenimiento,tratamiento,finalidad,justificacion_finalidad,estado FROM dbo.mantenimiento
 WHERE id_mantenimiento=@id_mantenimiento;
END;
GO
/* 6) Cierre integral: una reparacion EJECUTADA y asociada puede cerrar los reportes.
   Se conserva trazabilidad por el trigger existente tr_reporte_historial.
   El procedimiento no permite usar una reparacion de otro bache. */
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
/* 7) Vista PUBLICA: reportes NO SIMULADOS, prioridad validada y no simulada;
   severidad solo desde observacion validada no simulada;
   tratamiento solo tras EJECUCION. Sin dimensiones, costos ni datos personales. */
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
/* 8) Consulta TECNICA: historial, no publicable; permite auditar cambio de prioridad. */
CREATE OR ALTER VIEW dbo.v_historial_prioridades_v31 AS
SELECT ep.id_evaluacion,ep.id_reporte,r.folio,ep.fecha_evaluacion,ep.etapa,ep.nivel,
 ep.criterio,ep.naturaleza,ep.validacion,ep.id_usuario,ep.id_observacion
FROM dbo.evaluacion_prioridad ep JOIN dbo.reporte r ON r.id_reporte=ep.id_reporte;
GO
PRINT N'V3.1 instalada: severidad tecnica, prioridad historica, finalidad de mantenimiento, vista publica y procedimientos.';
GO
