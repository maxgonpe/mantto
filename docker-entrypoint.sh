#!/bin/bash
set -e

echo "🚀 Iniciando aplicación Mantto..."

# Crear directorio de datos si no existe
mkdir -p /app/data
mkdir -p /app/media
mkdir -p /app/staticfiles

# Esperar a que la base de datos esté lista (si usas PostgreSQL)
if [ "$DB_ENGINE" = "django.db.backends.postgresql" ]; then
    echo "⏳ Esperando a PostgreSQL..."
    # Usar Python para verificar conexión (más portable)
    python -c "
import socket
import sys
import time
host = '${DB_HOST}'
port = int('${DB_PORT}')
while True:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            break
    except:
        pass
    time.sleep(0.5)
"
    echo "✅ PostgreSQL está listo"
fi

# Ejecutar migraciones
echo "📦 Ejecutando migraciones..."
python manage.py migrate --noinput

# Recopilar archivos estáticos
echo "📁 Recopilando archivos estáticos..."
python manage.py collectstatic --noinput

# Crear superusuario si no existe (opcional, solo en primera ejecución)
# python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='admin').exists() or User.objects.create_superuser('admin', 'admin@example.com', 'changeme')"

echo "✅ Aplicación lista para iniciar"

# Ejecutar comando principal
exec "$@"

