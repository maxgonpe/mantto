from django.contrib import admin
from .models import PerfilUsuario, Actividad, DetalleActividad, Seguimiento, Insumo, HistorialActividad, ExcepcionBonoActividad, BonoGenerado, PagoTrabajador


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ('user', 'tipo', 'nombre_completo', 'cargo', 'telefono', 'foto', 'fecha_creacion')
    list_filter = ('tipo', 'fecha_creacion')
    search_fields = ('user__username', 'nombre_completo', 'cargo')
    readonly_fields = ('fecha_creacion',)


@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'estado', 'tipo', 'creador', 'asignado_a', 'fecha_inicio', 'fecha_fin', 'porcentaje_avance', 'bono_fijo')
    list_filter = ('estado', 'tipo', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')
    date_hierarchy = 'fecha_creacion'


@admin.register(DetalleActividad)
class DetalleActividadAdmin(admin.ModelAdmin):
    list_display = ('actividad', 'fecha', 'completado', 'factor_cumplimiento', 'completado_por', 'fecha_completado')
    list_filter = ('completado', 'fecha', 'fecha_creacion')
    search_fields = ('actividad__nombre', 'notas')
    date_hierarchy = 'fecha'
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion', 'factor_cumplimiento')
    fieldsets = (
        ('Información Básica', {
            'fields': ('actividad', 'fecha', 'completado')
        }),
        ('Cumplimiento', {
            'fields': ('fecha_completado', 'completado_por', 'factor_cumplimiento', 'notas')
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Seguimiento)
class SeguimientoAdmin(admin.ModelAdmin):
    list_display = ('actividad', 'creado_por', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('actividad__nombre', 'descripcion')


@admin.register(Insumo)
class InsumoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'actividad', 'cantidad', 'unidad', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('nombre', 'actividad__nombre')


@admin.register(HistorialActividad)
class HistorialActividadAdmin(admin.ModelAdmin):
    list_display = ('actividad', 'tipo_cambio', 'usuario', 'fecha')
    list_filter = ('tipo_cambio', 'fecha')
    search_fields = ('actividad__nombre', 'descripcion')
    readonly_fields = ('fecha',)


@admin.register(ExcepcionBonoActividad)
class ExcepcionBonoActividadAdmin(admin.ModelAdmin):
    list_display = ('actividad', 'creado_por', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('actividad__nombre', 'motivo')
    readonly_fields = ('fecha_creacion',)


@admin.register(BonoGenerado)
class BonoGeneradoAdmin(admin.ModelAdmin):
    list_display = ('trabajador', 'actividad', 'monto', 'factor_cumplimiento_aplicado', 'pagado', 'fecha_generacion')
    list_filter = ('pagado', 'fecha_generacion', 'fecha_pago')
    search_fields = ('trabajador__username', 'actividad__nombre')
    readonly_fields = ('fecha_generacion',)
    date_hierarchy = 'fecha_generacion'


@admin.register(PagoTrabajador)
class PagoTrabajadorAdmin(admin.ModelAdmin):
    list_display = ('trabajador', 'monto', 'metodo_pago', 'fecha_pago', 'registrado_por')
    list_filter = ('metodo_pago', 'fecha_pago')
    search_fields = ('trabajador__username', 'notas')
    date_hierarchy = 'fecha_pago'
    filter_horizontal = ('bonos_aplicados',)
