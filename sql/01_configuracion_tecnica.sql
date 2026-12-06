/* Etapa 2: ejecutar una vez en SSMS. Ajusta USE a la BD que ya probaste.
   NO elimina datos. Registra identificador interno de laboratorio y fuente técnica.
*/
USE [BacheoChalco];
GO
IF OBJECT_ID(N'dbo.usuario_interno',N'U') IS NULL OR OBJECT_ID(N'dbo.evaluacion_prioridad',N'U') IS NULL
    THROW 60101,N'La base no tiene la migración V3.1 o las tablas originales.',1;
GO
IF NOT EXISTS(SELECT 1 FROM dbo.usuario_interno WHERE nombre_visible=N'Equipo académico Bacheo Inteligente - técnico local')
    INSERT dbo.usuario_interno(nombre_visible,rol,activo)
    VALUES(N'Equipo académico Bacheo Inteligente - técnico local',N'TECNICO',1);
IF NOT EXISTS(SELECT 1 FROM dbo.fuente
              WHERE nombre=N'Bacheo Inteligente - inspeccion tecnica' AND tipo_fuente=N'INSPECCION')
    INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
    VALUES(N'Bacheo Inteligente - inspeccion tecnica',
           N'Prototipo universitario',
           N'Inspecciones académicas; los datos ficticios deben marcarse SIMULADO',N'INSPECCION');
SELECT id_usuario,nombre_visible,rol,activo FROM dbo.usuario_interno
WHERE nombre_visible=N'Equipo académico Bacheo Inteligente - técnico local';
SELECT id_fuente,nombre,tipo_fuente FROM dbo.fuente
WHERE nombre=N'Bacheo Inteligente - inspeccion tecnica';
GO
/* Corrige V2: vincular un daño es EN_REVISION, no equivale a estar INSPECCIONADO.
   INSPECCIONADO requiere registro de una inspección real en el panel.
   Evita cambiar la asociación de un reporte ya vinculado.
*/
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
PRINT N'Configuración técnica preparada. Copia el id_usuario a TECH_USER_ID en .env.';
