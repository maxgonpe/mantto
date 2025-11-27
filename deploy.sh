#!/bin/bash
# Script de despliegue para Mantto en producción
# Ejecutar en: /home/max/myproject/mantto

set -e

echo "🚀 Iniciando despliegue de Mantto..."

# 1. Verificar que estamos en el directorio correcto
if [ ! -f "docker-compose.prod.yml" ]; then
    echo "❌ Error: No se encuentra docker-compose.prod.yml"
    echo "Asegúrate de estar en /home/max/myproject/mantto"
    exit 1
fi

# 2. Verificar que la red de Traefik existe
echo "🔍 Verificando red de Traefik..."
if ! docker network ls | grep -q traefik-network; then
    echo "⚠️  La red traefik-network no existe. Creándola..."
    docker network create traefik-network
    echo "✅ Red creada"
else
    echo "✅ Red traefik-network existe"
fi

# 3. Crear directorios necesarios
echo "📁 Creando directorios..."
mkdir -p data media staticfiles
chmod 755 data media staticfiles
echo "✅ Directorios creados"

# 4. Verificar archivo .env
if [ ! -f ".env" ]; then
    echo "⚠️  Archivo .env no encontrado. Creando uno básico..."
    cat > .env << EOF
SECRET_KEY=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())" 2>/dev/null || echo "cambiar-esta-clave-secreta-en-produccion")
DEBUG=False
ALLOWED_HOSTS=mantto.netgogo.cl
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=/app/data/db.sqlite3
TZ=America/Santiago
EOF
    echo "✅ Archivo .env creado. REVISA Y EDITA EL SECRET_KEY"
else
    echo "✅ Archivo .env existe"
fi

# 5. Construir imagen
echo "🔨 Construyendo imagen Docker..."
docker-compose -f docker-compose.prod.yml build

# 6. Iniciar contenedor
echo "🚀 Iniciando contenedor..."
docker-compose -f docker-compose.prod.yml up -d

# 7. Esperar a que el contenedor esté listo
echo "⏳ Esperando a que el contenedor esté listo..."
sleep 5

# 8. Ejecutar migraciones
echo "📦 Ejecutando migraciones..."
docker-compose -f docker-compose.prod.yml exec -T mantto python manage.py migrate --noinput

# 9. Recopilar archivos estáticos
echo "📁 Recopilando archivos estáticos..."
docker-compose -f docker-compose.prod.yml exec -T mantto python manage.py collectstatic --noinput

# 10. Verificar estado
echo "✅ Verificando estado..."
docker ps | grep mantto || echo "⚠️  El contenedor no está corriendo"

echo ""
echo "✅ Despliegue completado!"
echo ""
echo "📋 Próximos pasos:"
echo "1. Crear superusuario: docker-compose -f docker-compose.prod.yml exec mantto python manage.py createsuperuser"
echo "2. Ver logs: docker-compose -f docker-compose.prod.yml logs -f mantto"
echo "3. Verificar en: https://mantto.netgogo.cl"
echo ""



