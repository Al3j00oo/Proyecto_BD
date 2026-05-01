import reflex as rx
from typing import Any
from tallermecapp.database import SessionLocal
from tallermecapp.models import Cliente
from tallermecapp.state.auth import AuthState


class ClienteState(rx.State):
    clientes: list[dict[str, Any]] = []
    cliente_sel: dict[str, Any] = {}
    busqueda: str = ""
    modal_abierto: bool = False
    modo_edicion: bool = False
    error: str = ""

    form_tipo_documento: str = "CC"
    form_documento: str = ""
    form_nombre: str = ""
    form_apellido: str = ""
    form_telefono: str = ""
    form_correo: str = ""
    form_direccion: str = ""

    async def cargar_clientes(self):
        auth = await self.get_state(AuthState)
        if not auth.autenticado:
            return rx.redirect("/")
        if auth.usuario_rol not in ["administrador", "recepcionista"]:
            return rx.redirect(auth.ruta_inicio())

        db = SessionLocal()
        try:
            q = db.query(Cliente)
            if self.busqueda:
                term = f"%{self.busqueda}%"
                q = q.filter(
                    Cliente.nombre.ilike(term)
                    | Cliente.apellido.ilike(term)
                    | Cliente.documento.ilike(term)
                )
            rows = q.order_by(Cliente.apellido).all()
            self.clientes = [
                {
                    "id_cliente": c.id_cliente,
                    "tipo_documento": c.tipo_documento,
                    "documento": c.documento,
                    "nombre_completo": c.nombre_completo,
                    "telefono": c.telefono or "",
                    "correo": c.correo or "",
                    "direccion": c.direccion or "",
                }
                for c in rows
            ]
        finally:
            db.close()

    async def set_busqueda(self, valor: str):
        self.busqueda = valor
        await self.cargar_clientes()

    def set_form_tipo_documento(self, valor: str):
        self.form_tipo_documento = valor

    def set_form_documento(self, valor: str):
        self.form_documento = valor

    def set_form_nombre(self, valor: str):
        self.form_nombre = valor

    def set_form_apellido(self, valor: str):
        self.form_apellido = valor

    def set_form_telefono(self, valor: str):
        self.form_telefono = valor

    def set_form_correo(self, valor: str):
        self.form_correo = valor

    def set_form_direccion(self, valor: str):
        self.form_direccion = valor

    def abrir_modal_nuevo(self):
        self.modo_edicion = False
        self.limpiar_form()
        self.modal_abierto = True

    def abrir_modal_editar(self, cliente: dict[str, Any]):
        self.modo_edicion = True
        self.cliente_sel = cliente
        self.form_tipo_documento = cliente["tipo_documento"]
        self.form_documento = cliente["documento"]
        self.form_nombre = cliente["nombre_completo"].split(" ")[0]
        self.form_apellido = " ".join(cliente["nombre_completo"].split(" ")[1:])
        self.form_telefono = cliente["telefono"]
        self.form_correo = cliente["correo"]
        self.form_direccion = cliente["direccion"]
        self.modal_abierto = True

    def cerrar_modal(self):
        self.modal_abierto = False
        self.error = ""

    def limpiar_form(self):
        self.form_tipo_documento = "CC"
        self.form_documento = ""
        self.form_nombre = ""
        self.form_apellido = ""
        self.form_telefono = ""
        self.form_correo = ""
        self.form_direccion = ""
        self.error = ""

    async def guardar_cliente(self):
        if not self.form_documento or not self.form_nombre or not self.form_apellido:
            self.error = "Documento, nombre y apellido son obligatorios."
            return
        db = SessionLocal()
        try:
            if self.modo_edicion:
                c = db.query(Cliente).get(self.cliente_sel["id_cliente"])
                if c:
                    c.tipo_documento = self.form_tipo_documento
                    c.documento = self.form_documento
                    c.nombre = self.form_nombre
                    c.apellido = self.form_apellido
                    c.telefono = self.form_telefono
                    c.correo = self.form_correo
                    c.direccion = self.form_direccion
                    db.commit()
            else:
                nuevo = Cliente(
                    tipo_documento=self.form_tipo_documento,
                    documento=self.form_documento,
                    nombre=self.form_nombre,
                    apellido=self.form_apellido,
                    telefono=self.form_telefono,
                    correo=self.form_correo,
                    direccion=self.form_direccion,
                )
                db.add(nuevo)
                db.commit()
            self.modal_abierto = False
            await self.cargar_clientes()
        except Exception as e:
            db.rollback()
            self.error = f"Error al guardar: {str(e)}"
        finally:
            db.close()

    async def eliminar_cliente(self, id_cliente: int):
        db = SessionLocal()
        try:
            c = db.query(Cliente).get(id_cliente)
            if c:
                db.delete(c)
                db.commit()
            await self.cargar_clientes()
        except Exception as e:
            db.rollback()
            self.error = f"No se puede eliminar: {str(e)}"
        finally:
            db.close()
