-- Solo lectura. No crea reportes ni ejecuta mantenimiento.
USE BacheoChalco;
GO
SELECT id_reporte, folio AS FolioAnterior, folio_clc AS FolioNuevo, fecha_recepcion
FROM dbo.reporte ORDER BY id_reporte;
SELECT folio_clc, COUNT(*) AS Repeticiones FROM dbo.reporte
GROUP BY folio_clc HAVING COUNT(*) > 1;
SELECT r.folio AS FolioAnterior, r.folio_clc AS FolioNuevo,
       v.estado_atencion,v.prioridad_semaforo
FROM dbo.v_seguimiento_ciudadano_v31 v JOIN dbo.reporte r ON r.folio=v.folio
WHERE r.folio=N'BI-0000000007' OR r.folio_clc=N'CLC-26-007';
GO
