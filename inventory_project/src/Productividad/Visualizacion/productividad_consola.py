

def mostrar_reporte(lista_reporte):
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
        "CHAROLAS_A_PRODUCCION": "Charolas → Produccion",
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
                print(f"\n\t -- {cat} -- \n")
                for (origen, destino), cantidad in datos.items():
                    print(f"{origen} -> {destino}: {cantidad}")

                
        print("\n" + "=" * 100)
    

    """
    Esta parte es importante, imprime los resultados del diccionario devuelto por la funcion resumen de productividad por usuario y asi puedes comparar lo mostrado en los reportes de las graficas con streamlit.
    
    print("\n\n\nTOTAL DE REPORTES:")
    print(len(lista_reporte["reportes"]))

    print("\nCAMPOS GENERALES:")
    pprint.pprint(lista_reporte["reportes"][0].keys())

    print("\nTIPOS DE DATOS:")
    for campo, valor in lista_reporte["reportes"][0].items():
        print(campo, type(valor).__name__)

    print("\nEJEMPLOS DE DETALLES:")
    for reporte in lista_reporte["reportes"]:

        for categoria, movimientos in reporte[
            "detalle_por_categoria"
        ].items():

            if movimientos:
                print("Categoría:", categoria)
                pprint.pprint(movimientos)
                break

        else:
            continue

        break
    """


def mostrar_reporte_filtrado(lista_reporte, usuarios=None, turno=None):
    """
    Filtra los reportes por usuario(s) y/o turno de forma opcional.
    - usuarios: str (ej. "juan" o "juan, pedro, maria")
    - turno: str (ej. "07:00 - 15:00" o "Turno 1")
    """
    if not lista_reporte or not lista_reporte.get("reportes"):
        return lista_reporte

    reportes_filtrados = lista_reporte["reportes"]

    # 1. Filtrar por usuario o grupo de usuarios
    if usuarios:
        # Limpia espacios y convierte a minúsculas para evitar errores de dedo
        lista_usuarios = [u.strip().lower() for u in usuarios.split(",") if u.strip()]
        
        reportes_filtrados = [
            r for r in reportes_filtrados 
            if str(r.get("usuario", "")).strip().lower() in lista_usuarios
        ]

    # 2. Filtrar por turno
    if turno:
        turno_buscado = str(turno).strip().lower()
        
        reportes_filtrados = [
            r for r in reportes_filtrados 
            # Usa 'in' para que coincida aunque escribas solo "7 am" o el texto completo
            if turno_buscado in str(r.get("turno", "")).strip().lower()
        ]

    # Devuelve una copia de la estructura original pero solo con los datos filtrados
    resultado = lista_reporte.copy()
    resultado["reportes"] = reportes_filtrados
    return resultado


def menu_reportes(lista_reporte):
    """
    Menú interactivo en consola para filtrar y mostrar reportes.
    Maneja entradas vacías, opciones inválidas y búsquedas sin resultados.
    """
    # 1. Validación inicial de datos
    if not lista_reporte or not lista_reporte.get("reportes"):
        print("Error: No hay datos cargados para generar reportes.")
        return

    while True:
        print("\n" + "=" * 45)
        print("      MENÚ DE REPORTE DE PRODUCTIVIDAD")
        print("=" * 45)
        print("1. Ver reporte completo (Todos)")
        print("2. Filtrar por usuario(s)")
        print("3. Filtrar por turno")
        print("4. Filtrar por usuario(s) y turno")
        print("0. Salir")
        print("-" * 45)

        opcion = input("Selecciona una opción: ").strip()

        # Alternativa si no ingresa nada
        if not opcion:
            print("⚠️ No ingresaste ninguna opción. Intenta de nuevo.")
            continue

        # Salir del menú
        if opcion == "0":
            print("Saliendo del menú de reportes...")
            break

        # Opción 1: Reporte completo
        elif opcion == "1":
            mostrar_reporte(lista_reporte)

        # Opción 2: Solo por usuario(s)
        elif opcion == "2":
            usuarios = input("Ingresa el usuario (o varios separados por coma ','): ").strip()
            if not usuarios:
                print("⚠️ Operación cancelada: No escribiste ningún usuario.")
                continue
            
            datos_filtrados = mostrar_reporte_filtrado(lista_reporte, usuarios=usuarios)
            _verificar_y_mostrar(datos_filtrados)

        # Opción 3: Solo por turno
        elif opcion == "3":
            turno = _seleccionar_turno()
            if not turno:
                continue  # El usuario canceló o ingresó algo vacío
            
            datos_filtrados = mostrar_reporte_filtrado(lista_reporte, turno=turno)
            _verificar_y_mostrar(datos_filtrados)

        # Opción 4: Filtro combinado
        elif opcion == "4":
            usuarios = input("Ingresa el usuario (o varios separados por coma ','): ").strip()
            if not usuarios:
                print("⚠️ Operación cancelada: No escribiste ningún usuario.")
                continue

            turno = _seleccionar_turno()
            if not turno:
                continue

            datos_filtrados = mostrar_reporte_filtrado(lista_reporte, usuarios=usuarios, turno=turno)
            _verificar_y_mostrar(datos_filtrados)

        # Alternativa si ingresa cualquier otra letra o número
        else:
            print(f"❌ Opción '{opcion}' no válida. Elige un número del 0 al 4.")


def _seleccionar_turno():
    """Submenú auxiliar para evitar errores al escribir el turno."""
    print("\nSelecciona el turno:")
    print("  1. Turno 1 (7 am a 3 pm)")
    print("  2. Turno 2 (3 pm a 11 pm)")
    print("  3. Turno 3 (11 pm a 7 am)")
    print("  4. Escribir turno manualmente")
    
    op_turno = input("Elige una opción (Enter para cancelar): ").strip()

    if not op_turno:
        print("⚠️ Selección de turno cancelada.")
        return None
    elif op_turno == "1":
        # Ajusta este texto exactamente a como viene en tu reporte['turno']
        return "7 am a 3 pm" 
    elif op_turno == "2":
        return "3 pm a 11 pm"
    elif op_turno == "3":
        return "11 pm a 7 am"
    elif op_turno == "4":
        manual = input("Escribe el nombre u horario del turno: ").strip()
        if not manual:
            print("⚠️ No escribiste ningún turno.")
            return None
        return manual
    else:
        print("❌ Opción de turno no válida.")
        return None


def _verificar_y_mostrar(datos_filtrados):
    """Valida si el filtro arrojó resultados antes de imprimir."""
    if not datos_filtrados.get("reportes"):
        print("\n🔍 No se encontraron movimientos con los filtros ingresados. Verifica los nombres o el turno.")
    else:
        mostrar_reporte(datos_filtrados)
