import reflex as rx
from tallermecapp.database import SessionLocal
from tallermecapp.models import Usuario


class AuthState(rx.State):
    usuario_id: int = 0
    usuario_nombre: str = ""
    usuario_rol: str = ""
    autenticado: bool = False
    error_login: str = ""
    form_correo: str = ""
    form_contrasena: str = ""

    def set_form_correo(self, valor: str):
        self.form_correo = valor

    def set_form_contrasena(self, valor: str):
        self.form_contrasena = valor

    def ruta_inicio(self) -> str:
        if self.usuario_rol == "administrador":
            return "/dashboard"
        if self.usuario_rol == "recepcionista":
            return "/ordenes"
        if self.usuario_rol == "mecanico":
            return "/servicios"
        return "/"

    def login(self):
        correo = self.form_correo.strip()
        contrasena = self.form_contrasena
        db = SessionLocal()
        try:
            usuario = db.query(Usuario).filter(
                Usuario.correo == correo,
                Usuario.estado == "activo",
            ).first()
            if usuario and usuario.contrasena == contrasena:
                self.usuario_id = usuario.id_usuario
                self.usuario_nombre = usuario.nombre_completo
                self.usuario_rol = usuario.rol
                self.autenticado = True
                self.error_login = ""
                self.form_contrasena = ""
                return rx.redirect(self.ruta_inicio())
            else:
                self.error_login = "Correo o contraseña incorrectos."
        finally:
            db.close()

    def logout(self):
        self.usuario_id = 0
        self.usuario_nombre = ""
        self.usuario_rol = ""
        self.autenticado = False
        return rx.redirect("/")

    def requerir_auth(self):
        if not self.autenticado:
            return rx.redirect("/")

    def requerir_admin(self):
        if not self.autenticado:
            return rx.redirect("/")
        if self.usuario_rol != "administrador":
            return rx.redirect(self.ruta_inicio())

    def requerir_admin_o_recepcionista(self):
        if not self.autenticado:
            return rx.redirect("/")
        if self.usuario_rol not in ["administrador", "recepcionista"]:
            return rx.redirect(self.ruta_inicio())
