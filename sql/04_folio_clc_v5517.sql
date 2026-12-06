-- V5.5.17 | Ejecutar en el motor relacional de SSMS, no en Analysis Services.
-- Solo agrega un alias calculado: conserva folio BI, PK, vistas y procedimientos.
USE BacheoChalco;
GO
SET XACT_ABORT ON;
SET NOCOUNT ON;
BEGIN TRY
    BEGIN TRANSACTION;
    IF OBJECT_ID(N'dbo.reporte',N'U') IS NULL
        THROW 51017, N'No existe dbo.reporte; no se aplicó el cambio.', 1;
    IF COL_LENGTH(N'dbo.reporte',N'folio') IS NULL OR
       COL_LENGTH(N'dbo.reporte',N'fecha_recepcion') IS NULL OR
       COL_LENGTH(N'dbo.reporte',N'id_reporte') IS NULL
        THROW 51017, N'Esquema de reporte no compatible.', 1;
    IF EXISTS (SELECT 1 FROM dbo.reporte WHERE id_reporte <= 0 OR fecha_recepcion IS NULL)
        THROW 51017, N'Existen identidades o fechas no compatibles.', 1;
    IF COL_LENGTH(N'dbo.reporte',N'folio_clc') IS NULL
    BEGIN
        EXEC(N'ALTER TABLE dbo.reporte ADD folio_clc AS (
            CONVERT(nvarchar(17), N''CLC-'' +
              RIGHT(N''00'' + CONVERT(nvarchar(2), YEAR(fecha_recepcion) % 100), 2) + N''-'' +
              CASE WHEN id_reporte < 1000
                   THEN RIGHT(N''000'' + CONVERT(nvarchar(10), id_reporte), 3)
                   ELSE CONVERT(nvarchar(10), id_reporte) END)
            ) PERSISTED;');
    END;
    IF NOT EXISTS (SELECT 1 FROM sys.computed_columns
                   WHERE object_id=OBJECT_ID(N'dbo.reporte') AND name=N'folio_clc' AND is_persisted=1)
        THROW 51017, N'La columna folio_clc existente no es calculada persistida.', 1;
    EXEC(N'IF EXISTS (SELECT 1 FROM dbo.reporte
        WHERE folio_clc IS NULL OR folio_clc <> CONVERT(nvarchar(17), N''CLC-'' +
            RIGHT(N''00'' + CONVERT(nvarchar(2), YEAR(fecha_recepcion) % 100),2) + N''-'' +
            CASE WHEN id_reporte < 1000 THEN RIGHT(N''000'' + CONVERT(nvarchar(10),id_reporte),3)
            ELSE CONVERT(nvarchar(10),id_reporte) END))
        THROW 51017, N''La columna CLC no coincide con el formato esperado.'', 1;
        IF EXISTS (SELECT folio_clc FROM dbo.reporte GROUP BY folio_clc HAVING COUNT_BIG(*) > 1)
        THROW 51017, N''Existen folios CLC repetidos.'', 1;');
    COMMIT;
    SELECT N'Alias CLC disponible. Folios BI conservados.' AS Resultado;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK;
    THROW;
END CATCH;
GO
SELECT TOP (100) id_reporte, folio AS FolioAnterior, folio_clc AS FolioNuevo, fecha_recepcion
FROM dbo.reporte ORDER BY id_reporte;
GO
