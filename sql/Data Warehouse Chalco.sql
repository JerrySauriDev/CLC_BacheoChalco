-- Crea el almacén de datos: dimensiones, hechos, vistas de extracción y bitácora.
-- Requiere la base operativa. La carga de datos se realiza mediante SSIS.
USE master;
GO
IF DB_ID(N'BacheoChalco') IS NULL
    THROW 51000,N'No existe BacheoChalco en esta instancia.',1;
IF DB_ID(N'DW_BacheoChalco') IS NULL
    EXEC(N'CREATE DATABASE [DW_BacheoChalco]');
GO
USE [DW_BacheoChalco];
GO
IF DB_NAME() <> N'DW_BacheoChalco'
    THROW 51001,N'Base incorrecta. No se ejecutara el DDL.',1;
SET XACT_ABORT ON;
BEGIN TRY
 BEGIN TRANSACTION;
 IF OBJECT_ID(N'dbo.DimFecha',N'U') IS NULL
    CREATE TABLE dbo.DimFecha (
        FechaKey INT NOT NULL PRIMARY KEY,
        Fecha DATE NOT NULL UNIQUE,
        Anio SMALLINT NOT NULL,
        Trimestre TINYINT NOT NULL,
        Mes TINYINT NOT NULL,
        Dia TINYINT NOT NULL);
 IF OBJECT_ID(N'dbo.DimFuente',N'U') IS NULL
    CREATE TABLE dbo.DimFuente (
        FuenteKey INT NOT NULL PRIMARY KEY,
        Nombre NVARCHAR(150) NOT NULL,
        TipoFuente NVARCHAR(25) NOT NULL);
 IF OBJECT_ID(N'dbo.DimBache',N'U') IS NULL
    CREATE TABLE dbo.DimBache (
        BacheKey INT NOT NULL PRIMARY KEY,
        TramoId INT NULL,
        VialidadId INT NULL,
        Municipio NVARCHAR(80) NOT NULL,
        Vialidad NVARCHAR(150) NOT NULL,
        ReferenciaInicio NVARCHAR(150) NULL,
        ReferenciaFin NVARCHAR(150) NULL,
        EstadoFisico NVARCHAR(20) NULL);
 IF OBJECT_ID(N'dbo.DimReporte',N'U') IS NULL
    CREATE TABLE dbo.DimReporte (
        ReporteKey INT NOT NULL PRIMARY KEY,
        Folio NVARCHAR(30) NOT NULL,
        Canal NVARCHAR(25) NOT NULL,
        EstadoAtencion NVARCHAR(25) NOT NULL,
        Validacion NVARCHAR(20) NOT NULL,
        PrioridadPublica NVARCHAR(20) NOT NULL);
 IF OBJECT_ID(N'dbo.DimInspeccion',N'U') IS NULL
    CREATE TABLE dbo.DimInspeccion (
        InspeccionKey INT NOT NULL PRIMARY KEY,
        Pavimento NVARCHAR(20) NULL,
        Deterioro NVARCHAR(40) NULL,
        TratamientoPrevisto NVARCHAR(30) NULL,
        Severidad NVARCHAR(12) NULL,
        Naturaleza NVARCHAR(20) NOT NULL,
        Validacion NVARCHAR(20) NOT NULL);
 IF OBJECT_ID(N'dbo.DimMantenimiento',N'U') IS NULL
    CREATE TABLE dbo.DimMantenimiento (
        MantenimientoKey INT NOT NULL PRIMARY KEY,
        Finalidad NVARCHAR(12) NULL,
        Tratamiento NVARCHAR(80) NOT NULL,
        Estado NVARCHAR(20) NOT NULL,
        Procedencia NVARCHAR(20) NOT NULL);
 IF OBJECT_ID(N'dbo.FactReporte',N'U') IS NULL
    CREATE TABLE dbo.FactReporte (
        ReporteKey INT NOT NULL PRIMARY KEY REFERENCES dbo.DimReporte(ReporteKey),
        FechaKey INT NOT NULL REFERENCES dbo.DimFecha(FechaKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        BacheKey INT NOT NULL REFERENCES dbo.DimBache(BacheKey),
        CantidadReportes INT NOT NULL,
        EsPublicable INT NOT NULL);
 IF OBJECT_ID(N'dbo.FactInspeccion',N'U') IS NULL
    CREATE TABLE dbo.FactInspeccion (
        InspeccionKey INT NOT NULL PRIMARY KEY REFERENCES dbo.DimInspeccion(InspeccionKey),
        FechaKey INT NOT NULL REFERENCES dbo.DimFecha(FechaKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        BacheKey INT NOT NULL REFERENCES dbo.DimBache(BacheKey),
        Largo_m DECIMAL(8,3) NULL,
        Ancho_m DECIMAL(8,3) NULL,
        ProfMedia_m DECIMAL(8,4) NULL,
        ProfMax_m DECIMAL(8,4) NULL,
        Area_m2 DECIMAL(10,4) NULL,
        VolumenPreliminar_m3 DECIMAL(19,8) NULL,
        CantidadInspecciones INT NOT NULL,
        ObservadaValidada INT NOT NULL);
 IF OBJECT_ID(N'dbo.FactCalculo',N'U') IS NULL
    CREATE TABLE dbo.FactCalculo (
        CalculoKey INT NOT NULL PRIMARY KEY,
        InspeccionKey INT NOT NULL REFERENCES dbo.DimInspeccion(InspeccionKey),
        FechaKey INT NOT NULL REFERENCES dbo.DimFecha(FechaKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        BacheKey INT NOT NULL REFERENCES dbo.DimBache(BacheKey),
        Metodo NVARCHAR(60) NOT NULL,
        Naturaleza NVARCHAR(20) NOT NULL,
        Validacion NVARCHAR(20) NOT NULL,
        VolumenAutomatico_m3 DECIMAL(14,6) NOT NULL,
        VolumenTecnico_m3 DECIMAL(14,6) NULL,
        Diferencia_pct DECIMAL(12,4) NULL,
        CantidadCalculos INT NOT NULL,
        ObservadoValidado INT NOT NULL);
 IF OBJECT_ID(N'dbo.FactPrioridad',N'U') IS NULL
    CREATE TABLE dbo.FactPrioridad (
        EvaluacionKey BIGINT NOT NULL PRIMARY KEY,
        ReporteKey INT NOT NULL REFERENCES dbo.DimReporte(ReporteKey),
        InspeccionKey INT NOT NULL REFERENCES dbo.DimInspeccion(InspeccionKey),
        FechaKey INT NOT NULL REFERENCES dbo.DimFecha(FechaKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        Etapa NVARCHAR(12) NOT NULL,
        Nivel NVARCHAR(6) NOT NULL,
        Naturaleza NVARCHAR(12) NOT NULL,
        Validacion NVARCHAR(10) NOT NULL,
        CantidadEvaluaciones INT NOT NULL,
        ObservadaValidada INT NOT NULL);
 IF OBJECT_ID(N'dbo.FactMantenimiento',N'U') IS NULL
    CREATE TABLE dbo.FactMantenimiento (
        MantenimientoKey INT NOT NULL PRIMARY KEY REFERENCES dbo.DimMantenimiento(MantenimientoKey),
        FechaProgramadaKey INT NULL REFERENCES dbo.DimFecha(FechaKey),
        FechaEjecucionKey INT NULL REFERENCES dbo.DimFecha(FechaKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        CantidadIntervenciones INT NOT NULL,
        EjecutadasNoSimuladas INT NOT NULL);
 IF OBJECT_ID(N'dbo.FactCosto',N'U') IS NULL
    CREATE TABLE dbo.FactCosto (
        CostoKey INT NOT NULL PRIMARY KEY,
        MantenimientoKey INT NOT NULL REFERENCES dbo.DimMantenimiento(MantenimientoKey),
        FuenteKey INT NOT NULL REFERENCES dbo.DimFuente(FuenteKey),
        FechaProgramadaKey INT NULL REFERENCES dbo.DimFecha(FechaKey),
        FechaEjecucionKey INT NULL REFERENCES dbo.DimFecha(FechaKey),
        NaturalezaCosto NVARCHAR(10) NOT NULL,
        MontoMXN DECIMAL(16,2) NOT NULL,
        CostoEstimadoNoSimuladoMXN DECIMAL(16,2) NULL,
        CostoRealNoSimuladoMXN DECIMAL(16,2) NULL,
        CantidadCostos INT NOT NULL);
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimFecha AS
 WITH fechas AS (
 SELECT CAST(fecha_recepcion AS date) AS Fecha FROM BacheoChalco.dbo.reporte
 UNION SELECT CAST(fecha_hora AS date) FROM BacheoChalco.dbo.observacion
 UNION SELECT CAST(fecha_calculo AS date) FROM BacheoChalco.dbo.calculo_volumen
 UNION SELECT CAST(fecha_evaluacion AS date) FROM BacheoChalco.dbo.evaluacion_prioridad
 UNION SELECT fecha_programada FROM BacheoChalco.dbo.mantenimiento
 UNION SELECT fecha_ejecucion FROM BacheoChalco.dbo.mantenimiento
), limites AS (SELECT MIN(Fecha) AS Inicio, MAX(Fecha) AS Fin FROM fechas),
 dig AS (SELECT n FROM (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) d(n)),
 numeros AS (SELECT a.n+10*b.n+100*c.n+1000*d.n+10000*e.n+100000*f.n+1000000*g.n AS n
 FROM dig a CROSS JOIN dig b CROSS JOIN dig c CROSS JOIN dig d CROSS JOIN dig e CROSS JOIN dig f CROSS JOIN (SELECT n FROM dig WHERE n<4) g),
 calendario AS (SELECT DATEADD(day, CASE WHEN n<=DATEDIFF(day,Inicio,Fin) THEN n ELSE 0 END,Inicio) AS Fecha
 FROM numeros CROSS JOIN limites WHERE n<=DATEDIFF(day,Inicio,Fin))
 SELECT CONVERT(int,CONVERT(char(8),Fecha,112)) AS FechaKey, Fecha, CAST(YEAR(Fecha) AS smallint) AS Anio,
 CAST(DATEPART(quarter,Fecha) AS tinyint) AS Trimestre, CAST(MONTH(Fecha) AS tinyint) AS Mes, CAST(DAY(Fecha) AS tinyint) AS Dia FROM calendario');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimFuente AS
 SELECT id_fuente AS FuenteKey, nombre AS Nombre, tipo_fuente AS TipoFuente FROM BacheoChalco.dbo.fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimBache AS
 SELECT b.id_bache AS BacheKey,t.id_tramo AS TramoId,v.id_vialidad AS VialidadId,v.municipio AS Municipio,v.nombre AS Vialidad,t.referencia_inicio AS ReferenciaInicio,t.referencia_fin AS ReferenciaFin,b.estado_fisico AS EstadoFisico
 FROM BacheoChalco.dbo.bache b JOIN BacheoChalco.dbo.tramo t ON t.id_tramo=b.id_tramo JOIN BacheoChalco.dbo.vialidad v ON v.id_vialidad=t.id_vialidad
 UNION ALL SELECT 0,NULL,NULL,N''Sin confirmar'',N''Sin confirmar'',NULL,NULL,NULL');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimReporte AS
 SELECT r.id_reporte AS ReporteKey,CAST(r.folio_clc AS nvarchar(30)) AS Folio,r.canal AS Canal,r.estado_atencion AS EstadoAtencion,r.validacion AS Validacion,CAST(COALESCE(v.prioridad_semaforo,N''NO_PUBLICABLE'') AS nvarchar(20)) AS PrioridadPublica
 FROM BacheoChalco.dbo.reporte r LEFT JOIN BacheoChalco.dbo.v_seguimiento_ciudadano_v31 v ON v.folio=r.folio');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimInspeccion AS
 SELECT id_observacion AS InspeccionKey,tipo_pavimento AS Pavimento,tipo_deterioro AS Deterioro,tipo_intervencion AS TratamientoPrevisto,severidad_tecnica AS Severidad,naturaleza AS Naturaleza,validacion AS Validacion FROM BacheoChalco.dbo.observacion
 UNION ALL SELECT 0,NULL,NULL,NULL,NULL,N''NO_APLICA'',N''NO_APLICA'' ');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_DimMantenimiento AS
 SELECT m.id_mantenimiento AS MantenimientoKey,m.finalidad AS Finalidad,m.tratamiento AS Tratamiento,m.estado AS Estado,CAST(CASE WHEN f.tipo_fuente=N''SIMULACION'' THEN N''SIMULADO'' ELSE N''NO_SIMULACION'' END AS nvarchar(20)) AS Procedencia
 FROM BacheoChalco.dbo.mantenimiento m JOIN BacheoChalco.dbo.fuente f ON f.id_fuente=m.id_fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactReporte AS
 SELECT r.id_reporte AS ReporteKey,CONVERT(int,CONVERT(char(8),CAST(r.fecha_recepcion AS date),112)) AS FechaKey,r.id_fuente AS FuenteKey,COALESCE(r.id_bache,0) AS BacheKey,1 AS CantidadReportes,CASE WHEN v.folio IS NULL THEN 0 ELSE 1 END AS EsPublicable
 FROM BacheoChalco.dbo.reporte r LEFT JOIN BacheoChalco.dbo.v_seguimiento_ciudadano_v31 v ON v.folio=r.folio');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactInspeccion AS
 SELECT o.id_observacion AS InspeccionKey,CONVERT(int,CONVERT(char(8),CAST(o.fecha_hora AS date),112)) AS FechaKey,o.id_fuente AS FuenteKey,o.id_bache AS BacheKey,o.largo_m AS Largo_m,o.ancho_m AS Ancho_m,o.prof_media_m AS ProfMedia_m,o.prof_max_m AS ProfMax_m,o.area_m2 AS Area_m2,CAST(CASE WHEN o.area_m2>0 AND o.prof_media_m>0 THEN o.area_m2*o.prof_media_m END AS decimal(19,8)) AS VolumenPreliminar_m3,1 AS CantidadInspecciones,CASE WHEN o.naturaleza=N''OBSERVADO'' AND o.validacion=N''VALIDADO'' AND f.tipo_fuente<>N''SIMULACION'' THEN 1 ELSE 0 END AS ObservadaValidada
 FROM BacheoChalco.dbo.observacion o JOIN BacheoChalco.dbo.fuente f ON f.id_fuente=o.id_fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactCalculo AS
 SELECT c.id_calculo AS CalculoKey,c.id_observacion AS InspeccionKey,CONVERT(int,CONVERT(char(8),CAST(c.fecha_calculo AS date),112)) AS FechaKey,o.id_fuente AS FuenteKey,o.id_bache AS BacheKey,c.metodo AS Metodo,c.naturaleza AS Naturaleza,c.validacion AS Validacion,c.volumen_automatico_m3 AS VolumenAutomatico_m3,c.volumen_tecnico_m3 AS VolumenTecnico_m3,c.diferencia_pct AS Diferencia_pct,1 AS CantidadCalculos,CASE WHEN c.naturaleza=N''OBSERVADO'' AND c.validacion=N''VALIDADO'' AND o.naturaleza=N''OBSERVADO'' AND o.validacion=N''VALIDADO'' AND f.tipo_fuente<>N''SIMULACION'' THEN 1 ELSE 0 END AS ObservadoValidado
 FROM BacheoChalco.dbo.calculo_volumen c JOIN BacheoChalco.dbo.observacion o ON o.id_observacion=c.id_observacion JOIN BacheoChalco.dbo.fuente f ON f.id_fuente=o.id_fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactPrioridad AS
 SELECT e.id_evaluacion AS EvaluacionKey,e.id_reporte AS ReporteKey,COALESCE(e.id_observacion,0) AS InspeccionKey,CONVERT(int,CONVERT(char(8),CAST(e.fecha_evaluacion AS date),112)) AS FechaKey,e.id_fuente AS FuenteKey,e.etapa AS Etapa,e.nivel AS Nivel,e.naturaleza AS Naturaleza,e.validacion AS Validacion,1 AS CantidadEvaluaciones,CASE WHEN e.naturaleza=N''OBSERVADO'' AND e.validacion=N''VALIDADO'' AND f.tipo_fuente<>N''SIMULACION'' THEN 1 ELSE 0 END AS ObservadaValidada
 FROM BacheoChalco.dbo.evaluacion_prioridad e JOIN BacheoChalco.dbo.fuente f ON f.id_fuente=e.id_fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactMantenimiento AS
 SELECT m.id_mantenimiento AS MantenimientoKey,CONVERT(int,CONVERT(char(8),CAST(m.fecha_programada AS date),112)) AS FechaProgramadaKey,CONVERT(int,CONVERT(char(8),CAST(m.fecha_ejecucion AS date),112)) AS FechaEjecucionKey,m.id_fuente AS FuenteKey,1 AS CantidadIntervenciones,CASE WHEN m.estado=N''EJECUTADO'' AND m.fecha_ejecucion IS NOT NULL AND f.tipo_fuente<>N''SIMULACION'' THEN 1 ELSE 0 END AS EjecutadasNoSimuladas
 FROM BacheoChalco.dbo.mantenimiento m JOIN BacheoChalco.dbo.fuente f ON f.id_fuente=m.id_fuente');
 EXEC(N'CREATE OR ALTER VIEW dbo.src_FactCosto AS
 SELECT c.id_costo AS CostoKey,c.id_mantenimiento AS MantenimientoKey,c.id_fuente AS FuenteKey,CONVERT(int,CONVERT(char(8),CAST(m.fecha_programada AS date),112)) AS FechaProgramadaKey,CONVERT(int,CONVERT(char(8),CAST(m.fecha_ejecucion AS date),112)) AS FechaEjecucionKey,c.naturaleza AS NaturalezaCosto,c.monto_mxn AS MontoMXN,CASE WHEN c.naturaleza=N''ESTIMADO'' AND fc.tipo_fuente<>N''SIMULACION'' AND fm.tipo_fuente<>N''SIMULACION'' THEN c.monto_mxn END AS CostoEstimadoNoSimuladoMXN,CASE WHEN c.naturaleza=N''REAL'' AND fc.tipo_fuente<>N''SIMULACION'' AND fm.tipo_fuente<>N''SIMULACION'' THEN c.monto_mxn END AS CostoRealNoSimuladoMXN,1 AS CantidadCostos
 FROM BacheoChalco.dbo.mantenimiento_costo c JOIN BacheoChalco.dbo.mantenimiento m ON m.id_mantenimiento=c.id_mantenimiento JOIN BacheoChalco.dbo.fuente fc ON fc.id_fuente=c.id_fuente JOIN BacheoChalco.dbo.fuente fm ON fm.id_fuente=m.id_fuente');
 -- Registro de ejecuciones de la integración de datos.
 IF OBJECT_ID(N'dbo.BitacoraETL', N'U') IS NULL
BEGIN

    CREATE TABLE dbo.BitacoraETL
    (
        IdEjecucion BIGINT IDENTITY(1,1) PRIMARY KEY,
        NombrePaquete NVARCHAR(100) NOT NULL,
        FechaEjecucion DATETIME2(0) NOT NULL
            DEFAULT SYSDATETIME(),
        Estado NVARCHAR(20) NOT NULL,
        CantidadReportes BIGINT NOT NULL,
        CantidadInspecciones BIGINT NOT NULL,
        CantidadCalculos BIGINT NOT NULL,
        CantidadEvaluaciones BIGINT NOT NULL,
        CantidadMantenimientos BIGINT NOT NULL,
        CantidadCostos BIGINT NOT NULL,
        Mensaje NVARCHAR(1000) NULL
    );

END;
 COMMIT TRANSACTION;
END TRY
BEGIN CATCH
 IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
 THROW;
END CATCH;
GO
