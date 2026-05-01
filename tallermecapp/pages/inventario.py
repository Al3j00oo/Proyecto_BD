import reflex as rx
from tallermecapp.state.inventario import InventarioState
from tallermecapp.components import layout, tabla_header


def form_repuesto() -> rx.Component:
    return rx.vstack(
        rx.grid(
            rx.vstack(
                rx.text("Código", size="2", weight="medium"),
                rx.input(value=InventarioState.form_codigo, on_change=InventarioState.set_form_codigo, width="100%"),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Nombre", size="2", weight="medium"),
                rx.input(value=InventarioState.form_nombre, on_change=InventarioState.set_form_nombre, width="100%"),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Precio unitario ($)", size="2", weight="medium"),
                rx.input(value=InventarioState.form_precio, on_change=InventarioState.set_form_precio, type="number", width="100%"),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Unidad medida", size="2", weight="medium"),
                rx.select(
                    ["unidad", "litro", "metro", "par", "kit", "juego"],
                    value=InventarioState.form_unidad,
                    on_change=InventarioState.set_form_unidad,
                    width="100%",
                ),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Stock actual", size="2", weight="medium"),
                rx.input(value=InventarioState.form_stock_actual, on_change=InventarioState.set_form_stock_actual, type="number", width="100%"),
                spacing="1",
            ),
            rx.vstack(
                rx.text("Stock mínimo", size="2", weight="medium"),
                rx.input(value=InventarioState.form_stock_minimo, on_change=InventarioState.set_form_stock_minimo, type="number", width="100%"),
                spacing="1",
            ),
            columns="2",
            spacing="3",
            width="100%",
        ),
        rx.vstack(
            rx.text("Proveedor", size="2", weight="medium"),
            rx.select(
                InventarioState.proveedores_opciones.foreach(
                    lambda p: rx.select.item(p["label"], value=p["value"])
                ),
                placeholder="Selecciona proveedor",
                value=InventarioState.form_id_proveedor,
                on_change=InventarioState.set_form_id_proveedor,
                width="100%",
            ),
            spacing="1",
            width="100%",
        ),
        rx.cond(
            InventarioState.error != "",
            rx.callout(InventarioState.error, icon="circle-alert", color_scheme="red", size="1"),
        ),
        rx.hstack(
            rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=InventarioState.cerrar_modal),
            rx.button(rx.icon("save", size=14), "Guardar", on_click=InventarioState.guardar_repuesto),
            justify="end",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )


def modal_repuesto() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(InventarioState.modo_edicion, "Editar repuesto", "Nuevo repuesto")
            ),
            form_repuesto(),
            max_width="600px",
        ),
        open=InventarioState.modal_abierto,
    )


def badge_stock(rep: dict) -> rx.Component:
    return rx.cond(
        rep["stock_bajo"],
        rx.badge("Stock bajo", color_scheme="red", variant="soft", size="1"),
        rx.badge("Normal", color_scheme="green", variant="soft", size="1"),
    )


def fila_repuesto(r: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(r["codigo"], size="1", font_family="monospace")),
        rx.table.cell(r["nombre"]),
        rx.table.cell(r["proveedor"]),
        rx.table.cell(f"${r['precio_unitario']:,.0f}"),
        rx.table.cell(
            rx.hstack(
                rx.text(r["stock_actual"], weight="bold"),
                rx.text(f"/ mín {r['stock_minimo']}", size="1", color="var(--gray-10)"),
                spacing="2",
            )
        ),
        rx.table.cell(badge_stock(r)),
        rx.table.cell(
            rx.icon_button(
                rx.icon("pencil", size=14),
                variant="ghost",
                color_scheme="blue",
                on_click=lambda: InventarioState.abrir_modal_editar(r),
                cursor="pointer",
            )
        ),
    )


@rx.page(route="/inventario", title="Inventario — TallerMecDB", on_load=InventarioState.cargar_repuestos)
def inventario() -> rx.Component:
    return layout(
        "Inventario de repuestos",
        modal_repuesto(),
        rx.hstack(
            rx.input(
                placeholder="Buscar por código o nombre...",
                value=InventarioState.busqueda,
                on_change=InventarioState.set_busqueda,
                width="320px",
            ),
            rx.button(
                rx.icon("package-x", size=15),
                "Solo stock bajo",
                variant=rx.cond(InventarioState.solo_stock_bajo, "solid", "outline"),
                color_scheme="red",
                on_click=InventarioState.toggle_stock_bajo,
            ),
            rx.spacer(),
            rx.button(
                rx.icon("plus", size=16),
                "Nuevo repuesto",
                on_click=InventarioState.abrir_modal_nuevo,
            ),
            width="100%",
            margin_bottom="1em",
        ),
        rx.card(
            rx.table.root(
                tabla_header("Código", "Nombre", "Proveedor", "Precio", "Stock", "Estado", ""),
                rx.table.body(rx.foreach(InventarioState.repuestos, fila_repuesto)),
                width="100%",
                variant="surface",
            ),
            padding="0",
            overflow="hidden",
        ),
    )
