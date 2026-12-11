# Modelo de datos temporales para el recorrido demostrativo.
from datetime import date
from bacheo.demo.ubicacion import validar_punto, foto_temporal
from decimal import Decimal, InvalidOperation
from collections import Counter
from uuid import uuid4
from bacheo.tecnico.tecnico_logica import analizar_secciones, validar_criterio
from bacheo.datos.integral_analisis import integrar
from bacheo.utilidades.formularios import TIPOS_CIUDADANOS, GRADOS_CIUDADANOS, componer_descripcion_ciudadana

CLAVE = 'demo_v5513_datos'
PREFIJO = 'demo_v5513_'
ZONAS = ('Sector ficticio A', 'Sector ficticio B', 'Sector ficticio C')
VIAS = ('Vialidad de práctica 1', 'Vialidad de práctica 2', 'Vialidad de práctica 3')
NIVELES = ('BAJA', 'MEDIA', 'ALTA')
TRATAMIENTOS = {'PREVENTIVO': ('Sellado de grietas', 'Conservación superficial'),
                'CORRECTIVO': ('Bacheo superficial', 'Bacheo profundo')}
MEDIDAS = ('Reportes', 'Inspecciones', 'Cálculos', 'Evaluaciones', 'Intervenciones')
LIMITE = 40

# Inicializamos los registros del ejercicio: reportes, inspecciones e intervenciones.
def nuevo_estado():
    return {'token': uuid4().hex[:12].upper(), 'reportes': [], 'inspecciones': [], 'intervenciones': [], 'ultimo': ''}

def estado_sesion(sesion):
    if CLAVE not in sesion:
        sesion[CLAVE] = nuevo_estado()
    return sesion[CLAVE]

# Eliminamos únicamente las claves del ejercicio de esta sesión.
def reiniciar(sesion):
    for k in list(sesion.keys()):
        if isinstance(k, str) and k.startswith(PREFIJO):
            del sesion[k]

def fecha_valida(fecha):
    if not isinstance(fecha, date):
        raise ValueError('Selecciona una fecha válida.')
    return fecha.isoformat()[:10]

def reporte(estado, folio):
    # Buscar el folio en los registros de esta sesión, sin consultar SQL Server.
    for registro in estado['reportes']:
        if registro['folio'] == str(folio).strip().upper():
            return registro
    return None

def _requerir(estado, folio):
    r = reporte(estado, folio)
    if r is None:
        raise ValueError('El folio no existe en esta sesión.')
    return r

def _limite(filas):
    if len(filas) >= LIMITE:
        raise ValueError('Se alcanzó el límite de 40 registros de esta clase. Reinicia el ejercicio si deseas continuar.')

# Validación y creación del reporte ficticio.
def crear_reporte(e, zona, via, tipo, grado, fecha, *, punto=None, origen=None,
                    foto=None, observacion='', confirmar_via=False):
    if punto is None:
        if zona not in ZONAS or via not in VIAS:
            raise ValueError('Selecciona una ubicación ficticia del catálogo.')
        if origen is not None:
            raise ValueError('Falta el punto de práctica.')
    else:
        punto = validar_punto(punto)
        if origen not in ('DISPOSITIVO','MAPA','MANUAL') or not confirmar_via:
            raise ValueError('Confirma la vialidad y el punto de práctica.')
        via = ' '.join(str(via or '').split())
        if not via or len(via)>150:
            raise ValueError('Introduce una calle o avenida de práctica (hasta 150 caracteres).')
        zona = 'Sin sector asignado'  # No inferir colonia por coordenadas.
    imagen = foto_temporal(foto)
    if fecha_valida(fecha) > date.today().isoformat():
        raise ValueError('El reporte de práctica no puede tener una fecha futura.')
    descripcion = componer_descripcion_ciudadana(tipo, grado, observacion)
    datos = {'zona': zona, 'via': via, 'tipo': tipo, 'grado': grado, 'fecha': fecha_valida(fecha), 'descripcion': descripcion, 'punto': punto, 'origen': origen, 'foto': imagen}
    # Un doble clic idéntico no crea otro reporte. Es una regla del ejercicio, no del portal real.
    for r in e['reportes']:
        if all(r.get(k) == v for k,v in datos.items()) and r['estado'] != 'FINALIZADO':
            e['ultimo'] = r['folio']
            return r['folio'], False
    _limite(e['reportes'])
    folio = f"DEMO-CLC-{datos['fecha'][2:4]}-{e['token']}-{len(e['reportes'])+1:03d}"
    e['reportes'].append(dict(datos, folio=folio, estado='NUEVO', prioridad='PENDIENTE'))
    e['ultimo'] = folio
    return folio, True

# Registro de mediciones, cálculo integral y prioridad del ejercicio.
def inspeccionar(e, folio, texto, severidad, prioridad, criterio, fecha):
    r = _requerir(e, folio)
    if r['estado'] == 'FINALIZADO':
        raise ValueError('El folio de práctica ya está finalizado.')
    if severidad not in NIVELES or prioridad not in NIVELES:
        raise ValueError('Selecciona severidad y prioridad por separado.')
    if len(texto) > 4000:
        raise ValueError('Demasiadas secciones.')
    puntos = analizar_secciones(texto)
    # Convertir las parejas de medición a registros que entiende el módulo integral.
    secciones = []
    for posicion, area in puntos:
        seccion = {
            'posicion_m': posicion,
            'area_m2': area,
            'naturaleza': 'SIMULADO',
        }
        secciones.append(seccion)
    _, vol = integrar(secciones)
    datos = dict(folio=r['folio'], fecha=fecha_valida(fecha), secciones=secciones, volumen=vol,
                    severidad=severidad, prioridad=prioridad, criterio=validar_criterio(criterio), naturaleza='SIMULADO')
    if datos['fecha'] > date.today().isoformat():
        raise ValueError('La inspección de práctica no puede tener una fecha futura.')
    if datos['fecha'] < r['fecha']:
        raise ValueError('La inspección no puede preceder al reporte.')
    for i in reversed(e['inspecciones']):
        if i['folio'] == folio:
            if all(i[k] == v for k,v in datos.items()):
                return i, False
            if datos['fecha'] < i['fecha']:
                raise ValueError('La nueva inspección no puede preceder a la última registrada.')
            break
    _limite(e['inspecciones'])
    i = dict(datos, id=len(e['inspecciones'])+1)
    e['inspecciones'].append(i)
    activo = any(x['folio']==folio and x['estado']=='PLANIFICADO' for x in e['intervenciones'])
    r.update(estado='PLANIFICADO' if activo else 'INSPECCIONADO', prioridad=prioridad)
    return i, True

# Validación de importes con precisión de dos decimales.
def dinero(valor):
    if valor is None:
        return None
    try:
        d = Decimal(str(valor))
        if not d.is_finite() or not 0 <= d <= 10000000 or d != d.quantize(Decimal('.01')):
            raise ValueError('Introduce un importe de 0 a 10,000,000 MXN con hasta dos decimales.')
        return d.quantize(Decimal('.01'))
    except (InvalidOperation, TypeError):
        raise ValueError('Importe no válido.') from None

# Planificación de una intervención simulada.
def planificar(e, folio, finalidad, tratamiento, fecha, estimado, criterio):
    r = _requerir(e, folio)
    if r['estado'] == 'FINALIZADO' or not any(i['folio']==folio for i in e['inspecciones']):
        raise ValueError('Selecciona un folio inspeccionado y no finalizado.')
    if tratamiento not in TRATAMIENTOS.get(finalidad, ()):
        raise ValueError('Tratamiento incompatible con la finalidad seleccionada.')
    datos = dict(folio=folio, finalidad=finalidad, tratamiento=tratamiento, fecha=fecha_valida(fecha),
                 estimado=dinero(estimado), criterio=validar_criterio(criterio))
    ultima = max(i['fecha'] for i in e['inspecciones'] if i['folio']==folio)
    if datos['fecha'] < ultima:
        raise ValueError('La planificación no puede preceder a la inspección.')
    for m in e['intervenciones']:
        if m['estado']=='PLANIFICADO' and all(m[k]==datos[k] for k in ('folio','finalidad','tratamiento','fecha')):
            return m, False
    if finalidad=='CORRECTIVO' and any(x['folio']==folio and x['finalidad']=='CORRECTIVO' and x['estado']=='PLANIFICADO' for x in e['intervenciones']):
        raise ValueError('Ya existe una intervención correctiva activa para este folio de práctica.')
    _limite(e['intervenciones'])
    m = dict(datos, id=len(e['intervenciones'])+1, estado='PLANIFICADO', ejecucion=None, importe_ejercicio=None, naturaleza='SIMULADO')
    e['intervenciones'].append(m)
    r['estado']='PLANIFICADO'
    return m, True

# Registro de la ejecución simulada y actualización del estado del folio.
def ejecutar(e, id_m, fecha, importe):
    # Buscar la intervención por su identificador antes de cambiar su estado.
    m = None
    for intervencion in e['intervenciones']:
        if intervencion['id'] == id_m:
            m = intervencion
            break
    if m is None or m['estado']!='PLANIFICADO':
        raise ValueError('Selecciona una intervención pendiente.')
    r = _requerir(e,m['folio'])
    if r['estado']=='FINALIZADO':
        raise ValueError('El folio de práctica ya se cerró; no se registra otra ejecución.')
    f = fecha_valida(fecha)
    if f < m['fecha'] or f > date.today().isoformat():
        raise ValueError('La ejecución de práctica debe estar entre la fecha programada y hoy.')
    if m['finalidad']=='CORRECTIVO' and any(x['id']!=id_m and x['folio']==r['folio'] and x['estado']=='PLANIFICADO' for x in e['intervenciones']):
        raise ValueError('Completa primero las otras intervenciones planificadas para este folio de práctica.')
    costo = dinero(importe)
    m.update(estado='EJECUTADO', ejecucion=f, importe_ejercicio=costo)
    if m['finalidad']=='CORRECTIVO':
        r['estado']='FINALIZADO'
    elif not any(x['folio']==r['folio'] and x['estado']=='PLANIFICADO' for x in e['intervenciones']):
        r['estado']='INSPECCIONADO'
    return m

# Indicadores de la sesión, independientes de SQL Server.
def resumen(e):
    n = len(e['inspecciones'])
    return [('Reportes',len(e['reportes'])), ('Inspecciones',n), ('Cálculos',n), ('Evaluaciones',n),
            ('Intervenciones',len(e['intervenciones'])), ('Finalizados de prueba',sum(r['estado']=='FINALIZADO' for r in e['reportes']))]

# Agrupación de registros por periodo y territorio de práctica.
def explorar(e, medida, tiempo, territorio):
    if medida not in MEDIDAS or tiempo not in ('Sin filtro','Año','Trimestre','Mes','Fecha') or territorio not in ('Sin filtro','Sector','Vialidad'):
        raise ValueError('Selección no reconocida.')
    # Cada medida tiene su propia lista de origen y no se suman entre sí.
    if medida == 'Reportes':
        filas = e['reportes']
    elif medida == 'Intervenciones':
        filas = e['intervenciones']
    else:
        filas = e['inspecciones']
    c = Counter()
    for f in filas:
        r = _requerir(e,f['folio'])
        d = date.fromisoformat(f['fecha'])
        t = {'Sin filtro':'Todos','Año':str(d.year),'Trimestre':f'{d.year} / T{(d.month-1)//3+1}', 'Mes':d.strftime('%Y-%m'), 'Fecha':d.isoformat()}[tiempo]
        z = {'Sin filtro':'Todos','Sector':r['zona'],'Vialidad':r['zona']+' / '+r['via']}[territorio]
        c[t,z]+=1
    resultados = []
    for (periodo, ubicacion), cantidad in sorted(c.items()):
        resultados.append({'Periodo': periodo, 'Ubicación de práctica': ubicacion, medida: cantidad})
    return resultados

# Resumen de mantenimiento preventivo y correctivo del ejercicio.
def economia(e):
    filas=[]
    for finalidad in TRATAMIENTOS:
        ms=[m for m in e['intervenciones'] if m['finalidad']==finalidad]
        def suma(k):
            valores=[m[k] for m in ms if m[k] is not None]
            return sum(valores,Decimal(0)) if valores else None
        filas.append({'Finalidad':finalidad,'Intervenciones':len(ms),'Ejecutadas de prueba':sum(m['estado']=='EJECUTADO' for m in ms),
                        'Estimado (MXN)':suma('estimado'),'Importe de ejercicio (MXN)':suma('importe_ejercicio')})
    return filas
