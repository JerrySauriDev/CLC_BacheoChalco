/* V6.0: lectura independiente del Data Warehouse. Ejecutar solo si ya existe.
   No procesa SSAS, no ejecuta ETL y no modifica tablas. Los resultados dependen
   de la última carga efectuada. Comparar con la base operativa en un corte común. */
USE [DW_BacheoChalco];
GO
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
