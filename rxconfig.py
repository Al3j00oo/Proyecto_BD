import reflex as rx

config = rx.Config(
    app_name="tallermecapp",
    frontend_port=3000,
    backend_port=8000,
    env=rx.Env.DEV,
)
