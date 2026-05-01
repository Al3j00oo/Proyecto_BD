import reflex as rx
from typing import Any
from datetime import date
from tallermecapp.database import SessionLocal
from tallermecapp.models import OrdenServicio, Cliente, Vehiculo, Usuario
from tallermecapp.state.auth import AuthState


class OrdenState(rx.State):
    ordenes: list[dict[str, Any]] = []
    filtro_estado: str = "todos"
    busqueda: str = ""
    modal_abierto: bool = False
    error: str = ""

    clientes_opciones: list[str] = []
    vehiculos_opciones: list[str] = []

    form_codigo: str = ""
    form_fecha_ingreso: str = str(date.today())
    form_km_ingreso: str = "0"
    form_fecha_estimada: str = ""
    form_diagnostico: str = ""
    form_observaciones: str = ""
    form_id_cliente: str = ""
    form_id_vehiculo: str = ""
    form_id_usuario_recep: str = ""

    @staticmethod
    def _normalizar_busqueda(valor: str) -> str:
        return (
            (valor or "")
            .strip()
            .lower()
            .replace(" ", "")
            .replace("-", "/")
            .replace(".", "/")
        )

    @staticmethod
    def _formatos_fecha_busqueda(fecha: date | None) -> list[str]:
        if not fecha:
            return []
        return [
            fecha.strftime("%Y-%m-%d"),
            fecha.strftime("%d/%m/%Y"),
            fecha.strftime("%d-%m-%Y"),
            fecha.strftime("%d/%m"),
            fecha.strftime("%d-%m"),
            f"{fecha.day}/{fecha.month}",
            f"{fecha.day}-{fecha.month}",
        ]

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
            rows = q.order_by(OrdenServicio.fecha_ingreso.desc()).all()

            if self.busqueda:
                term = self._normalizar_busqueda(self.busqueda)
                rows = [
                    o for o in rows
                    if term in self._normalizar_busqueda(" | ".join([
                        o.codigo_orden or "",
                        o.cliente.nombre if o.cliente and o.cliente.nombre else "",
                        o.cliente.apellido if o.cliente and o.cliente.apellido else "",
                        o.vehiculo.placa if o.vehiculo and o.vehiculo.placa else "",
                        *self._formatos_fecha_busqueda(o.fecha_ingreso),
                        *self._formatos_fecha_busqueda(o.fecha_estimada_entrega),
                        *self._formatos_fecha_busqueda(o.fecha_salida),
                    ]))
                ]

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
                f"{c.id_cliente} - {c.nombre_completo}"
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

    def set_form_id_cliente(self, valor: str):
        self.cargar_vehiculos_cliente(valor)

    @staticmethod
    def _extraer_id(valor: str) -> str:
        return valor.split(" - ", 1)[0].strip() if valor else ""

    def set_form_km_ingreso(self, valor: str):
        self.form_km_ingreso = valor

    def set_form_fecha_estimada(self, valor: str):
        self.form_fecha_estimada = valor

    def set_form_diagnostico(self, valor: str):
        self.form_diagnostico = valor

    def cargar_vehiculos_cliente(self, id_cliente: str):
        self.form_id_cliente = id_cliente or ""
        self.form_id_vehiculo = ""
        self.vehiculos_opciones = []
        cliente_id_txt = self._extraer_id(id_cliente)
        if not cliente_id_txt:
            return
        db = SessionLocal()
        try:
            cliente_id = int(cliente_id_txt)
            self.vehiculos_opciones = [
                f"{v.id_vehiculo} - {v.placa} — {v.marca} {v.modelo}"
                for v in db.query(Vehiculo).filter(Vehiculo.id_cliente == cliente_id).all()
            ]
        except ValueError:
            self.error = "Cliente inválido."
        finally:
            db.close()

    def abrir_modal(self):
        self.modal_abierto = True
        self.error = ""
        self.form_id_cliente = ""
        self.form_id_vehiculo = ""
        self.vehiculos_opciones = []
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
        id_cliente = self._extraer_id(self.form_id_cliente)
        id_vehiculo = self._extraer_id(self.form_id_vehiculo)
        if not id_cliente or not id_vehiculo:
            self.error = "Selecciona cliente y vehículo."
            return
        try:
            km_ingreso = int(self.form_km_ingreso or 0)
        except ValueError:
            self.error = "El kilometraje de ingreso es inválido."
            return

        if km_ingreso < 0:
            self.error = "El kilometraje de ingreso no puede ser negativo."
            return
        try:
            fecha_ingreso = date.fromisoformat(self.form_fecha_ingreso)
        except ValueError:
            self.error = "La fecha de ingreso es inválida."
            return

        hoy = date.today()
        if fecha_ingreso > hoy:
            self.error = "La fecha de ingreso no puede ser superior a la fecha actual."
            return

        fecha_estimada = None
        if self.form_fecha_estimada:
            try:
                fecha_estimada = date.fromisoformat(self.form_fecha_estimada)
            except ValueError:
                self.error = "La fecha estimada de entrega es inválida."
                return

            if fecha_estimada < fecha_ingreso:
                self.error = "La fecha estimada de entrega no puede ser anterior a la fecha de ingreso."
                return
        db = SessionLocal()
        try:
            vehiculo = db.query(Vehiculo).get(int(id_vehiculo))
            if not vehiculo:
                self.error = "Vehículo no encontrado."
                return
            if km_ingreso < int(vehiculo.kilometraje_actual or 0):
                self.error = "El km de ingreso no puede ser menor al kilometraje actual del vehículo."
                return

            recep = db.query(Usuario).filter(Usuario.rol == "recepcionista").first()
            nueva = OrdenServicio(
                codigo_orden=self.form_codigo,
                fecha_ingreso=fecha_ingreso,
                kilometraje_ingreso=km_ingreso,
                fecha_estimada_entrega=fecha_estimada,
                estado="pendiente",
                diagnostico_inicial=self.form_diagnostico,
                observaciones=self.form_observaciones,
                id_cliente=int(id_cliente),
                id_vehiculo=int(id_vehiculo),
                id_usuario_recep=recep.id_usuario if recep else 1,
            )
            vehiculo.kilometraje_actual = km_ingreso
            db.add(nueva)
            db.commit()
            self.modal_abierto = False
            self.cargar_ordenes()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar: {str(e)}"
        finally:
            db.close()

    async def cambiar_estado(self, id_orden: int, nuevo_estado: str):
        auth = await self.get_state(AuthState)
        db = SessionLocal()
        try:
            o = db.query(OrdenServicio).get(id_orden)
            if o:
                if nuevo_estado == "en_proceso":
                    if auth.usuario_rol not in ["administrador", "recepcionista"]:
                        self.error = "Solo administrador o recepcionista pueden iniciar la orden."
                        return
                    o.estado = nuevo_estado
                    db.commit()
                elif nuevo_estado == "finalizada":
                    self.error = "La orden debe finalizarla el mecánico desde Servicios."
                    return
            self.cargar_ordenes()
        finally:
            db.close()
