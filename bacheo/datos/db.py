# Conexión SQL Server y operaciones del portal ciudadano.
import os
from contextlib import contextmanager
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
FUENTE_NOMBRE = 'Ciudadania - formulario web Bacheo Inteligente'

# Configuración de la conexión con la instancia local.
def conexion_sql():
    # El modo demostrativo y las pruebas de lógica no necesitan cargar ODBC.
    import pyodbc
    servidor = os.getenv('SQL_SERVER', '').strip()
    base = os.getenv('SQL_DATABASE', '').strip()
    driver = os.getenv('SQL_DRIVER', 'ODBC Driver 17 for SQL Server').strip()
    if not servidor or not base:
        raise RuntimeError('Configura SQL_SERVER y SQL_DATABASE en el archivo .env.')
    # Conexión local mediante identidad del usuario Windows que ejecuta Streamlit.
    # TrustServerCertificate=yes SOLO para prácticas locales, nunca producción.
    cadena = (f'DRIVER={{{driver}}};SERVER={{{servidor}}};DATABASE={{{base}}};'
                'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;')
    return pyodbc.connect(cadena, autocommit=False, timeout=8)

# Si la operación falla, revertimos los cambios y cerramos la conexión.
@contextmanager
def transaccion():
    # Todas las operaciones usan esta misma regla de confirmación o reversión.
    conn = conexion_sql()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# Comprobación de conexión y objetos necesarios para el portal.
def comprobar_conexion():
    with transaccion() as db:
        c = db.cursor()
        c.execute('SELECT 1').fetchone()
        c.execute("SELECT OBJECT_ID(N'dbo.sp_registrar_reporte',N'P'), OBJECT_ID(N'dbo.v_seguimiento_ciudadano_v31',N'V')")
        fila = c.fetchone()
        if fila[0] is None or fila[1] is None:
            raise RuntimeError('Faltan el procedimiento de reportes o la vista de seguimiento V3.1.')
    return True

# Guardado del aviso y recuperación del folio asignado por la base.
def registrar_reporte(datos):
    """SQL Server crea la identidad; devuelve su folio CLC en la misma transacción."""
    with transaccion() as db:
        c = db.cursor()
        c.execute('''SELECT TOP (1) id_fuente FROM dbo.fuente
                     WHERE nombre=? AND tipo_fuente=N'CIUDADANA' ORDER BY id_fuente''', FUENTE_NOMBRE)
        fuente = c.fetchone()
        if not fuente:
            raise RuntimeError('Ejecuta antes sql/00_configuracion_inicial.sql en SSMS.')
        c.execute('''EXEC dbo.sp_registrar_reporte
                    @id_fuente=?, @canal=?, @descripcion=?, @latitud=?, @longitud=?, @ubicacion=?''',
                    int(fuente[0]), 'FORMULARIO', datos['descripcion'],
                    datos['latitud'], datos['longitud'], datos['ubicacion'])
        while c.description is None:
            if not c.nextset():
                raise RuntimeError('El procedimiento no devolvió el folio del reporte.')
        fila = c.fetchone()
        if fila is None:
            raise RuntimeError('No se recibió el reporte guardado.')
        id_reporte = int(fila.id_reporte)
        while c.nextset():
            pass
        c.execute('SELECT folio_clc FROM dbo.reporte WHERE id_reporte=?', id_reporte)
        nuevo = c.fetchone()
        if not nuevo or not nuevo[0]:
            raise RuntimeError('No se obtuvo el folio CLC; se cancela el registro.')
        folio = str(nuevo[0])
        c.close()
    return folio

# Seguimiento ciudadano a partir de la vista pública.
def consultar_folio(folio):
    """Solo información autorizada por la vista pública V3.1."""
    with transaccion() as db:
        c = db.cursor()
        c.execute('''SELECT r.folio_clc AS folio, s.fecha_recepcion, s.estado_atencion, s.prioridad_semaforo,
                            s.etapa_prioridad, s.severidad_tecnica, s.finalidad_mantenimiento,
                            s.tratamiento_ejecutado, s.fecha_reparacion
                     FROM dbo.v_seguimiento_ciudadano_v31 s
                     JOIN dbo.reporte r ON r.folio=s.folio
                     WHERE (r.folio=? OR r.folio_clc=?)''', folio, folio)
        fila = c.fetchone()
        if not fila:
            return None
        return dict(zip([x[0] for x in c.description], fila))

# Consultas de lectura para los marcadores y expedientes georreferenciados.
def listar_reportes_mapa(maximos=350):
    """Pines de reportes del entorno local. No equivalen a obras municipales."""
    maximos = max(1, min(int(maximos), 350))
    with transaccion() as con:
        c = con.cursor()
        c.execute(f'''SELECT TOP ({maximos}) r.folio_clc AS folio,r.estado_atencion,
                         r.latitud_reportada,r.longitud_reportada
                     FROM dbo.reporte r JOIN dbo.fuente f ON f.id_fuente=r.id_fuente
                     WHERE r.latitud_reportada IS NOT NULL AND r.longitud_reportada IS NOT NULL
                       AND r.validacion<>N'RECHAZADO' AND f.tipo_fuente<>N'SIMULACION'
                     ORDER BY r.fecha_recepcion DESC''')
        return [{'folio': x.folio, 'estado':x.estado_atencion,
                 'lat':float(x.latitud_reportada),'lon':float(x.longitud_reportada)} for x in c.fetchall()]

def listar_expedientes_mapa(maximos=250):
    """Fichas públicas verificadas sobre los reportes locales georreferenciados.

    El semáforo, la severidad y los mantenimientos salen de la vista pública V3.1,
    que excluye evaluaciones simuladas. Solo se añaden medidas de inspecciones
    OBSERVADAS y VALIDADAS y archivos explícitamente APROBADOS.
    """
    maximos = max(1, min(int(maximos), 350))
    with transaccion() as con:
        c = con.cursor()
        c.execute(f"""
        SELECT TOP ({maximos}) r.folio_clc AS folio, s.fecha_recepcion, s.estado_atencion,
            s.prioridad_semaforo, s.severidad_tecnica,
            s.tratamiento_ejecutado, s.finalidad_mantenimiento, s.fecha_reparacion,
            r.latitud_reportada, r.longitud_reportada,
            gr.vialidad_sugerida,
            ob.id_observacion, ob.tipo_intervencion,
            ob.largo_m, ob.ancho_m, ob.prof_max_m, ob.area_m2,
            ev_pre.archivo_sanitizado AS foto_antes,
            ev_pos.archivo_sanitizado AS foto_despues
        FROM dbo.v_seguimiento_ciudadano_v31 AS s
        INNER JOIN dbo.reporte AS r ON r.folio=s.folio
        LEFT JOIN dbo.georreferencia_reporte_v33 AS gr ON gr.id_reporte=r.id_reporte
        OUTER APPLY (
            SELECT TOP (1) o.id_observacion, o.tipo_intervencion,
                   o.largo_m, o.ancho_m, o.prof_max_m, o.area_m2
            FROM dbo.observacion AS o
            JOIN dbo.fuente AS fo ON fo.id_fuente=o.id_fuente
            WHERE o.id_bache=r.id_bache AND o.validacion=N'VALIDADO'
              AND o.naturaleza=N'OBSERVADO' AND fo.tipo_fuente<>N'SIMULACION'
            ORDER BY o.fecha_hora DESC, o.id_observacion DESC
        ) AS ob
        OUTER APPLY (
            SELECT TOP (1) e.archivo_sanitizado
            FROM dbo.evidencia AS e
            WHERE e.id_observacion=ob.id_observacion
              AND e.revision_privacidad=N'APROBADA'
            ORDER BY e.id_evidencia DESC
        ) AS ev_pre
        OUTER APPLY (
            SELECT TOP (1) e.archivo_sanitizado
            FROM dbo.mantenimiento_bache AS mb
            JOIN dbo.mantenimiento AS m ON m.id_mantenimiento=mb.id_mantenimiento
            JOIN dbo.fuente AS fm ON fm.id_fuente=m.id_fuente
            JOIN dbo.evidencia AS e ON e.id_mantenimiento=m.id_mantenimiento
            WHERE mb.id_bache=r.id_bache
              AND s.estado_atencion=N'FINALIZADO'
              AND m.estado=N'EJECUTADO' AND m.fecha_ejecucion IS NOT NULL
              AND fm.tipo_fuente<>N'SIMULACION' AND e.revision_privacidad=N'APROBADA'
            ORDER BY m.fecha_ejecucion DESC, e.id_evidencia DESC
        ) AS ev_pos
        WHERE r.latitud_reportada IS NOT NULL AND r.longitud_reportada IS NOT NULL
        ORDER BY s.fecha_recepcion DESC, r.id_reporte DESC
        """)
        resultados=[]
        for r in c.fetchall():
            resultados.append({
                'folio':str(r.folio),
                'estado':r.estado_atencion,
                'prioridad':r.prioridad_semaforo,
                'severidad':r.severidad_tecnica,
                'tipo_intervencion':r.tratamiento_ejecutado or r.tipo_intervencion,
                'fecha':r.fecha_recepcion,
                'fecha_reparacion':r.fecha_reparacion,
                'finalidad_mantenimiento':r.finalidad_mantenimiento,
                'lat':float(r.latitud_reportada),
                'lon':float(r.longitud_reportada),
                'calle':str(r.vialidad_sugerida) if r.vialidad_sugerida else None,
                'inspeccion_publica':r.id_observacion is not None,
                'largo_m':r.largo_m,
                'ancho_m':r.ancho_m,
                'prof_max_m':r.prof_max_m,
                'area_m2':r.area_m2,
                'foto_antes':r.foto_antes,
                'foto_despues':r.foto_despues,
            })
        return resultados

def localizacion_por_folio(folio):
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT r.latitud_reportada,r.longitud_reportada,r.ubicacion_referencia,
                            gr.vialidad_sugerida,gr.confirmado_ciudadano,gr.distancia_m
                     FROM dbo.reporte r LEFT JOIN dbo.georreferencia_reporte_v33 gr
                      ON gr.id_reporte=r.id_reporte
                     WHERE (r.folio=? OR r.folio_clc=?) AND r.validacion<>N'RECHAZADO' ''', folio, folio)
        x=c.fetchone()
        if not x: return None
        return {'lat':float(x[0]) if x[0] is not None else None,
                'lon':float(x[1]) if x[1] is not None else None,
                'referencia':x[2], 'vialidad_sugerida':x[3],
                'confirmado_ciudadano':bool(x[4]), 'distancia_m':x[5]}

# Guardado de los datos de ubicación asociados al aviso.
def guardar_georreferencia(folio, vialidad=None, osm_way_id=None, distancia=None, confirmado=False):
    with transaccion() as con:
        c=con.cursor()
        c.execute('SELECT id_reporte FROM dbo.reporte WHERE folio=? OR folio_clc=?',folio,folio)
        fila=c.fetchone()
        if not fila: raise ValueError('No existe el folio.')
        c.execute('''INSERT dbo.georreferencia_reporte_v33
                   (id_reporte,vialidad_sugerida,osm_way_id,distancia_m,confirmado_ciudadano)
                   VALUES(?,?,?,?,?)''',int(fila[0]),
                  str(vialidad).strip()[:150] if vialidad else None,
                  int(osm_way_id) if osm_way_id is not None else None,
                  float(distancia) if distancia is not None else None,1 if confirmado else 0)

# Registro de la referencia a una evidencia fotográfica local.
def registrar_evidencia(archivo_ruta, *, folio=None, id_observacion=None, id_mantenimiento=None):
    if sum(x is not None for x in [folio,id_observacion,id_mantenimiento]) != 1:
        raise ValueError('Una fotografía debe asociarse exactamente con un evento.')
    with transaccion() as con:
        c=con.cursor()
        id_rep=None
        if folio:
            c.execute('SELECT id_reporte FROM dbo.reporte WHERE folio=? OR folio_clc=?',folio,folio)
            r=c.fetchone()
            if not r: raise ValueError('No existe el folio de la fotografía.')
            id_rep=int(r[0])
        c.execute('''INSERT dbo.evidencia (id_reporte,id_observacion,id_mantenimiento,
                    archivo_sanitizado,fecha_captura,revision_privacidad)
                    VALUES(?,?,?,?,SYSDATETIME(),N'PENDIENTE')''',
                  id_rep,id_observacion,id_mantenimiento,archivo_ruta)

def foto_final_publicada(folio):
    """Solo foto aprobada de mantenimiento ejecutado que no sea simulación."""
    with transaccion() as con:
        c=con.cursor()
        c.execute('''SELECT TOP(1) e.archivo_sanitizado
                     FROM dbo.reporte r
                     JOIN dbo.mantenimiento_bache mb ON mb.id_bache=r.id_bache
                     JOIN dbo.mantenimiento m ON m.id_mantenimiento=mb.id_mantenimiento
                     JOIN dbo.fuente f ON f.id_fuente=m.id_fuente
                     JOIN dbo.evidencia e ON e.id_mantenimiento=m.id_mantenimiento
                     WHERE (r.folio=? OR r.folio_clc=?) AND r.estado_atencion=N'FINALIZADO'
                       AND m.estado=N'EJECUTADO' AND f.tipo_fuente<>N'SIMULACION'
                       AND e.revision_privacidad=N'APROBADA'
                     ORDER BY m.fecha_ejecucion DESC,e.id_evidencia DESC''',folio,folio)
        r=c.fetchone()
        return str(r[0]) if r else None