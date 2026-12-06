USE DW_BacheoChalco;
GO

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
GO

USE DW_BacheoChalco;
GO

SELECT *
FROM dbo.BitacoraETL
ORDER BY IdEjecucion DESC;

USE DW_BacheoChalco;
GO

SELECT TOP (5) *
FROM dbo.BitacoraETL
ORDER BY IdEjecucion DESC;