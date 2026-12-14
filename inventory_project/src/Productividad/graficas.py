
import plotly.express as px


def crear_grafica(
    df,
    eje_x,
    eje_y,
    tipo_grafica="Barras",
    agrupacion=None,
    agregacion="Suma",
    titulo="Análisis de productividad"
):

    if df.empty:
        return None

    datos = df.copy()

    # Si no se especifica una variable Y,
    # se cuentan los registros.
    if eje_y == "Número de registros":

        datos = (
            datos.groupby(
                [eje_x] + ([agrupacion] if agrupacion else []),
                dropna=False
            )
            .size()
            .reset_index(name="registros")
        )

        eje_y_real = "registros"

    else:

        if agregacion == "Suma":
            funcion = "sum"

        elif agregacion == "Promedio":
            funcion = "mean"

        elif agregacion == "Máximo":
            funcion = "max"

        elif agregacion == "Mínimo":
            funcion = "min"

        else:
            funcion = "sum"

        columnas = [eje_x]

        if agrupacion and agrupacion != eje_x:
            columnas.append(agrupacion)

        datos = (
            datos.groupby(
                columnas,
                dropna=False
            )[eje_y]
            .agg(funcion)
            .reset_index()
        )

        eje_y_real = eje_y

    color = agrupacion if agrupacion != eje_x else None

    configuracion = {
        "title": titulo,
        "labels": {
            eje_x: eje_x.replace("_", " ").title(),
            eje_y_real: eje_y_real.replace("_", " ").title()
        },
    }

    if tipo_grafica == "Barras":

        figura = px.bar(
            datos,
            x=eje_x,
            y=eje_y_real,
            color=color,
            barmode="group",
            text_auto=True,
            **configuracion
        )

        # (Opcional) Asegura que los números queden por fuera arriba y no se corten
        #figura.update_traces(textposition="outside")
        #figura.update_layout(uniformtext_minsize=8, uniformtext_mode="hide")


    elif tipo_grafica == "Barras agrupadas":

        figura = px.bar(
            datos,
            x=eje_x,
            y=eje_y_real,
            color=color,
            barmode="group",
            text_auto=True,
            **configuracion
        )

        # (Opcional) Asegura que los números queden por fuera arriba y no se corten
        #figura.update_traces(textposition="outside")
        #figura.update_layout(uniformtext_minsize=8, uniformtext_mode="hide")

    elif tipo_grafica == "Barras apiladas":

        figura = px.bar(
            datos,
            x=eje_x,
            y=eje_y_real,
            color=color,
            barmode="stack",
            **configuracion
        )

    elif tipo_grafica == "Líneas":

        figura = px.line(
            datos,
            x=eje_x,
            y=eje_y_real,
            color=color,
            markers=True,
            **configuracion
        )

    elif tipo_grafica == "Circular":

        figura = px.pie(
            datos,
            names=eje_x,
            values=eje_y_real,
            **configuracion
        )

    else:
        return None

    figura.update_layout(
        template="plotly_white",
        font=dict(
            family="Arial",
            size=12
        ),
        title_x=0.02,
        legend_title_text="Agrupación",
        margin=dict(
            l=30,
            r=30,
            t=65,
            b=40
        )
    )

    return figura


def aplicar_linea_meta(figura, mostrar_meta, valor_meta, color_meta):
    if figura is not None and mostrar_meta:
        # Evita errores si el usuario elige gráfica "Circular" en el Tab 4
        if figura.data and figura.data[0].type != "pie":
            figura.add_hline(
                y=valor_meta,
                line_color=color_meta,
                line_dash="dash",
                line_width=2,
                annotation_text=f"Meta: {valor_meta}",
                annotation_position="top left"
            )
    return figura
