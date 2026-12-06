/* BACHEO INTELIGENTE 3.3 · complemento de georreferenciación.
   NO destruye tablas ni borra reportes. Ejecutar en copia respaldada.
   IMPORTANTE: usa exactamente la base donde ya funciona Streamlit y V3.1.
*/
USE [BacheoChalco];
GO
IF OBJECT_ID(N'dbo.reporte',N'U') IS NULL
    THROW 63300,N'No se encontró dbo.reporte. Revisa la base seleccionada.',1;
GO
IF OBJECT_ID(N'dbo.georreferencia_reporte_v33',N'U') IS NULL
BEGIN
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
END;
GO
SELECT OBJECT_ID(N'dbo.georreferencia_reporte_v33',N'U') AS tabla_georreferencia_creada;
GO
/* Fuente para pruebas SIN contaminar seguimiento público. */
IF NOT EXISTS (SELECT 1 FROM dbo.fuente WHERE nombre=N'Bacheo Inteligente - simulaciones de mantenimiento')
BEGIN
    INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
    VALUES(N'Bacheo Inteligente - simulaciones de mantenimiento',
           N'Prototipo universitario',N'No representa una obra municipal real',N'SIMULACION');
END;
GO
