
import pandas as pd


CATEGORIAS_ESPECIALES = [
    "HOI_OTRAS",
    "HOO_OTRAS",
    "RECIBO_OTRAS",
    "OTROS_MOVIMIENTOS",
    "MOVIMIENTOS_REPETIDOS",
]


def preparar_datos(lista_reporte):

    # No modificar la información recibida.
    reportes = lista_reporte["reportes"]

    filas_reportes = []
    filas_categorias = []
    filas_detalles = []

    for reporte in reportes:

        # Información general
        base = {
            "fecha_laboral": reporte["fecha_laboral"],
            "usuario": reporte["usuario"],
            "turno": reporte["turno"],
            "cargas_unicas": reporte["cargas_unicas"],
            "movimientos_productivos": reporte["movimientos_productivos"],
            "secuencias_procesadas": reporte["secuencias_procesadas"],
            "movimientos_excluidos_productividad": reporte["movimientos_excluidos_productividad"],
            }

        filas_reportes.append(base)

        # Categorías y cantidades
        for categoria, cantidad in reporte["categorias"].items():

            filas_categorias.append({
                **base,
                "categoria": categoria,
                "cantidad": cantidad,
            })

        # Detalles por categoría
        for categoria, movimientos in reporte["detalle_por_categoria"].items():

            for ubicaciones, cantidad in movimientos.items():

                origen, destino = ubicaciones

                filas_detalles.append({
                    **base,
                    "categoria": categoria,
                    "origen": origen,
                    "destino": destino,
                    "cantidad": cantidad,
                })

    df_reportes = pd.DataFrame(filas_reportes)

    df_categorias = pd.DataFrame(
        filas_categorias,
        columns=[
            "fecha_laboral",
            "usuario",
            "turno",
            "cargas_unicas",
            "movimientos_productivos",
            "secuencias_procesadas",
            "movimientos_excluidos_productividad",
            "categoria",
            "cantidad",
        ]
    )

    df_detalles = pd.DataFrame(
        filas_detalles,
        columns=[
            "fecha_laboral",
            "usuario",
            "turno",
            "cargas_unicas",
            "movimientos_productivos",
            "secuencias_procesadas",
            "movimientos_excluidos_productividad",
            "categoria",
            "origen",
            "destino",
            "cantidad",
        ]
    )

    # Conversión auxiliar para facilitar filtros por fecha.
    if not df_reportes.empty:
        df_reportes["fecha_laboral"] = pd.to_datetime(
            df_reportes["fecha_laboral"],
            errors="coerce"
        )

    if not df_categorias.empty:
        df_categorias["fecha_laboral"] = pd.to_datetime(
            df_categorias["fecha_laboral"],
            errors="coerce"
        )

    if not df_detalles.empty:
        df_detalles["fecha_laboral"] = pd.to_datetime(
            df_detalles["fecha_laboral"],
            errors="coerce"
        )

    return df_reportes, df_categorias, df_detalles


def filtrar_datos(
    df,
    usuarios=None,
    fechas=None,
    turnos=None
):

    resultado = df.copy()

    if usuarios:
        resultado = resultado[
            resultado["usuario"].isin(usuarios)
        ]

    if fechas:
        resultado = resultado[
            resultado["fecha_laboral"].isin(fechas)
        ]

    if turnos:
        resultado = resultado[
            resultado["turno"].isin(turnos)
        ]

    return resultado


def obtener_categorias(df_categorias):

    if df_categorias.empty:
        return []

    return sorted(
        df_categorias["categoria"].dropna().unique().tolist()
    )


def obtener_categorias_especiales(df_detalles):

    if df_detalles.empty:
        return []

    disponibles = df_detalles["categoria"].unique()

    return [
        categoria
        for categoria in CATEGORIAS_ESPECIALES
        if categoria in disponibles
    ]
