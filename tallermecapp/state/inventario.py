import reflex as rx
from typing import Any
from tallermecapp.database import SessionLocal
from tallermecapp.models import Repuesto, Proveedor


class InventarioState(rx.State):
    repuestos: list[dict[str, Any]] = []
    busqueda: str = ""
    solo_stock_bajo: bool = False
    modal_abierto: bool = False
    modo_edicion: bool = False
    repuesto_sel_id: int = 0
    error: str = ""

    proveedores_opciones: list[dict[str, str]] = []

    form_codigo: str = ""
    form_nombre: str = ""
    form_descripcion: str = ""
    form_unidad: str = "unidad"
    form_precio: str = ""
    form_stock_actual: str = ""
    form_stock_minimo: str = ""
    form_id_proveedor: str = ""

    def cargar_repuestos(self):
        db = SessionLocal()
        try:
            q = db.query(Repuesto).join(Proveedor)
            if self.busqueda:
                term = f"%{self.busqueda}%"
                q = q.filter(
                    Repuesto.nombre.ilike(term) | Repuesto.codigo.ilike(term)
                )
            if self.solo_stock_bajo:
                q = q.filter(Repuesto.stock_actual <= Repuesto.stock_minimo)
            rows = q.order_by(Repuesto.nombre).all()
            self.repuestos = [
                {
                    "id_repuesto": r.id_repuesto,
                    "codigo": r.codigo,
                    "nombre": r.nombre,
                    "unidad_medida": r.unidad_medida,
                    "precio_unitario": float(r.precio_unitario),
                    "stock_actual": r.stock_actual,
                    "stock_minimo": r.stock_minimo,
                    "stock_bajo": r.stock_bajo,
                    "id_proveedor": r.id_proveedor,
                    "proveedor": r.proveedor.nombre,
                }
                for r in rows
            ]
        finally:
            db.close()

    def toggle_stock_bajo(self):
        self.solo_stock_bajo = not self.solo_stock_bajo
        self.cargar_repuestos()

    def set_busqueda(self, valor: str):
        self.busqueda = valor
        self.cargar_repuestos()

    def set_form_codigo(self, valor: str):
        self.form_codigo = valor

    def set_form_nombre(self, valor: str):
        self.form_nombre = valor

    def set_form_precio(self, valor: str):
        self.form_precio = valor

    def set_form_unidad(self, valor: str):
        self.form_unidad = valor

    def set_form_stock_actual(self, valor: str):
        self.form_stock_actual = valor

    def set_form_stock_minimo(self, valor: str):
        self.form_stock_minimo = valor

    def set_form_id_proveedor(self, valor: str):
        self.form_id_proveedor = valor

    def cargar_proveedores(self):
        db = SessionLocal()
        try:
            self.proveedores_opciones = [
                {"value": str(p.id_proveedor), "label": p.nombre}
                for p in db.query(Proveedor).order_by(Proveedor.nombre).all()
            ]
        finally:
            db.close()

    def abrir_modal_nuevo(self):
        self.modo_edicion = False
        self.limpiar_form()
        self.cargar_proveedores()
        self.modal_abierto = True

    def abrir_modal_editar(self, rep: dict[str, Any]):
        self.modo_edicion = True
        self.repuesto_sel_id = rep["id_repuesto"]
        self.form_codigo = rep["codigo"]
        self.form_nombre = rep["nombre"]
        self.form_unidad = rep["unidad_medida"]
        self.form_precio = str(rep["precio_unitario"])
        self.form_stock_actual = str(rep["stock_actual"])
        self.form_stock_minimo = str(rep["stock_minimo"])
        self.form_id_proveedor = str(rep["id_proveedor"])
        self.cargar_proveedores()
        self.modal_abierto = True

    def cerrar_modal(self):
        self.modal_abierto = False
        self.error = ""

    def limpiar_form(self):
        self.form_codigo = ""
        self.form_nombre = ""
        self.form_descripcion = ""
        self.form_unidad = "unidad"
        self.form_precio = ""
        self.form_stock_actual = ""
        self.form_stock_minimo = ""
        self.form_id_proveedor = ""
        self.error = ""

    def guardar_repuesto(self):
        if not self.form_codigo or not self.form_nombre or not self.form_precio:
            self.error = "Código, nombre y precio son obligatorios."
            return
        if not self.form_id_proveedor:
            self.error = "Debes seleccionar un proveedor."
            return
        db = SessionLocal()
        try:
            if self.modo_edicion:
                r = db.query(Repuesto).get(self.repuesto_sel_id)
                if r:
                    r.codigo = self.form_codigo
                    r.nombre = self.form_nombre
                    r.descripcion = self.form_descripcion
                    r.unidad_medida = self.form_unidad
                    r.precio_unitario = float(self.form_precio)
                    r.stock_actual = int(self.form_stock_actual or 0)
                    r.stock_minimo = int(self.form_stock_minimo or 0)
                    r.id_proveedor = int(self.form_id_proveedor)
                    db.commit()
            else:
                nuevo = Repuesto(
                    codigo=self.form_codigo,
                    nombre=self.form_nombre,
                    descripcion=self.form_descripcion,
                    unidad_medida=self.form_unidad,
                    precio_unitario=float(self.form_precio),
                    stock_actual=int(self.form_stock_actual or 0),
                    stock_minimo=int(self.form_stock_minimo or 0),
                    id_proveedor=int(self.form_id_proveedor),
                )
                db.add(nuevo)
                db.commit()
            self.modal_abierto = False
            self.error = ""
            self.cargar_repuestos()
        except ValueError:
            db.rollback()
            self.error = "Precio, stock y proveedor deben tener valores válidos."
        except Exception as e:
            db.rollback()
            self.error = f"Error: {str(e)}"
        finally:
            db.close()
