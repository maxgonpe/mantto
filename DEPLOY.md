# 🚀 Guía de Despliegue - Mantto en netgogo.cl

## 📍 Ubicación del Proyecto

Basado en tu estructura actual, copia el proyecto en:

```bash
/home/max/myproject/mantto
```

O si prefieres mantenerlo separado:

```bash
/home/max/mantto
```

## 📦 Pasos para Desplegar

### 1. Subir el Proyecto al Servidor

Desde tu máquina local:

```bash
# Opción 1: Usando SCP
scp -r /home/maxgonpe/mantto root@netgogo.cl:/home/max/myproject/

# Opción 2: Usando rsync (mejor para actualizaciones)
rsync -avz --exclude 'env' --exclude '__pycache__' --exclude '*.pyc' \
  --exclude 'db.sqlite3' --exclude '.git' \
  /home/maxgonpe/mantto/ root@netgogo.cl:/home/max/myproject/mantto/
```

### 2. Conectarse al Servidor

```bash
ssh root@netgogo.cl
cd /home/max/myproject/mantto
```

### 3. Verificar la Red de Traefik

```bash
# Verificar que la red existe
docker network ls | grep traefik-network

# Si no existe, crearla
docker network create traefik-network
```

### 4. Configurar Variables de Entorno

Crea un archivo `.env` en el directorio del proyecto:

```bash
nano .env
```

Contenido del `.env`:

```bash
# Django
SECRET_KEY=genera-una-clave-secreta-super-segura-aqui
DEBUG=False
ALLOWED_HOSTS=mantto.netgogo.cl

# Base de Datos
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=/app/data/db.sqlite3

# Timezone
TZ=America/Santiago
```

**Generar SECRET_KEY seguro:**
```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Construir la Imagen Docker

```bash
docker-compose -f docker-compose.prod.yml build
```

### 6. Crear Directorios Necesarios

```bash
mkdir -p data media staticfiles
chmod 755 data media staticfiles
```

### 7. Iniciar el Contenedor

```bash
docker-compose -f docker-compose.prod.yml up -d
```

### 8. Verificar que Está Corriendo

```bash
# Ver logs
docker-compose -f docker-compose.prod.yml logs -f

# Ver estado
docker ps | grep mantto
```

### 9. Ejecutar Migraciones y Crear Superusuario

```bash
# Migraciones
docker-compose -f docker-compose.prod.yml exec mantto python manage.py migrate

# Crear superusuario
docker-compose -f docker-compose.prod.yml exec mantto python manage.py createsuperuser
```

### 10. Verificar en Traefik

Accede al dashboard de Traefik (si está habilitado):
```
http://tu-servidor:8080
```

Deberías ver el router `mantto` y `mantto-secure` listados.

## 🔧 Comandos Útiles

```bash
# Ver logs en tiempo real
docker-compose -f docker-compose.prod.yml logs -f mantto

# Reiniciar contenedor
docker-compose -f docker-compose.prod.yml restart mantto

# Detener contenedor
docker-compose -f docker-compose.prod.yml down

# Actualizar código (después de hacer cambios)
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d

# Ejecutar comandos Django
docker-compose -f docker-compose.prod.yml exec mantto python manage.py <comando>

# Backup de base de datos
docker-compose -f docker-compose.prod.yml exec mantto python manage.py dumpdata > backup.json
```

## 📝 Estructura Final en el Servidor

```
/home/max/myproject/
├── mantto/                    # Tu nuevo proyecto
│   ├── Dockerfile
│   ├── docker-compose.prod.yml
│   ├── docker-entrypoint.sh
│   ├── requirements.txt
│   ├── .env                  # Variables de entorno (NO subir a git)
│   ├── data/                 # Base de datos SQLite
│   ├── media/                # Archivos subidos
│   ├── staticfiles/          # Archivos estáticos
│   ├── seguimiento/
│   ├── mantto/
│   └── manage.py
├── cliente_gcmotori/         # Tus otros proyectos
├── cliente_theskynet/
└── ...
```

## ⚠️ Notas Importantes

1. **Dominio**: Asegúrate de que el DNS apunte `mantto.netgogo.cl` a tu servidor
2. **Puertos**: No necesitas exponer puertos manualmente, Traefik se encarga
3. **SSL**: Traefik generará automáticamente el certificado SSL con Let's Encrypt
4. **Backups**: Haz backups regulares de `./data/db.sqlite3` y `./media/`

## 🐛 Troubleshooting

### El contenedor no aparece en Traefik

```bash
# Verificar que está en la red correcta
docker inspect mantto | grep -A 10 Networks

# Verificar labels
docker inspect mantto | grep -A 20 Labels
```

### Error de permisos

```bash
# Ajustar permisos de directorios
chown -R 1000:1000 data media staticfiles
```

### El sitio no carga

```bash
# Ver logs detallados
docker-compose -f docker-compose.prod.yml logs mantto

# Verificar que Traefik detecta el servicio
# Accede a http://tu-servidor:8080/api/http/routers
```

## ✅ Checklist de Despliegue

- [ ] Proyecto copiado a `/home/max/myproject/mantto`
- [ ] Archivo `.env` creado con variables correctas
- [ ] Red `traefik-network` existe
- [ ] Imagen Docker construida
- [ ] Contenedor corriendo (`docker ps`)
- [ ] Migraciones ejecutadas
- [ ] Superusuario creado
- [ ] DNS configurado para `mantto.netgogo.cl`
- [ ] SSL funcionando (verificar en navegador)
- [ ] Archivos estáticos cargando correctamente



