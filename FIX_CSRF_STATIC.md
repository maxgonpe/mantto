# 🔧 Fix: CSRF Error y Archivos Estáticos

## Problemas Corregidos

1. **Error CSRF 403**: Configuración mejorada para Traefik
2. **CSS no carga**: Agregado WhiteNoise para servir archivos estáticos en producción

## Cambios Realizados

### 1. Agregado WhiteNoise (`requirements.txt`)
- Permite servir archivos estáticos en producción sin necesidad de servidor web separado

### 2. Configuración de CSRF mejorada (`settings.py`)
- `CSRF_COOKIE_SECURE = True` - Solo enviar cookies CSRF por HTTPS
- `SESSION_COOKIE_SECURE = True` - Solo enviar cookies de sesión por HTTPS
- Headers de seguridad configurados correctamente para Traefik

### 3. Middleware de Traefik (`docker-compose.prod.yml`)
- Agregado middleware para enviar `X-Forwarded-Proto: https` a Django

## 🚀 Pasos para Aplicar en Producción

### Opción 1: Usando el script de actualización (Recomendado)

```bash
cd /home/max/myproject/mantto

# 1. Reconstruir imagen con los nuevos cambios
docker compose -f docker-compose.prod.yml build

# 2. Actualizar contenedor preservando configuración
./update_mantto.sh

# 3. Verificar logs
docker logs -f mantto
```

### Opción 2: Usando docker-compose directamente

```bash
cd /home/max/myproject/mantto

# 1. Detener contenedor
docker compose -f docker-compose.prod.yml down

# 2. Reconstruir imagen
docker compose -f docker-compose.prod.yml build

# 3. Iniciar contenedor
docker compose -f docker-compose.prod.yml up -d

# 4. Verificar logs
docker logs -f mantto
```

## ✅ Verificación

Después de aplicar los cambios:

1. **Verificar que los archivos estáticos cargan:**
   - Abre `https://mantto.netgogo.cl/login/`
   - Deberías ver el CSS aplicado (no texto plano)

2. **Verificar que el login funciona:**
   - Intenta iniciar sesión con tus credenciales
   - No debería aparecer el error CSRF 403

3. **Verificar logs del contenedor:**
   ```bash
   docker logs mantto | tail -20
   ```
   - Deberías ver que WhiteNoise está activo
   - No deberían aparecer errores de CSRF

## 🔍 Solución de Problemas

### Si aún aparece error CSRF:

1. Verifica que Traefik está enviando el header:
   ```bash
   docker exec mantto python manage.py shell -c "from django.conf import settings; print(settings.CSRF_TRUSTED_ORIGINS)"
   ```

2. Verifica los headers que recibe Django (temporalmente activa DEBUG):
   - Edita `.env` y cambia `DEBUG=True`
   - Reconstruye el contenedor
   - Revisa los logs para ver los headers recibidos

### Si los archivos estáticos no cargan:

1. Verifica que WhiteNoise está instalado:
   ```bash
   docker exec mantto pip list | grep whitenoise
   ```

2. Verifica que los archivos estáticos existen:
   ```bash
   docker exec mantto ls -la /app/staticfiles/mantto/css/
   ```

3. Recolecta archivos estáticos manualmente:
   ```bash
   docker compose -f docker-compose.prod.yml exec mantto python manage.py collectstatic --noinput
   ```

## 📝 Notas

- WhiteNoise sirve archivos estáticos directamente desde Django, no necesitas configurar Nginx o Apache
- Los archivos estáticos se comprimen automáticamente para mejor rendimiento
- La configuración de CSRF ahora es más estricta y segura

