import reflex as rx
from tallermecapp.state.clientes import ClienteState
from tallermecapp.components import layout, tabla_header

TIPOS_DOC = ["CC", "NIT", "CE", "TI", "pasaporte"]


def form_cliente() -> rx.Component:
    return rx.vstack(
        rx.grid(
            rx.vstack(
                rx.text("Tipo documento", size="2", weight="medium"),
                rx.select(
                    TIPOS_DOC,
                    value=ClienteState.form_tipo_documento,
                    on_change=ClienteState.set_form_tipo_documento,
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Número documento", size="2", weight="medium"),
                rx.input(
                    value=ClienteState.form_documento,
                    on_change=ClienteState.set_form_documento,
                    placeholder="Ej: 10234567",
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Nombre", size="2", weight="medium"),
                rx.input(
                    value=ClienteState.form_nombre,
                    on_change=ClienteState.set_form_nombre,
                    placeholder="Nombre",
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Apellido", size="2", weight="medium"),
                rx.input(
                    value=ClienteState.form_apellido,
                    on_change=ClienteState.set_form_apellido,
                    placeholder="Apellido",
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Teléfono", size="2", weight="medium"),
                rx.input(
                    value=ClienteState.form_telefono,
                    on_change=ClienteState.set_form_telefono,
                    placeholder="3XXXXXXXXX",
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Correo", size="2", weight="medium"),
                rx.input(
                    value=ClienteState.form_correo,
                    on_change=ClienteState.set_form_correo,
                    placeholder="correo@ejemplo.com",
                    type="email",
                    width="100%",
                ),
                spacing="1",
            ),
            columns="2",
            spacing="3",
            width="100%",
        ),
        rx.vstack(
            rx.text("Dirección", size="2", weight="medium"),
            rx.input(
                value=ClienteState.form_direccion,
                on_change=ClienteState.set_form_direccion,
                placeholder="Cra 15 # 22-45, Pereira",
                width="100%",
            ),
            spacing="1",
            width="100%",
        ),
        rx.cond(
            ClienteState.error != "",
            rx.callout(ClienteState.error, icon="circle-alert", color_scheme="red", size="1"),
        ),
        rx.hstack(
            rx.button(
                "Cancelar",
                variant="soft",
                color_scheme="gray",
                on_click=ClienteState.cerrar_modal,
            ),
            rx.button(
                rx.icon("save", size=14),
                "Guardar",
                on_click=ClienteState.guardar_cliente,
            ),
            justify="end",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )


def modal_cliente() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(ClienteState.modo_edicion, "Editar cliente", "Nuevo cliente")
            ),
            form_cliente(),
            max_width="600px",
        ),
        open=ClienteState.modal_abierto,
    )


def fila_cliente(c: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(c["tipo_documento"]),
        rx.table.cell(c["documento"]),
        rx.table.cell(c["nombre_completo"], weight="medium"),
        rx.table.cell(c["telefono"]),
        rx.table.cell(c["correo"]),
        rx.table.cell(
            rx.hstack(
                rx.icon_button(
                    rx.icon("pencil", size=14),
                    variant="ghost",
                    color_scheme="blue",
                    on_click=lambda: ClienteState.abrir_modal_editar(c),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=14),
                    variant="ghost",
                    color_scheme="red",
                    on_click=lambda: ClienteState.eliminar_cliente(c["id_cliente"]),
                    cursor="pointer",
                ),
                spacing="2",
            )
        ),
    )


@rx.page(route="/clientes", title="Clientes — TallerMecDB", on_load=ClienteState.cargar_clientes)
def clientes() -> rx.Component:
    return layout(
        "Clientes",
        modal_cliente(),
        rx.hstack(
            rx.input(
                placeholder="Buscar por nombre, apellido o documento...",
                value=ClienteState.busqueda,
                on_change=ClienteState.set_busqueda,
                width="350px",
            ),
            rx.spacer(),
            rx.button(
                rx.icon("plus", size=16),
                "Nuevo cliente",
                on_click=ClienteState.abrir_modal_nuevo,
            ),
            width="100%",
            margin_bottom="1em",
        ),
        rx.card(
            rx.table.root(
                tabla_header("Tipo", "Documento", "Nombre", "Teléfono", "Correo", "Acciones"),
                rx.table.body(
                    rx.foreach(ClienteState.clientes, fila_cliente)
                ),
                width="100%",
                variant="surface",
            ),
            padding="0",
            overflow="hidden",
        ),
    )
