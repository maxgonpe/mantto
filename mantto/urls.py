from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Autenticación
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.custom_logout, name='logout'),
    path('registro/', views.registro, name='registro'),
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Admin (cambiar de admin/ a app-admin/ para evitar conflicto con Django admin)
    path('app-admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('app-admin/calendario/', views.admin_calendario, name='admin_calendario'),
    path('app-admin/actividad/crear/', views.admin_crear_actividad, name='admin_crear_actividad'),
    path('app-admin/actividad/<int:actividad_id>/', views.admin_detalle_actividad, name='admin_detalle_actividad'),
    path('app-admin/actividad/<int:actividad_id>/editar/', views.admin_editar_actividad, name='admin_editar_actividad'),
    path('app-admin/clonar-actividades/', views.admin_clonar_actividades, name='admin_clonar_actividades'),
    
    # Gestión de Usuarios (Solo Administradores)
    path('app-admin/usuarios/', views.admin_usuarios, name='admin_usuarios'),
    path('app-admin/usuarios/crear/', views.admin_crear_usuario, name='admin_crear_usuario'),
    path('app-admin/usuarios/<int:usuario_id>/editar/', views.admin_editar_usuario, name='admin_editar_usuario'),
    path('app-admin/usuarios/<int:usuario_id>/eliminar/', views.admin_eliminar_usuario, name='admin_eliminar_usuario'),
    
    # Trabajador
    path('trabajador/dashboard/', views.trabajador_dashboard, name='trabajador_dashboard'),
    path('trabajador/actividades/', views.trabajador_mis_actividades, name='trabajador_mis_actividades'),
    path('trabajador/actividad/<int:actividad_id>/', views.trabajador_detalle_actividad, name='trabajador_detalle_actividad'),
    path('trabajador/actividad/crear/', views.trabajador_crear_actividad, name='trabajador_crear_actividad'),
    
    # API endpoints
    path('api/actividad/<int:actividad_id>/seguimiento/', views.agregar_seguimiento, name='agregar_seguimiento'),
    path('api/actividad/<int:actividad_id>/insumo/', views.agregar_insumo, name='agregar_insumo'),
    path('api/actividad/<int:actividad_id>/detalle/<int:detalle_id>/completar/', views.marcar_dia_completado, name='marcar_dia_completado'),
    path('api/actividad/<int:actividad_id>/toggle-detener/', views.toggle_detener_actividad, name='toggle_detener_actividad'),
    
    # Estadísticas
    path('estadisticas/', views.estadisticas, name='estadisticas'),
    
    # Bonos (solo admin)
    path('app-admin/actividad/<int:actividad_id>/asignar-bono/', views.admin_asignar_bono, name='admin_asignar_bono'),
    path('app-admin/actividad/<int:actividad_id>/excepcion-bono/', views.admin_excepcion_bono, name='admin_excepcion_bono'),
    path('app-admin/actividad/<int:actividad_id>/generar-bono/', views.admin_generar_bono, name='admin_generar_bono'),
    path('app-admin/bonos/', views.admin_bonos, name='admin_bonos'),
    path('app-admin/saldos-trabajadores/', views.admin_saldos_trabajadores, name='admin_saldos_trabajadores'),
    path('app-admin/registrar-pago/', views.admin_registrar_pago, name='admin_registrar_pago'),
    path('app-admin/registrar-pago/<int:trabajador_id>/', views.admin_registrar_pago, name='admin_registrar_pago_trabajador'),
    
    # PWA
    path('manifest.json', views.manifest_view, name='manifest'),
    path('service-worker.js', views.service_worker_view, name='service_worker'),
    path('clear-cache/', views.clear_cache_view, name='clear_cache'),
]

