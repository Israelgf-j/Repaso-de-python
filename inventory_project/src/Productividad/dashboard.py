import sys
import pathlib
import streamlit as st
import pandas as pd
import pickle
import pathlib
from graficas import aplicar_linea_meta

# Agrega la carpeta 'inventory_project' a las rutas de búsqueda de Python
ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.Productividad.consultas import (
    preparar_datos,
    filtrar_datos,
    obtener_categorias,
    obtener_categorias_especiales,
)

from src.Productividad.graficas import crear_grafica


# --------------------------------------------------
# CONFIGURACIÓN
# --------------------------------------------------

st.set_page_config(
    page_title="Productividad Logística",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard de Productividad Logística")

st.caption(
    "Análisis interactivo de movimientos, usuarios, "
    "turnos y ubicaciones."
)


# --------------------------------------------------
# CARGA DE INFORMACIÓN
# --------------------------------------------------

@st.cache_data(show_spinner=False)
def cargar_datos():

    ruta_datos = (
        pathlib.Path(__file__).resolve().parent
        / "datos_productividad.pkl"
    )

    if not ruta_datos.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {ruta_datos}"
        )

    with open(ruta_datos, "rb") as archivo:
        resultado = pickle.load(archivo)

    return preparar_datos(resultado)


try:

    df_reportes, df_categorias, df_detalles = cargar_datos()

    st.write("Reportes:", df_reportes.shape)
    st.write("Categorías:", df_categorias.shape)
    st.write("Detalles:", df_detalles.shape)

except Exception as error:

    st.error("Error al cargar los datos de productividad.")
    st.exception(error)
    st.stop()


st.success("Los tres DataFrames se cargaron correctamente.")


# --------------------------------------------------
# FILTROS GENERALES
# --------------------------------------------------

st.sidebar.header("Filtros")

usuarios_disponibles = sorted(
    df_reportes["usuario"].dropna().unique().tolist()
)

turnos_disponibles = sorted(
    df_reportes["turno"].dropna().unique().tolist()
)

fechas_disponibles = sorted(
    df_reportes["fecha_laboral"].dropna().unique().tolist()
)

usuarios = st.sidebar.multiselect(
    "Usuarios",
    usuarios_disponibles,
    default=usuarios_disponibles
)

turnos = st.sidebar.multiselect(
    "Turnos",
    turnos_disponibles,
    default=turnos_disponibles
)

fechas = st.sidebar.multiselect(
    "Fechas laborales",
    fechas_disponibles,
    default=fechas_disponibles,
    format_func=lambda x: x.strftime("%Y-%m-%d")
)


# --- Aqui ponemos una herramienta para poner la barra de los movimientos de un monta y un patin, el limite de los 140 y 160---
st.sidebar.divider()
st.sidebar.subheader("Línea de referencia / Meta")

mostrar_meta = st.sidebar.toggle("Activar línea de meta", value=False)

valor_meta1 = st.sidebar.number_input("Valor de la meta", value=140, step=10, disabled=not mostrar_meta)
valor_meta2 = st.sidebar.number_input("Valor de la meta", value=160, step=10, disabled=not mostrar_meta)

color_meta1 = st.sidebar.color_picker("Color de línea", value="#FF0000", disabled=not mostrar_meta)
color_meta2 = st.sidebar.color_picker("Color de línea", value="#FFD500", disabled=not mostrar_meta)

# --------------------------------------------------
# APLICAR FILTROS
# --------------------------------------------------

reportes = filtrar_datos(
    df_reportes,
    usuarios,
    fechas,
    turnos
)

categorias = filtrar_datos(
    df_categorias,
    usuarios,
    fechas,
    turnos
)

detalles = filtrar_datos(
    df_detalles,
    usuarios,
    fechas,
    turnos
)


# --------------------------------------------------
# INDICADORES GENERALES
# --------------------------------------------------

st.header("Resumen general")

col1, col2, col3, col4 = st.columns(4)

total_movimientos = reportes[
    "movimientos_productivos"
].sum()

total_usuarios = reportes["usuario"].nunique()

total_turnos = reportes["turno"].nunique()

total_cargas = reportes["cargas_unicas"].sum()

col1.metric(
    "Movimientos productivos",
    f"{total_movimientos:,.0f}"
)

col2.metric(
    "Usuarios",
    f"{total_usuarios:,.0f}"
)

col3.metric(
    "Turnos",
    f"{total_turnos:,.0f}"
)

col4.metric(
    "Cargas únicas",
    f"{total_cargas:,.0f}"
)


# --------------------------------------------------
# NAVEGACIÓN
# --------------------------------------------------

tab1, tab2, tab3, tab4 = st.tabs([
    "General",
    "Usuarios",
    "Categorías",
    "Constructor de gráficas"
])


# --------------------------------------------------
# TAB 1: GENERAL
# --------------------------------------------------

with tab1:

    st.subheader("Productividad por fecha")

    if not reportes.empty:

        grafica = (
            reportes.groupby(
                "fecha_laboral"
            )["movimientos_productivos"]
            .sum()
            .reset_index()
        )

        fig = crear_grafica(
            grafica,
            "fecha_laboral",
            "movimientos_productivos",
            "Líneas",
            titulo="Movimientos productivos por fecha"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# --------------------------------------------------
# TAB 2: USUARIOS
# --------------------------------------------------

with tab2:

    st.subheader("Comparación de usuarios")

    if not reportes.empty:

        fig = crear_grafica(
            reportes,
            "usuario",
            "movimientos_productivos",
            "Barras",
            titulo="Productividad por usuario"
        )

        fig = aplicar_linea_meta(fig, mostrar_meta, valor_meta1, color_meta1)
        fig = aplicar_linea_meta(fig, mostrar_meta, valor_meta2, color_meta2)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Productividad por turno")

        fig_turnos = crear_grafica(
            reportes,
            "turno",
            "movimientos_productivos",
            "Barras agrupadas",
            agrupacion="usuario",
            titulo="Comparación de usuarios por turno"
        )

        st.plotly_chart(fig_turnos, use_container_width=True)


# --------------------------------------------------
# TAB 3: CATEGORÍAS
# --------------------------------------------------

with tab3:

    st.subheader("Análisis por categoría")

    categorias_disponibles = obtener_categorias(
        df_categorias
    )

    categoria_seleccionada = st.selectbox(
        "Seleccionar categoría",
        categorias_disponibles
    )

    datos_categoria = categorias[
        categorias["categoria"] == categoria_seleccionada
    ]

    st.metric(
        "Cantidad de movimientos",
        f"{datos_categoria['cantidad'].sum():,.0f}"
    )

    fig_categoria = crear_grafica(
        datos_categoria,
        "usuario",
        "cantidad",
        "Barras",
        titulo=f"Categoría: {categoria_seleccionada}"
    )

    if fig_categoria:
        st.plotly_chart(
            fig_categoria,
            use_container_width=True
        )

    st.subheader("Detalle de origen y destino")

    detalle_categoria = detalles[
        detalles["categoria"] == categoria_seleccionada
    ]

    if not detalle_categoria.empty:

        st.dataframe(
            detalle_categoria[
                [
                    "fecha_laboral",
                    "usuario",
                    "turno",
                    "categoria",
                    "origen",
                    "destino",
                    "cantidad",
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No existen detalles registrados "
            "para esta categoría y filtros."
        )

    st.subheader("Movimientos especiales")

    especiales = obtener_categorias_especiales(
        df_detalles
    )

    if especiales:

        especial = st.selectbox(
            "Seleccionar movimiento especial",
            especiales,
            key="categoria_especial"
        )

        datos_especiales = detalles[
            detalles["categoria"] == especial
        ]

        st.dataframe(
            datos_especiales[
                [
                    "fecha_laboral",
                    "usuario",
                    "turno",
                    "origen",
                    "destino",
                    "cantidad",
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No hay detalles de movimientos especiales "
            "en los registros disponibles."
        )


# --------------------------------------------------
# TAB 4: CONSTRUCTOR DINÁMICO
# --------------------------------------------------

with tab4:

    st.subheader("Constructor dinámico de gráficas")

    fuente = st.selectbox(
        "Origen de información",
        [
            "Reportes generales",
            "Categorías",
            "Detalles de movimientos"
        ]
    )

    if fuente == "Reportes generales":
        datos = reportes

    elif fuente == "Categorías":
        datos = categorias

    else:
        datos = detalles

    if datos.empty:

        st.warning("No hay información disponible.")

    else:

        columnas = datos.columns.tolist()

        numericas = datos.select_dtypes(
            include="number"
        ).columns.tolist()

        variables_x = [
            c for c in columnas
            if c not in numericas
        ]

        variables_y = [
            "Número de registros"
        ] + numericas

        c1, c2 = st.columns(2)

        with c1:

            eje_x = st.selectbox(
                "Variable del eje X",
                variables_x
            )

            eje_y = st.selectbox(
                "Variable del eje Y",
                variables_y
            )

        with c2:

            tipo = st.selectbox(
                "Tipo de gráfica",
                [
                    "Barras",
                    "Barras agrupadas",
                    "Barras apiladas",
                    "Líneas",
                    "Circular"
                ]
            )

            agrupaciones = [
                "Sin agrupación"
            ] + [
                c for c in variables_x
                if c != eje_x
            ]

            agrupacion = st.selectbox(
                "Agrupar por",
                agrupaciones
            )

        agregacion = st.selectbox(
            "Operación matemática",
            [
                "Suma",
                "Promedio",
                "Máximo",
                "Mínimo"
            ]
        )

        if eje_y == "Número de registros":
            agregacion = "Suma"

        fig = crear_grafica(
            datos,
            eje_x,
            eje_y,
            tipo,
            agrupacion=(
                None
                if agrupacion == "Sin agrupación"
                else agrupacion
            ),
            agregacion=agregacion,
            titulo="Gráfica personalizada"
        )

        if fig:

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.divider()

            st.subheader("Exportar gráfica")

            col_png, col_pdf = st.columns(2)

            with col_png:

                try:

                    png = fig.to_image(
                        format="png",
                        width=1600,
                        height=900,
                        scale=2
                    )

                    st.download_button(
                        "Descargar PNG",
                        data=png,
                        file_name="productividad.png",
                        mime="image/png"
                    )

                except Exception:

                    st.warning(
                        "Para exportar imágenes instala "
                        "Kaleido."
                    )

            with col_pdf:

                try:

                    pdf = fig.to_image(
                        format="pdf",
                        width=1600,
                        height=900
                    )

                    st.download_button(
                        "Descargar PDF",
                        data=pdf,
                        file_name="productividad.pdf",
                        mime="application/pdf"
                    )

                except Exception:

                    st.warning(
                        "No fue posible generar el PDF. "
                        "Verifica la instalación de Kaleido."
                    )


# --------------------------------------------------
# PIE DE PÁGINA
# --------------------------------------------------

st.divider()

st.caption(
    "Dashboard de Productividad Logística | "
    "Visualización de información procesada"
)
