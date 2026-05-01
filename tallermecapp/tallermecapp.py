import reflex as rx

from tallermecapp.pages.login import login
from tallermecapp.pages.dashboard import dashboard
from tallermecapp.pages.clientes import clientes
from tallermecapp.pages.ordenes import ordenes
from tallermecapp.pages.servicios import servicios
from tallermecapp.pages.inventario import inventario
from tallermecapp.pages.otros import vehiculos, proveedores, facturacion, reportes

app = rx.App(
    theme=rx.theme(
        appearance="light",
        accent_color="blue",
        radius="medium",
        scaling="95%",
    ),
)
