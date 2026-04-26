import reflex as rx
from tallermecapp.state.ordenes import OrdenState
from tallermecapp.components import layout, badge_estado, tabla_header

ESTADOS = ["todos", "pendiente", "en_proceso", "finalizada", "cancelada"]


def modal_nueva_orden() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Nueva orden de servicio"),
            rx.vstack(
                rx.grid(
                    rx.vstack(
                        rx.text("Código", size="2", weight="medium"),
                        rx.input(value=OrdenState.form_codigo, read_only=True, width="100%"),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Fecha ingreso", size="2", weight="medium"),
                        rx.input(
                            value=OrdenState.form_fecha_ingreso,
                            on_change=OrdenState.set_form_fecha_ingreso,
                            type="date", width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Cliente", size="2", weight="medium"),
                        rx.select(
                            OrdenState.clientes_opciones.foreach(
                                lambda o: rx.select.item(o["label"], value=o["value"])
                            ),
                            placeholder="Selecciona cliente",
                            on_change=OrdenState.cargar_vehiculos_cliente,
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Vehículo", size="2", weight="medium"),
                        rx.select(
                            OrdenState.vehiculos_opciones.foreach(
                                lambda v: rx.select.item(v["label"], value=v["value"])
                            ),
                            placeholder="Selecciona vehículo",
                            on_change=OrdenState.set_form_id_vehiculo,
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Km. ingreso", size="2", weight="medium"),
                        rx.input(
                            value=OrdenState.form_km_ingreso,
                            on_change=OrdenState.set_form_km_ingreso,
                            type="number", width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Entrega estimada", size="2", weight="medium"),
                        rx.input(
                            value=OrdenState.form_fecha_estimada,
                            on_change=OrdenState.set_form_fecha_estimada,
                            type="date", width="100%",
                        ),
                        spacing="1",
                    ),
                    columns="2",
                    spacing="3",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Diagnóstico inicial", size="2", weight="medium"),
                    rx.text_area(
                        value=OrdenState.form_diagnostico,
                        on_change=OrdenState.set_form_diagnostico,
                        placeholder="Descripción del problema reportado por el cliente...",
                        rows="3",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.cond(
                    OrdenState.error != "",
                    rx.callout(OrdenState.error, icon="circle-alert", color_scheme="red", size="1"),
                ),
                rx.hstack(
                    rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=OrdenState.cerrar_modal),
                    rx.button(rx.icon("save", size=14), "Crear orden", on_click=OrdenState.guardar_orden),
                    justify="end",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="640px",
        ),
        open=OrdenState.modal_abierto,
    )


def fila_orden(o: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(o["codigo_orden"], weight="medium", color="var(--blue-9)")
        ),
        rx.table.cell(o["cliente"]),
        rx.table.cell(
            rx.vstack(
                rx.text(o["placa"], size="2", weight="bold"),
                rx.text(o["vehiculo"], size="1", color="var(--gray-11)"),
                spacing="0",
            )
        ),
        rx.table.cell(badge_estado(o["estado"])),
        rx.table.cell(o["fecha_ingreso"]),
        rx.table.cell(o["fecha_estimada"]),
        rx.table.cell(
            rx.hstack(
                rx.cond(
                    o["estado"] == "pendiente",
                    rx.icon_button(
                        rx.icon("play", size=13),
                        variant="ghost",
                        color_scheme="blue",
                        title="Iniciar",
                        on_click=lambda: OrdenState.cambiar_estado(o["id_orden"], "en_proceso"),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    o["estado"] == "en_proceso",
                    rx.icon_button(
                        rx.icon("check", size=13),
                        variant="ghost",
                        color_scheme="green",
                        title="Finalizar",
                        on_click=lambda: OrdenState.cambiar_estado(o["id_orden"], "finalizada"),
                        cursor="pointer",
                    ),
                ),
                spacing="1",
            )
        ),
    )


@rx.page(route="/ordenes", title="Órdenes — TallerMecDB", on_load=OrdenState.cargar_ordenes)
def ordenes() -> rx.Component:
    return layout(
        "Órdenes de servicio",
        modal_nueva_orden(),
        rx.hstack(
            rx.input(
                placeholder="Buscar por código, cliente o placa...",
                value=OrdenState.busqueda,
                on_change=OrdenState.set_busqueda,
                width="320px",
            ),
            rx.select(
                ESTADOS,
                value=OrdenState.filtro_estado,
                on_change=OrdenState.set_filtro_estado,
                width="160px",
            ),
            rx.spacer(),
            rx.button(
                rx.icon("plus", size=16),
                "Nueva orden",
                on_click=OrdenState.abrir_modal,
            ),
            width="100%",
            margin_bottom="1em",
        ),
        rx.card(
            rx.table.root(
                tabla_header("Código", "Cliente", "Vehículo", "Estado", "Ingreso", "Entrega est.", ""),
                rx.table.body(rx.foreach(OrdenState.ordenes, fila_orden)),
                width="100%",
                variant="surface",
            ),
            padding="0",
            overflow="hidden",
        ),
    )
