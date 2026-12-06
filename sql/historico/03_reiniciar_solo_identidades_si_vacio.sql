/*
  Bacheo Inteligente · Reiniciar contadores IDENTITY, solo con datos operativos vacios.

  PROTECCIONES:
   - No borra reportes, ni tablas, ni datos.
   - Si existe UN SOLO dato operativo, cancela la operacion antes de cambiar nada.
   - No afecta dbo.usuario_interno, dbo.fuente ni dbo.material.
   - Por defecto es SOLO DIAGNOSTICO (@CONFIRMAR = 0).

  Instrucciones:
   1. Haz copia de seguridad.
   2. Conserva primero los resultados de la prueba actual si los necesitas.
   3. Si decides borrar las pruebas, ejecuta previamente el script de limpieza
      de datos operativos que ya conoces. ESTE SCRIPT NO LIMPIA NADA.
   4. Ejecuta el presente script con @CONFIRMAR = 0; examina el resultado.
   5. Solo si todas las tablas operativas estan vacias, cambia a 1 y vuelve
      a ejecutar. El siguiente ID de una tabla IDENTITY(1,1) sera 1.

  NOTA: SQL Server puede crear huecos en los IDs en futuras operaciones.
  La continuidad numerica no esta garantizada y no es requisito de trazabilidad.
*/
USE [BacheoChalco];
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
DECLARE @CONFIRMAR bit = 0;  -- 0 = PREVISUALIZAR; 1 = RESTABLECER IDENTIDADES

IF DB_NAME() <> N'BacheoChalco' OR OBJECT_ID(N'dbo.reporte',N'U') IS NULL
   THROW 62101, N'Base distinta o esquema inesperado. No se cambio nada.',1;

DECLARE @Tablas TABLE(nombre sysname PRIMARY KEY);
INSERT INTO @Tablas(nombre)
VALUES
 (N'evaluacion_prioridad'),(N'evidencia'),(N'seccion_medida'),
 (N'calculo_volumen'),(N'cantidad_material'),(N'mantenimiento_costo'),
 (N'mantenimiento_bache'),(N'georreferencia_reporte_v33'),
 (N'historial_reporte'),(N'observacion'),(N'reporte'),(N'mantenimiento'),
 (N'bache'),(N'tramo'),(N'vialidad'),(N'siniestro_bache'),
 (N'siniestro'),(N'ruta_parada'),(N'ruta');

DECLARE @T sysname, @sql nvarchar(max), @filas bigint, @hay bigint=0;
DECLARE @Resumen TABLE(tabla sysname,filas bigint,identidad sysname NULL,semilla bigint NULL,incremento bigint NULL);
DECLARE curTablas CURSOR LOCAL FAST_FORWARD FOR
 SELECT nombre FROM @Tablas WHERE OBJECT_ID(N'dbo.'+nombre,N'U') IS NOT NULL ORDER BY nombre;
OPEN curTablas;
FETCH NEXT FROM curTablas INTO @T;
WHILE @@FETCH_STATUS=0
BEGIN
  SET @filas=0;
  SET @sql=N'SELECT @x=COUNT_BIG(*) FROM dbo.'+QUOTENAME(@T)+N';';
  EXEC sys.sp_executesql @sql,N'@x bigint OUTPUT',@x=@filas OUTPUT;
  SET @hay+=@filas;
  INSERT INTO @Resumen(tabla,filas,identidad,semilla,incremento)
  SELECT @T,@filas,c.name,TRY_CONVERT(bigint,c.seed_value),TRY_CONVERT(bigint,c.increment_value)
  FROM (SELECT 1 AS unica) x
  LEFT JOIN sys.identity_columns c ON c.object_id=OBJECT_ID(N'dbo.'+@T);
  FETCH NEXT FROM curTablas INTO @T;
END;
CLOSE curTablas;
DEALLOCATE curTablas;

SELECT * FROM @Resumen ORDER BY tabla;
IF @hay>0
BEGIN
  PRINT N'CANCELADO: Aun hay registros operativos. Conserva tus pruebas o limpia los datos primero.';
  THROW 62102, N'Se encontraron datos: no se ha modificado ningun contador.',1;
END;
IF @CONFIRMAR=0
BEGIN
  PRINT N'DIAGNOSTICO: tablas operativas vacias. No se modifico ningun contador.';
  RETURN;
END;
IF @CONFIRMAR<>1
    THROW 62103,N'Confirmacion incorrecta.',1;

IF EXISTS(SELECT 1 FROM @Resumen WHERE identidad IS NOT NULL AND (semilla<>1 OR incremento<>1))
    THROW 62104,N'Se encontro IDENTITY con semilla o incremento diferente de 1. No se modifica.',1;

DECLARE curId CURSOR LOCAL FAST_FORWARD FOR
 SELECT tabla FROM @Resumen WHERE identidad IS NOT NULL ORDER BY tabla;
OPEN curId;
FETCH NEXT FROM curId INTO @T;
WHILE @@FETCH_STATUS=0
BEGIN
  -- Tablas borradas con DELETE (no TRUNCATE): RESEED 0 => proximo numero 1.
  SET @sql=N'DBCC CHECKIDENT (N''dbo.'+REPLACE(@T,N'''',N'''''')+N''', RESEED, 0) WITH NO_INFOMSGS;';
  EXEC sys.sp_executesql @sql;
  PRINT N'Contador restablecido: dbo.'+@T;
  FETCH NEXT FROM curId INTO @T;
END;
CLOSE curId;
DEALLOCATE curId;
PRINT N'TERMINADO: solo se ajustaron contadores IDENTITY de tablas vacias.';
