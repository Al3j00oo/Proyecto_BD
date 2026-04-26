import reflex as rx
from tallermecapp.state.dashboard import DashboardState
from tallermecapp.components import layout, stat_card, badge_estado, tabla_header


def ultimas_ordenes_tabla() -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.heading("Últimas órdenes de servicio", size="4"),
            rx.table.root(
                tabla_header("Código", "Cliente", "Vehículo", "Estado", "Ingreso"),
                rx.table.body(
                    rx.foreach(
                        DashboardState.ultimas_ordenes,
                        lambda o: rx.table.row(
                            rx.table.cell(
                                rx.link(o["codigo_orden"], href="/ordenes", color="var(--blue-9)")
                            ),
                            rx.table.cell(o["cliente"]),
                            rx.table.cell(o["vehiculo"]),
                            rx.table.cell(badge_estado(o["estado"])),
                            rx.table.cell(o["fecha_ingreso"]),
                        ),
                    )
                ),
                width="100%",
                variant="surface",
            ),
            spacing="3",
            width="100%",
        ),
        padding="1.2em",
        width="100%",
    )


@rx.page(route="/dashboard", title="Dashboard — TallerMecDB", on_load=DashboardState.cargar_dashboard)
def dashboard() -> rx.Component:
    return layout(
        "Dashboard",
        rx.grid(
            stat_card("Órdenes hoy",       DashboardState.total_ordenes_hoy,    "calendar-check", "blue"),
            stat_card("Pendientes",         DashboardState.ordenes_pendientes,   "clock",          "yellow"),
            stat_card("En proceso",         DashboardState.ordenes_en_proceso,   "wrench",         "orange"),
            stat_card("Clientes",           DashboardState.clientes_total,       "users",          "green"),
            stat_card("Facturación mes ($)",
                      DashboardState.facturacion_mes.to(str),                   "receipt",        "purple"),
            stat_card("Stock bajo",         DashboardState.repuestos_stock_bajo, "package-x",      "red"),
            columns="3",
            spacing="4",
            width="100%",
        ),
        rx.box(height="1.5em"),
        ultimas_ordenes_tabla(),
    )
