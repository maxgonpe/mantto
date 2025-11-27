# 🚀 Comandos para Producción - Mantto

## 📍 Ubicación
```bash
cd /home/max/myproject/mantto
```

## 🔧 Comandos Paso a Paso

### 1. Verificar que estás en el directorio correcto
```bash
cd /home/max/myproject/mantto
ls -la
```

### 2. Verificar/Crear red de Traefik
```bash
docker network ls | grep traefik-network || docker network create traefik-network
```

### 3. Crear directorios necesarios
```bash
mkdir -p data media staticfiles
chmod 755 data media staticfiles
```

### 4. Crear archivo .env (si no existe)
```bash
cat > .env << 'EOF'
SECRET_KEY=cambiar-esta-clave-secreta-por-una-segura
DEBUG=False
ALLOWED_HOSTS=mantto.netgogo.cl
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=/app/data/db.sqlite3
TZ=America/Santiago
EOF
```

**⚠️ IMPORTANTE:** Genera un SECRET_KEY seguro:
```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Copia el resultado y reemplaza `cambiar-esta-clave-secreta-por-una-segura` en el archivo `.env`

### 5. Construir la imagen Docker
```bash
docker-compose -f docker-compose.prod.yml build
```

### 6. Iniciar el contenedor
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### 7. Ejecutar migraciones
```bash
docker-compose -f docker-compose.prod.yml exec mantto python manage.py migrate --noinput
```

### 8. Recopilar archivos estáticos
```bash
docker-compose -f docker-compose.prod.yml exec mantto python manage.py collectstatic --noinput
```

### 9. Crear superusuario
```bash
docker-compose -f docker-compose.prod.yml exec mantto python manage.py createsuperuser
```

### 10. Verificar que está corriendo
```bash
docker ps | grep mantto
```

---

## 🎯 Comandos Rápidos (Todo en uno)

### Opción A: Usando el script automático
```bash
cd /home/max/myproject/mantto
./deploy.sh
```

### Opción B: Comandos manuales (copiar y pegar todo)
```bash
cd /home/max/myproject/mantto && \
docker network ls | grep traefik-network || docker network create traefik-network && \
mkdir -p data media staticfiles && \
chmod 755 data media staticfiles && \
docker-compose -f docker-compose.prod.yml build && \
docker-compose -f docker-compose.prod.yml up -d && \
sleep 5 && \
docker-compose -f docker-compose.prod.yml exec -T mantto python manage.py migrate --noinput && \
docker-compose -f docker-compose.prod.yml exec -T mantto python manage.py collectstatic --noinput && \
echo "✅ Contenedor iniciado. Ejecuta: docker-compose -f docker-compose.prod.yml exec mantto python manage.py createsuperuser"
```

---

## 📋 Comandos Útiles Post-Despliegue

### Ver logs
```bash
docker-compose -f docker-compose.prod.yml logs -f mantto
```

### Ver logs en tiempo real (últimas 100 líneas)
```bash
docker-compose -f docker-compose.prod.yml logs --tail=100 -f mantto
```

### Reiniciar contenedor
```bash
docker-compose -f docker-compose.prod.yml restart mantto
```

### Detener contenedor
```bash
docker-compose -f docker-compose.prod.yml down
```

### Detener y eliminar contenedor (sin eliminar volúmenes)
```bash
docker-compose -f docker-compose.prod.yml down
```

### Detener y eliminar TODO (incluyendo volúmenes - CUIDADO)
```bash
docker-compose -f docker-compose.prod.yml down -v
```

### Ejecutar comandos Django
```bash
docker-compose -f docker-compose.prod.yml exec mantto python manage.py <comando>
```

### Acceder al shell del contenedor
```bash
docker-compose -f docker-compose.prod.yml exec mantto bash
```

### Ver estado del contenedor
```bash
docker ps | grep mantto
docker-compose -f docker-compose.prod.yml ps
```

### Verificar en Traefik
```bash
# Ver routers de Traefik
curl http://localhost:8080/api/http/routers | grep mantto
```

---

## 🔄 Actualizar Código

### Después de hacer cambios en el código:

```bash
cd /home/max/myproject/mantto

# 1. Reconstruir imagen
docker-compose -f docker-compose.prod.yml build

# 2. Reiniciar contenedor
docker-compose -f docker-compose.prod.yml up -d

# 3. Si hay nuevas migraciones
docker-compose -f docker-compose.prod.yml exec mantto python manage.py migrate

# 4. Si hay cambios en archivos estáticos
docker-compose -f docker-compose.prod.yml exec mantto python manage.py collectstatic --noinput
```

---

## 🐛 Troubleshooting

### El contenedor no inicia
```bash
# Ver logs detallados
docker-compose -f docker-compose.prod.yml logs mantto

# Ver configuración
docker-compose -f docker-compose.prod.yml config
```

### Error de permisos
```bash
chown -R 1000:1000 data media staticfiles
```

### El contenedor no aparece en Traefik
```bash
# Verificar que está en la red correcta
docker inspect mantto | grep -A 10 Networks

# Verificar labels
docker inspect mantto | grep -A 20 Labels
```

### Reconstruir desde cero
```bash
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml build --no-cache
docker-compose -f docker-compose.prod.yml up -d
```

---

## ✅ Checklist de Verificación

Después de ejecutar los comandos, verifica:

```bash
# 1. Contenedor corriendo
docker ps | grep mantto

# 2. Logs sin errores
docker-compose -f docker-compose.prod.yml logs mantto | tail -20

# 3. Acceso al sitio (desde el servidor)
curl -I http://localhost:8000

# 4. Verificar en Traefik dashboard (si está habilitado)
# http://tu-servidor:8080
```

---

## 📝 Notas Importantes

1. **Primera vez**: Debes crear el superusuario manualmente
2. **DNS**: Asegúrate de que `mantto.netgogo.cl` apunte a tu servidor
3. **SSL**: Traefik generará el certificado automáticamente (puede tardar unos minutos)
4. **Backups**: Haz backups regulares de `./data/db.sqlite3` y `./media/`



