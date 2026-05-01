import reflex as rx
from datetime import datetime, date
from typing import Any

from tallermecapp.database import SessionLocal
from tallermecapp.models import (
    ServicioMecanico,
    OrdenServicio,
    Usuario,
    CategoriaServicio,
    Cliente,
    Vehiculo,
    Repuesto,
    OrdenRepuesto,
    Factura,
)
from tallermecapp.state.auth import AuthState


class ServicioState(rx.State):
    servicios: list[dict[str, Any]] = []
    filtro_estado: str = "todos"
    busqueda: str = ""

    modal_abierto: bool = False
    modo_edicion: bool = False
    servicio_editar_id: int = 0
    servicio_editar_titulo: str = ""
    error: str = ""

    modal_repuesto_abierto: bool = False
    error_repuesto: str = ""
    repuestos_opciones: list[str] = []
    form_repuesto_sel: str = ""
    form_repuesto_cantidad: str = "1"
    servicio_sel_id: int = 0
    orden_sel_id: int = 0
    servicio_sel_titulo: str = ""

    modal_finalizar_abierto: bool = False
    error_finalizar: str = ""
    servicio_finalizar_id: int = 0
    servicio_finalizar_titulo: str = ""
    form_descripcion_cierre: str = ""

    ordenes_opciones: list[str] = []
    mecanicos_opciones: list[str] = []
    categorias_opciones: list[str] = []

    form_nombre_servicio: str = ""
    form_descripcion: str = ""
    form_costo: str = "0"
    form_id_orden: str = ""
    form_id_mecanico: str = ""
    form_id_categoria: str = ""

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
    def _formatos_fecha_busqueda(fecha: datetime | date | None) -> list[str]:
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
            fecha.strftime("%Y-%m-%d %H:%M") if isinstance(fecha, datetime) else "",
            fecha.strftime("%d/%m/%Y %H:%M") if isinstance(fecha, datetime) else "",
            fecha.strftime("%d-%m-%Y %H:%M") if isinstance(fecha, datetime) else "",
        ]

    @staticmethod
    def _sincronizar_factura_orden(db, orden: OrdenServicio):
        factura = db.query(Factura).filter(Factura.id_orden == orden.id_orden).first()
        if not factura or str(factura.estado) == "anulada":
            return

        mano_obra, repuestos, total = ServicioState._calcular_totales_orden(orden)
        total_red = round(total, 2)
        factura.subtotal = total_red
        factura.impuesto = 0
        factura.total = total_red

        saldo = total_red - float(factura.total_pagado)
        factura.estado = "pagada" if saldo <= 0 else ("pagada_parcial" if float(factura.total_pagado) > 0 else "pendiente")

    @staticmethod
    def _extraer_id(valor: str) -> str:
        if not valor:
            return ""
        return valor.split(" - ", 1)[0].strip()

    @staticmethod
    def _calcular_totales_orden(orden: OrdenServicio) -> tuple[float, float, float]:
        mano_obra = sum(float(sv.costo_mano_obra or 0) for sv in orden.servicios)
        repuestos = sum(float(r.precio_unitario_momento or 0) * int(r.cantidad or 0) for r in orden.repuestos)
        total = mano_obra + repuestos
        return mano_obra, repuestos, total

    @staticmethod
    def _generar_numero_factura(db) -> str:
        ultimo = db.query(Factura).order_by(Factura.id_factura.desc()).first()
        siguiente = (ultimo.id_factura + 1) if ultimo else 1
        return f"FAC-{date.today().year}-{siguiente:04d}"

    async def cargar_servicios(self):
        auth = await self.get_state(AuthState)
        db = SessionLocal()
        try:
            q = (
                db.query(ServicioMecanico)
                .join(OrdenServicio)
                .join(Cliente)
                .join(Vehiculo)
                .join(Usuario, ServicioMecanico.id_mecanico == Usuario.id_usuario)
                .join(CategoriaServicio)
            )

            if auth.usuario_rol == "mecanico":
                q = q.filter(ServicioMecanico.id_mecanico == auth.usuario_id)
                # El mecanico solo debe ver trabajo activo en su tablero.
                q = q.filter(ServicioMecanico.estado != "finalizado")

            if self.filtro_estado != "todos":
                q = q.filter(ServicioMecanico.estado == self.filtro_estado)

            rows = q.order_by(ServicioMecanico.id_servicio.desc()).all()
            if self.busqueda:
                term = self._normalizar_busqueda(self.busqueda)
                rows = [
                    s for s in rows
                    if term in self._normalizar_busqueda(" | ".join(
                        part for part in [
                            s.nombre_servicio or "",
                            s.orden.codigo_orden if s.orden else "",
                            s.orden.vehiculo.placa if s.orden and s.orden.vehiculo else "",
                            s.mecanico.nombre if s.mecanico else "",
                            s.mecanico.apellido if s.mecanico else "",
                            s.categoria.nombre if s.categoria else "",
                            *self._formatos_fecha_busqueda(s.orden.fecha_ingreso if s.orden else None),
                            *self._formatos_fecha_busqueda(s.fecha_inicio),
                            *self._formatos_fecha_busqueda(s.fecha_fin),
                        ]
                    ))
                ]
            self.servicios = [
                {
                    "id_servicio": s.id_servicio,
                    "id_orden": s.id_orden,
                    "servicio": s.nombre_servicio,
                    "descripcion": s.descripcion or "",
                    "orden": s.orden.codigo_orden,
                    "cliente": s.orden.cliente.nombre_completo,
                    "vehiculo": f"{s.orden.vehiculo.placa} - {s.orden.vehiculo.marca} {s.orden.vehiculo.modelo}",
                    "mecanico": s.mecanico.nombre_completo,
                    "categoria": s.categoria.nombre,
                    "costo": float(s.costo_mano_obra or 0),
                    "estado": str(s.estado),
                    "fecha_inicio": s.fecha_inicio.strftime("%Y-%m-%d %H:%M") if s.fecha_inicio else "",
                    "fecha_fin": s.fecha_fin.strftime("%Y-%m-%d %H:%M") if s.fecha_fin else "",
                    "es_mio": s.id_mecanico == auth.usuario_id,
                    "repuestos_count": len(s.orden.repuestos),
                }
                for s in rows
            ]
        finally:
            db.close()

    def cargar_repuestos_opciones(self):
        db = SessionLocal()
        try:
            self.repuestos_opciones = [
                f"{r.id_repuesto} - {r.codigo} | {r.nombre} (Stock: {r.stock_actual})"
                for r in (
                    db.query(Repuesto)
                    .filter(Repuesto.stock_actual > 0)
                    .order_by(Repuesto.nombre)
                    .all()
                )
            ]
        finally:
            db.close()

    def cargar_opciones(self):
        db = SessionLocal()
        try:
            self.ordenes_opciones = [
                f"{o.id_orden} - {o.codigo_orden} ({o.vehiculo.placa})"
                for o in (
                    db.query(OrdenServicio)
                    .join(Vehiculo)
                    .filter(
                        OrdenServicio.estado != "cancelada",
                        OrdenServicio.estado != "finalizada",
                    )
                    .order_by(OrdenServicio.fecha_ingreso.desc())
                    .all()
                )
            ]
            self.mecanicos_opciones = [
                f"{m.id_usuario} - {m.nombre_completo}"
                for m in db.query(Usuario).filter(Usuario.rol == "mecanico", Usuario.estado == "activo").all()
            ]
            self.categorias_opciones = [
                f"{c.id_categoria} - {c.nombre}"
                for c in db.query(CategoriaServicio).order_by(CategoriaServicio.nombre).all()
            ]
        finally:
            db.close()

    async def set_filtro_estado(self, valor: str):
        self.filtro_estado = valor
        await self.cargar_servicios()

    async def set_busqueda(self, valor: str):
        self.busqueda = valor
        await self.cargar_servicios()

    def set_form_nombre_servicio(self, valor: str):
        self.form_nombre_servicio = valor

    def set_form_descripcion(self, valor: str):
        self.form_descripcion = valor

    def set_form_costo(self, valor: str):
        self.form_costo = valor

    def set_form_id_orden(self, valor: str):
        self.form_id_orden = valor

    def set_form_id_mecanico(self, valor: str):
        self.form_id_mecanico = valor

    def set_form_id_categoria(self, valor: str):
        self.form_id_categoria = valor

    def limpiar_form(self):
        self.modo_edicion = False
        self.servicio_editar_id = 0
        self.servicio_editar_titulo = ""
        self.form_nombre_servicio = ""
        self.form_descripcion = ""
        self.form_costo = "0"
        self.form_id_orden = ""
        self.form_id_mecanico = ""
        self.form_id_categoria = ""
        self.error = ""

    async def abrir_modal_nuevo(self):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            self.error = "Solo administrador o recepcionista pueden asignar servicios."
            return
        self.limpiar_form()
        self.cargar_opciones()
        self.modal_abierto = True

    async def abrir_modal_editar(self, id_servicio: int):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            self.error = "Solo administrador o recepcionista pueden modificar servicios."
            return

        db = SessionLocal()
        try:
            s = db.query(ServicioMecanico).get(id_servicio)
            if not s:
                self.error = "Servicio no encontrado."
                return

            self.modo_edicion = True
            self.servicio_editar_id = s.id_servicio
            self.servicio_editar_titulo = f"{s.nombre_servicio} - {s.orden.codigo_orden}"
            self.form_nombre_servicio = s.nombre_servicio
            self.form_descripcion = s.descripcion or ""
            self.form_costo = f"{float(s.costo_mano_obra or 0):.2f}"
            self.form_id_orden = f"{s.id_orden} - {s.orden.codigo_orden} ({s.orden.vehiculo.placa})"
            self.form_id_mecanico = f"{s.id_mecanico} - {s.mecanico.nombre_completo}"
            self.form_id_categoria = f"{s.id_categoria} - {s.categoria.nombre}"
            self.error = ""
            self.cargar_opciones()
            self.modal_abierto = True
        finally:
            db.close()

    def cerrar_modal(self):
        self.modal_abierto = False
        self.error = ""

    def set_form_repuesto_sel(self, valor: str):
        self.form_repuesto_sel = valor

    def set_form_repuesto_cantidad(self, valor: str):
        self.form_repuesto_cantidad = valor

    def cerrar_modal_repuesto(self):
        self.modal_repuesto_abierto = False
        self.error_repuesto = ""

    def set_form_descripcion_cierre(self, valor: str):
        self.form_descripcion_cierre = valor

    def cerrar_modal_finalizar(self):
        self.modal_finalizar_abierto = False
        self.error_finalizar = ""

    async def abrir_modal_finalizar(self, id_servicio: int):
        auth = await self.get_state(AuthState)
        db = SessionLocal()
        try:
            s = db.query(ServicioMecanico).get(id_servicio)
            if not s:
                self.error = "Servicio no encontrado."
                return
            if auth.usuario_rol != "mecanico" or s.id_mecanico != auth.usuario_id:
                self.error = "Solo el mecánico asignado puede finalizar este servicio."
                return
            if str(s.estado) == "finalizado":
                return

            self.servicio_finalizar_id = s.id_servicio
            self.servicio_finalizar_titulo = f"{s.nombre_servicio} - {s.orden.codigo_orden}"
            self.form_descripcion_cierre = s.descripcion or ""
            self.error_finalizar = ""
            self.modal_finalizar_abierto = True
        finally:
            db.close()

    async def abrir_modal_repuesto(self, id_servicio: int):
        auth = await self.get_state(AuthState)
        db = SessionLocal()
        try:
            s = db.query(ServicioMecanico).get(id_servicio)
            if not s:
                self.error_repuesto = "Servicio no encontrado."
                return

            # Mecanico solo puede usar repuestos en sus servicios.
            if auth.usuario_rol == "mecanico" and s.id_mecanico != auth.usuario_id:
                self.error_repuesto = "Solo puedes registrar repuestos en servicios asignados a ti."
                return
            if auth.usuario_rol not in ["administrador", "recepcionista", "mecanico"]:
                self.error_repuesto = "No tienes permisos para registrar repuestos."
                return

            self.servicio_sel_id = s.id_servicio
            self.orden_sel_id = s.id_orden
            self.servicio_sel_titulo = f"{s.nombre_servicio} - {s.orden.codigo_orden}"
            self.form_repuesto_sel = ""
            self.form_repuesto_cantidad = "1"
            self.error_repuesto = ""
            self.cargar_repuestos_opciones()
            self.modal_repuesto_abierto = True
        finally:
            db.close()

    async def registrar_repuesto_orden(self):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol not in ["administrador", "recepcionista", "mecanico"]:
            self.error_repuesto = "No tienes permisos para registrar repuestos."
            return

        id_repuesto = self._extraer_id(self.form_repuesto_sel)
        if not self.servicio_sel_id or not self.orden_sel_id or not id_repuesto:
            self.error_repuesto = "Selecciona un repuesto válido."
            return

        try:
            cantidad = int(self.form_repuesto_cantidad)
        except ValueError:
            self.error_repuesto = "Cantidad inválida."
            return

        if cantidad <= 0:
            self.error_repuesto = "La cantidad debe ser mayor a cero."
            return

        db = SessionLocal()
        try:
            servicio = db.query(ServicioMecanico).get(self.servicio_sel_id)
            if not servicio:
                self.error_repuesto = "Servicio no encontrado."
                return
            if auth.usuario_rol == "mecanico" and servicio.id_mecanico != auth.usuario_id:
                self.error_repuesto = "Solo puedes registrar repuestos en servicios asignados a ti."
                return

            rep = db.query(Repuesto).get(int(id_repuesto))
            if not rep:
                self.error_repuesto = "Repuesto no encontrado."
                return
            if rep.stock_actual < cantidad:
                self.error_repuesto = f"Stock insuficiente. Disponible: {rep.stock_actual}."
                return

            orden_rep = (
                db.query(OrdenRepuesto)
                .filter(
                    OrdenRepuesto.id_orden == self.orden_sel_id,
                    OrdenRepuesto.id_repuesto == rep.id_repuesto,
                )
                .first()
            )

            if orden_rep:
                orden_rep.cantidad += cantidad
            else:
                orden_rep = OrdenRepuesto(
                    id_orden=self.orden_sel_id,
                    id_repuesto=rep.id_repuesto,
                    cantidad=cantidad,
                    precio_unitario_momento=rep.precio_unitario,
                )
                db.add(orden_rep)

            rep.stock_actual -= cantidad
            db.commit()
            self.modal_repuesto_abierto = False
            self.error_repuesto = ""
            await self.cargar_servicios()
        except Exception as e:
            db.rollback()
            self.error_repuesto = f"Error al registrar repuesto: {str(e)}"
        finally:
            db.close()

    async def guardar_servicio(self):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            self.error = "No tienes permisos para asignar servicios."
            return

        id_orden = self._extraer_id(self.form_id_orden)
        id_mecanico = self._extraer_id(self.form_id_mecanico)
        id_categoria = self._extraer_id(self.form_id_categoria)

        if not self.form_nombre_servicio.strip() or not id_orden or not id_mecanico or not id_categoria:
            self.error = "Nombre, orden, mecánico y categoría son obligatorios."
            return

        try:
            costo = float(self.form_costo or 0)
        except ValueError:
            self.error = "Costo inválido."
            return

        if costo < 0:
            self.error = "El costo no puede ser negativo."
            return

        db = SessionLocal()
        try:
            if self.modo_edicion and self.servicio_editar_id:
                servicio = db.query(ServicioMecanico).get(self.servicio_editar_id)
                if not servicio:
                    self.error = "Servicio no encontrado."
                    return

                servicio.nombre_servicio = self.form_nombre_servicio.strip()
                servicio.descripcion = self.form_descripcion.strip() or None
                servicio.costo_mano_obra = costo
                servicio.id_mecanico = int(id_mecanico)
                servicio.id_categoria = int(id_categoria)
                orden = servicio.orden
            else:
                nuevo = ServicioMecanico(
                    nombre_servicio=self.form_nombre_servicio.strip(),
                    descripcion=self.form_descripcion.strip() or None,
                    costo_mano_obra=costo,
                    estado="pendiente",
                    id_orden=int(id_orden),
                    id_mecanico=int(id_mecanico),
                    id_categoria=int(id_categoria),
                )
                db.add(nuevo)
                orden = db.query(OrdenServicio).get(int(id_orden))
                if orden and str(orden.estado) == "pendiente":
                    orden.estado = "en_proceso"

            db.flush()

            if orden:
                if any(str(sv.estado) != "finalizado" for sv in orden.servicios):
                    if str(orden.estado) == "pendiente":
                        orden.estado = "en_proceso"
                self._sincronizar_factura_orden(db, orden)

            db.commit()
            self.modal_abierto = False
            self.limpiar_form()
            await self.cargar_servicios()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar servicio: {str(e)}"
        finally:
            db.close()

    async def eliminar_servicio(self, id_servicio: int):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol != "administrador":
            self.error = "Solo el administrador puede eliminar servicios."
            return

        db = SessionLocal()
        try:
            servicio = db.query(ServicioMecanico).get(id_servicio)
            if not servicio:
                self.error = "Servicio no encontrado."
                return

            orden = servicio.orden
            db.delete(servicio)
            db.flush()

            if orden:
                if len(orden.servicios) <= 1:
                    orden.estado = "pendiente"
                    orden.fecha_salida = None
                elif any(str(sv.estado) != "finalizado" for sv in orden.servicios if sv.id_servicio != id_servicio):
                    orden.estado = "en_proceso"
                    orden.fecha_salida = None
                else:
                    orden.estado = "finalizada"

                self._sincronizar_factura_orden(db, orden)

            db.commit()
            self.error = ""
            await self.cargar_servicios()
        except Exception as e:
            db.rollback()
            self.error = f"No se pudo eliminar el servicio: {str(e)}"
        finally:
            db.close()

    async def iniciar_servicio(self, id_servicio: int):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol != "mecanico":
            return

        db = SessionLocal()
        try:
            s = db.query(ServicioMecanico).get(id_servicio)
            if not s:
                self.error = "Servicio no encontrado."
                return
            if s.id_mecanico != auth.usuario_id:
                self.error = "Solo puedes iniciar servicios asignados a ti."
                return
            if str(s.estado) == "finalizado":
                return

            s.estado = "en_proceso"
            if not s.fecha_inicio:
                s.fecha_inicio = datetime.now()

            if s.orden and str(s.orden.estado) == "pendiente":
                s.orden.estado = "en_proceso"

            db.commit()
            await self.cargar_servicios()
        finally:
            db.close()

    async def finalizar_servicio(self):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol != "mecanico":
            self.error_finalizar = "Solo los mecánicos pueden finalizar servicios."
            return

        if not self.servicio_finalizar_id:
            self.error_finalizar = "Servicio inválido."
            return
        if not self.form_descripcion_cierre.strip():
            self.error_finalizar = "Debes registrar la descripción del trabajo realizado."
            return

        db = SessionLocal()
        try:
            s = db.query(ServicioMecanico).get(self.servicio_finalizar_id)
            if not s:
                self.error_finalizar = "Servicio no encontrado."
                return
            if s.id_mecanico != auth.usuario_id:
                self.error_finalizar = "Solo puedes finalizar servicios asignados a ti."
                return
            if str(s.estado) == "finalizado":
                return

            if not s.fecha_inicio:
                s.fecha_inicio = datetime.now()
            s.fecha_fin = datetime.now()
            s.estado = "finalizado"
            s.descripcion = self.form_descripcion_cierre.strip()

            if s.orden:
                abiertos = [sv for sv in s.orden.servicios if str(sv.estado) != "finalizado"]
                if len(abiertos) == 0:
                    s.orden.estado = "finalizada"
                    s.orden.fecha_salida = date.today()

                    mano_obra, repuestos, total = self._calcular_totales_orden(s.orden)
                    total_red = round(total, 2)

                    factura = db.query(Factura).filter(Factura.id_orden == s.orden.id_orden).first()
                    if factura:
                        if str(factura.estado) != "anulada":
                            factura.subtotal = total_red
                            factura.impuesto = 0
                            factura.total = total_red
                            saldo = total_red - float(factura.total_pagado)
                            factura.estado = "pagada" if saldo <= 0 else ("pagada_parcial" if float(factura.total_pagado) > 0 else "pendiente")
                    else:
                        factura = Factura(
                            numero_factura=self._generar_numero_factura(db),
                            fecha_emision=date.today(),
                            subtotal=total_red,
                            impuesto=0,
                            total=total_red,
                            estado="pendiente",
                            id_orden=s.orden.id_orden,
                        )
                        db.add(factura)

            db.commit()
            self.modal_finalizar_abierto = False
            self.error_finalizar = ""
            await self.cargar_servicios()
        finally:
            db.close()
