/*
 BACHEO INTELIGENTE | MODELO RELACIONAL V2
 SQL Server, SSMS | Esquema de creación inicial (NO migra datos de BacheoChalco existente)
 Fecha: noviembre de 2026
 Origen: revisión del SQL original del equipo y de los diagramas ER/relacional.
 Ejecutar en una instancia de prueba. No borra tablas ni datos.
 Datos municipales oficiales NO se cargan en este script.
*/
IF DB_ID(N'BacheoChalco') IS NULL
    CREATE DATABASE BacheoChalco;
GO
USE BacheoChalco;
GO

/* PROCEDENCIA Y RED VIAL: se conserva la estructura del modelo original. */
CREATE TABLE dbo.fuente (
    id_fuente INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_fuente PRIMARY KEY,
    nombre NVARCHAR(150) NOT NULL,
    institucion NVARCHAR(150) NULL,
    referencia NVARCHAR(500) NULL,
    fecha_consulta DATE NULL,
    tipo_fuente NVARCHAR(25) NOT NULL DEFAULT N'OTRA',
    CONSTRAINT CK_fuente_tipo CHECK (tipo_fuente IN (N'MUNICIPAL',N'INEGI',N'INSPECCION',N'CIUDADANA',N'SIMULACION',N'OTRA'))
);
GO
CREATE TABLE dbo.vialidad (
    id_vialidad INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_vialidad PRIMARY KEY,
    nombre NVARCHAR(150) NOT NULL,
    municipio NVARCHAR(80) NOT NULL,
    jerarquia NVARCHAR(30) NULL
);
GO
CREATE TABLE dbo.tramo (
    id_tramo INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tramo PRIMARY KEY,
    id_vialidad INT NOT NULL,
    referencia_inicio NVARCHAR(150) NOT NULL,
    referencia_fin NVARCHAR(150) NOT NULL,
    sentido NVARCHAR(30) NULL,
    pavimento NVARCHAR(30) NULL,
    CONSTRAINT FK_tramo_vialidad FOREIGN KEY(id_vialidad) REFERENCES dbo.vialidad(id_vialidad)
);
GO

/* BACHE: defecto verificado, NO se identifica de manera única por latitud/longitud. */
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
GO

/* USUARIO_INTERNO: información de autorización de funcionarios; NO almacena contraseñas.
   La autenticación real debe resolverse de forma segura en la aplicación. */
CREATE TABLE dbo.usuario_interno (
    id_usuario INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_usuario_interno PRIMARY KEY,
    nombre_visible NVARCHAR(120) NOT NULL,
    rol NVARCHAR(20) NOT NULL,
    activo BIT NOT NULL DEFAULT 1,
    CONSTRAINT CK_usuario_rol CHECK (rol IN (N'TECNICO',N'ADMINISTRADOR',N'ANALISTA'))
);
GO

/* REPORTE: un ciudadano puede avisar sin medir, identificarse ni conocer id_bache. */
CREATE TABLE dbo.reporte (
    id_reporte INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_reporte PRIMARY KEY,
    folio AS (N'BI-' + RIGHT(N'0000000000' + CONVERT(NVARCHAR(20), id_reporte), 10)) PERSISTED,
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
GO
CREATE UNIQUE INDEX UX_reporte_folio ON dbo.reporte(folio);
GO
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
GO
/* El trigger registra el estado inicial y todo cambio, incluso si se modifica desde SSMS.
   El usuario autor del cambio se asocia mediante SESSION_CONTEXT('id_usuario'), si existe. */
CREATE TRIGGER dbo.tr_reporte_historial ON dbo.reporte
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

/* OBSERVACION = inspección técnica, permite conservar mediciones históricas. */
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
GO
/* Áreas de secciones transversales de la zona a excavar; medidas reales o simuladas. */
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
GO
/* Resultado automático + estimación independiente del técnico.
   La coincidencia numérica NO demuestra que la excavación geométrica sea exacta. */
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
GO

/* MANTENIMIENTO: costo conjunto por intervención; no sumarlo tras unir cada bache. */
CREATE TABLE dbo.mantenimiento (
    id_mantenimiento INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_mantenimiento PRIMARY KEY,
    fecha_programada DATE NULL,
    fecha_ejecucion DATE NULL,
    tratamiento NVARCHAR(80) NOT NULL,
    estado NVARCHAR(20) NOT NULL,
    id_fuente INT NOT NULL,
    id_responsable INT NULL,
    descripcion_resultado NVARCHAR(800) NULL,
    CONSTRAINT FK_mantenimiento_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
    CONSTRAINT FK_mantenimiento_usuario FOREIGN KEY(id_responsable) REFERENCES dbo.usuario_interno(id_usuario),
    CONSTRAINT CK_mantenimiento_estado CHECK(estado IN (N'PLANIFICADO',N'EN_PROCESO',N'EJECUTADO',N'CANCELADO')),
    CONSTRAINT CK_mantenimiento_ejecutado CHECK(estado <> N'EJECUTADO' OR fecha_ejecucion IS NOT NULL)
);
GO
CREATE TABLE dbo.mantenimiento_bache (
    id_mantenimiento INT NOT NULL,
    id_bache INT NOT NULL,
    nota NVARCHAR(500) NULL,
    CONSTRAINT PK_mantenimiento_bache PRIMARY KEY(id_mantenimiento,id_bache),
    CONSTRAINT FK_mb_mantenimiento FOREIGN KEY(id_mantenimiento) REFERENCES dbo.mantenimiento(id_mantenimiento),
    CONSTRAINT FK_mb_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache)
);
GO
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
GO
CREATE TABLE dbo.material (
    id_material INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_material PRIMARY KEY,
    nombre NVARCHAR(100) NOT NULL,
    unidad NVARCHAR(10) NOT NULL,
    CONSTRAINT UQ_material_nombre UNIQUE(nombre,unidad),
    CONSTRAINT CK_material_unidad CHECK(unidad IN (N'm3',N'kg',N'L'))
);
GO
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
GO

/* EVIDENCIA: una fotografía de reporte, observación O intervención; nunca más de una. */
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
GO

/* CONTEXTO VIAL, NO CAUSALIDAD AUTOMÁTICA ENTRE SINIESTROS Y BACHES. */
CREATE TABLE dbo.siniestro (
    id_siniestro INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_siniestro PRIMARY KEY,
    id_tramo INT NOT NULL,
    id_fuente INT NOT NULL,
    identificador_externo NVARCHAR(120) NULL,
    fecha_evento DATE NOT NULL,
    hora_evento TIME(0) NULL,
    tipo NVARCHAR(60) NOT NULL,
    validacion NVARCHAR(20) NOT NULL DEFAULT N'PENDIENTE',
    CONSTRAINT FK_siniestro_tramo FOREIGN KEY(id_tramo) REFERENCES dbo.tramo(id_tramo),
    CONSTRAINT FK_siniestro_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
    CONSTRAINT CK_siniestro_validacion CHECK(validacion IN (N'PENDIENTE',N'VALIDADO',N'RECHAZADO'))
);
GO
CREATE TABLE dbo.siniestro_bache (
    id_siniestro INT NOT NULL,
    id_bache INT NOT NULL,
    id_fuente INT NOT NULL,
    nivel_asociacion NVARCHAR(30) NOT NULL,
    nota_evidencia NVARCHAR(500) NULL,
    CONSTRAINT PK_siniestro_bache PRIMARY KEY(id_siniestro,id_bache),
    CONSTRAINT FK_sb_siniestro FOREIGN KEY(id_siniestro) REFERENCES dbo.siniestro(id_siniestro),
    CONSTRAINT FK_sb_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache),
    CONSTRAINT FK_sb_fuente FOREIGN KEY(id_fuente) REFERENCES dbo.fuente(id_fuente),
    CONSTRAINT CK_sb_asociacion CHECK(nivel_asociacion IN (N'PROXIMIDAD',N'RELACION_DOCUMENTADA'))
);
GO

/* Planeación de cuadrillas: se conserva del diseño original; fase posterior. */
CREATE TABLE dbo.ruta (
    id_ruta INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_ruta PRIMARY KEY,
    fecha DATE NOT NULL,
    version INT NOT NULL DEFAULT 1,
    estado NVARCHAR(20) NOT NULL,
    metodo NVARCHAR(100) NULL,
    CONSTRAINT CK_ruta_version CHECK(version > 0),
    CONSTRAINT CK_ruta_estado CHECK(estado IN (N'PLANIFICADA',N'EJECUTADA',N'CANCELADA'))
);
GO
CREATE TABLE dbo.ruta_parada (
    id_ruta INT NOT NULL,
    orden INT NOT NULL,
    id_bache INT NOT NULL,
    CONSTRAINT PK_ruta_parada PRIMARY KEY(id_ruta,orden),
    CONSTRAINT UQ_ruta_parada_bache UNIQUE(id_ruta,id_bache),
    CONSTRAINT FK_rp_ruta FOREIGN KEY(id_ruta) REFERENCES dbo.ruta(id_ruta),
    CONSTRAINT FK_rp_bache FOREIGN KEY(id_bache) REFERENCES dbo.bache(id_bache),
    CONSTRAINT CK_rp_orden CHECK(orden > 0)
);
GO

/* ÍNDICES DE ACCESO HABITUAL */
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
CREATE INDEX IX_siniestro_fecha ON dbo.siniestro(fecha_evento);
CREATE INDEX IX_siniestro_bache ON dbo.siniestro_bache(id_bache);
CREATE INDEX IX_mb_bache ON dbo.mantenimiento_bache(id_bache);
CREATE INDEX IX_cantidad_bache ON dbo.cantidad_material(id_bache,id_mantenimiento);
CREATE INDEX IX_ruta_parada_bache ON dbo.ruta_parada(id_bache);
GO

/* VISTAS: datos autorizados para la consulta; no publican medidas sin validar. */
CREATE VIEW dbo.v_observacion_actual_validada AS
WITH ranking AS (
    SELECT o.*,
        ROW_NUMBER() OVER (PARTITION BY o.id_bache ORDER BY o.fecha_hora DESC,o.id_observacion DESC) AS rn
    FROM dbo.observacion AS o
    WHERE o.validacion = N'VALIDADO' AND o.naturaleza <> N'SIMULADO'
)
SELECT id_observacion,id_bache,id_fuente,fecha_hora,estado,
       tipo_pavimento,tipo_deterioro,tipo_intervencion,
       largo_m,ancho_m,prof_media_m,prof_max_m,area_m2,metodo_medicion,nota_tecnica
FROM ranking WHERE rn=1;
GO
CREATE VIEW dbo.v_evidencia_publicable AS
SELECT id_evidencia,id_reporte,id_observacion,id_mantenimiento,archivo_sanitizado,fecha_captura
FROM dbo.evidencia WHERE revision_privacidad=N'APROBADA';
GO
CREATE VIEW dbo.v_reporte_publico AS
SELECT r.folio,r.fecha_recepcion,r.estado_atencion,r.id_bache
FROM dbo.reporte AS r
WHERE r.validacion <> N'RECHAZADO';
GO
CREATE VIEW dbo.v_costo_por_intervencion AS
SELECT m.id_mantenimiento,m.fecha_programada,m.fecha_ejecucion,
       m.tratamiento,m.estado,
       MAX(CASE WHEN c.naturaleza=N'ESTIMADO' THEN c.monto_mxn END) AS costo_estimado_mxn,
       MAX(CASE WHEN c.naturaleza=N'REAL' THEN c.monto_mxn END) AS costo_real_mxn,
       (SELECT COUNT(*) FROM dbo.mantenimiento_bache b WHERE b.id_mantenimiento=m.id_mantenimiento) AS baches_atendidos
FROM dbo.mantenimiento m LEFT JOIN dbo.mantenimiento_costo c ON c.id_mantenimiento=m.id_mantenimiento
GROUP BY m.id_mantenimiento,m.fecha_programada,m.fecha_ejecucion,m.tratamiento,m.estado;
GO
/* No se incluye la antigua v_observacion_severidad: el largo no es diámetro. */

/* Procedimiento atómico de registro ciudadano. Devuelve ID y folio. */
CREATE PROCEDURE dbo.sp_registrar_reporte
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

/* Vincula reporte con bache confirmado sin obligar al ciudadano a identificarlo. */
CREATE PROCEDURE dbo.sp_vincular_reporte_bache
    @id_reporte INT,@id_bache INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF NOT EXISTS(SELECT 1 FROM dbo.bache WHERE id_bache=@id_bache)
        THROW 51001,N'El bache indicado no existe.',1;
    IF NOT EXISTS(SELECT 1 FROM dbo.reporte WHERE id_reporte=@id_reporte)
        THROW 51002,N'El reporte indicado no existe.',1;
    UPDATE dbo.reporte SET id_bache=@id_bache,validacion=N'VALIDADO',estado_atencion=N'INSPECCIONADO'
    WHERE id_reporte=@id_reporte;
END;
GO

/* Cálculo por promedio de áreas extremas, aproximación trapezoidal de integral definida.
   Exige >=2 secciones, un único tipo de naturaleza y observación no rechazada.
   Nótese: el dato de referencia técnico es independiente; no asumimos que coincidan. */
CREATE PROCEDURE dbo.sp_calcular_volumen_secciones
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
