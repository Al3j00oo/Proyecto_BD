TallerMecApp — Aplicación web con Reflex para TallerMecDB

REQUISITOS
----------
- Python 3.11+
- Node.js 18+ (Reflex lo necesita para el frontend)
- MySQL corriendo en XAMPP en puerto 3306
- La base de datos TallerMecDB ya creada con los scripts SQL

INSTALACIÓN
-----------
1. Descomprime el proyecto y entra a la carpeta:
   cd tallermecapp

2. Crea y activa el entorno virtual:
   python -m venv venv
   venv\Scripts\activate        (Windows)
   source venv/bin/activate     (Linux/Mac)

3. Instala las dependencias:
   pip install -r requirements.txt

4. Configura la base de datos:
   Edita el archivo .env con tus credenciales de MySQL:
     DB_HOST=localhost
     DB_PORT=3306
     DB_NAME=TallerMecDB
     DB_USER=root
     DB_PASSWORD=         (deja vacío si no tienes contraseña en XAMPP)

5. Corre la app:
   reflex run

6. Abre en el navegador:
   http://localhost:3000

CREDENCIALES DE PRUEBA
----------------------
Correo:     admin@tallermec.co
Contraseña: (el hash en la BD es ilustrativo; cambia el campo
             contrasena del admin por tu contraseña en texto plano
             mientras implementas bcrypt)

NOTA SOBRE CONTRASEÑAS
-----------------------
El campo contrasena está preparado para guardar hashes bcrypt.
Para las pruebas, puedes actualizar el campo directamente en MySQL:

  UPDATE USUARIO
  SET contrasena = 'mi_clave_prueba'
  WHERE correo = 'admin@tallermec.co';

Y en state/auth.py la validación ya compara el campo directamente.
Cuando vayas a producción, integra bcrypt así:

  pip install bcrypt

  En guardar: bcrypt.hashpw(clave.encode(), bcrypt.gensalt())
  En login:   bcrypt.checkpw(clave.encode(), hash_guardado)

ESTRUCTURA DEL PROYECTO
------------------------
tallermecapp/
  tallermecapp/
    __init__.py          Punto de entrada de Reflex
    database.py          Conexión SQLAlchemy a MySQL
    models/
      __init__.py        Todos los modelos ORM (espejo de TallerMecDB)
    state/
      auth.py            Estado de autenticación y sesión
      dashboard.py       Estado del panel principal
      clientes.py        CRUD de clientes
      ordenes.py         Gestión de órdenes de servicio
      inventario.py      Gestión de repuestos
    pages/
      login.py           Página de inicio de sesión
      dashboard.py       Panel principal con métricas
      clientes.py        Módulo de clientes
      ordenes.py         Módulo de órdenes de servicio
      inventario.py      Módulo de inventario
      otros.py           Vehículos, proveedores, facturación, reportes
    components/
      __init__.py        Sidebar, layout, componentes reutilizables
  rxconfig.py            Configuración de Reflex
  requirements.txt       Dependencias Python
  .env                   Variables de entorno (NO subir a Git)
