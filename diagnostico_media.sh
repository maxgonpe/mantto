#!/bin/bash
echo "=== DIAGNÓSTICO DE ARCHIVOS MEDIA ==="
echo ""
echo "1. Verificando archivo urls.py en el servidor:"
echo "----------------------------------------"
cat /home/max/myproject/mantto/seguimiento/urls.py | tail -10
echo ""
echo ""
echo "2. Verificando que el archivo existe dentro del contenedor:"
echo "----------------------------------------"
docker compose -f /home/max/myproject/mantto/docker-compose.prod.yml exec mantto cat /app/seguimiento/urls.py | tail -10
echo ""
echo ""
echo "3. Verificando que el directorio media existe dentro del contenedor:"
echo "----------------------------------------"
docker compose -f /home/max/myproject/mantto/docker-compose.prod.yml exec mantto ls -la /app/media/seguimiento/1/ | head -5
echo ""
echo ""
echo "4. Verificando logs recientes del contenedor (últimas 20 líneas):"
echo "----------------------------------------"
docker logs mantto --tail 20
echo ""
echo ""
echo "5. Verificando configuración de MEDIA_ROOT y MEDIA_URL en settings:"
echo "----------------------------------------"
docker compose -f /home/max/myproject/mantto/docker-compose.prod.yml exec mantto python manage.py shell -c "from django.conf import settings; print(f'MEDIA_ROOT: {settings.MEDIA_ROOT}'); print(f'MEDIA_URL: {settings.MEDIA_URL}')"
echo ""
echo ""
echo "6. Probando acceso directo al archivo desde el contenedor:"
echo "----------------------------------------"
docker compose -f /home/max/myproject/mantto/docker-compose.prod.yml exec mantto test -f /app/media/seguimiento/1/car-filtro.png && echo "✅ Archivo existe" || echo "❌ Archivo NO existe"
echo ""
echo "=== FIN DEL DIAGNÓSTICO ==="


