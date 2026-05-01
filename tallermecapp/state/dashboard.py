import reflex as rx
from typing import Any
from datetime import date, timedelta
from tallermecapp.database import SessionLocal
from tallermecapp.models import OrdenServicio, Factura, Repuesto, Cliente, Pago
from tallermecapp.state.auth import AuthState
from sqlalchemy import func


class DashboardState(rx.State):
    total_ordenes_hoy: int = 0
    ordenes_pendientes: int = 0
    ordenes_en_proceso: int = 0
    clientes_total: int = 0
    facturacion_mes: float = 0.0
    repuestos_stock_bajo: int = 0
    ultimas_ordenes: list[dict[str, Any]] = []

    async def cargar_dashboard(self):
        auth = await self.get_state(AuthState)
        if not auth.autenticado:
            return rx.redirect("/")
        if auth.usuario_rol != "administrador":
            return rx.redirect(auth.ruta_inicio())

        db = SessionLocal()
        try:
            hoy = date.today()
            inicio_mes = hoy.replace(day=1)
            if inicio_mes.month == 12:
                proximo_mes = inicio_mes.replace(year=inicio_mes.year + 1, month=1)
            else:
                proximo_mes = inicio_mes.replace(month=inicio_mes.month + 1)

            self.total_ordenes_hoy = db.query(OrdenServicio).filter(
                OrdenServicio.fecha_ingreso == hoy
            ).count()

            self.ordenes_pendientes = db.query(OrdenServicio).filter(
                OrdenServicio.estado == "pendiente"
            ).count()

            self.ordenes_en_proceso = db.query(OrdenServicio).filter(
                OrdenServicio.estado == "en_proceso"
            ).count()

            self.clientes_total = db.query(Cliente).count()

            resultado = db.query(func.sum(Factura.total)).filter(
                Factura.fecha_emision >= inicio_mes,
                Factura.fecha_emision < proximo_mes,
            ).scalar()
            self.facturacion_mes = float(resultado or 0)

            self.repuestos_stock_bajo = db.query(Repuesto).filter(
                Repuesto.stock_actual <= Repuesto.stock_minimo
            ).count()

            ultimas = (
                db.query(OrdenServicio)
                .order_by(OrdenServicio.fecha_ingreso.desc())
                .limit(8)
                .all()
            )
            self.ultimas_ordenes = [
                {
                    "codigo_orden": o.codigo_orden,
                    "cliente": o.cliente.nombre_completo,
                    "vehiculo": f"{o.vehiculo.placa} — {o.vehiculo.marca} {o.vehiculo.modelo}",
                    "estado": o.estado,
                    "fecha_ingreso": str(o.fecha_ingreso),
                }
                for o in ultimas
            ]
        finally:
            db.close()
