from sqlalchemy import (
    Column, Integer, String, Enum, Text, Date, DateTime,
    DECIMAL, SmallInteger, ForeignKey, UniqueConstraint, CheckConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from tallermecapp.database import Base
import enum


class RolEnum(str, enum.Enum):
    administrador = "administrador"
    mecanico = "mecanico"
    recepcionista = "recepcionista"


class EstadoUsuario(str, enum.Enum):
    activo = "activo"
    inactivo = "inactivo"


class TipoDoc(str, enum.Enum):
    CC = "CC"
    NIT = "NIT"
    CE = "CE"
    TI = "TI"
    pasaporte = "pasaporte"


class TipoVehiculo(str, enum.Enum):
    carro = "carro"
    moto = "moto"


class EstadoOrden(str, enum.Enum):
    pendiente = "pendiente"
    en_proceso = "en_proceso"
    finalizada = "finalizada"
    cancelada = "cancelada"


class EstadoServicio(str, enum.Enum):
    pendiente = "pendiente"
    en_proceso = "en_proceso"
    finalizado = "finalizado"


class EstadoFactura(str, enum.Enum):
    pendiente = "pendiente"
    pagada = "pagada"
    pagada_parcial = "pagada_parcial"
    anulada = "anulada"


class MetodoPago(str, enum.Enum):
    efectivo = "efectivo"
    transferencia = "transferencia"
    tarjeta_credito = "tarjeta_credito"
    tarjeta_debito = "tarjeta_debito"
    cheque = "cheque"


class Usuario(Base):
    __tablename__ = "USUARIO"

    id_usuario     = Column(Integer, primary_key=True, autoincrement=True)
    nombre         = Column(String(80), nullable=False)
    apellido       = Column(String(80), nullable=False)
    correo         = Column(String(120), nullable=False, unique=True)
    contrasena     = Column(String(255), nullable=False)
    telefono       = Column(String(20))
    rol            = Column(Enum(RolEnum), nullable=False)
    estado         = Column(Enum(EstadoUsuario), nullable=False, default="activo")
    fecha_registro = Column(DateTime, server_default=func.now())

    ordenes_recepcionadas = relationship("OrdenServicio", back_populates="recepcionista", foreign_keys="OrdenServicio.id_usuario_recep")
    servicios_ejecutados  = relationship("ServicioMecanico", back_populates="mecanico")
    pagos_registrados     = relationship("Pago", back_populates="usuario")

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class Cliente(Base):
    __tablename__ = "CLIENTE"

    id_cliente     = Column(Integer, primary_key=True, autoincrement=True)
    tipo_documento = Column(Enum(TipoDoc), nullable=False)
    documento      = Column(String(20), nullable=False)
    nombre         = Column(String(80), nullable=False)
    apellido       = Column(String(80), nullable=False)
    telefono       = Column(String(20))
    correo         = Column(String(120))
    direccion      = Column(String(200))
    fecha_registro = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("tipo_documento", "documento", name="uq_cliente_doc"),
    )

    vehiculos = relationship("Vehiculo", back_populates="cliente")
    ordenes   = relationship("OrdenServicio", back_populates="cliente")

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class Vehiculo(Base):
    __tablename__ = "VEHICULO"

    id_vehiculo        = Column(Integer, primary_key=True, autoincrement=True)
    placa              = Column(String(10), nullable=False, unique=True)
    tipo               = Column(Enum(TipoVehiculo), nullable=False)
    marca              = Column(String(60), nullable=False)
    modelo             = Column(String(60), nullable=False)
    anio               = Column(SmallInteger, nullable=False)
    color              = Column(String(40))
    numero_serie       = Column(String(60))
    kilometraje_actual = Column(Integer, nullable=False, default=0)
    id_cliente         = Column(Integer, ForeignKey("CLIENTE.id_cliente"), nullable=False)

    cliente = relationship("Cliente", back_populates="vehiculos")
    ordenes = relationship("OrdenServicio", back_populates="vehiculo")


class CategoriaServicio(Base):
    __tablename__ = "CATEGORIA_SERVICIO"

    id_categoria = Column(Integer, primary_key=True, autoincrement=True)
    nombre       = Column(String(80), nullable=False, unique=True)
    descripcion  = Column(String(200))

    servicios = relationship("ServicioMecanico", back_populates="categoria")


class Proveedor(Base):
    __tablename__ = "PROVEEDOR"

    id_proveedor    = Column(Integer, primary_key=True, autoincrement=True)
    nombre          = Column(String(120), nullable=False)
    nit             = Column(String(20), unique=True)
    telefono        = Column(String(20))
    correo          = Column(String(120))
    direccion       = Column(String(200))
    contacto_nombre = Column(String(120))

    repuestos = relationship("Repuesto", back_populates="proveedor")


class Repuesto(Base):
    __tablename__ = "REPUESTO"

    id_repuesto     = Column(Integer, primary_key=True, autoincrement=True)
    codigo          = Column(String(40), nullable=False, unique=True)
    nombre          = Column(String(120), nullable=False)
    descripcion     = Column(Text)
    unidad_medida   = Column(String(30), nullable=False, default="unidad")
    precio_unitario = Column(DECIMAL(12, 2), nullable=False)
    stock_actual    = Column(Integer, nullable=False, default=0)
    stock_minimo    = Column(Integer, nullable=False, default=0)
    id_proveedor    = Column(Integer, ForeignKey("PROVEEDOR.id_proveedor"), nullable=False)

    proveedor       = relationship("Proveedor", back_populates="repuestos")
    orden_repuestos = relationship("OrdenRepuesto", back_populates="repuesto")

    @property
    def stock_bajo(self):
        return self.stock_actual <= self.stock_minimo


class OrdenServicio(Base):
    __tablename__ = "ORDEN_SERVICIO"

    id_orden               = Column(Integer, primary_key=True, autoincrement=True)
    codigo_orden           = Column(String(20), nullable=False, unique=True)
    fecha_ingreso          = Column(Date, nullable=False)
    kilometraje_ingreso    = Column(Integer, nullable=False, default=0)
    fecha_estimada_entrega = Column(Date)
    fecha_salida           = Column(Date)
    estado                 = Column(Enum(EstadoOrden), nullable=False, default="pendiente")
    diagnostico_inicial    = Column(Text)
    observaciones          = Column(Text)
    id_cliente             = Column(Integer, ForeignKey("CLIENTE.id_cliente"), nullable=False)
    id_vehiculo            = Column(Integer, ForeignKey("VEHICULO.id_vehiculo"), nullable=False)
    id_usuario_recep       = Column(Integer, ForeignKey("USUARIO.id_usuario"), nullable=False)

    cliente       = relationship("Cliente", back_populates="ordenes")
    vehiculo      = relationship("Vehiculo", back_populates="ordenes")
    recepcionista = relationship("Usuario", back_populates="ordenes_recepcionadas", foreign_keys=[id_usuario_recep])
    servicios     = relationship("ServicioMecanico", back_populates="orden")
    repuestos     = relationship("OrdenRepuesto", back_populates="orden")
    factura       = relationship("Factura", back_populates="orden", uselist=False)


class ServicioMecanico(Base):
    __tablename__ = "SERVICIO_MECANICO"

    id_servicio     = Column(Integer, primary_key=True, autoincrement=True)
    nombre_servicio = Column(String(120), nullable=False)
    descripcion     = Column(Text)
    costo_mano_obra = Column(DECIMAL(12, 2), nullable=False, default=0)
    fecha_inicio    = Column(DateTime)
    fecha_fin       = Column(DateTime)
    estado          = Column(Enum(EstadoServicio), nullable=False, default="pendiente")
    id_orden        = Column(Integer, ForeignKey("ORDEN_SERVICIO.id_orden"), nullable=False)
    id_mecanico     = Column(Integer, ForeignKey("USUARIO.id_usuario"), nullable=False)
    id_categoria    = Column(Integer, ForeignKey("CATEGORIA_SERVICIO.id_categoria"), nullable=False)

    orden     = relationship("OrdenServicio", back_populates="servicios")
    mecanico  = relationship("Usuario", back_populates="servicios_ejecutados")
    categoria = relationship("CategoriaServicio", back_populates="servicios")


class OrdenRepuesto(Base):
    __tablename__ = "ORDEN_REPUESTO"

    id_orden_repuesto       = Column(Integer, primary_key=True, autoincrement=True)
    id_orden                = Column(Integer, ForeignKey("ORDEN_SERVICIO.id_orden"), nullable=False)
    id_repuesto             = Column(Integer, ForeignKey("REPUESTO.id_repuesto"), nullable=False)
    cantidad                = Column(Integer, nullable=False)
    precio_unitario_momento = Column(DECIMAL(12, 2), nullable=False)

    __table_args__ = (
        UniqueConstraint("id_orden", "id_repuesto", name="uq_orden_repuesto"),
    )

    orden    = relationship("OrdenServicio", back_populates="repuestos")
    repuesto = relationship("Repuesto", back_populates="orden_repuestos")

    @property
    def subtotal(self):
        return float(self.cantidad) * float(self.precio_unitario_momento)


class Factura(Base):
    __tablename__ = "FACTURA"

    id_factura      = Column(Integer, primary_key=True, autoincrement=True)
    numero_factura  = Column(String(20), nullable=False, unique=True)
    fecha_emision   = Column(Date, nullable=False)
    subtotal        = Column(DECIMAL(14, 2), nullable=False, default=0)
    impuesto        = Column(DECIMAL(14, 2), nullable=False, default=0)
    total           = Column(DECIMAL(14, 2), nullable=False, default=0)
    estado          = Column(Enum(EstadoFactura), nullable=False, default="pendiente")
    id_orden        = Column(Integer, ForeignKey("ORDEN_SERVICIO.id_orden"), nullable=False, unique=True)

    orden  = relationship("OrdenServicio", back_populates="factura")
    pagos  = relationship("Pago", back_populates="factura")

    @property
    def total_pagado(self):
        return sum(float(p.monto) for p in self.pagos)

    @property
    def saldo_pendiente(self):
        return float(self.total) - self.total_pagado


class Pago(Base):
    __tablename__ = "PAGO"

    id_pago     = Column(Integer, primary_key=True, autoincrement=True)
    fecha_pago  = Column(Date, nullable=False)
    monto       = Column(DECIMAL(14, 2), nullable=False)
    metodo_pago = Column(Enum(MetodoPago), nullable=False)
    referencia  = Column(String(80))
    notas       = Column(Text)
    id_factura  = Column(Integer, ForeignKey("FACTURA.id_factura"), nullable=False)
    id_usuario  = Column(Integer, ForeignKey("USUARIO.id_usuario"), nullable=False)

    factura = relationship("Factura", back_populates="pagos")
    usuario = relationship("Usuario", back_populates="pagos_registrados")
