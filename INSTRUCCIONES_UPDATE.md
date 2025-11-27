# 🔄 Script de Actualización de Mantto

Este script actualiza el contenedor Docker de `mantto` preservando toda la configuración (variables de entorno, labels de Traefik, volúmenes, redes, etc.).

## 📍 Ubicación del Script

El script debe estar en el directorio del proyecto:
```bash
/home/max/myproject/mantto/update_mantto.sh
```

## 🚀 Uso del Script

### Paso 1: Construir la nueva imagen

Antes de ejecutar el script, debes construir la nueva imagen con los cambios:

```bash
cd /home/max/myproject/mantto
docker compose -f docker-compose.prod.yml build
```

Esto creará/actualizará la imagen `mantto-mantto:latest` con:
- Nuevos templates
- Nuevos archivos estáticos
- Nuevos modelos (migraciones se ejecutarán al iniciar)
- Cualquier cambio en el código

### Paso 2: Ejecutar el script de actualización

```bash
cd /home/max/myproject/mantto
./update_mantto.sh
```

O si prefieres especificar otra imagen:

```bash
IMAGE_NAME=otra-imagen:tag ./update_mantto.sh
```

## ✅ Lo que hace el script

1. ✅ Verifica que el contenedor `mantto` existe
2. ✅ Verifica que la imagen existe localmente
3. ✅ Extrae toda la configuración actual del contenedor:
   - Variables de entorno (SECRET_KEY, DB_*, etc.)
   - Labels de Traefik
   - Volúmenes montados (data, media, staticfiles)
   - Redes conectadas
   - Política de reinicio
4. ✅ Detiene y elimina el contenedor antiguo
5. ✅ Crea un nuevo contenedor con la nueva imagen preservando toda la configuración
6. ✅ Conecta las redes necesarias (traefik_default, etc.)

## 🔄 Flujo de Trabajo Completo

Cuando hagas cambios en el código y quieras actualizar producción:

```bash
# 1. Ir al directorio del proyecto
cd /home/max/myproject/mantto

# 2. Construir nueva imagen con los cambios
docker compose -f docker-compose.prod.yml build

# 3. Ejecutar script de actualización
./update_mantto.sh

# 4. Verificar que todo funciona
docker logs -f mantto
```

## 📋 Verificación Post-Actualización

Después de ejecutar el script, verifica:

```bash
# Ver logs del contenedor (debería mostrar migraciones y collectstatic)
docker logs -f mantto

# Verificar que el contenedor está corriendo
docker ps | grep mantto

# Verificar que está en la red correcta
docker inspect mantto | grep -A 5 Networks

# Probar acceso web
curl -I https://mantto.netgogo.cl
```

## ⚠️ Notas Importantes

- **El script preserva TODO**: No perderás configuración, volúmenes, ni datos
- **Las migraciones se ejecutan automáticamente**: El `docker-entrypoint.sh` las ejecuta al iniciar
- **Los archivos estáticos se recopilan automáticamente**: También en el entrypoint
- **No se pierden datos**: Los volúmenes (`data`, `media`, `staticfiles`) se mantienen

## 🐛 Solución de Problemas

### Error: "jq no encontrado"
```bash
sudo apt-get update && sudo apt-get install -y jq
```

### Error: "La imagen no existe"
Asegúrate de haber construido la imagen primero:
```bash
docker compose -f docker-compose.prod.yml build
```

### Error: "El contenedor no existe"
Crea el contenedor primero:
```bash
docker compose -f docker-compose.prod.yml up -d
```

### El contenedor no inicia después de actualizar
Revisa los logs:
```bash
docker logs mantto
```

Si hay errores de migraciones, ejecuta manualmente:
```bash
docker compose -f docker-compose.prod.yml exec mantto python manage.py migrate
```

