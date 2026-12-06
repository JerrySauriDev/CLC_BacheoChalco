USE BacheoChalco;
GO

SELECT
    mb.id_bache,
    m.finalidad,
    m.tratamiento,
    m.fecha_programada,
    f.tipo_fuente,
    COUNT(*) AS CantidadRegistros
FROM dbo.mantenimiento AS m
INNER JOIN dbo.mantenimiento_bache AS mb
    ON m.id_mantenimiento = mb.id_mantenimiento
INNER JOIN dbo.fuente AS f
    ON m.id_fuente = f.id_fuente
WHERE m.estado = 'PLANIFICADO'
GROUP BY
    mb.id_bache,
    m.finalidad,
    m.tratamiento,
    m.fecha_programada,
    f.tipo_fuente
HAVING COUNT(*) > 1;