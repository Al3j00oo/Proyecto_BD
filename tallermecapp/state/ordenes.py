import reflex as rx
from typing import Any
from datetime import date
from tallermecapp.database import SessionLocal
from tallermecapp.models import OrdenServicio, Cliente, Vehiculo, Usuario


class OrdenState(rx.State):
    ordenes: list[dict[str, Any]] = []
    filtro_estado: str = "todos"
    busqueda: str = ""
    modal_abierto: bool = False
    error: str = ""

    clientes_opciones: list[dict[str, str]] = []
    vehiculos_opciones: list[dict[str, str]] = []

    form_codigo: str = ""
    form_fecha_ingreso: str = str(date.today())
    form_km_ingreso: str = "0"
    form_fecha_estimada: str = ""
    form_diagnostico: str = ""
    form_observaciones: str = ""
    form_id_cliente: str = ""
    form_id_vehiculo: str = ""
    form_id_usuario_recep: str = ""

    def cargar_ordenes(self):
        db = SessionLocal()
        try:
            q = (
                db.query(OrdenServicio)
                .join(Cliente)
                .join(Vehiculo)
            )
            if self.filtro_estado != "todos":
                q = q.filter(OrdenServicio.estado == self.filtro_estado)
            if self.busqueda:
                term = f"%{self.busqueda}%"
                q = q.filter(
                    OrdenServicio.codigo_orden.ilike(term)
                    | Cliente.nombre.ilike(term)
                    | Cliente.apellido.ilike(term)
                    | Vehiculo.placa.ilike(term)
                )
            rows = q.order_by(OrdenServicio.fecha_ingreso.desc()).all()
            self.ordenes = [
                {
                    "id_orden": o.id_orden,
                    "codigo_orden": o.codigo_orden,
                    "fecha_ingreso": str(o.fecha_ingreso),
                    "fecha_estimada": str(o.fecha_estimada_entrega) if o.fecha_estimada_entrega else "",
                    "fecha_salida": str(o.fecha_salida) if o.fecha_salida else "",
                    "estado": o.estado,
                    "cliente": o.cliente.nombre_completo,
                    "placa": o.vehiculo.placa,
                    "vehiculo": f"{o.vehiculo.marca} {o.vehiculo.modelo} {o.vehiculo.anio}",
                    "km_ingreso": o.kilometraje_ingreso,
                    "diagnostico": o.diagnostico_inicial or "",
                    "observaciones": o.observaciones or "",
                }
                for o in rows
            ]
        finally:
            db.close()

    def cargar_opciones(self):
        db = SessionLocal()
        try:
            self.clientes_opciones = [
                {"value": str(c.id_cliente), "label": c.nombre_completo}
                for c in db.query(Cliente).order_by(Cliente.apellido).all()
            ]
        finally:
            db.close()

    def set_filtro_estado(self, valor: str):
        self.filtro_estado = valor
        self.cargar_ordenes()

    def set_busqueda(self, valor: str):
        self.busqueda = valor
        self.cargar_ordenes()

    def set_form_fecha_ingreso(self, valor: str):
        self.form_fecha_ingreso = valor

    def set_form_id_vehiculo(self, valor: str):
        self.form_id_vehiculo = valor

    def set_form_km_ingreso(self, valor: str):
        self.form_km_ingreso = valor

    def set_form_fecha_estimada(self, valor: str):
        self.form_fecha_estimada = valor

    def set_form_diagnostico(self, valor: str):
        self.form_diagnostico = valor

    def cargar_vehiculos_cliente(self, id_cliente: str):
        self.form_id_cliente = id_cliente
        db = SessionLocal()
        try:
            self.vehiculos_opciones = [
                {"value": str(v.id_vehiculo), "label": f"{v.placa} — {v.marca} {v.modelo}"}
                for v in db.query(Vehiculo).filter(Vehiculo.id_cliente == int(id_cliente)).all()
            ]
        finally:
            db.close()

    def abrir_modal(self):
        self.modal_abierto = True
        self.error = ""
        self.cargar_opciones()
        db = SessionLocal()
        try:
            ultimo = (
                db.query(OrdenServicio)
                .order_by(OrdenServicio.id_orden.desc())
                .first()
            )
            siguiente = (ultimo.id_orden + 1) if ultimo else 1
            self.form_codigo = f"OS-{date.today().year}-{siguiente:03d}"
        finally:
            db.close()

    def cerrar_modal(self):
        self.modal_abierto = False

    def guardar_orden(self):
        if not self.form_id_cliente or not self.form_id_vehiculo:
            self.error = "Selecciona cliente y vehículo."
            return
        db = SessionLocal()
        try:
            recep = db.query(Usuario).filter(Usuario.rol == "recepcionista").first()
            nueva = OrdenServicio(
                codigo_orden=self.form_codigo,
                fecha_ingreso=date.fromisoformat(self.form_fecha_ingreso),
                kilometraje_ingreso=int(self.form_km_ingreso or 0),
                fecha_estimada_entrega=date.fromisoformat(self.form_fecha_estimada) if self.form_fecha_estimada else None,
                estado="pendiente",
                diagnostico_inicial=self.form_diagnostico,
                observaciones=self.form_observaciones,
                id_cliente=int(self.form_id_cliente),
                id_vehiculo=int(self.form_id_vehiculo),
                id_usuario_recep=recep.id_usuario if recep else 1,
            )
            db.add(nueva)
            db.commit()
            self.modal_abierto = False
            self.cargar_ordenes()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar: {str(e)}"
        finally:
            db.close()

    def cambiar_estado(self, id_orden: int, nuevo_estado: str):
        db = SessionLocal()
        try:
            o = db.query(OrdenServicio).get(id_orden)
            if o:
                o.estado = nuevo_estado
                if nuevo_estado == "finalizada":
                    o.fecha_salida = date.today()
                db.commit()
            self.cargar_ordenes()
        finally:
            db.close()
