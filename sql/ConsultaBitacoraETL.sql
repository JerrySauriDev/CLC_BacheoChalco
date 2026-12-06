USE BacheoChalco;
GO

SELECT
    m.id_mantenimiento,
    mb.id_bache,
    m.finalidad,
    m.tratamiento,
    m.estado,
    m.fecha_programada,
    m.fecha_ejecucion,
    f.tipo_fuente AS FuenteMantenimiento,
    mc.naturaleza AS NaturalezaCosto,
    mc.monto_mxn,
    fc.tipo_fuente AS FuenteCosto,
    m.justificacion_finalidad
FROM dbo.mantenimiento AS m
INNER JOIN dbo.mantenimiento_bache AS mb
    ON m.id_mantenimiento = mb.id_mantenimiento
INNER JOIN dbo.fuente AS f
    ON m.id_fuente = f.id_fuente
LEFT JOIN dbo.mantenimiento_costo AS mc
    ON m.id_mantenimiento = mc.id_mantenimiento
LEFT JOIN dbo.fuente AS fc
    ON mc.id_fuente = fc.id_fuente
WHERE m.id_mantenimiento IN (4, 5)
ORDER BY m.id_mantenimiento;


USE DW_BacheoChalco;
GO

SELECT TOP (5) *
FROM dbo.BitacoraETL
ORDER BY IdEjecucion DESC;


SELECT
    'FactMantenimiento' AS Tabla,
    (SELECT COUNT(*) FROM dbo.src_FactMantenimiento) AS Origen,
    (SELECT COUNT(*) FROM dbo.FactMantenimiento) AS Destino

UNION ALL

SELECT
    'FactCosto',
    (SELECT COUNT(*) FROM dbo.src_FactCosto),
    (SELECT COUNT(*) FROM dbo.FactCosto);