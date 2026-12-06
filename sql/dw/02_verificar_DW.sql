/* Solo lectura. Antes de SSIS, Destino normalmente sera 0.
   Despues de SSIS, comparar origen/destino con la aplicacion detenida. */
USE [DW_BacheoChalco];
GO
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

-- Inspecciones simuladas de la prueba (si siguen presentes)
SELECT c.CalculoKey,c.InspeccionKey,c.VolumenAutomatico_m3,c.Naturaleza,c.Validacion,c.ObservadoValidado
FROM dbo.src_FactCalculo c WHERE c.InspeccionKey IN (5,6);
SELECT c.CalculoKey,c.InspeccionKey,c.VolumenAutomatico_m3,c.Naturaleza,c.Validacion,c.ObservadoValidado
FROM dbo.FactCalculo c WHERE c.InspeccionKey IN (5,6);
-- No equiparar evaluaciones historicas con semaforo actual
SELECT d.Folio,d.PrioridadPublica,e.Nivel,e.Naturaleza,e.ObservadaValidada
FROM dbo.src_FactPrioridad e JOIN dbo.src_DimReporte d ON d.ReporteKey=e.ReporteKey WHERE e.ReporteKey=7;
