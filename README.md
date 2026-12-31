<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo-light.svg" alt="GestInvent" width="420">
  </picture>
</p>

Sistema web de gestión de inventario y almacén, desarrollado con Django 5.2 y PostgreSQL 17.

## Requisitos

- Python 3.12
- Docker y Docker Compose

## Instalación

Todos los comandos se ejecutan desde la raíz del proyecto.

### 1. Entorno virtual y dependencias

```bash
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

### 2. Variables de entorno

Crea el archivo `.env.local` (los valores son de ejemplo):

```env
POSTGRES_DB=gestinvent
POSTGRES_USER=gestinvent_user
POSTGRES_PASSWORD=cambia_esta_clave
DB_HOST=db
DB_PORT=5432
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000
DJANGO_SERVE_STATIC=true
```

## Ejecución

```bash
docker compose -f docker-compose.local.yml up --build
```

La primera vez, en otra terminal:

```bash
docker compose -f docker-compose.local.yml exec web python manage.py migrate
docker compose -f docker-compose.local.yml exec web python manage.py createsuperuser
```

Aplicación: <http://localhost:8000>

Para detenerla:

```bash
docker compose -f docker-compose.local.yml down
```

## Configuración de roles

1. Entra en <http://localhost:8000/admin/> con el superusuario.
2. Crea los grupos `Gestor` e `Instalador`, escritos exactamente así.
3. Asigna a `Gestor` los permisos de ver, añadir, cambiar y eliminar producto, proveedor, localización y stock, además de añadir movimiento.
4. Añade cada usuario a su grupo. El superusuario también necesita el grupo `Gestor` para usar el área de gestión.

## Ejemplo de uso

1. Como gestor, crea un proveedor, un producto y una localización.
2. En **Almacén → Registrar movimiento**, registra una entrada.
3. Como instalador, busca el producto, indica la cantidad y pulsa **Recoger**.
4. Como gestor, consulta la operación en **Recogidas**.

## Logs

Con `DJANGO_DEBUG=true` se guardan en `logs/gestinvent.log`.

## Documentación

Para conocer la arquitectura, los diagramas, las decisiones técnicas y el manual de usuario, consulta la [memoria técnica](docs/MemoriaTecnica_GestInvent.pdf).
