import reflex as rx
from typing import Any
from collections import defaultdict
from datetime import date, datetime, time
from tallermecapp.components import layout
from tallermecapp.database import SessionLocal
from tallermecapp.models import Vehiculo, Cliente, Proveedor, Factura, OrdenServicio, Pago, Usuario
from tallermecapp.state.auth import AuthState
from sqlalchemy import func


class VehiculoState(rx.State):
    vehiculos: list[dict[str, Any]] = []
    busqueda: str = ""
    filtro_tipo: str = "todos"
    modal_abierto: bool = False
    error: str = ""

    clientes_opciones: list[str] = []

    form_placa: str = ""
    form_tipo: str = "carro"
    form_marca: str = ""
    form_modelo: str = ""
    form_anio: str = ""
    form_color: str = ""
    form_km: str = "0"
    form_id_cliente: str = ""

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

    def set_form_placa(self, v: str):
        self.form_placa = v

    def set_form_tipo(self, v: str):
        self.form_tipo = v

    def set_form_marca(self, v: str):
        self.form_marca = v

    def set_form_modelo(self, v: str):
        self.form_modelo = v

    def set_form_anio(self, v: str):
        self.form_anio = v

    def set_form_color(self, v: str):
        self.form_color = v

    def set_form_km(self, v: str):
        self.form_km = v

    def _extraer_valor_select(self, v: Any) -> str:
        if isinstance(v, str):
            return v
        if isinstance(v, dict):
            props = v.get("props") or {}
            if isinstance(props, dict) and props.get("value") is not None:
                return str(props.get("value"))
            if v.get("value") is not None:
                return str(v.get("value"))
        return str(v) if v is not None else ""

    def _extraer_id(self, valor: str) -> str:
        if not valor:
            return ""
        return valor.split(" - ", 1)[0].strip()

    def set_form_id_cliente(self, v: Any):
        self.form_id_cliente = self._extraer_valor_select(v)

    def cargar_clientes_opciones(self):
        db = SessionLocal()
        try:
            self.clientes_opciones = [
                f"{c.id_cliente} - {c.nombre_completo} ({c.documento})"
                for c in db.query(Cliente).order_by(Cliente.apellido, Cliente.nombre).all()
            ]
        finally:
            db.close()

    def limpiar_form(self):
        self.form_placa = ""
        self.form_tipo = "carro"
        self.form_marca = ""
        self.form_modelo = ""
        self.form_anio = ""
        self.form_color = ""
        self.form_km = "0"
        self.form_id_cliente = ""
        self.error = ""

    def abrir_modal_nuevo(self):
        self.limpiar_form()
        self.cargar_clientes_opciones()
        self.modal_abierto = True

    def cerrar_modal(self):
        self.modal_abierto = False
        self.error = ""

    def guardar_vehiculo(self):
        placa = self.form_placa.strip().upper()
        id_cliente = self._extraer_id(self.form_id_cliente)
        if not placa or not self.form_marca.strip() or not self.form_modelo.strip() or not self.form_anio.strip() or not id_cliente:
            self.error = "Placa, marca, modelo, año y cliente son obligatorios."
            return
        db = SessionLocal()
        try:
            existe = db.query(Vehiculo).filter(Vehiculo.placa == placa).first()
            if existe:
                self.error = "La placa ya existe."
                return

            nuevo = Vehiculo(
                placa=placa,
                tipo=self.form_tipo,
                marca=self.form_marca.strip(),
                modelo=self.form_modelo.strip(),
                anio=int(self.form_anio),
                color=self.form_color.strip() or None,
                kilometraje_actual=int(self.form_km or 0),
                id_cliente=int(id_cliente),
            )
            db.add(nuevo)
            db.commit()
            self.modal_abierto = False
            self.cargar()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar: {str(e)}"
        finally:
            db.close()


class ProveedorState(rx.State):
    proveedores: list[dict[str, Any]] = []
    modal_abierto: bool = False
    modo_edicion: bool = False
    proveedor_sel_id: int = 0
    error: str = ""

    form_nombre: str = ""
    form_nit: str = ""
    form_telefono: str = ""
    form_correo: str = ""
    form_direccion: str = ""
    form_contacto: str = ""

    async def cargar(self):
        auth = await self.get_state(AuthState)
        if not auth.autenticado:
            return rx.redirect("/")
        if auth.usuario_rol != "administrador":
            return rx.redirect(auth.ruta_inicio())

        db = SessionLocal()
        try:
            self.proveedores = [
                {
                    "id_proveedor": p.id_proveedor,
                    "nombre": p.nombre,
                    "nit": p.nit or "",
                    "telefono": p.telefono or "",
                    "correo": p.correo or "",
                    "direccion": p.direccion or "",
                    "contacto": p.contacto_nombre or "",
                    "total_repuestos": len(p.repuestos),
                }
                for p in db.query(Proveedor).order_by(Proveedor.nombre).all()
            ]
        finally:
            db.close()

    def set_form_nombre(self, v: str):
        self.form_nombre = v

    def set_form_nit(self, v: str):
        self.form_nit = v

    def set_form_telefono(self, v: str):
        self.form_telefono = v

    def set_form_correo(self, v: str):
        self.form_correo = v

    def set_form_direccion(self, v: str):
        self.form_direccion = v

    def set_form_contacto(self, v: str):
        self.form_contacto = v

    def limpiar_form(self):
        self.form_nombre = ""
        self.form_nit = ""
        self.form_telefono = ""
        self.form_correo = ""
        self.form_direccion = ""
        self.form_contacto = ""
        self.error = ""

    def abrir_modal_nuevo(self):
        self.modo_edicion = False
        self.proveedor_sel_id = 0
        self.limpiar_form()
        self.modal_abierto = True

    def abrir_modal_editar(self, proveedor: dict[str, Any]):
        self.modo_edicion = True
        self.proveedor_sel_id = int(proveedor["id_proveedor"])
        self.form_nombre = proveedor["nombre"]
        self.form_nit = proveedor["nit"]
        self.form_telefono = proveedor["telefono"]
        self.form_correo = proveedor["correo"]
        self.form_direccion = proveedor["direccion"]
        self.form_contacto = proveedor["contacto"]
        self.error = ""
        self.modal_abierto = True

    def cerrar_modal(self):
        self.modal_abierto = False
        self.error = ""

    async def guardar_proveedor(self):
        nombre = self.form_nombre.strip()
        nit = self.form_nit.strip() or None

        if not nombre:
            self.error = "El nombre del proveedor es obligatorio."
            return

        db = SessionLocal()
        try:
            if nit:
                q_nit = db.query(Proveedor).filter(Proveedor.nit == nit)
                if self.modo_edicion and self.proveedor_sel_id:
                    q_nit = q_nit.filter(Proveedor.id_proveedor != self.proveedor_sel_id)
                if q_nit.first():
                    self.error = "Ya existe un proveedor con ese NIT."
                    return

            if self.modo_edicion:
                p = db.query(Proveedor).get(self.proveedor_sel_id)
                if not p:
                    self.error = "Proveedor no encontrado."
                    return
            else:
                p = Proveedor()
                db.add(p)

            p.nombre = nombre
            p.nit = nit
            p.telefono = self.form_telefono.strip() or None
            p.correo = self.form_correo.strip() or None
            p.direccion = self.form_direccion.strip() or None
            p.contacto_nombre = self.form_contacto.strip() or None

            db.commit()
            self.modal_abierto = False
            self.error = ""
            await self.cargar()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar proveedor: {str(e)}"
        finally:
            db.close()

    async def eliminar_proveedor(self, id_proveedor: int):
        db = SessionLocal()
        try:
            p = db.query(Proveedor).get(id_proveedor)
            if not p:
                self.error = "Proveedor no encontrado."
                return
            if len(p.repuestos) > 0:
                self.error = "No se puede eliminar: este proveedor tiene repuestos asociados."
                return

            db.delete(p)
            db.commit()
            self.error = ""
            await self.cargar()
        except Exception as e:
            db.rollback()
            self.error = f"No se pudo eliminar el proveedor: {str(e)}"
        finally:
            db.close()


class FacturacionState(rx.State):
    facturas: list[dict[str, Any]] = []
    filtro_estado: str = "todos"
    modal_pago_abierto: bool = False
    error_pago: str = ""
    pago_factura_id: int = 0
    pago_factura_numero: str = ""
    pago_factura_saldo: float = 0.0
    form_pago_monto: str = ""
    form_pago_metodo: str = "efectivo"
    form_pago_referencia: str = ""
    form_pago_notas: str = ""
    modal_detalle_abierto: bool = False
    detalle_factura_numero: str = ""
    detalle_factura_cliente: str = ""
    detalle_factura_orden: str = ""
    detalle_servicios: list[dict[str, Any]] = []
    detalle_repuestos: list[dict[str, Any]] = []
    detalle_total_mano_obra: float = 0.0
    detalle_total_repuestos: float = 0.0
    detalle_total: float = 0.0

    @staticmethod
    def _calcular_totales_orden(orden: OrdenServicio) -> tuple[float, float, float]:
        mano_obra = sum(float(s.costo_mano_obra or 0) for s in orden.servicios)
        repuestos = sum(float(r.precio_unitario_momento or 0) * int(r.cantidad or 0) for r in orden.repuestos)
        total = mano_obra + repuestos
        return mano_obra, repuestos, total

    async def cargar(self):
        auth = await self.get_state(AuthState)
        if not auth.autenticado:
            return rx.redirect("/")
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            return rx.redirect(auth.ruta_inicio())

        db = SessionLocal()
        try:
            q = db.query(Factura).join(OrdenServicio).join(Cliente).filter(OrdenServicio.estado == "finalizada")
            if self.filtro_estado != "todos":
                q = q.filter(Factura.estado == self.filtro_estado)
            dirty = False
            rows = q.order_by(Factura.fecha_emision.desc()).all()
            self.facturas = [
                {
                    "id_factura": f.id_factura,
                    "numero": f.numero_factura,
                    "fecha": str(f.fecha_emision),
                    "cliente": f.orden.cliente.nombre_completo,
                    "orden": f.orden.codigo_orden,
                    "mano_obra": mano_obra,
                    "repuestos": repuestos,
                    "subtotal": total_calculado,
                    "impuesto": 0.0,
                    "total": total_calculado,
                    "pagado": f.total_pagado,
                    "saldo": max(total_calculado - f.total_pagado, 0.0),
                    "estado": str(f.estado),
                    "puede_registrar_pago": (str(f.estado) != "anulada") and ((total_calculado - f.total_pagado) > 0),
                }
                for f in rows
                for mano_obra, repuestos, total_calculado in [self._calcular_totales_orden(f.orden)]
            ]

            for f in rows:
                _, _, total_calculado = self._calcular_totales_orden(f.orden)
                total_red = round(total_calculado, 2)
                if round(float(f.subtotal or 0), 2) != total_red:
                    f.subtotal = total_red
                    dirty = True
                if round(float(f.impuesto or 0), 2) != 0.0:
                    f.impuesto = 0
                    dirty = True
                if round(float(f.total or 0), 2) != total_red:
                    f.total = total_red
                    dirty = True

                if str(f.estado) != "anulada":
                    saldo = total_red - float(f.total_pagado)
                    nuevo_estado = "pagada" if saldo <= 0 else ("pagada_parcial" if float(f.total_pagado) > 0 else "pendiente")
                    if str(f.estado) != nuevo_estado:
                        f.estado = nuevo_estado
                        dirty = True

            if dirty:
                db.commit()
        finally:
            db.close()

    async def set_filtro(self, v: str):
        self.filtro_estado = v
        await self.cargar()

    def set_form_pago_monto(self, v: str):
        self.form_pago_monto = v

    def set_form_pago_metodo(self, v: str):
        self.form_pago_metodo = v

    def set_form_pago_referencia(self, v: str):
        self.form_pago_referencia = v

    def set_form_pago_notas(self, v: str):
        self.form_pago_notas = v

    def cerrar_modal_pago(self):
        self.modal_pago_abierto = False
        self.error_pago = ""

    def abrir_modal_detalle(self, id_factura: int):
        db = SessionLocal()
        try:
            factura = db.query(Factura).get(id_factura)
            if not factura:
                return

            orden = factura.orden
            mano_obra, repuestos, total = self._calcular_totales_orden(orden)

            self.detalle_factura_numero = factura.numero_factura
            self.detalle_factura_cliente = orden.cliente.nombre_completo
            self.detalle_factura_orden = orden.codigo_orden
            self.detalle_total_mano_obra = mano_obra
            self.detalle_total_repuestos = repuestos
            self.detalle_total = total

            self.detalle_servicios = [
                {
                    "nombre": s.nombre_servicio,
                    "mecanico": s.mecanico.nombre_completo,
                    "estado": str(s.estado),
                    "costo": float(s.costo_mano_obra or 0),
                    "descripcion": s.descripcion or "",
                }
                for s in orden.servicios
            ]
            self.detalle_repuestos = [
                {
                    "codigo": r.repuesto.codigo,
                    "nombre": r.repuesto.nombre,
                    "cantidad": int(r.cantidad or 0),
                    "precio": float(r.precio_unitario_momento or 0),
                    "subtotal": float(r.precio_unitario_momento or 0) * int(r.cantidad or 0),
                }
                for r in orden.repuestos
            ]

            self.modal_detalle_abierto = True
        finally:
            db.close()

    def cerrar_modal_detalle(self):
        self.modal_detalle_abierto = False

    def abrir_modal_pago(self, id_factura: int):
        db = SessionLocal()
        try:
            factura = db.query(Factura).get(id_factura)
            if not factura:
                self.error_pago = "No se encontró la factura."
                return
            if factura.estado == "anulada":
                self.error_pago = "No se pueden registrar pagos en facturas anuladas."
                return
            _, _, total_calculado = self._calcular_totales_orden(factura.orden)
            saldo = max(total_calculado - float(factura.total_pagado), 0.0)
            if saldo <= 0:
                self.error_pago = "La factura ya está pagada."
                return

            self.pago_factura_id = factura.id_factura
            self.pago_factura_numero = factura.numero_factura
            self.pago_factura_saldo = saldo
            self.form_pago_monto = f"{saldo:.2f}"
            self.form_pago_metodo = "efectivo"
            self.form_pago_referencia = ""
            self.form_pago_notas = ""
            self.error_pago = ""
            self.modal_pago_abierto = True
        finally:
            db.close()

    async def registrar_pago(self):
        auth = await self.get_state(AuthState)
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            self.error_pago = "Solo administrador o recepcionista pueden registrar pagos."
            return
        if not self.pago_factura_id:
            self.error_pago = "Factura inválida."
            return
        try:
            monto = float(self.form_pago_monto)
        except ValueError:
            self.error_pago = "Monto inválido."
            return

        if monto <= 0:
            self.error_pago = "El monto debe ser mayor a 0."
            return

        db = SessionLocal()
        try:
            factura = db.query(Factura).get(self.pago_factura_id)
            if not factura:
                self.error_pago = "No se encontró la factura."
                return
            if factura.estado == "anulada":
                self.error_pago = "No se pueden registrar pagos en facturas anuladas."
                return

            mano_obra, repuestos, total_calculado = self._calcular_totales_orden(factura.orden)
            saldo_actual = max(total_calculado - float(factura.total_pagado), 0.0)
            if monto > saldo_actual:
                self.error_pago = f"El monto no puede superar el saldo pendiente ({saldo_actual:.2f})."
                return

            usuario_id = auth.usuario_id
            if not usuario_id:
                usuario = db.query(Usuario).filter(Usuario.rol == "recepcionista").first()
                usuario_id = usuario.id_usuario if usuario else 1

            pago = Pago(
                fecha_pago=date.today(),
                monto=monto,
                metodo_pago=self.form_pago_metodo,
                referencia=self.form_pago_referencia.strip() or None,
                notas=self.form_pago_notas.strip() or None,
                id_factura=factura.id_factura,
                id_usuario=usuario_id,
            )
            db.add(pago)
            db.flush()

            total_red = round(total_calculado, 2)
            factura.subtotal = total_red
            factura.impuesto = 0
            factura.total = total_red

            nuevo_saldo = total_red - float(factura.total_pagado)
            if nuevo_saldo <= 0:
                factura.estado = "pagada"
            elif float(factura.total_pagado) > 0:
                factura.estado = "pagada_parcial"
            else:
                factura.estado = "pendiente"

            db.commit()
            self.modal_pago_abierto = False
            self.error_pago = ""
            await self.cargar()
        except Exception as e:
            db.rollback()
            self.error_pago = f"Error al registrar pago: {str(e)}"
        finally:
            db.close()


class ReporteState(rx.State):
    periodo_inicio: str = date.today().replace(day=1).isoformat()
    periodo_fin: str = date.today().isoformat()
    ingresos_por_mes: list[dict[str, Any]] = []
    top_mecanicos: list[dict[str, Any]] = []
    total_servicios_periodo: int = 0
    total_facturas_periodo: int = 0
    total_mano_obra_periodo: float = 0.0
    total_ingresos_periodo: float = 0.0
    promedio_duracion_horas: float = 0.0
    mecanicos_activos_periodo: int = 0
    mecanicos_con_servicios_periodo: int = 0
    error: str = ""

    async def set_periodo_inicio(self, valor: str):
        self.periodo_inicio = valor
        await self.cargar()

    async def set_periodo_fin(self, valor: str):
        self.periodo_fin = valor
        await self.cargar()

    async def cargar(self):
        auth = await self.get_state(AuthState)
        if not auth.autenticado:
            return rx.redirect("/")
        if auth.usuario_rol != "administrador":
            return rx.redirect(auth.ruta_inicio())

        try:
            inicio = date.fromisoformat(self.periodo_inicio)
            fin = date.fromisoformat(self.periodo_fin)
        except ValueError:
            self.error = "El período seleccionado no es válido."
            return

        if inicio > fin:
            self.error = "La fecha inicial no puede ser mayor que la fecha final."
            return

        db = SessionLocal()
        try:
            from tallermecapp.models import ServicioMecanico, Usuario
            self.error = ""
            inicio_dt = datetime.combine(inicio, time.min)
            fin_dt = datetime.combine(fin, time.max)

            facturas = (
                db.query(Factura.fecha_emision, Factura.total)
                .filter(Factura.fecha_emision >= inicio, Factura.fecha_emision <= fin)
                .order_by(Factura.fecha_emision)
                .all()
            )
            resumen_mensual = defaultdict(lambda: {"facturas": 0, "total": 0.0})
            for factura_fecha, factura_total in facturas:
                mes = factura_fecha.strftime("%Y-%m")
                resumen_mensual[mes]["facturas"] += 1
                resumen_mensual[mes]["total"] += float(factura_total or 0)
            self.ingresos_por_mes = [
                {"mes": mes, "facturas": datos["facturas"], "total": datos["total"]}
                for mes, datos in sorted(resumen_mensual.items())
            ]

            self.mecanicos_activos_periodo = (
                db.query(func.count(Usuario.id_usuario))
                .filter(Usuario.rol == "mecanico", Usuario.estado == "activo")
                .scalar()
                or 0
            )

            servicios = (
                db.query(ServicioMecanico)
                .join(Usuario, ServicioMecanico.id_mecanico == Usuario.id_usuario)
                .filter(
                    ServicioMecanico.estado == "finalizado",
                    ServicioMecanico.fecha_fin.isnot(None),
                    ServicioMecanico.fecha_fin >= inicio_dt,
                    ServicioMecanico.fecha_fin <= fin_dt,
                )
                .all()
            )

            mecanicos: dict[int, dict[str, Any]] = {}
            total_horas = 0.0
            servicios_con_duracion = 0
            for servicio in servicios:
                registro = mecanicos.setdefault(
                    servicio.id_mecanico,
                    {
                        "nombre": servicio.mecanico.nombre_completo,
                        "servicios": 0,
                        "mano_obra": 0.0,
                        "horas": 0.0,
                    },
                )
                registro["servicios"] += 1
                registro["mano_obra"] += float(servicio.costo_mano_obra or 0)
                if servicio.fecha_inicio and servicio.fecha_fin:
                    duracion = (servicio.fecha_fin - servicio.fecha_inicio).total_seconds() / 3600
                    registro["horas"] += duracion
                    total_horas += duracion
                    servicios_con_duracion += 1

            self.top_mecanicos = [
                {
                    "nombre": datos["nombre"],
                    "servicios": datos["servicios"],
                    "mano_obra": datos["mano_obra"],
                    "promedio_horas": (datos["horas"] / datos["servicios"]) if datos["servicios"] else 0.0,
                }
                for datos in sorted(mecanicos.values(), key=lambda item: (item["servicios"], item["mano_obra"]), reverse=True)
            ]
            self.total_servicios_periodo = len(servicios)
            self.total_facturas_periodo = len(facturas)
            self.total_mano_obra_periodo = sum(float(s.costo_mano_obra or 0) for s in servicios)
            self.total_ingresos_periodo = sum(float(total or 0) for _, total in facturas)
            self.mecanicos_con_servicios_periodo = len(mecanicos)
            self.promedio_duracion_horas = (total_horas / servicios_con_duracion) if servicios_con_duracion else 0.0
        finally:
            db.close()


def tarjeta_resumen(
    titulo: str,
    valor: Any,
    detalle: str,
    color: str = "blue",
    prefijo: str = "",
    sufijo: str = "",
) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.text(titulo, size="2", weight="medium", color="var(--gray-11)"),
            rx.hstack(
                rx.text(prefijo, size="4", weight="bold", color=f"var(--{color}-9)") if prefijo else rx.fragment(),
                rx.heading(valor, size="6", color=f"var(--{color}-9)"),
                rx.text(sufijo, size="4", weight="bold", color=f"var(--{color}-9)") if sufijo else rx.fragment(),
                spacing="1",
                align="center",
            ),
            rx.text(detalle, size="1", color="var(--gray-10)"),
            spacing="1",
            align="start",
        ),
        padding="1.1em",
    )


@rx.page(route="/vehiculos", title="Vehículos — TallerMecDB", on_load=VehiculoState.cargar)
def vehiculos() -> rx.Component:
    return layout(
        "Vehículos",
        rx.dialog.root(
            rx.dialog.content(
                rx.dialog.title("Nuevo vehículo"),
                rx.vstack(
                    rx.grid(
                        rx.vstack(
                            rx.text("Placa", size="2", weight="medium"),
                            rx.input(
                                value=VehiculoState.form_placa,
                                on_change=VehiculoState.set_form_placa,
                                placeholder="ABC123",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Tipo", size="2", weight="medium"),
                            rx.select(
                                ["carro", "moto"],
                                value=VehiculoState.form_tipo,
                                on_change=VehiculoState.set_form_tipo,
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Marca", size="2", weight="medium"),
                            rx.input(
                                value=VehiculoState.form_marca,
                                on_change=VehiculoState.set_form_marca,
                                placeholder="Toyota",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Modelo", size="2", weight="medium"),
                            rx.input(
                                value=VehiculoState.form_modelo,
                                on_change=VehiculoState.set_form_modelo,
                                placeholder="Corolla",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Año", size="2", weight="medium"),
                            rx.input(
                                value=VehiculoState.form_anio,
                                on_change=VehiculoState.set_form_anio,
                                type="number",
                                placeholder="2020",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Kilometraje", size="2", weight="medium"),
                            rx.input(
                                value=VehiculoState.form_km,
                                on_change=VehiculoState.set_form_km,
                                type="number",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        columns="2",
                        spacing="3",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Color", size="2", weight="medium"),
                        rx.input(
                            value=VehiculoState.form_color,
                            on_change=VehiculoState.set_form_color,
                            placeholder="Blanco",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Propietario", size="2", weight="medium"),
                        rx.select(
                            VehiculoState.clientes_opciones,
                            placeholder="Selecciona cliente",
                            value=VehiculoState.form_id_cliente,
                            on_change=VehiculoState.set_form_id_cliente,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.cond(
                        VehiculoState.error != "",
                        rx.callout(VehiculoState.error, icon="circle-alert", color_scheme="red", size="1"),
                    ),
                    rx.hstack(
                        rx.button(
                            "Cancelar",
                            variant="soft",
                            color_scheme="gray",
                            on_click=VehiculoState.cerrar_modal,
                        ),
                        rx.button(
                            rx.icon("save", size=14),
                            "Guardar",
                            on_click=VehiculoState.guardar_vehiculo,
                        ),
                        justify="end",
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                ),
                max_width="600px",
            ),
            open=VehiculoState.modal_abierto,
        ),
        rx.hstack(
            rx.input(placeholder="Buscar placa, marca o modelo...", value=VehiculoState.busqueda, on_change=VehiculoState.set_busqueda, width="300px"),
            rx.select(["todos", "carro", "moto"], value=VehiculoState.filtro_tipo, on_change=VehiculoState.set_filtro_tipo, width="140px"),
            rx.spacer(),
            rx.cond(
                (AuthState.usuario_rol == "administrador") | (AuthState.usuario_rol == "recepcionista"),
                rx.button(
                    rx.icon("plus", size=16),
                    "Nuevo vehículo",
                    on_click=VehiculoState.abrir_modal_nuevo,
                ),
            ),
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
        rx.dialog.root(
            rx.dialog.content(
                rx.dialog.title(rx.cond(ProveedorState.modo_edicion, "Editar proveedor", "Nuevo proveedor")),
                rx.vstack(
                    rx.grid(
                        rx.vstack(
                            rx.text("Nombre", size="2", weight="medium"),
                            rx.input(
                                value=ProveedorState.form_nombre,
                                on_change=ProveedorState.set_form_nombre,
                                placeholder="Nombre del proveedor",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("NIT", size="2", weight="medium"),
                            rx.input(
                                value=ProveedorState.form_nit,
                                on_change=ProveedorState.set_form_nit,
                                placeholder="Opcional",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Teléfono", size="2", weight="medium"),
                            rx.input(
                                value=ProveedorState.form_telefono,
                                on_change=ProveedorState.set_form_telefono,
                                placeholder="Opcional",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Correo", size="2", weight="medium"),
                            rx.input(
                                value=ProveedorState.form_correo,
                                on_change=ProveedorState.set_form_correo,
                                placeholder="correo@proveedor.com",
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
                            value=ProveedorState.form_direccion,
                            on_change=ProveedorState.set_form_direccion,
                            placeholder="Opcional",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Contacto", size="2", weight="medium"),
                        rx.input(
                            value=ProveedorState.form_contacto,
                            on_change=ProveedorState.set_form_contacto,
                            placeholder="Nombre del contacto",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.cond(
                        ProveedorState.error != "",
                        rx.callout(ProveedorState.error, icon="circle-alert", color_scheme="red", size="1"),
                    ),
                    rx.hstack(
                        rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=ProveedorState.cerrar_modal),
                        rx.button(rx.icon("save", size=14), "Guardar", on_click=ProveedorState.guardar_proveedor),
                        justify="end",
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                ),
                max_width="700px",
            ),
            open=ProveedorState.modal_abierto,
        ),
        rx.hstack(
            rx.spacer(),
            rx.button(
                rx.icon("plus", size=16),
                "Nuevo proveedor",
                on_click=ProveedorState.abrir_modal_nuevo,
            ),
            width="100%",
            margin_bottom="1em",
        ),
        rx.cond(
            (ProveedorState.error != "") & (ProveedorState.modal_abierto == False),
            rx.callout(ProveedorState.error, icon="circle-alert", color_scheme="red", size="1"),
        ),
        rx.card(
            rx.table.root(
                rx.table.header(rx.table.row(
                    *[rx.table.column_header_cell(c) for c in ["Nombre", "NIT", "Teléfono", "Correo", "Contacto", "Repuestos", "Acciones"]]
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
                            rx.table.cell(
                                rx.hstack(
                                    rx.icon_button(
                                        rx.icon("pencil", size=14),
                                        variant="ghost",
                                        color_scheme="blue",
                                        title="Editar",
                                        on_click=lambda: ProveedorState.abrir_modal_editar(p),
                                        cursor="pointer",
                                    ),
                                    rx.icon_button(
                                        rx.icon("trash", size=14),
                                        variant="ghost",
                                        color_scheme="red",
                                        title="Eliminar",
                                        on_click=lambda: ProveedorState.eliminar_proveedor(p["id_proveedor"]),
                                        cursor="pointer",
                                    ),
                                    spacing="1",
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


@rx.page(route="/facturacion", title="Facturación — TallerMecDB", on_load=FacturacionState.cargar)
def facturacion() -> rx.Component:
    return layout(
        "Facturación",
        rx.dialog.root(
            rx.dialog.content(
                rx.dialog.title("Detalle de factura"),
                rx.vstack(
                    rx.hstack(
                        rx.badge(f"Factura {FacturacionState.detalle_factura_numero}", color_scheme="blue", variant="soft"),
                        rx.spacer(),
                        rx.text(FacturacionState.detalle_factura_orden, weight="bold", color="var(--blue-9)"),
                        width="100%",
                    ),
                    rx.text(FacturacionState.detalle_factura_cliente, size="2", color="var(--gray-11)"),
                    rx.card(
                        rx.vstack(
                            rx.heading("Mano de obra", size="3"),
                            rx.table.root(
                                rx.table.header(
                                    rx.table.row(
                                        rx.table.column_header_cell("Servicio"),
                                        rx.table.column_header_cell("Mecánico"),
                                        rx.table.column_header_cell("Estado"),
                                        rx.table.column_header_cell("Costo"),
                                    )
                                ),
                                rx.table.body(
                                    rx.foreach(
                                        FacturacionState.detalle_servicios,
                                        lambda s: rx.table.row(
                                            rx.table.cell(s["nombre"]),
                                            rx.table.cell(s["mecanico"]),
                                            rx.table.cell(rx.badge(s["estado"], variant="soft")),
                                            rx.table.cell(rx.text(f"${s['costo']:,.0f}", weight="bold")),
                                        ),
                                    )
                                ),
                                width="100%",
                                variant="surface",
                            ),
                            align="start",
                            width="100%",
                            spacing="2",
                        ),
                        padding="1em",
                        width="100%",
                    ),
                    rx.card(
                        rx.vstack(
                            rx.heading("Repuestos usados", size="3"),
                            rx.table.root(
                                rx.table.header(
                                    rx.table.row(
                                        rx.table.column_header_cell("Código"),
                                        rx.table.column_header_cell("Repuesto"),
                                        rx.table.column_header_cell("Cantidad"),
                                        rx.table.column_header_cell("P. unitario"),
                                        rx.table.column_header_cell("Subtotal"),
                                    )
                                ),
                                rx.table.body(
                                    rx.foreach(
                                        FacturacionState.detalle_repuestos,
                                        lambda r: rx.table.row(
                                            rx.table.cell(rx.text(r["codigo"], font_family="monospace", size="1")),
                                            rx.table.cell(r["nombre"]),
                                            rx.table.cell(r["cantidad"]),
                                            rx.table.cell(rx.text(f"${r['precio']:,.0f}")),
                                            rx.table.cell(rx.text(f"${r['subtotal']:,.0f}", weight="bold")),
                                        ),
                                    )
                                ),
                                width="100%",
                                variant="surface",
                            ),
                            align="start",
                            width="100%",
                            spacing="2",
                        ),
                        padding="1em",
                        width="100%",
                    ),
                    rx.hstack(
                        rx.badge(f"Mano de obra: ${FacturacionState.detalle_total_mano_obra:,.0f}", color_scheme="blue", variant="soft"),
                        rx.badge(f"Repuestos: ${FacturacionState.detalle_total_repuestos:,.0f}", color_scheme="orange", variant="soft"),
                        rx.spacer(),
                        rx.heading(f"Total: ${FacturacionState.detalle_total:,.0f}", size="4"),
                        width="100%",
                    ),
                    rx.hstack(
                        rx.spacer(),
                        rx.button("Cerrar", variant="soft", color_scheme="gray", on_click=FacturacionState.cerrar_modal_detalle),
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                max_width="920px",
            ),
            open=FacturacionState.modal_detalle_abierto,
        ),
        rx.dialog.root(
            rx.dialog.content(
                rx.dialog.title("Registrar pago"),
                rx.vstack(
                    rx.hstack(
                        rx.badge(f"Factura {FacturacionState.pago_factura_numero}", color_scheme="blue", variant="soft"),
                        rx.spacer(),
                        rx.text(f"Saldo: ${FacturacionState.pago_factura_saldo}", weight="bold"),
                        width="100%",
                    ),
                    rx.grid(
                        rx.vstack(
                            rx.text("Monto", size="2", weight="medium"),
                            rx.input(
                                value=FacturacionState.form_pago_monto,
                                on_change=FacturacionState.set_form_pago_monto,
                                type="number",
                                step="0.01",
                                min="0.01",
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        rx.vstack(
                            rx.text("Método de pago", size="2", weight="medium"),
                            rx.select(
                                ["efectivo", "transferencia", "tarjeta_credito", "tarjeta_debito", "cheque"],
                                value=FacturacionState.form_pago_metodo,
                                on_change=FacturacionState.set_form_pago_metodo,
                                width="100%",
                            ),
                            spacing="1",
                        ),
                        columns="2",
                        spacing="3",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Referencia", size="2", weight="medium"),
                        rx.input(
                            value=FacturacionState.form_pago_referencia,
                            on_change=FacturacionState.set_form_pago_referencia,
                            placeholder="N° transferencia / recibo",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Notas", size="2", weight="medium"),
                        rx.text_area(
                            value=FacturacionState.form_pago_notas,
                            on_change=FacturacionState.set_form_pago_notas,
                            placeholder="Observaciones del pago...",
                            rows="3",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.cond(
                        FacturacionState.error_pago != "",
                        rx.callout(FacturacionState.error_pago, icon="circle-alert", color_scheme="red", size="1"),
                    ),
                    rx.hstack(
                        rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=FacturacionState.cerrar_modal_pago),
                        rx.button(rx.icon("save", size=14), "Registrar pago", on_click=FacturacionState.registrar_pago),
                        justify="end",
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                ),
                max_width="600px",
            ),
            open=FacturacionState.modal_pago_abierto,
        ),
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
                    *[rx.table.column_header_cell(c) for c in ["N° Factura", "Fecha", "Cliente", "Orden", "Mano obra", "Repuestos", "Total", "Pagado", "Saldo", "Estado", "Acciones"]]
                )),
                rx.table.body(
                    rx.foreach(
                        FacturacionState.facturas,
                        lambda f: rx.table.row(
                            rx.table.cell(rx.text(f["numero"], weight="bold", size="1")),
                            rx.table.cell(f["fecha"]),
                            rx.table.cell(f["cliente"]),
                            rx.table.cell(f["orden"]),
                            rx.table.cell(rx.text(f["mano_obra"])),
                            rx.table.cell(rx.text(f["repuestos"])),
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
                            rx.table.cell(
                                rx.hstack(
                                    rx.button(
                                        rx.icon("eye", size=14),
                                        "Ver detalle",
                                        size="1",
                                        variant="soft",
                                        on_click=lambda: FacturacionState.abrir_modal_detalle(f["id_factura"]),
                                    ),
                                    rx.cond(
                                        ((AuthState.usuario_rol == "administrador") | (AuthState.usuario_rol == "recepcionista")) & f["puede_registrar_pago"],
                                        rx.button(
                                            rx.icon("credit-card", size=14),
                                            "Registrar pago",
                                            size="1",
                                            variant="soft",
                                            color_scheme="green",
                                            on_click=lambda: FacturacionState.abrir_modal_pago(f["id_factura"]),
                                        ),
                                        rx.text("-", color="var(--gray-9)"),
                                    ),
                                    spacing="2",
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
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.text("Desde", size="2", weight="medium"),
                    rx.input(
                        type="date",
                        value=ReporteState.periodo_inicio,
                        max=ReporteState.periodo_fin,
                        on_change=ReporteState.set_periodo_inicio,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Hasta", size="2", weight="medium"),
                    rx.input(
                        type="date",
                        value=ReporteState.periodo_fin,
                        min=ReporteState.periodo_inicio,
                        on_change=ReporteState.set_periodo_fin,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.spacer(),
                rx.text(
                    "Los indicadores de desempeño usan la fecha de finalización de cada servicio.",
                    size="1",
                    color="var(--gray-10)",
                ),
                width="100%",
                align="end",
            ),
            rx.cond(
                ReporteState.error != "",
                rx.callout(ReporteState.error, icon="circle-alert", color_scheme="red", size="1"),
            ),
            rx.grid(
                tarjeta_resumen(
                    "Servicios finalizados",
                    ReporteState.total_servicios_periodo,
                    "Servicios cerrados dentro del período.",
                    "blue",
                ),
                tarjeta_resumen(
                    "Mecánicos activos",
                    ReporteState.mecanicos_activos_periodo,
                    "Mecánicos con estado activo en el sistema.",
                    "orange",
                ),
                tarjeta_resumen(
                    "Mano de obra",
                    ReporteState.total_mano_obra_periodo,
                    "Suma de costos de mano de obra del período.",
                    "green",
                    prefijo="$",
                ),
                tarjeta_resumen(
                    "Promedio de duración",
                    f"{ReporteState.promedio_duracion_horas:.2f}",
                    "Tiempo promedio por servicio finalizado.",
                    "violet",
                    sufijo=" h",
                ),
                tarjeta_resumen(
                    "Facturas emitidas",
                    ReporteState.total_facturas_periodo,
                    "Facturas registradas en el período.",
                    "cyan",
                ),
                tarjeta_resumen(
                    "Mecánicos con actividad",
                    ReporteState.mecanicos_con_servicios_periodo,
                    "Mecánicos con al menos un servicio finalizado en el período.",
                    "violet",
                ),
                tarjeta_resumen(
                    "Ingresos",
                    ReporteState.total_ingresos_periodo,
                    "Total facturado dentro del período.",
                    "red",
                    prefijo="$",
                ),
                columns="3",
                spacing="3",
                width="100%",
            ),
            rx.grid(
                rx.card(
                    rx.vstack(
                        rx.heading("Ingresos por mes en el período", size="4"),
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
                            width="100%",
                            variant="surface",
                        ),
                        spacing="3",
                    ),
                    padding="1.2em",
                ),
                rx.card(
                    rx.vstack(
                        rx.vstack(
                            rx.heading("Desempeño de mecánicos", size="4"),
                            rx.text(f"{ReporteState.periodo_inicio} a {ReporteState.periodo_fin}", size="1", color="var(--gray-10)"),
                            spacing="1",
                        ),
                        rx.table.root(
                            rx.table.header(rx.table.row(
                                *[rx.table.column_header_cell(c) for c in ["Mecánico", "Servicios", "Mano de obra ($)", "Prom. h/servicio"]]
                            )),
                            rx.table.body(
                                rx.foreach(
                                    ReporteState.top_mecanicos,
                                    lambda r: rx.table.row(
                                        rx.table.cell(r["nombre"]),
                                        rx.table.cell(r["servicios"]),
                                        rx.table.cell(rx.text(f"${r['mano_obra']:,.0f}", weight="bold", color="var(--green-9)")),
                                        rx.table.cell(rx.text(f"{r['promedio_horas']:.2f} h")),
                                    )
                                )
                            ),
                            width="100%",
                            variant="surface",
                        ),
                        spacing="3",
                    ),
                    padding="1.2em",
                ),
                columns="2",
                spacing="4",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
    )
