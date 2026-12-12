-- Consultas de solo lectura para comprobar reportes, contexto y almacén de datos.
USE [BacheoChalco];
GO
-- Estados de atención y folios.
SELECT estado_atencion, COUNT_BIG(*) AS reportes
FROM dbo.reporte GROUP BY estado_atencion;
SELECT id_reporte, folio_clc AS folio, fecha_recepcion, estado_atencion
FROM dbo.reporte ORDER BY id_reporte;
SELECT folio_clc, COUNT_BIG(*) AS repeticiones
FROM dbo.reporte GROUP BY folio_clc HAVING COUNT_BIG(*) > 1;
SELECT id_reporte, folio, folio_clc
FROM dbo.reporte WHERE folio <> folio_clc OR folio_clc NOT LIKE N'CLC-%';
-- Registros de referencia; no equivalen a reportes ni a inspecciones.
SELECT N'Accidentes' AS origen, COUNT_BIG(*) AS registros FROM dbo.accidente
UNION ALL SELECT N'Centros educativos', COUNT_BIG(*) FROM dbo.centro_educativo
UNION ALL SELECT N'Comunidades', COUNT_BIG(*) FROM dbo.comunidad;
SELECT CAUSAACCI, COUNT_BIG(*) AS accidentes FROM dbo.accidente GROUP BY CAUSAACCI;
SELECT clave_ut, COUNT_BIG(*) AS registros FROM dbo.comunidad
GROUP BY clave_ut HAVING COUNT_BIG(*) > 1;
-- Usuario técnico configurado.
SELECT id_usuario, nombre_visible, rol, activo FROM dbo.usuario_interno;
GO
USE [DW_BacheoChalco];
GO
-- Compara los conteos de origen y destino después de la carga ETL.
SELECT N'DimFecha' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimFecha) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimFecha) AS Destino
UNION ALL
SELECT N'DimFuente' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimFuente) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimFuente) AS Destino
UNION ALL
SELECT N'DimBache' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimBache) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimBache) AS Destino
UNION ALL
SELECT N'DimReporte' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimReporte) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimReporte) AS Destino
UNION ALL
SELECT N'DimInspeccion' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimInspeccion) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimInspeccion) AS Destino
UNION ALL
SELECT N'DimMantenimiento' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_DimMantenimiento) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.DimMantenimiento) AS Destino
UNION ALL
SELECT N'FactReporte' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactReporte) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactReporte) AS Destino
UNION ALL
SELECT N'FactInspeccion' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactInspeccion) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactInspeccion) AS Destino
UNION ALL
SELECT N'FactCalculo' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactCalculo) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactCalculo) AS Destino
UNION ALL
SELECT N'FactPrioridad' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactPrioridad) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactPrioridad) AS Destino
UNION ALL
SELECT N'FactMantenimiento' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactMantenimiento) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactMantenimiento) AS Destino
UNION ALL
SELECT N'FactCosto' AS Objeto,(SELECT COUNT_BIG(*) FROM dbo.src_FactCosto) AS Origen,(SELECT COUNT_BIG(*) FROM dbo.FactCosto) AS Destino;

-- Indicadores del almacén de datos.
SELECT N'Reportes' AS Indicador, COUNT_BIG(*) AS Registros FROM dbo.FactReporte
UNION ALL SELECT N'Inspecciones', COUNT_BIG(*) FROM dbo.FactInspeccion
UNION ALL SELECT N'Cálculos', COUNT_BIG(*) FROM dbo.FactCalculo
UNION ALL SELECT N'Evaluaciones', COUNT_BIG(*) FROM dbo.FactPrioridad
UNION ALL SELECT N'Intervenciones', COUNT_BIG(*) FROM dbo.FactMantenimiento;
SELECT SUM(VolumenAutomatico_m3) AS SumaHistorica_m3,
       AVG(VolumenAutomatico_m3) AS Promedio_m3,
       SUM(VolumenTecnico_m3) AS VolumenTecnico_m3
FROM dbo.FactCalculo;
SELECT d.Anio,d.Mes,b.Municipio,b.Vialidad,COUNT_BIG(*) AS Reportes
FROM dbo.FactReporte r JOIN dbo.DimFecha d ON d.FechaKey=r.FechaKey
JOIN dbo.DimBache b ON b.BacheKey=r.BacheKey
GROUP BY d.Anio,d.Mes,b.Municipio,b.Vialidad
ORDER BY d.Anio,d.Mes,b.Municipio,b.Vialidad;
-- No simulados no equivale a gasto auditado; NULL conserva ausencia de importes.
SELECT SUM(CostoEstimadoNoSimuladoMXN) AS EstimadoNoSimulado_MXN,
       SUM(CostoRealNoSimuladoMXN) AS RealNoSimulado_MXN
FROM dbo.FactCosto;


-- Últimas ejecuciones registradas por el ETL.
SELECT TOP (5) * FROM dbo.BitacoraETL ORDER BY IdEjecucion DESC;
GO
