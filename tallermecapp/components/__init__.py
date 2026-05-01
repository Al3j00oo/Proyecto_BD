import reflex as rx
from tallermecapp.state.auth import AuthState

SIDEBAR_ITEMS = [
    ("Dashboard",   "/dashboard",   "layout-dashboard"),
    ("Clientes",    "/clientes",    "users"),
    ("Vehículos",   "/vehiculos",   "car"),
    ("Órdenes",     "/ordenes",     "clipboard-list"),
    ("Servicios",   "/servicios",   "wrench"),
    ("Inventario",  "/inventario",  "package"),
    ("Proveedores", "/proveedores", "truck"),
    ("Facturación", "/facturacion", "receipt"),
    ("Reportes",    "/reportes",    "bar-chart-2"),
]


def _puede_ver_ruta(ruta: str):
    es_admin = AuthState.usuario_rol == "administrador"
    es_recep = AuthState.usuario_rol == "recepcionista"
    es_mecanico = AuthState.usuario_rol == "mecanico"

    if ruta in ["/dashboard", "/reportes", "/proveedores"]:
        return es_admin
    if ruta in ["/clientes", "/facturacion"]:
        return es_admin | es_recep
    # Rutas operativas disponibles para todos los roles autenticados.
    return es_admin | es_recep | es_mecanico

ESTADO_COLORES = {
    "pendiente":   "yellow",
    "en_proceso":  "blue",
    "finalizada":  "green",
    "cancelada":   "red",
    "finalizado":  "green",
    "pagada":      "green",
    "pagada_parcial": "orange",
    "anulada":     "red",
    "activo":      "green",
    "inactivo":    "gray",
}


def badge_estado(estado: str) -> rx.Component:
    texto_estado = rx.match(
        estado,
        ("en_proceso", "En Proceso"),
        ("pagada_parcial", "Pagada Parcial"),
        ("pendiente", "Pendiente"),
        ("finalizada", "Finalizada"),
        ("finalizado", "Finalizado"),
        ("cancelada", "Cancelada"),
        ("pagada", "Pagada"),
        ("anulada", "Anulada"),
        ("activo", "Activo"),
        ("inactivo", "Inactivo"),
        "Estado",
    )
    color_estado = rx.match(
        estado,
        ("pendiente", "yellow"),
        ("en_proceso", "blue"),
        ("finalizada", "green"),
        ("cancelada", "red"),
        ("finalizado", "green"),
        ("pagada", "green"),
        ("pagada_parcial", "orange"),
        ("anulada", "red"),
        ("activo", "green"),
        ("inactivo", "gray"),
        "gray",
    )
    return rx.badge(
        texto_estado,
        color_scheme=color_estado,
        variant="soft",
        size="1",
    )


def sidebar() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.box(
                rx.heading("TallerMec", size="5", color="white"),
                rx.text("Sistema de Gestión", size="1", color="rgba(255,255,255,0.6)"),
                padding="1.2em 1.5em",
                border_bottom="1px solid rgba(255,255,255,0.1)",
                width="100%",
            ),
            rx.vstack(
                *[
                    rx.cond(
                        _puede_ver_ruta(item[1]),
                        rx.link(
                            rx.hstack(
                                rx.icon(item[2], size=18),
                                rx.text(item[0], size="2"),
                                spacing="3",
                                align="center",
                            ),
                            href=item[1],
                            color="rgba(255,255,255,0.85)",
                            _hover={
                                "color": "white",
                                "background": "rgba(255,255,255,0.12)",
                                "border_radius": "8px",
                            },
                            padding="0.6em 1em",
                            width="100%",
                            text_decoration="none",
                            transition="all 0.15s",
                        ),
                    )
                    for item in SIDEBAR_ITEMS
                ],
                width="100%",
                padding="1em",
                spacing="1",
            ),
            rx.spacer(),
            rx.box(
                rx.vstack(
                    rx.text(AuthState.usuario_nombre, size="2", color="white", weight="bold"),
                    rx.text(AuthState.usuario_rol, size="1", color="rgba(255,255,255,0.6)"),
                    rx.button(
                        rx.icon("log-out", size=14),
                        "Cerrar sesión",
                        on_click=AuthState.logout,
                        variant="ghost",
                        color="rgba(255,255,255,0.7)",
                        size="1",
                        cursor="pointer",
                    ),
                    spacing="1",
                ),
                padding="1em 1.5em",
                border_top="1px solid rgba(255,255,255,0.1)",
                width="100%",
            ),
        ),
        width="240px",
        min_height="100vh",
        background="linear-gradient(180deg, #1e293b 0%, #0f172a 100%)",
        position="fixed",
        left="0",
        top="0",
        display="flex",
        flex_direction="column",
    )


def layout(titulo: str, *contenido) -> rx.Component:
    return rx.hstack(
        sidebar(),
        rx.box(
            rx.vstack(
                rx.box(
                    rx.heading(titulo, size="6"),
                    padding="1.5em 2em 0.5em",
                    border_bottom="1px solid var(--gray-4)",
                    width="100%",
                    background="white",
                ),
                rx.box(
                    *contenido,
                    padding="1.5em 2em",
                    width="100%",
                ),
                spacing="0",
                width="100%",
            ),
            margin_left="240px",
            min_height="100vh",
            background="var(--gray-2)",
            width="calc(100% - 240px)",
        ),
        spacing="0",
        align="start",
        width="100%",
    )


def stat_card(titulo: str, valor, icono: str, color: str = "blue") -> rx.Component:
    return rx.card(
        rx.hstack(
            rx.vstack(
                rx.text(titulo, size="2", color="var(--gray-11)"),
                rx.heading(valor, size="7", weight="bold"),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.box(
                rx.icon(icono, size=28, color=f"var(--{color}-9)"),
                padding="0.8em",
                background=f"var(--{color}-3)",
                border_radius="12px",
            ),
            align="center",
            width="100%",
        ),
        padding="1.2em",
        width="100%",
    )


def tabla_header(*columnas: str) -> rx.Component:
    return rx.table.header(
        rx.table.row(
            *[
                rx.table.column_header_cell(col, weight="bold")
                for col in columnas
            ]
        )
    )


def modal_base(titulo: str, abierto: bool, on_close, *contenido) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(titulo),
            *contenido,
            rx.dialog.close(
                rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=on_close),
            ),
            max_width="520px",
        ),
        open=abierto,
    )
