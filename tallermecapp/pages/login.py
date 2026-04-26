import reflex as rx
from tallermecapp.state.auth import AuthState


def login_page() -> rx.Component:
    return rx.center(
        rx.card(
            rx.vstack(
                rx.vstack(
                    rx.icon("wrench", size=40, color="var(--blue-9)"),
                    rx.heading("TallerMecDB", size="7", weight="bold"),
                    rx.text("Sistema de Gestión de Taller Mecánico", size="2", color="var(--gray-11)"),
                    align="center",
                    spacing="2",
                    margin_bottom="1em",
                ),
                rx.vstack(
                    rx.text("Correo electrónico", size="2", weight="medium"),
                    rx.input(
                        value=AuthState.form_correo,
                        on_change=AuthState.set_form_correo,
                        placeholder="usuario@tallermec.co",
                        name="correo",
                        type="email",
                        width="100%",
                    ),
                    rx.text("Contraseña", size="2", weight="medium"),
                    rx.input(
                        value=AuthState.form_contrasena,
                        on_change=AuthState.set_form_contrasena,
                        placeholder="••••••••",
                        name="contrasena",
                        type="password",
                        width="100%",
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.cond(
                    AuthState.error_login != "",
                    rx.callout(
                        AuthState.error_login,
                        icon="circle-alert",
                        color_scheme="red",
                        size="1",
                    ),
                ),
                rx.button(
                    rx.icon("log-in", size=16),
                    "Ingresar",
                    width="100%",
                    size="3",
                    on_click=AuthState.login,
                ),
                spacing="4",
                width="100%",
            ),
            as_child=True,
        ),
        min_height="100vh",
        background="var(--gray-2)",
    )


@rx.page(route="/", title="Iniciar sesión — TallerMecDB")
def login() -> rx.Component:
    return login_page()
