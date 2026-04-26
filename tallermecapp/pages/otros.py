import reflex as rx
from typing import Any
from collections import defaultdict
from tallermecapp.components import layout
from tallermecapp.database import SessionLocal
from tallermecapp.models import Vehiculo, Cliente, Proveedor, Factura, OrdenServicio
from sqlalchemy import func


class VehiculoState(rx.State):
    vehiculos: list[dict[str, Any]] = []
    busqueda: str = ""
    filtro_tipo: str = "todos"

    def cargar(self):
        db = SessionLocal()
        try:
            q = db.query(Vehiculo).join(Cliente)
            if self.filtro_tipo != "todos":
                q = q.filter(Vehiculo.tipo == self.filtro_tipo)
            if self.busqueda:
                term = f"%{self.busqueda}%"
                q = q.filter(
                    Vehiculo.placa.ilike(term) | Vehiculo.marca.ilike(term) | Vehiculo.modelo.ilike(term)
                )
            self.vehiculos = [
                {
                    "id_vehiculo": v.id_vehiculo,
                    "placa": v.placa,
                    "tipo": v.tipo,
                    "marca": v.marca,
                    "modelo": v.modelo,
                    "anio": v.anio,
                    "color": v.color or "",
                    "km": v.kilometraje_actual,
                    "propietario": v.cliente.nombre_completo,
                }
                for v in q.order_by(Vehiculo.placa).all()
            ]
        finally:
            db.close()

    def set_busqueda(self, v: str):
        self.busqueda = v
        self.cargar()

    def set_filtro_tipo(self, v: str):
        self.filtro_tipo = v
        self.cargar()


class ProveedorState(rx.State):
    proveedores: list[dict[str, Any]] = []

    def cargar(self):
        db = SessionLocal()
        try:
            self.proveedores = [
                {
                    "id_proveedor": p.id_proveedor,
                    "nombre": p.nombre,
                    "nit": p.nit or "",
                    "telefono": p.telefono or "",
                    "correo": p.correo or "",
                    "contacto": p.contacto_nombre or "",
                    "total_repuestos": len(p.repuestos),
                }
                for p in db.query(Proveedor).order_by(Proveedor.nombre).all()
            ]
        finally:
            db.close()


class FacturacionState(rx.State):
    facturas: list[dict[str, Any]] = []
    filtro_estado: str = "todos"

    def cargar(self):
        db = SessionLocal()
        try:
            q = db.query(Factura).join(OrdenServicio).join(Cliente)
            if self.filtro_estado != "todos":
                q = q.filter(Factura.estado == self.filtro_estado)
            self.facturas = [
                {
                    "id_factura": f.id_factura,
                    "numero": f.numero_factura,
                    "fecha": str(f.fecha_emision),
                    "cliente": f.orden.cliente.nombre_completo,
                    "orden": f.orden.codigo_orden,
                    "subtotal": float(f.subtotal),
                    "impuesto": float(f.impuesto),
                    "total": float(f.total),
                    "pagado": f.total_pagado,
                    "saldo": f.saldo_pendiente,
                    "estado": f.estado,
                }
                for f in q.order_by(Factura.fecha_emision.desc()).all()
            ]
        finally:
            db.close()

    def set_filtro(self, v: str):
        self.filtro_estado = v
        self.cargar()


class ReporteState(rx.State):
    ingresos_por_mes: list[dict[str, Any]] = []
    top_mecanicos: list[dict[str, Any]] = []

    def cargar(self):
        db = SessionLocal()
        try:
            from tallermecapp.models import ServicioMecanico, Usuario
            facturas = db.query(Factura.fecha_emision, Factura.total).order_by(Factura.fecha_emision).all()
            resumen_mensual = defaultdict(lambda: {"facturas": 0, "total": 0.0})
            for factura_fecha, factura_total in facturas:
                mes = factura_fecha.strftime("%Y-%m")
                resumen_mensual[mes]["facturas"] += 1
                resumen_mensual[mes]["total"] += float(factura_total or 0)
            self.ingresos_por_mes = [
                {"mes": mes, "facturas": datos["facturas"], "total": datos["total"]}
                for mes, datos in sorted(resumen_mensual.items())
            ]
            mec_rows = (
                db.query(
                    Usuario.nombre,
                    Usuario.apellido,
                    func.count(ServicioMecanico.id_servicio).label("servicios"),
                    func.sum(ServicioMecanico.costo_mano_obra).label("mano_obra"),
                )
                .join(ServicioMecanico, ServicioMecanico.id_mecanico == Usuario.id_usuario)
                .filter(ServicioMecanico.estado == "finalizado")
                .group_by(Usuario.id_usuario)
                .order_by(func.sum(ServicioMecanico.costo_mano_obra).desc())
                .all()
            )
            self.top_mecanicos = [
                {
                    "nombre": f"{r.nombre} {r.apellido}",
                    "servicios": r.servicios,
                    "mano_obra": float(r.mano_obra or 0),
                }
                for r in mec_rows
            ]
        finally:
            db.close()


@rx.page(route="/vehiculos", title="Vehículos — TallerMecDB", on_load=VehiculoState.cargar)
def vehiculos() -> rx.Component:
    return layout(
        "Vehículos",
        rx.hstack(
            rx.input(placeholder="Buscar placa, marca o modelo...", value=VehiculoState.busqueda, on_change=VehiculoState.set_busqueda, width="300px"),
            rx.select(["todos", "carro", "moto"], value=VehiculoState.filtro_tipo, on_change=VehiculoState.set_filtro_tipo, width="140px"),
            width="100%", margin_bottom="1em",
        ),
        rx.card(
            rx.table.root(
                rx.table.header(rx.table.row(
                    *[rx.table.column_header_cell(c) for c in ["Placa", "Tipo", "Marca", "Modelo", "Año", "Color", "Km.", "Propietario"]]
                )),
                rx.table.body(
                    rx.foreach(
                        VehiculoState.vehiculos,
                        lambda v: rx.table.row(
                            rx.table.cell(rx.text(v["placa"], weight="bold")),
                            rx.table.cell(rx.badge(v["tipo"], color_scheme=rx.cond(v["tipo"] == "carro", "blue", "orange"), variant="soft", size="1")),
                            rx.table.cell(v["marca"]),
                            rx.table.cell(v["modelo"]),
                            rx.table.cell(v["anio"]),
                            rx.table.cell(v["color"]),
                            rx.table.cell(f"{v['km']:,} km"),
                            rx.table.cell(v["propietario"]),
                        )
                    )
                ),
                width="100%", variant="surface",
            ),
            padding="0", overflow="hidden",
        ),
    )


@rx.page(route="/proveedores", title="Proveedores — TallerMecDB", on_load=ProveedorState.cargar)
def proveedores() -> rx.Component:
    return layout(
        "Proveedores",
        rx.card(
            rx.table.root(
                rx.table.header(rx.table.row(
                    *[rx.table.column_header_cell(c) for c in ["Nombre", "NIT", "Teléfono", "Correo", "Contacto", "Repuestos"]]
                )),
                rx.table.body(
                    rx.foreach(
                        ProveedorState.proveedores,
                        lambda p: rx.table.row(
                            rx.table.cell(rx.text(p["nombre"], weight="medium")),
                            rx.table.cell(p["nit"]),
                            rx.table.cell(p["telefono"]),
                            rx.table.cell(p["correo"]),
                            rx.table.cell(p["contacto"]),
                            rx.table.cell(rx.badge(p["total_repuestos"], color_scheme="blue", variant="soft")),
                        )
                    )
                ),
                width="100%", variant="surface",
            ),
            padding="0", overflow="hidden",
        ),
    )


@rx.page(route="/facturacion", title="Facturación — TallerMecDB", on_load=FacturacionState.cargar)
def facturacion() -> rx.Component:
    return layout(
        "Facturación",
        rx.hstack(
            rx.select(
                ["todos", "pendiente", "pagada", "pagada_parcial", "anulada"],
                value=FacturacionState.filtro_estado,
                on_change=FacturacionState.set_filtro,
                width="180px",
            ),
            width="100%", margin_bottom="1em",
        ),
        rx.card(
            rx.table.root(
                rx.table.header(rx.table.row(
                    *[rx.table.column_header_cell(c) for c in ["N° Factura", "Fecha", "Cliente", "Orden", "Subtotal", "Impuesto", "Total", "Pagado", "Saldo", "Estado"]]
                )),
                rx.table.body(
                    rx.foreach(
                        FacturacionState.facturas,
                        lambda f: rx.table.row(
                            rx.table.cell(rx.text(f["numero"], weight="bold", size="1")),
                            rx.table.cell(f["fecha"]),
                            rx.table.cell(f["cliente"]),
                            rx.table.cell(f["orden"]),
                            rx.table.cell(rx.text(f["subtotal"])),
                            rx.table.cell(rx.text(f["impuesto"])),
                            rx.table.cell(rx.text(f["total"], weight="bold")),
                            rx.table.cell(rx.text(f["pagado"], color="var(--green-9)")),
                            rx.table.cell(
                                rx.text(
                                    f["saldo"],
                                    color=rx.match(
                                        f["estado"],
                                        ("pagada", "var(--gray-10)"),
                                        ("anulada", "var(--gray-10)"),
                                        "var(--red-9)",
                                    ),
                                )
                            ),
                            rx.table.cell(
                                rx.badge(
                                    rx.match(
                                        f["estado"],
                                        ("pagada_parcial", "Pagada Parcial"),
                                        ("pendiente", "Pendiente"),
                                        ("pagada", "Pagada"),
                                        ("anulada", "Anulada"),
                                        "Estado",
                                    ),
                                    color_scheme=rx.match(
                                        f["estado"],
                                        ("pagada", "green"),
                                        ("pendiente", "yellow"),
                                        ("anulada", "gray"),
                                        "orange",
                                    ),
                                    variant="soft",
                                    size="1",
                                )
                            ),
                        )
                    )
                ),
                width="100%", variant="surface",
            ),
            padding="0", overflow="hidden",
        ),
    )


@rx.page(route="/reportes", title="Reportes — TallerMecDB", on_load=ReporteState.cargar)
def reportes() -> rx.Component:
    return layout(
        "Reportes",
        rx.grid(
            rx.card(
                rx.vstack(
                    rx.heading("Ingresos por mes", size="4"),
                    rx.table.root(
                        rx.table.header(rx.table.row(
                            *[rx.table.column_header_cell(c) for c in ["Mes", "Facturas", "Total ($)"]]
                        )),
                        rx.table.body(
                            rx.foreach(
                                ReporteState.ingresos_por_mes,
                                lambda r: rx.table.row(
                                    rx.table.cell(r["mes"]),
                                    rx.table.cell(r["facturas"]),
                                    rx.table.cell(rx.text(f"${r['total']:,.0f}", weight="bold")),
                                )
                            )
                        ),
                        width="100%", variant="surface",
                    ),
                    spacing="3",
                ),
                padding="1.2em",
            ),
            rx.card(
                rx.vstack(
                    rx.heading("Desempeño mecánicos", size="4"),
                    rx.table.root(
                        rx.table.header(rx.table.row(
                            *[rx.table.column_header_cell(c) for c in ["Mecánico", "Servicios", "Mano de obra ($)"]]
                        )),
                        rx.table.body(
                            rx.foreach(
                                ReporteState.top_mecanicos,
                                lambda r: rx.table.row(
                                    rx.table.cell(r["nombre"]),
                                    rx.table.cell(r["servicios"]),
                                    rx.table.cell(rx.text(f"${r['mano_obra']:,.0f}", weight="bold", color="var(--green-9)")),
                                )
                            )
                        ),
                        width="100%", variant="surface",
                    ),
                    spacing="3",
                ),
                padding="1.2em",
            ),
            columns="2",
            spacing="4",
            width="100%",
        ),
    )
