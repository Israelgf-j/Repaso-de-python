from datetime import datetime, timedelta
from itertools import chain



def resumen_productividad_por_usuario(datos):
    """
        Función: resumen_productividad_por_usuario(datos)

    Objetivo

    Procesar registros históricos de movimientos logísticos y productivos para reconstruir secuencias de movimientos asociados a una misma carga (load_number), identificar su origen y destino final, clasificarlos según las reglas de negocio establecidas y generar indicadores de productividad por usuario, fecha laboral y turno.

    La función permite transformar registros individuales de movimientos en información consolidada que facilita el análisis de productividad operativa.

    Parámetros

    datos

    Fuente de registros que contiene el historial de movimientos.

    Se admiten los siguientes formatos:

    Cursores de SQLite3.
    Objetos sqlite3.Row.
    Diccionarios.
    Tuplas, siempre que el cursor proporcione el atributo description con los nombres de las columnas.

    Los registros deben contener los encabezados requeridos para realizar el procesamiento.

    Funcionamiento general

    La función realiza las siguientes operaciones:

    Validación de encabezados: verifica que los registros contengan todas las columnas necesarias para el análisis, independientemente del orden en que aparezcan.
    Clasificación de ubicaciones: establece familias logísticas a partir de los prefijos de las ubicaciones de origen y destino.
    Filtrado de actividades: excluye actividades administrativas o no productivas definidas en actividades_excluidas.
    Reconstrucción de secuencias: agrupa registros consecutivos que comparten el mismo load_number y usuario, identificando el origen inicial y el último destino registrado.
    Asignación de fecha laboral y turno: determina la fecha laboral y el turno correspondientes a partir de la fecha y hora del primer registro de cada secuencia.
    Validación de movimientos: verifica que las secuencias tengan origen, destino y fecha válidos.
    Clasificación de movimientos: identifica la categoría del movimiento mediante la combinación de las familias logísticas de origen y destino.
    Consolidación de productividad: contabiliza cargas, movimientos productivos, categorías y detalles de ubicaciones por usuario, fecha laboral y turno.
    Generación de diagnósticos: calcula indicadores generales que permiten evaluar la integridad y consistencia de los registros procesados.
    Construcción del reporte: organiza los resultados en una estructura de datos que puede utilizarse para generar reportes, tablas, dashboards o análisis posteriores.
    Reglas de negocio principales
    Una secuencia se identifica mediante la combinación de load_number y user_id.
    Los registros deben ser consecutivos para pertenecer a una misma secuencia.
    El origen corresponde a la ubicación inicial de la secuencia.
    El destino corresponde a la última ubicación registrada dentro de la secuencia.
    Cuando una misma carga continúa en una nueva secuencia consecutiva, se intenta utilizar el último destino conocido como origen del siguiente movimiento.
    La fecha laboral y el turno se determinan utilizando la fecha y hora del primer registro de la secuencia.
    Los movimientos incompletos no se contabilizan como movimientos productivos.
    Las cargas sin identificador se excluyen de la reconstrucción de movimientos.
    Las actividades administrativas especificadas se excluyen del procesamiento.
    Cada secuencia contabilizada representa una carga para el grupo de fecha laboral, usuario y turno correspondiente.
    Definición de turnos
    Horario	Turno	Fecha laboral
    23:00 a 06:59	23:00-07:00	Día anterior
    07:00 a 14:59	07:00-15:00	Día actual
    15:00 a 22:59	15:00-23:00	Día actual

    El turno nocturno considera que las operaciones realizadas entre las 23:00 y las 06:59 pertenecen a una misma jornada laboral, por lo que las operaciones realizadas antes de las 07:00 se asignan al día calendario anterior.

    Valor de retorno

    La función devuelve un diccionario con dos elementos principales:

    diagnosticos

    Contiene los indicadores generales del procesamiento, incluyendo:

    Filas procesadas.
    Filas excluidas por actividad.
    Cargas únicas.
    Secuencias identificadas.
    Cambios de secuencia.
    Secuencias incompletas.
    Cargas sin identificador.
    Ubicaciones desconocidas.
    Cambios de usuario.
    Cambios de fecha o turno.
    Movimientos productivos.
    Movimientos clasificados.
    Movimientos sin categoría específica.
    Registros inválidos.

    reportes

    Contiene una lista de resultados agrupados por fecha laboral, usuario y turno.

    Cada elemento incluye:

    fecha_laboral: fecha a la que pertenece la operación.
    usuario: identificador del usuario responsable.
    turno: turno operativo correspondiente.
    cargas_unicas: cantidad de secuencias contabilizadas.
    movimientos_productivos: cantidad de movimientos válidos.
    categorias: contadores por tipo de movimiento.
    detalle_ubicaciones: frecuencia de cada combinación de origen y destino.
    detalle_por_categoria: detalle de ubicaciones separado por categoría de movimiento.
    Consideraciones

    La función procesa los registros en una sola pasada, sin necesidad de cargar todo el conjunto de datos en memoria.

    La reconstrucción de secuencias depende del orden en que se reciben los registros. Por lo tanto, es importante que la consulta de origen entregue los movimientos en el orden cronológico y de agrupación esperado.

    La clasificación de movimientos depende de los prefijos de ubicación y de las reglas definidas en reglas_movimientos. Los movimientos internos dentro de la misma familia física de rack se consideran repetidos; los traslados entre familias físicas de rack son productivos. ASH/AST identifican bahías de preparación de embarques Supply y STG identifica abastecimiento a producción.

    Uso esperado

    La información generada puede utilizarse para analizar la productividad individual de los operadores, comparar turnos, identificar patrones de movimientos logísticos y detectar inconsistencias en los registros operativos.
    """

    # ---------------------------------------------------------
    # 1. Encabezados admitidos
    # ---------------------------------------------------------

    encabezados_requeridos = {
        "from_location",
        "to_location",
        "activity_code",
        "operation_code",
        "user_id",
        "item_number",
        "last_updated_date",
        "quantity",
        "load_number",
        "lot_number",
        "supplier_lot_number"
    }

    
    # ---------------------------------------------------------
    # 2. PREFIJOS Y FAMILIAS DE UBICACIONES
    # ---------------------------------------------------------

    prefijos_ubicacion = [
        ("CRITICALTRAY", "CHAROLAS"),
        ("BRCTRAY18", "RECIBO"),
        ("FINISH", "PRODUCCION"),
        ("RECALL", "PRODUCCION"),
        ("BRCST", "RECIBO"),
        ("BLDST", "RECIBO"),
        ("TRAY", "CHAROLAS"),

        ("HOI", "HOI"),
        ("HO0", "HO0"),
        ("HO1", "HO1"),
        ("HOO", "HOO"),
        ("HOS", "HOS"),

        ("ASH", "SUPPLY_STG"),
        ("AST", "SUPPLY_STG"),
        ("STG", "PRODUCCION"),
        ("RTN", "RETORNO"),

        ("A1", "RACK_SUPPLY"),
        ("A2", "RACK_SUPPLY"),

        ("B1", "RACK_WH"),
        ("C1", "RACK_WH"),
        ("D1", "RACK_WH"),

        ("G1", "RACK_COVACHA"),

        ("F1", "RACK_EXTERNO"),
        ("F2", "RACK_EXTERNO"),

        ("E1", "RACK_CHEMATE"),
        ("E2", "RACK_CHEMATE"),
    ]

    # ---------------------------------------------------------
    # 3. NORMALIZACIÓN DE FAMILIAS PARA CLASIFICACIÓN
    # ---------------------------------------------------------

    # Familia física -> Familia utilizada por las reglas.

    familias_clasificacion = {
        "RACK_SUPPLY": "RACK",
        "RACK_WH": "RACK",
        "RACK_COVACHA": "RACK",
        "RACK_EXTERNO": "RACK",
        "RACK_CHEMATE": "RACK",

        "HO0": "SUPPLY",
        "HO1": "SUPPLY",

        "HOI": "HOI",
        "HOO": "HOO",
        "HOS": "HOS",

        "RECIBO": "RECIBO",
        "PRODUCCION": "PRODUCCION",
        "RETORNO": "RETORNO",
        "EMBARQUE": "EMBARQUE",

        "SUPPLY_STG": "SUPPLY_STG",
        "CHAROLAS": "CHAROLAS",
    }

    # Familias que participan en la clasificación logística.

    familias_logisticas = {
        "RACK",
        "SUPPLY",
        "HOI",
        "HOO",
        "HOS",
        "RECIBO",
        "PRODUCCION",
        "EMBARQUE",
        "RETORNO",
        "SUPPLY_STG",
        "CHAROLAS",
    }

    # ---------------------------------------------------------
    # 4. REGLAS ESPECÍFICAS DE MOVIMIENTOS
    # ---------------------------------------------------------

    reglas_movimientos = {
        # RACK hacia otras familias.
        ("RACK", "HOO"): "RACK_A_HOO",
        ("RACK", "RECIBO"): "RACK_A_RECIBO",
        ("RACK", "EMBARQUE"): "RACK_A_EMBARQUE",
        ("RACK", "HOI"): "RACK_A_HOI",
        ("RACK", "SUPPLY"): "RACK_A_SUPPLY",
        ("RACK", "PRODUCCION"): "RACK_A_PRODUCCION",
        ("RACK", "SUPPLY_STG"): "RACK_A_SUPPLY_STG",

        # HOI_WH: entrada al almacén.
        ("HOI", "RACK"): "HOI_A_RACK",
        ("HOI", "PRODUCCION"): "HOI_A_PRODUCCION",
        ("HOI", "RECIBO"): "HOI_A_RECIBO",
        ("HOI", "EMBARQUE"): "HOI_A_EMBARQUE",
        ("HOI", "SUPPLY"): "HOI_A_SUPPLY",

        # HOO_WH: salida del almacén.
        ("HOO", "RACK"): "HOO_A_RACK",
        ("HOO", "PRODUCCION"): "HOO_A_PRODUCCION",
        ("HOO", "EMBARQUE"): "HOO_A_EMBARQUE",
        ("HOO", "RECIBO"): "HOO_A_RECIBO",
        ("HOO", "SUPPLY"): "HOO_A_SUPPLY",
        ("HOO", "SUPPLY_STG"): "HOO_A_SUPPLY_STG",

        # RECIBO.
        ("RECIBO", "RACK"): "RECIBO_A_RACK",
        ("RECIBO", "HOI"): "RECIBO_A_HOI",
        ("RECIBO", "SUPPLY"): "RECIBO_A_SUPPLY",
        ("RECIBO", "HOO"): "RECIBO_A_HOO",

        # SUPPLY: HO0 y HO1.
        ("SUPPLY", "RACK"): "SUPPLY_A_RACK",
        ("SUPPLY", "PRODUCCION"): "SUPPLY_A_PRODUCCION",
        ("SUPPLY", "EMBARQUE"): "SUPPLY_A_EMBARQUE",
        ("SUPPLY", "RECIBO"): "SUPPLY_A_RECIBO",
        ("SUPPLY", "SUPPLY_STG"): "SUPPLY_A_SUPPLY_STG",

        # Producción, FINISH y retornos.
        ("PRODUCCION", "HOI"): "PRODUCCION_A_WH",
        ("RETORNO", "HOI"): "PRODUCCION_A_WH",
        ("PRODUCCION", "SUPPLY"): "PRODUCCION_A_SUPPLY",
        ("PRODUCCION", "SUPPLY_STG"): "PRODUCCION_A_SUPPLY_STG",
        ("RETORNO", "PRODUCCION"): "RETORNO_A_PRODUCCION",
        ("RETORNO", "SUPPLY_STG"): "RETORNO_A_SUPPLY_STG",

        # CHAROLAS / CRITICALTRAY hacia entradas de almacén.
        ("CHAROLAS", "HOI"): "CHAROLAS_A_HOI",
        ("CHAROLAS", "SUPPLY"): "CHAROLAS_A_SUPPLY",
        ("CHAROLAS", "RACK"): "CHAROLAS_A_RACK",
    }

    # ---------------------------------------------------------
    # 5. CATEGORÍAS AUTOMÁTICAS
    # ---------------------------------------------------------

    categorias_no_productivas = {
        "MOVIMIENTOS_REPETIDOS",
    }

    # Categorías generadas por reglas específicas y generales.

    categorias_generales = {
        "ENTRE_FAMILIAS_LOGISTICAS",
        "MOVIMIENTOS_REPETIDOS",
        "HOI_OTRAS",
        "HOO_OTRAS",
        "RECIBO_OTRAS",
        "OTROS_MOVIMIENTOS",
        "RACK_ENTRE_ALMACENES",
    }

    nombres_categorias = sorted(
        set(reglas_movimientos.values())
        | categorias_generales
    )

    # ---------------------------------------------------------
    # 6. FUNCIONES AUXILIARES DE CLASIFICACIÓN
    # ---------------------------------------------------------

    # Los prefijos más largos tienen prioridad.
    prefijos_ordenados = sorted(
        prefijos_ubicacion,
        key=lambda elemento: len(elemento[0]),
        reverse=True
    )

    def obtener_familia(ubicacion):
        """
        Obtiene la familia física y la familia de clasificación
        de una ubicación.
        """

        if ubicacion is None:
            return "OTRAS", "OTRAS"

        ubicacion = str(ubicacion).strip().upper()

        if not ubicacion:
            return "OTRAS", "OTRAS"

        for prefijo, familia in prefijos_ordenados:

            if ubicacion.startswith(prefijo):

                familia_clasificacion = familias_clasificacion.get(
                    familia,
                    familia
                )

                return familia, familia_clasificacion

        return "OTRAS", "OTRAS"


    def clasificar_movimiento(origen, destino):
        """Clasifica el movimiento usando familias físicas y operativas."""

        familia_origen, clasificacion_origen = obtener_familia(origen)
        familia_destino, clasificacion_destino = obtener_familia(destino)

        par_familias = (clasificacion_origen, clasificacion_destino)

        # Los traslados entre sububicaciones de la misma familia física
        # de rack son repetidos. Entre tipos de rack distintos sí cuentan
        # como movimiento productivo.
        if clasificacion_origen == "RACK" and clasificacion_destino == "RACK":
            if familia_origen == familia_destino:
                categoria = "MOVIMIENTOS_REPETIDOS"
            else:
                categoria = "RACK_ENTRE_ALMACENES"

        # Las reglas explícitas tienen prioridad sobre las automáticas.
        elif par_familias in reglas_movimientos:
            categoria = reglas_movimientos[par_familias]

        # HOI1 -> HOI2 y HOO2 -> HOO3, entre otros movimientos
        # internos de la misma familia, son movimientos repetidos.
        elif (
            clasificacion_origen == clasificacion_destino
            and clasificacion_origen in familias_logisticas
        ):
            categoria = "MOVIMIENTOS_REPETIDOS"

        elif (
            clasificacion_origen in familias_logisticas
            and clasificacion_destino in familias_logisticas
        ):
            categoria = "ENTRE_FAMILIAS_LOGISTICAS"

        elif clasificacion_origen == "HOI":
            categoria = "HOI_OTRAS"
        elif clasificacion_origen == "HOO":
            categoria = "HOO_OTRAS"
        elif clasificacion_origen == "RECIBO":
            categoria = "RECIBO_OTRAS"
        else:
            categoria = "OTROS_MOVIMIENTOS"

        return {
            "familia_origen": familia_origen,
            "familia_destino": familia_destino,
            "clasificacion_origen": clasificacion_origen,
            "clasificacion_destino": clasificacion_destino,
            "categoria": categoria,
        }

    # ---------------------------------------------------------
    # 7. Diagnósticos generales
    # ---------------------------------------------------------

    diagnosticos = {
        "filas_procesadas": 0,
        "filas_excluidas_activity_code": 0,

        # Identificadores y secuencias.
        "cargas_unicas": 0,
        "secuencias_identificadas": 0,
        "secuencias_procesadas": 0,
        "cambios_secuencia": 0,
        "secuencias_incompletas": 0,

        # Calidad de registros.
        "cargas_sin_identificador": 0,
        "registros_invalidos": 0,
        "ubicaciones_desconocidas": 0,

        # Cambios operativos.
        "cambios_usuario": 0,
        "cambios_fecha_turno": 0,

        # Productividad.
        "movimientos_productivos": 0,
        "movimientos_clasificados": 0,
        "movimientos_sin_categoria_especifica": 0,
        "movimientos_excluidos_productividad": 0,
    }


    # ---------------------------------------------------------
    # 7.1. Actividades excluidas
    # ---------------------------------------------------------

    actividades_excluidas = {
        "Location Allocate to Empty Clear Automatic",
        "Cancel Pick",
        "Location Status Change"
        }

    # ---------------------------------------------------------
    # 8. Preparación del cursor y encabezados
    # ---------------------------------------------------------

    iterador = iter(datos)
    centinela = object()

    primera_fila = next(iterador, centinela)

    descripcion = getattr(datos, "description", None)

    if descripcion is not None:
        nombres_columnas = [columna[0] for columna in descripcion]

    elif primera_fila is not centinela and hasattr(primera_fila, "keys"):
        nombres_columnas = list(primera_fila.keys())

    elif isinstance(primera_fila, dict):
        nombres_columnas = list(primera_fila.keys())

    elif primera_fila is centinela:
        nombres_columnas = []

    else:
        raise ValueError(
            "Las tuplas necesitan un cursor con description."
        )

    # Normalizar nombres sin depender de su posición.

    mapa_columnas = {
        str(nombre).strip().lower().replace(" ", "_"): nombre
        for nombre in nombres_columnas
    }

    faltantes = encabezados_requeridos - set(mapa_columnas)

    if faltantes:
        raise ValueError(
            f"Faltan encabezados requeridos: {sorted(faltantes)}"
        )

    indices_columnas = {
        nombre: nombres_columnas.index(mapa_columnas[nombre])
        for nombre in encabezados_requeridos
    }

    # ---------------------------------------------------------
    # 9. Estructuras de acumulación
    # ---------------------------------------------------------

    grupos = {}
    cargas_registradas = set()

    secuencia = None

    # ---------------------------------------------------------
    # 10. Procesamiento de una sola pasada
    # ---------------------------------------------------------

    if primera_fila is centinela:
        filas = iter((centinela,))
    else:
        filas = chain(
            (primera_fila,),
            iterador,
            (centinela,)
        )

    for fila in filas:

        es_fin = fila is centinela

        if not es_fin:
            diagnosticos["filas_procesadas"] += 1

            # Obtener valores sin depender del orden.

            valores = {}

            for nombre in encabezados_requeridos:
                columna = mapa_columnas[nombre]

                if isinstance(fila, dict):
                    valor = fila[columna]

                elif hasattr(fila, "keys"):
                    valor = fila[columna]

                else:
                    valor = fila[indices_columnas[nombre]]

                valores[nombre] = valor

            
            # -------------------------------------------------
            # 10.1. Ignorar actividades no productivas
            # -------------------------------------------------

            if (
                valores["activity_code"] is not None and str(valores["activity_code"]).strip() in actividades_excluidas
            ):
                diagnosticos["filas_excluidas_activity_code"] += 1
                continue

            load_actual = valores["load_number"]

            if load_actual is None or not str(load_actual).strip():
                load_actual = None
                diagnosticos["cargas_sin_identificador"] += 1
                diagnosticos["registros_invalidos"] += 1

            else:
                load_actual = str(load_actual).strip()

            # ----------------------------------
            # Obtencion del usuario actual
            # ----------------------------------

            usuario_actual = valores["user_id"]

            if usuario_actual is None or not str(usuario_actual).strip():
                usuario_actual = "(SIN USUARIO)"
            else:
                usuario_actual = str(usuario_actual).strip()

        else:
            load_actual = None

        # -----------------------------------------------------
        # 11. Detectar el final de una secuencia
        # -----------------------------------------------------

        if secuencia is not None and (
            es_fin
            or load_actual != secuencia["load_number"]
            or usuario_actual != secuencia["usuario"]
        ):

            diagnosticos["secuencias_procesadas"] += 1

            if not es_fin:
                diagnosticos["cambios_secuencia"] += 1

            # Registrar cambios detectados dentro de la secuencia.

            # El cambio de usuario provoca el cierre de la secuencia actual.
            if not es_fin and usuario_actual != secuencia["usuario"]:
                diagnosticos["cambios_usuario"] += 1

            if secuencia["cambio_fecha_turno"]:
                diagnosticos["cambios_fecha_turno"] += 1

            origen = secuencia["origen"]
            destino = secuencia["destino"]

            # -------------------------------------------------
            # 12. Validar el movimiento
            # -------------------------------------------------

            movimiento_valido = (
                origen is not None
                and destino is not None
                and secuencia["fecha_valida"]
            )

            if not movimiento_valido:
                diagnosticos["secuencias_incompletas"] += 1

            # La secuencia se asigna al primer registro.

            if secuencia["fecha_laboral"] is not None:

                clave_grupo = (
                    secuencia["fecha_laboral"],
                    secuencia["usuario"],
                    secuencia["turno"]
                )

                if clave_grupo not in grupos:
                    grupos[clave_grupo] = {
                        "cargas_unicas": 0,
                        "secuencias_procesadas": 0,
                        "_cargas_registradas": set(),
                        "movimientos_productivos": 0,
                        "movimientos_excluidos_productividad": 0,
                        "categorias": {
                            categoria: 0
                            for categoria in nombres_categorias
                        },
                        "detalle_ubicaciones": {},
                        "detalle_por_categoria": {
                            categoria: {}
                            for categoria in nombres_categorias
                        }
                    }

                grupo = grupos[clave_grupo]

                grupo["secuencias_procesadas"] += 1
                grupo["_cargas_registradas"].add(secuencia["load_number"])

                
                # -------------------------------------------------
                # 13. CLASIFICAR MOVIMIENTOS VÁLIDOS
                # -------------------------------------------------

                if movimiento_valido:

                    resultado_clasificacion = clasificar_movimiento(
                        origen,
                        destino
                    )

                    categoria = resultado_clasificacion["categoria"]

                    familia_origen = resultado_clasificacion["familia_origen"]

                    familia_destino = resultado_clasificacion["familia_destino"]

                    # -------------------------------------------------
                    # 14. ACTUALIZAR CONTADORES
                    # -------------------------------------------------

                    grupo["categorias"][categoria] += 1

                    diagnosticos["movimientos_clasificados"] += 1

                    # Movimientos productivos y no productivos.

                    if categoria in categorias_no_productivas:

                        grupo["movimientos_excluidos_productividad"] += 1

                        diagnosticos["movimientos_excluidos_productividad"] += 1

                    else:

                        grupo["movimientos_productivos"] += 1

                        diagnosticos["movimientos_productivos"] += 1

                    # Movimientos sin clasificación específica.

                    if categoria == "OTROS_MOVIMIENTOS":

                        diagnosticos[
                            "movimientos_sin_categoria_especifica"
                        ] += 1

                    # Ubicaciones desconocidas.

                    if familia_origen == "OTRAS":

                        diagnosticos["ubicaciones_desconocidas"] += 1

                    if familia_destino == "OTRAS":

                        diagnosticos["ubicaciones_desconocidas"] += 1

                    # -------------------------------------------------
                    # 15. DETALLES DE UBICACIONES
                    # -------------------------------------------------

                    clave_detalle = (origen, destino)

                    # Detalle general.

                    detalle = grupo["detalle_ubicaciones"]

                    detalle[clave_detalle] = (
                        detalle.get(clave_detalle, 0) + 1
                    )

                    # Detalle por categoría.

                    detalle_categoria = grupo["detalle_por_categoria"][categoria]

                    detalle_categoria[clave_detalle] = (
                        detalle_categoria.get(clave_detalle, 0) + 1
                    )

                    # Guardar último destino para continuación de carga.

                    ultimo_destino = destino

                    ultimo_load = secuencia["load_number"]



                    # -------------------------------------------------

            # La secuencia anterior ya fue procesada.
            secuencia = None

        # El centinela permite finalizar la última secuencia.

        if es_fin:
            break

        # -----------------------------------------------------
        # 16. Ignorar filas sin identificador
        # -----------------------------------------------------

        if load_actual is None:
            continue

        # -----------------------------------------------------
        # 17. Iniciar una nueva secuencia
        # -----------------------------------------------------

        if secuencia is None:

            diagnosticos["secuencias_identificadas"] += 1

            cargas_registradas.add(load_actual)

            # Fecha inicial.

            try:
                fecha_hora = datetime.strptime(
                    str(valores["last_updated_date"]).strip(),
                    "%Y-%m-%d %H:%M:%S"
                )

                fecha_valida = True

            except (ValueError, TypeError, AttributeError):
                fecha_hora = None
                fecha_valida = False

                diagnosticos["registros_invalidos"] += 1

            fecha_laboral = None
            turno = None

            if fecha_valida:

                hora = fecha_hora.hour

                if hora < 7:
                    fecha_laboral = (
                        fecha_hora.date()
                        - timedelta(days=1)
                    ).strftime("%Y-%m-%d")

                    turno = "23:00-07:00"

                elif hora < 15:
                    fecha_laboral = fecha_hora.strftime("%Y-%m-%d")
                    turno = "07:00-15:00"

                elif hora < 23:
                    fecha_laboral = fecha_hora.strftime("%Y-%m-%d")
                    turno = "15:00-23:00"

                else:
                    fecha_laboral = fecha_hora.strftime("%Y-%m-%d")
                    turno = "23:00-07:00"

            usuario = valores["user_id"]

            if usuario is None or not str(usuario).strip():
                usuario = "(SIN USUARIO)"
            else:
                usuario = str(usuario).strip()

            origen = valores["from_location"]


            # Si es una continuación de la misma carga,
            # utilizar el último destino de la secuencia anterior.
            if (
                secuencia is None
                and 'ultimo_destino' in locals()
                and ultimo_destino is not None
            ):
                if load_actual == ultimo_load:
                    origen = ultimo_destino


            if origen is not None:
                origen = str(origen).strip().upper() or None

            destino = valores["to_location"]

            if destino is not None:
                destino = str(destino).strip().upper() or None

            secuencia = {
                "load_number": load_actual,
                "origen": origen,
                "destino": destino,
                "fecha_laboral": fecha_laboral,
                "usuario": usuario,
                "turno": turno,
                "fecha_valida": fecha_valida,
                "cambio_usuario": False,
                "cambio_fecha_turno": False
            }

            continue

        # -----------------------------------------------------
        # 18. Continuar una secuencia existente
        # -----------------------------------------------------

        usuario_actual = valores["user_id"]

        if usuario_actual is None or not str(usuario_actual).strip():
            usuario_actual = "(SIN USUARIO)"
        else:
            usuario_actual = str(usuario_actual).strip()

        if usuario_actual != secuencia["usuario"]:
            secuencia["cambio_usuario"] = True

        # El destino siempre se actualiza.
        # El origen permanece siendo el de la primera fila.

        destino = valores["to_location"]

        if destino is not None:
            destino = str(destino).strip().upper() or None

        secuencia["destino"] = destino

        # Detectar cambios de fecha laboral o turno.

        try:
            fecha_actual = datetime.strptime(
                str(valores["last_updated_date"]).strip(),
                "%Y-%m-%d %H:%M:%S"
            )

            hora = fecha_actual.hour

            if hora < 7:
                fecha_actual_laboral = (
                    fecha_actual.date()
                    - timedelta(days=1)
                ).strftime("%Y-%m-%d")

                turno_actual = "23:00-07:00"

            elif hora < 15:
                fecha_actual_laboral = fecha_actual.strftime("%Y-%m-%d")
                turno_actual = "07:00-15:00"

            elif hora < 23:
                fecha_actual_laboral = fecha_actual.strftime("%Y-%m-%d")
                turno_actual = "15:00-23:00"

            else:
                fecha_actual_laboral = fecha_actual.strftime("%Y-%m-%d")
                turno_actual = "23:00-07:00"

            if (
                fecha_actual_laboral != secuencia["fecha_laboral"]
                or turno_actual != secuencia["turno"]
            ):
                secuencia["cambio_fecha_turno"] = True

        except (ValueError, TypeError, AttributeError):

            secuencia["fecha_valida"] = False
            diagnosticos["registros_invalidos"] += 1

    # ---------------------------------------------------------
    # 19. Construir resultados
    # ---------------------------------------------------------

    diagnosticos["cargas_unicas"] = len(cargas_registradas)     # cuenta las loads diferentes que hay en el archivo o que son cargadas al archivo, no importa si la load se proceso varias veces, es contada solo una vez.

    lista_reportes = []

    for clave, grupo in sorted(grupos.items()):

        fecha, usuario, turno = clave

        lista_reportes.append({
            "fecha_laboral": fecha,
            "usuario": usuario,
            "turno": turno,

            "secuencias_procesadas": grupo["secuencias_procesadas"],
            "cargas_unicas": len(grupo["_cargas_registradas"]),

            "movimientos_productivos": grupo["movimientos_productivos"],

            "movimientos_excluidos_productividad": grupo[
                "movimientos_excluidos_productividad"
            ],

            "categorias": grupo["categorias"],

            "detalle_ubicaciones": grupo["detalle_ubicaciones"],

            "detalle_por_categoria": grupo["detalle_por_categoria"]
        })

    # ---------------------------------------------------------
    # 20. Diagnóstico general
    # ---------------------------------------------------------

    print("\n========== DIAGNÓSTICO DE PRODUCTIVIDAD ==========")

    for indicador, cantidad in diagnosticos.items():
        print(f"{indicador:42}: {cantidad}")

    print("==================================================\n")

    return {
        "diagnosticos": diagnosticos,
        "reportes": lista_reportes
    }



def mostrar_reporte_en_pantalla(lista_reporte):
    """
    Presenta los resultados de productividad.
    No procesa ni modifica los registros originales.
    """

    if not lista_reporte or not lista_reporte.get("reportes"):
        print("No existen movimientos para mostrar.")
        return

    nombres = {
        "RACK_A_HOO": "Rack → HOO",
        "RACK_A_RECIBO": "Rack → Recibo",
        "RACK_A_EMBARQUE": "Rack → Embarque",
        "RACK_A_HOI": "Rack → HOI",
        "RACK_A_SUPPLY": "Rack → Supply",
        "RACK_A_PRODUCCION": "Rack → Producción",
        "HOI_A_RACK": "HOI → Rack",
        "HOI_A_PRODUCCION": "HOI → Producción",
        "HOI_A_RECIBO": "HOI → Recibo",
        "HOI_A_EMBARQUE": "HOI → Embarque",
        "HOI_A_SUPPLY": "HOI → Supply",
        "HOO_A_RACK": "HOO → Rack",
        "HOO_A_PRODUCCION": "HOO → Producción",
        "HOO_A_EMBARQUE": "HOO → Embarque",
        "HOO_A_RECIBO": "HOO → Recibo",
        "HOO_A_SUPPLY": "HOO → Supply",
        "RECIBO_A_RACK": "Recibo → Rack",
        "RECIBO_A_HOI": "Recibo → HOI",
        "RECIBO_A_SUPPLY": "Recibo → Supply",
        "RECIBO_A_HOO": "Recibo → HOO",
        "SUPPLY_A_RACK": "Supply → Rack",
        "SUPPLY_A_PRODUCCION": "Supply → Producción",
        "SUPPLY_A_EMBARQUE": "Supply → Embarque",
        "SUPPLY_A_RECIBO": "Supply → Recibo",
        "PRODUCCION_A_WH": "Producción/Retorno → HOI",
        "PRODUCCION_A_SUPPLY": "Producción → Supply",
        "RACK_A_SUPPLY_STG": "Rack → Bahías Supply (ASH/AST)",
        "HOO_A_SUPPLY_STG": "HOO → Bahías Supply (ASH/AST)",
        "SUPPLY_A_SUPPLY_STG": "HO0/HO1 → Bahías Supply (ASH/AST)",
        "PRODUCCION_A_SUPPLY_STG": "Producción/FINISH → Bahías Supply (ASH/AST)",
        "RETORNO_A_PRODUCCION": "RTN → Producción (STG)",
        "RETORNO_A_SUPPLY_STG": "RTN → Bahías Supply (ASH/AST)",
        "CHAROLAS_A_HOI": "Charolas → HOI",
        "CHAROLAS_A_SUPPLY": "Charolas → HO0/HO1",
        "CHAROLAS_A_RACK": "Charolas → Rack",
        "RACK_ENTRE_ALMACENES": "Rack → otro tipo de Rack",
        "ENTRE_FAMILIAS_LOGISTICAS": "Entre familias logísticas",
        "HOI_OTRAS": "HOI → otras ubicaciones",
        "HOO_OTRAS": "HOO → otras ubicaciones",
        "RECIBO_OTRAS": "Recibo → otras ubicaciones",
        "MOVIMIENTOS_REPETIDOS": "Movimientos repetidos",
        "OTROS_MOVIMIENTOS": "Otros movimientos"
    }

    reportes = lista_reporte["reportes"]

    fecha_actual = None

    print("\n" + "=" * 65)
    print("             REPORTE DE PRODUCTIVIDAD LOGÍSTICA")
    print("=" * 65)

    for reporte in reportes:

        if reporte["fecha_laboral"] != fecha_actual:

            fecha_actual = reporte["fecha_laboral"]

            print(f"\n\nFECHA LABORAL: {fecha_actual}")
            print("-" * 65)

        print(f"\nUsuario : {reporte['usuario']}")
        print(f"Turno   : {reporte['turno']}")

        print(f"Cargas / secuencias : {reporte['cargas_unicas']}")
        print(
            f"Movimientos productivos: "
            f"{reporte['movimientos_productivos']}"
        )

        print("\nCLASIFICACIÓN DE MOVIMIENTOS")

        for categoria, nombre in nombres.items():
            
            cantidad = reporte["categorias"].get(categoria, 0)

            if cantidad > 0:
                
                if categoria == "ENTRE_FAMILIAS_LOGISTICAS":
                    print(f"  {nombre:35}: {cantidad:>6} - HOO2 a HO03, HOI1 a HOI2, RTN01 a RTNMOL")
                    continue
                
                print(f"  {nombre:35}: {cantidad:>6}")

        # =========================================================================
        # ======== Impresion de los movimientos extraños o no comtemplados ========
        # =========================================================================

        categorias = ["HOI_OTRAS", "HOO_OTRAS", "RECIBO_OTRAS", "OTROS_MOVIMIENTOS", "MOVIMIENTOS_REPETIDOS"]

        for cat in categorias:
            datos = reporte["detalle_por_categoria"].get(cat)

            if datos:
                print(f"\n\t {cat}")
                for (origen, destino), cantidad in datos.items():
                    print(f"{origen} -> {destino}: {cantidad}")

            
        """
        otros = reporte["detalle_por_categoria"]["OTROS_MOVIMIENTOS"]
        if otros:

            #print("\nFecha:", reporte["fecha_laboral"])
            #print("Usuario:", reporte["usuario"])
            #print("Turno:", reporte["turno"])

            print("\nOTROS MOVIMIENTOS:")

            for (origen, destino), cantidad in otros.items():
                print(f"{origen} -> {destino}: {cantidad}")
        """
                
        print("\n" + "=" * 100)

        #break


def mostrar_reporte_en_pantalla_consolidado(lista_reporte):
    """
    Presenta el reporte de productividad agrupado por fecha y turno.
    """
    if not lista_reporte or not lista_reporte.get("reportes"):
        print("No existen movimientos para mostrar.")
        return

    from tabulate import tabulate
    import shutil

    nombres = {
        "RACK_A_HOO": "Rack-HOO",
        "RACK_A_RECIBO": "Rack-Recibo",
        "RACK_A_EMBARQUE": "Rack-Emb",
        "RACK_A_HOI": "Rack-HOI",
        "RACK_A_SUPPLY": "Rack-Supply",
        "RACK_A_PRODUCCION": "Rack-Prod",
        "HOI_A_RACK": "HOI-Rack",
        "HOI_A_PRODUCCION": "HOI-Prod",
        "HOI_A_RECIBO": "HOI-Rec",
        "HOI_A_EMBARQUE": "HOI-Emb",
        "HOI_A_SUPPLY": "HOI-Supply",
        "HOO_A_RACK": "HOO-Rack",
        "HOO_A_PRODUCCION": "HOO-Prod",
        "HOO_A_EMBARQUE": "HOO-Emb",
        "HOO_A_RECIBO": "HOO-Rec",
        "HOO_A_SUPPLY": "HOO-Supply",
        "RECIBO_A_RACK": "Rec-Rack",
        "RECIBO_A_HOI": "Rec-HOI",
        "RECIBO_A_SUPPLY": "Rec-Supply",
        "RECIBO_A_HOO": "Rec-HOO",
        "SUPPLY_A_RACK": "Supply-Rack",
        "SUPPLY_A_PRODUCCION": "Supply-Prod",
        "SUPPLY_A_EMBARQUE": "Supply-Emb",
        "SUPPLY_A_RECIBO": "Supply-Rec",
        "PRODUCCION_A_SUPPLY": "Prod-Supply",
        "RACK_A_SUPPLY_STG": "Rack-ASH/AST",
        "HOO_A_SUPPLY_STG": "HOO-ASH/AST",
        "SUPPLY_A_SUPPLY_STG": "Supply-ASH/AST",
        "PRODUCCION_A_SUPPLY_STG": "Prod-ASH/AST",
        "RETORNO_A_PRODUCCION": "RTN-STG",
        "RETORNO_A_SUPPLY_STG": "RTN-ASH/AST",
        "CHAROLAS_A_HOI": "Charolas-HOI",
        "CHAROLAS_A_SUPPLY": "Charolas-Supply",
        "CHAROLAS_A_RACK": "Charolas-Rack",
        "RACK_ENTRE_ALMACENES": "Rack-Rack almacenes",
        "PRODUCCION_A_WH": "Prod-HOI",
        "ENTRE_FAMILIAS_LOGISTICAS": "Entre familias",
        "HOI_OTRAS": "HOI-Otras",
        "HOO_OTRAS": "HOO-Otras",
        "RECIBO_OTRAS": "Rec-Otras",
        "MOVIMIENTOS_REPETIDOS": "Repetidos",
        "OTROS_MOVIMIENTOS": "Otros"
    }

    reportes = lista_reporte["reportes"]
    fechas = {}

    for reporte in reportes:
        fecha = reporte["fecha_laboral"]
        turno = reporte["turno"]
        fechas.setdefault(fecha, {}).setdefault(turno, []).append(reporte)

    ancho_pantalla = shutil.get_terminal_size((120, 30)).columns
    ancho_linea = min(ancho_pantalla, 100)

    print("\n" + "=" * ancho_linea)
    print("       REPORTE GENERAL DE PRODUCTIVIDAD")
    print("=" * ancho_linea)

    for fecha, turnos in fechas.items():
        print(f"\nFECHA LABORAL: {fecha}")
        print("=" * ancho_linea)

        for turno, registros in turnos.items():
            print(f"\nTURNO: {turno}")
            print("-" * ancho_linea)

            # 1. Recortar nombres muy largos si es necesario para evitar desbordes
            usuarios = [str(r["usuario"])[:12] for r in registros]

            # 2. Calcular ancho real dinámico (incluyendo 2 espacios de separación de tabulate)
            ancho_categoria = 18  # "MOV. PRODUCTIVOS" mide 16 + 2 espacios
            ancho_total = 9       # "TOTAL" mide 5 + margen + 2 espacios
            ancho_max_usuario = max((len(u) for u in usuarios), default=5)
            ancho_columna_usuario = max(ancho_max_usuario, 6) + 2

            espacio_disponible = ancho_pantalla - ancho_categoria - ancho_total
            max_columnas = max(1, espacio_disponible // ancho_columna_usuario)

            filas = []

            for categoria, nombre in nombres.items():
                cantidades = [r["categorias"].get(categoria, 0) for r in registros]
                if not any(cantidades):
                    continue
                filas.append([nombre] + cantidades + [sum(cantidades)])

            filas.append(
                ["CARGAS"] +
                [r["cargas_unicas"] for r in registros] +
                [sum(r["cargas_unicas"] for r in registros)]
            )

            filas.append(
                ["MOV. PRODUCTIVOS"] +
                [r["movimientos_productivos"] for r in registros] +
                [sum(r["movimientos_productivos"] for r in registros)]
            )

            # 3. Imprimir en bloques respetando el ancho real
            for inicio in range(0, len(usuarios), max_columnas):
                fin = inicio + max_columnas
                es_ultimo_bloque = fin >= len(usuarios)

                encabezados = ["CATEGORÍA"] + usuarios[inicio:fin]
                if es_ultimo_bloque:
                    encabezados.append("TOTAL TURNO")

                filas_grupo = []
                for fila in filas:
                    valores = fila[1 + inicio:1 + fin]
                    nueva_fila = [fila[0]] + valores
                    # Solo agregamos el total general en el último bloque de columnas
                    if es_ultimo_bloque:
                        nueva_fila.append(fila[-1])
                    filas_grupo.append(nueva_fila)

                print(
                    tabulate(
                        filas_grupo,
                        headers=encabezados,
                        tablefmt="simple",
                        numalign="right",
                        stralign="left"
                    )
                )

                if not es_ultimo_bloque:
                    print("\n--- SIGUIENTES USUARIOS ---\n")

            print()

    print("=" * ancho_linea)
