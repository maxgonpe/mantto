"""
Comando para generar detalles diarios para actividades existentes
Ejecutar: python manage.py generar_detalles
"""
from django.core.management.base import BaseCommand
from mantto.models import Actividad


class Command(BaseCommand):
    help = 'Genera detalles diarios para todas las actividades existentes'

    def handle(self, *args, **options):
        actividades = Actividad.objects.all()
        total = actividades.count()
        generadas = 0
        
        self.stdout.write(f'Procesando {total} actividades...')
        
        for actividad in actividades:
            try:
                actividad.generar_detalles_diarios()
                generadas += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ {actividad.nombre}: {actividad.total_dias} días generados'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'✗ Error en {actividad.nombre}: {str(e)}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ Proceso completado: {generadas}/{total} actividades procesadas'
            )
        )




