import reflex as rx

from tallermecapp.components import layout, badge_estado, tabla_header
from tallermecapp.state.auth import AuthState
from tallermecapp.state.servicios import ServicioState

ESTADOS = ["todos", "pendiente", "en_proceso", "finalizado"]


def modal_servicio() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(ServicioState.modo_edicion, "Editar servicio mecánico", "Asignar servicio mecánico")
            ),
            rx.vstack(
                rx.grid(
                    rx.vstack(
                        rx.text("Servicio", size="2", weight="medium"),
                        rx.input(
                            value=ServicioState.form_nombre_servicio,
                            on_change=ServicioState.set_form_nombre_servicio,
                            placeholder="Cambio de aceite",
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Costo mano de obra", size="2", weight="medium"),
                        rx.input(
                            value=ServicioState.form_costo,
                            on_change=ServicioState.set_form_costo,
                            type="number",
                            min="0",
                            step="0.01",
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Orden", size="2", weight="medium"),
                        rx.select(
                            ServicioState.ordenes_opciones,
                            value=ServicioState.form_id_orden,
                            on_change=ServicioState.set_form_id_orden,
                            placeholder="Selecciona orden",
                            disabled=ServicioState.modo_edicion,
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Mecánico", size="2", weight="medium"),
                        rx.select(
                            ServicioState.mecanicos_opciones,
                            value=ServicioState.form_id_mecanico,
                            on_change=ServicioState.set_form_id_mecanico,
                            placeholder="Selecciona mecánico",
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    rx.vstack(
                        rx.text("Categoría", size="2", weight="medium"),
                        rx.select(
                            ServicioState.categorias_opciones,
                            value=ServicioState.form_id_categoria,
                            on_change=ServicioState.set_form_id_categoria,
                            placeholder="Selecciona categoría",
                            width="100%",
                        ),
                        spacing="1",
                    ),
                    columns="2",
                    spacing="3",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Descripción", size="2", weight="medium"),
                    rx.text_area(
                        value=ServicioState.form_descripcion,
                        on_change=ServicioState.set_form_descripcion,
                        placeholder="Detalle del trabajo asignado...",
                        rows="3",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.cond(
                    ServicioState.error != "",
                    rx.callout(ServicioState.error, icon="circle-alert", color_scheme="red", size="1"),
                ),
                rx.hstack(
                    rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=ServicioState.cerrar_modal),
                    rx.button(
                        rx.icon("save", size=14),
                        rx.cond(ServicioState.modo_edicion, "Guardar cambios", "Asignar"),
                        on_click=ServicioState.guardar_servicio,
                    ),
                    justify="end",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="680px",
        ),
        open=ServicioState.modal_abierto,
    )


def modal_repuesto() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Registrar repuesto usado"),
            rx.vstack(
                rx.text(ServicioState.servicio_sel_titulo, size="2", color="var(--gray-11)"),
                rx.vstack(
                    rx.text("Repuesto", size="2", weight="medium"),
                    rx.select(
                        ServicioState.repuestos_opciones,
                        value=ServicioState.form_repuesto_sel,
                        on_change=ServicioState.set_form_repuesto_sel,
                        placeholder="Selecciona repuesto",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Cantidad", size="2", weight="medium"),
                    rx.input(
                        value=ServicioState.form_repuesto_cantidad,
                        on_change=ServicioState.set_form_repuesto_cantidad,
                        type="number",
                        min="1",
                        step="1",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.cond(
                    ServicioState.error_repuesto != "",
                    rx.callout(ServicioState.error_repuesto, icon="circle-alert", color_scheme="red", size="1"),
                ),
                rx.hstack(
                    rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=ServicioState.cerrar_modal_repuesto),
                    rx.button(rx.icon("save", size=14), "Registrar", on_click=ServicioState.registrar_repuesto_orden),
                    justify="end",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="620px",
        ),
        open=ServicioState.modal_repuesto_abierto,
    )


def modal_finalizar_servicio() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Finalizar servicio"),
            rx.vstack(
                rx.text(ServicioState.servicio_finalizar_titulo, size="2", color="var(--gray-11)"),
                rx.vstack(
                    rx.text("Descripción del trabajo realizado", size="2", weight="medium"),
                    rx.text_area(
                        value=ServicioState.form_descripcion_cierre,
                        on_change=ServicioState.set_form_descripcion_cierre,
                        placeholder="Describe qué se hizo y cómo quedó el vehículo...",
                        rows="4",
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.cond(
                    ServicioState.error_finalizar != "",
                    rx.callout(ServicioState.error_finalizar, icon="circle-alert", color_scheme="red", size="1"),
                ),
                rx.hstack(
                    rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=ServicioState.cerrar_modal_finalizar),
                    rx.button(rx.icon("check", size=14), "Finalizar", on_click=ServicioState.finalizar_servicio),
                    justify="end",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="620px",
        ),
        open=ServicioState.modal_finalizar_abierto,
    )


def fila_servicio(s: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(s["servicio"], weight="medium")),
        rx.table.cell(rx.text(s["orden"], weight="bold", color="var(--blue-9)")),
        rx.table.cell(
            rx.vstack(
                rx.text(s["cliente"], size="2"),
                rx.text(s["vehiculo"], size="1", color="var(--gray-11)"),
                spacing="0",
            )
        ),
        rx.table.cell(s["categoria"]),
        rx.table.cell(s["mecanico"]),
        rx.table.cell(rx.text(f"${s['costo']:,.0f}")),
        rx.table.cell(rx.badge(s["repuestos_count"], color_scheme="orange", variant="soft")),
        rx.table.cell(badge_estado(s["estado"])),
        rx.table.cell(s["fecha_inicio"]),
        rx.table.cell(s["fecha_fin"]),
        rx.table.cell(
            rx.hstack(
                rx.cond(
                    ((AuthState.usuario_rol == "mecanico") & s["es_mio"] & (s["estado"] != "finalizado"))
                    | (AuthState.usuario_rol == "administrador")
                    | (AuthState.usuario_rol == "recepcionista"),
                    rx.icon_button(
                        rx.icon("package-plus", size=13),
                        variant="ghost",
                        color_scheme="orange",
                        title="Usar repuesto",
                        on_click=lambda: ServicioState.abrir_modal_repuesto(s["id_servicio"]),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    (AuthState.usuario_rol == "mecanico") & s["es_mio"] & (s["estado"] == "pendiente"),
                    rx.icon_button(
                        rx.icon("play", size=13),
                        variant="ghost",
                        color_scheme="blue",
                        title="Aceptar e iniciar",
                        on_click=lambda: ServicioState.iniciar_servicio(s["id_servicio"]),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    (AuthState.usuario_rol == "mecanico") & s["es_mio"] & (s["estado"] != "finalizado"),
                    rx.icon_button(
                        rx.icon("check", size=13),
                        variant="ghost",
                        color_scheme="green",
                        title="Finalizar",
                        on_click=lambda: ServicioState.abrir_modal_finalizar(s["id_servicio"]),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    (AuthState.usuario_rol == "administrador") | (AuthState.usuario_rol == "recepcionista"),
                    rx.icon_button(
                        rx.icon("pencil", size=13),
                        variant="ghost",
                        color_scheme="blue",
                        title="Editar servicio",
                        on_click=lambda: ServicioState.abrir_modal_editar(s["id_servicio"]),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    AuthState.usuario_rol == "administrador",
                    rx.icon_button(
                        rx.icon("trash-2", size=13),
                        variant="ghost",
                        color_scheme="red",
                        title="Eliminar servicio",
                        on_click=lambda: ServicioState.eliminar_servicio(s["id_servicio"]),
                        cursor="pointer",
                    ),
                ),
                spacing="1",
            )
        ),
    )


@rx.page(route="/servicios", title="Servicios — TallerMecDB", on_load=ServicioState.cargar_servicios)
def servicios() -> rx.Component:
    return layout(
        "Servicios mecánicos",
        modal_servicio(),
        modal_repuesto(),
        modal_finalizar_servicio(),
        rx.hstack(
            rx.input(
                placeholder="Buscar por servicio, orden, placa, mecánico o fecha...",
                value=ServicioState.busqueda,
                on_change=ServicioState.set_busqueda,
                width="340px",
            ),
            rx.select(
                ESTADOS,
                value=ServicioState.filtro_estado,
                on_change=ServicioState.set_filtro_estado,
                width="170px",
            ),
            rx.spacer(),
            rx.cond(
                (AuthState.usuario_rol == "administrador") | (AuthState.usuario_rol == "recepcionista"),
                rx.button(
                    rx.icon("plus", size=16),
                    "Asignar servicio",
                    on_click=ServicioState.abrir_modal_nuevo,
                ),
            ),
            width="100%",
            margin_bottom="1em",
        ),
        rx.cond(
            ServicioState.error != "",
            rx.callout(ServicioState.error, icon="circle-alert", color_scheme="red", size="1"),
        ),
        rx.card(
            rx.table.root(
                tabla_header("Servicio", "Orden", "Cliente / Vehículo", "Categoría", "Mecánico", "Costo", "Repuestos", "Estado", "Inicio", "Fin", "Acciones"),
                rx.table.body(rx.foreach(ServicioState.servicios, fila_servicio)),
                width="100%",
                variant="surface",
            ),
            padding="0",
            overflow="hidden",
        ),
    )
