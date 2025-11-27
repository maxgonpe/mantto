# 🐳 Docker - Mantto

Configuración Docker para producción con Traefik.

## 📋 Requisitos Previos

- Docker y Docker Compose instalados
- Red de Traefik creada: `traefik-network`
- Traefik configurado con Let's Encrypt

## 🚀 Uso Rápido

### 1. Configurar Variables de Entorno

Crea un archivo `.env` en la raíz del proyecto:

```bash
# Django
SECRET_KEY=tu-secret-key-super-segura-aqui
DEBUG=False
ALLOWED_HOSTS=mantto.netgogo.cl

# Base de Datos (SQLite por defecto)
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=/app/data/db.sqlite3

# O si usas PostgreSQL:
# DB_ENGINE=django.db.backends.postgresql
# DB_NAME=mantto_db
# DB_USER=mantto_user
# DB_PASSWORD=tu-password-segura
# DB_HOST=postgres
# DB_PORT=5432
```

### 2. Construir y Ejecutar

```bash
# Construir imagen
docker-compose build

# Iniciar contenedor
docker-compose up -d

# Ver logs
docker-compose logs -f

# Detener
docker-compose down
```

### 3. Configurar Traefik

El `docker-compose.yml` ya incluye las etiquetas de Traefik. Solo asegúrate de:

1. **Red de Traefik**: El contenedor debe estar en la red `traefik-network`
2. **Dominio**: Cambia `mantto.netgogo.cl` por tu dominio en las labels
3. **Certificado SSL**: Traefik generará automáticamente el certificado con Let's Encrypt

### 4. Primera Ejecución

```bash
# Crear superusuario
docker-compose exec mantto python manage.py createsuperuser

# O ejecutar comandos Django
docker-compose exec mantto python manage.py migrate
docker-compose exec mantto python manage.py collectstatic
```

## 📦 Estructura de Volúmenes

Los siguientes directorios se persisten en el host:

- `./data/` - Base de datos SQLite
- `./media/` - Archivos subidos por usuarios
- `./staticfiles/` - Archivos estáticos recopilados

## 🔧 Personalización

### Cambiar Dominio

Edita `docker-compose.yml` y cambia todas las referencias de `mantto.netgogo.cl`:

```yaml
- "traefik.http.routers.mantto.rule=Host(`tu-dominio.netgogo.cl`)"
- "traefik.http.routers.mantto-secure.rule=Host(`tu-dominio.netgogo.cl`)"
```

### Usar PostgreSQL

1. Descomenta el servicio `postgres` en `docker-compose.yml`
2. Descomenta las variables de entorno de PostgreSQL
3. Comenta las variables de SQLite
4. Descomenta el volumen `postgres_data`

### Variables de Entorno Adicionales

Puedes agregar más variables en el archivo `.env` y referenciarlas en `docker-compose.yml`.

## 🔒 Seguridad

- ✅ Usuario no-root en el contenedor
- ✅ Variables de entorno para datos sensibles
- ✅ SSL/TLS automático con Let's Encrypt
- ✅ Headers de seguridad configurados
- ✅ DEBUG=False en producción

## 📝 Comandos Útiles

```bash
# Ver logs
docker-compose logs -f mantto

# Ejecutar shell de Django
docker-compose exec mantto python manage.py shell

# Hacer backup de la base de datos
docker-compose exec mantto python manage.py dumpdata > backup.json

# Restaurar backup
docker-compose exec mantto python manage.py loaddata backup.json

# Reiniciar contenedor
docker-compose restart mantto

# Ver estado
docker-compose ps
```

## 🐛 Troubleshooting

### El contenedor no inicia

```bash
# Ver logs detallados
docker-compose logs mantto

# Verificar configuración
docker-compose config
```

### Error de conexión a base de datos

- Verifica que PostgreSQL esté corriendo (si lo usas)
- Revisa las variables de entorno `DB_*`
- Verifica que la red `traefik-network` exista

### Archivos estáticos no se cargan

```bash
# Recolectar estáticos manualmente
docker-compose exec mantto python manage.py collectstatic --noinput
```

## 📚 Más Información

- [Docker Documentation](https://docs.docker.com/)
- [Traefik Documentation](https://doc.traefik.io/traefik/)
- [Django Deployment](https://docs.djangoproject.com/en/stable/howto/deployment/)



