/* Ejecutar DESPUÉS de instalar V2 y migración V3.1. Solo agrega una FUENTE de la app.
   ADAPTA la base de datos al nombre que realmente uses en SSMS. */
USE [BacheoChalco];
GO
IF OBJECT_ID(N'dbo.reporte',N'U') IS NULL
   OR OBJECT_ID(N'dbo.v_seguimiento_ciudadano_v31',N'V') IS NULL
    THROW 60001, N'Instala primero las tablas V2 y la vista V3.1 en esta base.', 1;
GO
IF NOT EXISTS (SELECT 1 FROM dbo.fuente
               WHERE nombre = N'Ciudadania - formulario web Bacheo Inteligente'
                 AND tipo_fuente = N'CIUDADANA')
BEGIN
    INSERT dbo.fuente(nombre,institucion,referencia,tipo_fuente)
    VALUES (N'Ciudadania - formulario web Bacheo Inteligente',
            N'Bacheo Inteligente (prototipo universitario)',
            N'Reportes generados desde el formulario local de Python',
            N'CIUDADANA');
END;
SELECT id_fuente,nombre,tipo_fuente FROM dbo.fuente
WHERE nombre=N'Ciudadania - formulario web Bacheo Inteligente';
GO
