-- Crea la base operativa de CLC, sus tablas, relaciones e índices.
-- Instalación nueva: no sobrescribe una base que ya contiene tablas.
USE master;
GO
IF DB_ID(N'BacheoChalco') IS NULL
    EXEC(N'CREATE DATABASE [BacheoChalco]');
GO
USE [BacheoChalco];
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET ARITHABORT ON;
SET NUMERIC_ROUNDABORT OFF;
IF DB_NAME() <> N'BacheoChalco'
    THROW 51000, N'Base de datos incorrecta.', 1;
IF EXISTS (SELECT 1 FROM sys.tables WHERE is_ms_shipped = 0)
    THROW 51000, N'La base ya contiene tablas. No se modificó el esquema.', 1;

BEGIN TRY
    BEGIN TRANSACTION;

    -- Fuentes y red vial
    CREATE TABLE dbo.fuente (
        id_fuente INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_fuente PRIMARY KEY,
        nombre NVARCHAR(150) NOT NULL,
        institucion NVARCHAR(150) NULL,
        referencia NVARCHAR(500) NULL,
        fecha_consulta DATE NULL,
        tipo_fuente NVARCHAR(25) NOT NULL DEFAULT N'OTRA',
        CONSTRAINT CK_fuente_tipo CHECK (tipo_fuente IN (N'MUNICIPAL',N'INEGI',N'INSPECCION',N'CIUDADANA',N'SIMULACION',N'OTRA'))
    );

    CREATE TABLE dbo.vialidad (
        id_vialidad INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_vialidad PRIMARY KEY,
        nombre NVARCHAR(150) NOT NULL,
        municipio NVARCHAR(80) NOT NULL,
        jerarquia NVARCHAR(30) NULL
    );

    CREATE TABLE dbo.tramo (
        id_tramo INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tramo PRIMARY KEY,
        id_vialidad INT NOT NULL,
        referencia_inicio NVARCHAR(150) NOT NULL,
        referencia_fin NVARCHAR(150) NOT NULL,
        sentido NVARCHAR(30) NULL,
        pavimento NVARCHAR(30) NULL,
        CONSTRAINT FK_tramo_vialidad FOREIGN KEY(id_vialidad) REFERENCES dbo.vialidad(id_vialidad)
    );

    CREATE TABLE dbo.bache (
        id_bache INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_bache PRIMARY KEY,
        id_tramo INT NOT NULL,
        latitud DECIMAL(9,6) NOT NULL,
        longitud DECIMAL(9,6) NOT NULL,
        precision_m DECIMAL(8,2) NULL,
        fecha_alta DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        estado_fisico NVARCHAR(20) NOT NULL DEFAULT N'ABIERTO',
        CONSTRAINT FK_bache_tramo FOREIGN KEY(id_tramo) REFERENCES dbo.tramo(id_tramo),
        CONSTRAINT CK_bache_lat CHECK(latitud BETWEEN -90 AND 90),
        CONSTRAINT CK_bache_lon CHECK(longitud BETWEEN -180 AND 180),
        CONSTRAINT CK_bache_precision CHECK(precision_m IS NULL OR precision_m >= 0),
        CONSTRAINT CK_bache_estado CHECK(estado_fisico IN (N'ABIERTO',N'REPARADO',N'REABIERTO',N'NO_LOCALIZADO'))
    );

    -- Acceso técnico y reportes
    CREATE TABLE dbo.usuario_interno (
        id_usuario INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_usuario_interno PRIMARY KEY,
        nombre_visible NVARCHAR(120) NOT NULL,
        rol NVARCHAR(20) NOT NULL,
        activo BIT NOT NULL DEFAULT 1,
        CONSTRAINT CK_usuario_rol CHECK (rol IN (N'TECNICO',N'ADMINISTRADOR',N'ANALISTA'))
    );

    CREATE TABLE dbo.reporte (
        id_reporte INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_reporte PRIMARY KEY,
        folio AS (CONVERT(nvarchar(17), N'CLC-' +
          RIGHT(N'00' + CONVERT(nvarchar(2), YEAR(fecha_recepcion) % 100), 2) + N'-' +
          CASE WHEN id_reporte < 1000
               THEN RIGHT(N'000' + CONVERT(nvarchar(10), id_reporte), 3)
               ELSE CONVERT(nvarchar(10), id_reporte) END)) PERSISTED,
        folio_clc AS (CONVERT(nvarchar(17), N'CLC-' +
          RIGHT(N'00' + CONVERT(nvarchar(2), YEAR(fecha_recepcion) % 100), 2) + N'-' +
          CASE WHEN id_reporte < 1000
               THEN RIGHT(N'000' + CONVERT(nvarchar(10), id_reporte), 3)
               ELSE CONVERT(nvarchar(10), id_reporte) END)) PERSISTED,
        id_bache INT NULL,
        id_fuente INT NOT NULL,
        fecha_recepcion DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        canal NVARCHAR(25) NOT NULL,
        descripcion NVARCHAR(1000) NULL,
        latitud_reportada DECIMAL(9,6) NULL,
        longitud_reportada DECIMAL(9,6) NULL,
        ubicacion_referencia NVARCHAR(300) NULL,
        validacion NVARCHAR(20) NOT NULL DEFAULT N'PENDIENTE',
        estado_atencion NVARCHAR(25) NOT NULL DEFAULT N'RECIBIDO',
        nota_tecnica NVARCHAR(500) NULL,
        CONSTRAINT FK_reporte_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache),
        CONSTRAINT FK_reporte_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
        CONSTRAINT CK_reporte_canal CHECK(canal IN (N'CAMPO',N'DATOS_PUBLICOS',N'FORMULARIO')),
        CONSTRAINT CK_reporte_validacion CHECK(validacion IN (N'PENDIENTE',N'VALIDADO',N'RECHAZADO')),
        CONSTRAINT CK_reporte_estado CHECK(estado_atencion IN (N'RECIBIDO',N'EN_REVISION',N'INSPECCIONADO',N'PROGRAMADO',N'EN_REPARACION',N'FINALIZADO',N'DESCARTADO')),
        CONSTRAINT CK_reporte_lat CHECK(latitud_reportada IS NULL OR latitud_reportada BETWEEN -90 AND 90),
        CONSTRAINT CK_reporte_lon CHECK(longitud_reportada IS NULL OR longitud_reportada BETWEEN -180 AND 180),
        CONSTRAINT CK_reporte_ubicacion CHECK (
            (latitud_reportada IS NOT NULL AND longitud_reportada IS NOT NULL)
            OR NULLIF(LTRIM(RTRIM(ubicacion_referencia)),N'') IS NOT NULL
        )
    );

    CREATE TABLE dbo.historial_reporte (
        id_historial BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_historial_reporte PRIMARY KEY,
        id_reporte INT NOT NULL,
        fecha_cambio DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        estado_anterior NVARCHAR(25) NULL,
        estado_nuevo NVARCHAR(25) NOT NULL,
        id_usuario INT NULL,
        motivo NVARCHAR(400) NULL,
        CONSTRAINT FK_historial_reporte FOREIGN KEY(id_reporte) REFERENCES dbo.reporte(id_reporte),
        CONSTRAINT FK_historial_usuario FOREIGN KEY(id_usuario) REFERENCES dbo.usuario_interno(id_usuario)
    );

    CREATE TABLE dbo.georreferencia_reporte_v33 (
          id_reporte INT NOT NULL PRIMARY KEY,
          vialidad_sugerida NVARCHAR(150) NULL,
          osm_way_id BIGINT NULL,
          distancia_m FLOAT NULL,
          confirmado_ciudadano BIT NOT NULL CONSTRAINT DF_geor_confirmado DEFAULT(0),
          fecha_consulta DATETIME2(0) NOT NULL CONSTRAINT DF_geor_fecha DEFAULT SYSDATETIME(),
          CONSTRAINT FK_geor_reporte_v33 FOREIGN KEY(id_reporte) REFERENCES dbo.reporte(id_reporte),
          CONSTRAINT CK_geor_distancia CHECK(distancia_m IS NULL OR distancia_m>=0)
        );

    -- Inspecciones, mediciones y prioridad
    CREATE TABLE dbo.observacion (
        id_observacion INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_observacion PRIMARY KEY,
        id_bache INT NOT NULL,
        id_fuente INT NOT NULL,
        id_usuario INT NULL,
        fecha_hora DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        estado NVARCHAR(20) NOT NULL,
        tipo_pavimento NVARCHAR(20) NOT NULL,
        tipo_deterioro NVARCHAR(40) NOT NULL,
        tipo_intervencion NVARCHAR(30) NULL,
        largo_m DECIMAL(8,3) NULL,
        ancho_m DECIMAL(8,3) NULL,
        prof_media_m DECIMAL(8,4) NULL,
        prof_max_m DECIMAL(8,4) NULL,
        area_m2 DECIMAL(10,4) NULL,
        metodo_medicion NVARCHAR(120) NULL,
        naturaleza NVARCHAR(20) NOT NULL,
        validacion NVARCHAR(20) NOT NULL DEFAULT N'PENDIENTE',
        nota_tecnica NVARCHAR(800) NULL,
        severidad_tecnica NVARCHAR(12) NULL,
        criterio_severidad NVARCHAR(600) NULL,
        CONSTRAINT CK_obs_severidad_v31 CHECK(severidad_tecnica IS NULL OR severidad_tecnica IN (N'BAJA',N'MEDIA',N'ALTA')),
        CONSTRAINT CK_obs_criterio_v31 CHECK(severidad_tecnica IS NULL OR NULLIF(LTRIM(RTRIM(criterio_severidad)),N'') IS NOT NULL),
        CONSTRAINT FK_observacion_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache),
        CONSTRAINT FK_observacion_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
        CONSTRAINT FK_observacion_usuario FOREIGN KEY(id_usuario) REFERENCES dbo.usuario_interno(id_usuario),
        CONSTRAINT CK_observacion_estado CHECK(estado IN (N'ABIERTO',N'REPARADO',N'REABIERTO',N'NO_LOCALIZADO')),
        CONSTRAINT CK_observacion_pavimento CHECK(tipo_pavimento IN (N'ASFALTICO',N'CONCRETO',N'OTRO',N'NO_DETERMINADO')),
        CONSTRAINT CK_observacion_deterioro CHECK(tipo_deterioro IN (N'BACHE',N'FRACTURA',N'GRIETAS',N'HUNDIMIENTO',N'OTRO',N'NO_DETERMINADO')),
        CONSTRAINT CK_observacion_intervencion CHECK(tipo_intervencion IS NULL OR tipo_intervencion IN (N'SUPERFICIAL',N'PROFUNDA',N'REHABILITACION',N'POR_DEFINIR')),
        CONSTRAINT CK_observacion_naturaleza CHECK(naturaleza IN (N'OBSERVADO',N'ESTIMADO',N'SIMULADO')),
        CONSTRAINT CK_observacion_validacion CHECK(validacion IN (N'PENDIENTE',N'VALIDADO',N'RECHAZADO')),
        CONSTRAINT CK_observacion_medidas CHECK(
            (largo_m IS NULL OR largo_m > 0) AND (ancho_m IS NULL OR ancho_m > 0)
            AND (prof_media_m IS NULL OR prof_media_m >= 0)
            AND (prof_max_m IS NULL OR prof_max_m >= 0)
            AND (area_m2 IS NULL OR area_m2 >= 0)
            AND (prof_media_m IS NULL OR prof_max_m IS NULL OR prof_media_m <= prof_max_m)
        )
    );

    CREATE TABLE dbo.seccion_medida (
        id_seccion INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_seccion_medida PRIMARY KEY,
        id_observacion INT NOT NULL,
        posicion_m DECIMAL(10,4) NOT NULL,
        area_m2 DECIMAL(12,6) NOT NULL,
        naturaleza NVARCHAR(20) NOT NULL,
        CONSTRAINT FK_seccion_observacion FOREIGN KEY(id_observacion) REFERENCES dbo.observacion(id_observacion),
        CONSTRAINT UQ_seccion_posicion UNIQUE(id_observacion, posicion_m),
        CONSTRAINT CK_seccion_pos CHECK(posicion_m >= 0),
        CONSTRAINT CK_seccion_area CHECK(area_m2 >= 0),
        CONSTRAINT CK_seccion_naturaleza CHECK(naturaleza IN (N'OBSERVADO',N'ESTIMADO',N'SIMULADO'))
    );

    CREATE TABLE dbo.calculo_volumen (
        id_calculo INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_calculo_volumen PRIMARY KEY,
        id_observacion INT NOT NULL,
        fecha_calculo DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        metodo NVARCHAR(60) NOT NULL,
        volumen_automatico_m3 DECIMAL(14,6) NOT NULL,
        volumen_tecnico_m3 DECIMAL(14,6) NULL,
        diferencia_pct DECIMAL(12,4) NULL,
        naturaleza NVARCHAR(20) NOT NULL,
        validacion NVARCHAR(20) NOT NULL DEFAULT N'PENDIENTE',
        nota NVARCHAR(500) NULL,
        CONSTRAINT FK_calculo_observacion FOREIGN KEY(id_observacion) REFERENCES dbo.observacion(id_observacion),
        CONSTRAINT CK_calculo_vol_auto CHECK(volumen_automatico_m3 >= 0),
        CONSTRAINT CK_calculo_vol_tec CHECK(volumen_tecnico_m3 IS NULL OR volumen_tecnico_m3 > 0),
        CONSTRAINT CK_calculo_diferencia CHECK(diferencia_pct IS NULL OR diferencia_pct >= 0),
        CONSTRAINT CK_calculo_naturaleza CHECK(naturaleza IN (N'OBSERVADO',N'ESTIMADO',N'SIMULADO')),
        CONSTRAINT CK_calculo_validacion CHECK(validacion IN (N'PENDIENTE',N'VALIDADO',N'RECHAZADO'))
    );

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

    -- Mantenimiento, costos y evidencia
    CREATE TABLE dbo.mantenimiento (
        id_mantenimiento INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_mantenimiento PRIMARY KEY,
        fecha_programada DATE NULL,
        fecha_ejecucion DATE NULL,
        tratamiento NVARCHAR(80) NOT NULL,
        estado NVARCHAR(20) NOT NULL,
        id_fuente INT NOT NULL,
        id_responsable INT NULL,
        descripcion_resultado NVARCHAR(800) NULL,
        finalidad NVARCHAR(12) NULL,
        justificacion_finalidad NVARCHAR(600) NULL,
        CONSTRAINT CK_mant_finalidad_v31 CHECK(finalidad IS NULL OR finalidad IN (N'PREVENTIVO',N'CORRECTIVO')),
        CONSTRAINT CK_mant_motivo_v31 CHECK(finalidad IS NULL OR NULLIF(LTRIM(RTRIM(justificacion_finalidad)),N'') IS NOT NULL),
        CONSTRAINT FK_mantenimiento_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
        CONSTRAINT FK_mantenimiento_usuario FOREIGN KEY(id_responsable) REFERENCES dbo.usuario_interno(id_usuario),
        CONSTRAINT CK_mantenimiento_estado CHECK(estado IN (N'PLANIFICADO',N'EN_PROCESO',N'EJECUTADO',N'CANCELADO')),
        CONSTRAINT CK_mantenimiento_ejecutado CHECK(estado <> N'EJECUTADO' OR fecha_ejecucion IS NOT NULL)
    );

    CREATE TABLE dbo.mantenimiento_bache (
        id_mantenimiento INT NOT NULL,
        id_bache INT NOT NULL,
        nota NVARCHAR(500) NULL,
        CONSTRAINT PK_mantenimiento_bache PRIMARY KEY(id_mantenimiento,id_bache),
        CONSTRAINT FK_mb_mantenimiento FOREIGN KEY(id_mantenimiento) REFERENCES dbo.mantenimiento(id_mantenimiento),
        CONSTRAINT FK_mb_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache)
    );

    CREATE TABLE dbo.mantenimiento_costo (
        id_costo INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_mantenimiento_costo PRIMARY KEY,
        id_mantenimiento INT NOT NULL,
        naturaleza NVARCHAR(10) NOT NULL,
        monto_mxn DECIMAL(16,2) NOT NULL,
        id_fuente INT NOT NULL,
        nota NVARCHAR(300) NULL,
        CONSTRAINT FK_mc_mantenimiento FOREIGN KEY(id_mantenimiento) REFERENCES dbo.mantenimiento(id_mantenimiento),
        CONSTRAINT FK_mc_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
        CONSTRAINT UQ_mc_mant_naturaleza UNIQUE(id_mantenimiento,naturaleza),
        CONSTRAINT CK_mc_naturaleza CHECK(naturaleza IN (N'ESTIMADO',N'REAL')),
        CONSTRAINT CK_mc_monto CHECK(monto_mxn >= 0)
    );

    CREATE TABLE dbo.material (
        id_material INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_material PRIMARY KEY,
        nombre NVARCHAR(100) NOT NULL,
        unidad NVARCHAR(10) NOT NULL,
        CONSTRAINT UQ_material_nombre UNIQUE(nombre,unidad),
        CONSTRAINT CK_material_unidad CHECK(unidad IN (N'm3',N'kg',N'L'))
    );

    CREATE TABLE dbo.cantidad_material (
        id_cantidad INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_cantidad_material PRIMARY KEY,
        id_mantenimiento INT NOT NULL,
        id_bache INT NOT NULL,
        id_material INT NOT NULL,
        naturaleza NVARCHAR(10) NOT NULL,
        cantidad DECIMAL(16,4) NOT NULL,
        metodo_cantidad NVARCHAR(160) NOT NULL,
        id_fuente INT NOT NULL,
        CONSTRAINT FK_cantidad_mb FOREIGN KEY(id_mantenimiento,id_bache) REFERENCES dbo.mantenimiento_bache(id_mantenimiento,id_bache),
        CONSTRAINT FK_cantidad_material FOREIGN KEY(id_material) REFERENCES dbo.material(id_material),
        CONSTRAINT FK_cantidad_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
        CONSTRAINT UQ_cantidad_unica UNIQUE(id_mantenimiento,id_bache,id_material,naturaleza),
        CONSTRAINT CK_cantidad_valor CHECK(cantidad >= 0),
        CONSTRAINT CK_cantidad_tipo CHECK(naturaleza IN (N'ESTIMADA',N'REAL'))
    );

    CREATE TABLE dbo.evidencia (
        id_evidencia INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_evidencia PRIMARY KEY,
        id_reporte INT NULL,
        id_observacion INT NULL,
        id_mantenimiento INT NULL,
        archivo_sanitizado NVARCHAR(400) NOT NULL,
        fecha_captura DATETIME2(0) NULL,
        revision_privacidad NVARCHAR(20) NOT NULL DEFAULT N'PENDIENTE',
        CONSTRAINT FK_evidencia_reporte FOREIGN KEY(id_reporte) REFERENCES dbo.reporte(id_reporte),
        CONSTRAINT FK_evidencia_observacion FOREIGN KEY(id_observacion) REFERENCES dbo.observacion(id_observacion),
        CONSTRAINT FK_evidencia_mantenimiento FOREIGN KEY(id_mantenimiento) REFERENCES dbo.mantenimiento(id_mantenimiento),
        CONSTRAINT CK_evidencia_privacidad CHECK(revision_privacidad IN (N'PENDIENTE',N'APROBADA',N'RECHAZADA')),
        CONSTRAINT CK_evidencia_un_origen CHECK(
          (CASE WHEN id_reporte IS NOT NULL THEN 1 ELSE 0 END +
           CASE WHEN id_observacion IS NOT NULL THEN 1 ELSE 0 END +
           CASE WHEN id_mantenimiento IS NOT NULL THEN 1 ELSE 0 END) = 1)
    );

    -- Índices para consultas y seguimiento.
    CREATE UNIQUE INDEX UX_reporte_folio ON dbo.reporte(folio);
    CREATE INDEX IX_tramo_vialidad ON dbo.tramo(id_vialidad);
    CREATE INDEX IX_bache_tramo ON dbo.bache(id_tramo);
    CREATE INDEX IX_reporte_bache_fecha ON dbo.reporte(id_bache,fecha_recepcion);
    CREATE INDEX IX_reporte_estado_fecha ON dbo.reporte(estado_atencion,fecha_recepcion);
    CREATE INDEX IX_historial_reporte_fecha ON dbo.historial_reporte(id_reporte,fecha_cambio);
    CREATE INDEX IX_observacion_bache_fecha ON dbo.observacion(id_bache,fecha_hora DESC);
    CREATE INDEX IX_seccion_observacion_pos ON dbo.seccion_medida(id_observacion,posicion_m);
    CREATE INDEX IX_calculo_observacion ON dbo.calculo_volumen(id_observacion,fecha_calculo DESC);
    CREATE INDEX IX_evidencia_reporte ON dbo.evidencia(id_reporte);
    CREATE INDEX IX_evidencia_observacion ON dbo.evidencia(id_observacion);
    CREATE INDEX IX_evidencia_mantenimiento ON dbo.evidencia(id_mantenimiento);
    CREATE INDEX IX_mb_bache ON dbo.mantenimiento_bache(id_bache);
    CREATE INDEX IX_cantidad_bache ON dbo.cantidad_material(id_bache,id_mantenimiento);
    CREATE INDEX IX_eval_reporte_fecha ON dbo.evaluacion_prioridad(id_reporte,fecha_evaluacion DESC,id_evaluacion DESC);

    -- Fuentes de operación y usuario técnico inicial.
    IF NOT EXISTS(SELECT 1 FROM dbo.fuente
                   WHERE nombre = N'Ciudadania - formulario web Bacheo Inteligente'
                     AND tipo_fuente = N'CIUDADANA')
    BEGIN
        INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
        VALUES (N'Ciudadania - formulario web Bacheo Inteligente',
                N'Bacheo Inteligente (prototipo universitario)',
                N'Reportes generados desde el formulario local de Python',
                N'CIUDADANA');
    END;
    IF NOT EXISTS(SELECT 1 FROM dbo.usuario_interno WHERE nombre_visible=N'Equipo académico Bacheo Inteligente - técnico local')
        INSERT dbo.usuario_interno(nombre_visible,rol,activo)
        VALUES(N'Equipo académico Bacheo Inteligente - técnico local',N'TECNICO',1);
    IF NOT EXISTS(SELECT 1 FROM dbo.fuente
                  WHERE nombre=N'Bacheo Inteligente - inspeccion tecnica' AND tipo_fuente=N'INSPECCION')
        INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
        VALUES(N'Bacheo Inteligente - inspeccion tecnica',
               N'Prototipo universitario',
               N'Inspecciones académicas; los datos ficticios deben marcarse SIMULADO',N'INSPECCION');
    IF NOT EXISTS (SELECT 1 FROM dbo.fuente WHERE nombre=N'Bacheo Inteligente - simulaciones de mantenimiento')
    BEGIN
        INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
        VALUES(N'Bacheo Inteligente - simulaciones de mantenimiento',
               N'Prototipo universitario',N'No representa una obra municipal real',N'SIMULACION');
    END;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

-- Identificador técnico para configurar TECH_USER_ID en .env.
SELECT id_usuario, nombre_visible, rol, activo
FROM dbo.usuario_interno
WHERE nombre_visible=N'Equipo académico Bacheo Inteligente - técnico local';
GO
