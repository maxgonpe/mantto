from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, HttpResponseRedirect
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q, Sum
from datetime import datetime, timedelta
from decimal import Decimal
import json

from .models import PerfilUsuario, Actividad, DetalleActividad, Seguimiento, Insumo, HistorialActividad, ExcepcionBonoActividad, BonoGenerado, PagoTrabajador
from .forms import ActividadForm, SeguimientoForm, InsumoForm, RegistroForm, AsignarBonoForm, ExcepcionBonoForm, PagoTrabajadorForm, UsuarioAdminForm
from django.contrib.auth.views import LoginView


def crear_historial(actividad, tipo_cambio, descripcion, usuario, datos_anteriores=None, datos_nuevos=None):
    """Función helper para crear registros de historial"""
    HistorialActividad.objects.create(
        actividad=actividad,
        tipo_cambio=tipo_cambio,
        descripcion=descripcion,
        usuario=usuario,
        datos_anteriores=datos_anteriores or {},
        datos_nuevos=datos_nuevos or {}
    )


class CustomLoginView(LoginView):
    template_name = 'mantto/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        """Redirige al dashboard apropiado después del login"""
        # Obtener el parámetro 'next' si existe
        next_url = self.request.GET.get('next', None)
        if next_url and next_url != '/':
            return next_url
        
        # Si no hay 'next', redirigir según el tipo de usuario
        try:
            perfil, created = PerfilUsuario.objects.get_or_create(user=self.request.user)
            if perfil.es_administrador:
                return '/app-admin/dashboard/'
            else:
                return '/trabajador/dashboard/'
        except Exception:
            # Si hay error, redirigir al dashboard genérico
            return '/dashboard/'


def custom_logout(request):
    """Vista personalizada de logout que maneja GET y POST"""
    logout(request)
    messages.success(request, 'Has cerrado sesión correctamente.')
    return redirect('login')


def home(request):
    """Vista de pizarra de eventos - muestra actividades de la semana"""
    if not request.user.is_authenticated:
        return HttpResponseRedirect('/login/')
    
    try:
        perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
        
        # Obtener la semana (puede venir como parámetro)
        hoy = timezone.now().date()
        semana_param = request.GET.get('semana', None)
        
        if semana_param:
            try:
                fecha_referencia = datetime.strptime(semana_param, '%Y-%m-%d').date()
                lunes = fecha_referencia - timedelta(days=fecha_referencia.weekday())
            except:
                lunes = hoy - timedelta(days=hoy.weekday())
        else:
            # Calcular el lunes de la semana actual
            lunes = hoy - timedelta(days=hoy.weekday())
        
        domingo = lunes + timedelta(days=6)
        
        # Obtener actividades según el tipo de usuario
        if perfil.es_administrador:
            actividades = Actividad.objects.all()
        else:
            actividades = Actividad.objects.filter(
                Q(asignado_a=request.user) | Q(creador=request.user)
            )
        
        # Filtrar actividades de la semana actual
        actividades_semana = actividades.filter(
            fecha_inicio__date__lte=domingo,
            fecha_fin__date__gte=lunes
        ).order_by('fecha_inicio')
        
        # Organizar actividades por día de la semana usando detalles
        dias_semana = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
        actividades_por_dia = []
        
        for i, dia_nombre in enumerate(dias_semana):
            fecha_dia = lunes + timedelta(days=i)
            actividades_dia = []
            
            # Obtener detalles de actividades para este día
            detalles_dia = DetalleActividad.objects.filter(
                fecha=fecha_dia,
                actividad__in=actividades_semana
            ).select_related('actividad')
            
            # Agrupar por actividad y obtener información
            for detalle in detalles_dia:
                actividad = detalle.actividad
                actividades_dia.append({
                    'actividad': actividad,
                    'detalle': detalle,
                    'completado': detalle.completado
                })
            
            actividades_por_dia.append({
                'nombre': dia_nombre,
                'fecha': fecha_dia,
                'actividades': actividades_dia
            })
        
        # Calcular semanas anterior y siguiente
        lunes_anterior = lunes - timedelta(days=7)
        lunes_siguiente = lunes + timedelta(days=7)
        
        context = {
            'perfil': perfil,
            'actividades_por_dia': actividades_por_dia,
            'dias_semana': dias_semana,
            'lunes': lunes,
            'domingo': domingo,
            'hoy': hoy,
            'lunes_anterior': lunes_anterior,
            'lunes_siguiente': lunes_siguiente,
        }
        
        return render(request, 'mantto/pizarra.html', context)
    except Exception as e:
        # Si hay error, redirigir al dashboard apropiado
        try:
            perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
            if perfil.es_administrador:
                return HttpResponseRedirect('/app-admin/dashboard/')
            else:
                return HttpResponseRedirect('/trabajador/dashboard/')
        except:
            return HttpResponseRedirect('/login/')


@login_required
def dashboard(request):
    """Vista principal del dashboard"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    if perfil.es_administrador:
        return redirect('admin_dashboard')
    else:
        return redirect('trabajador_dashboard')


@login_required
def admin_dashboard(request):
    """Dashboard del administrador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    # Estadísticas
    total_actividades = Actividad.objects.count()
    actividades_en_proceso = Actividad.objects.filter(estado='en_proceso').count()
    actividades_terminadas = Actividad.objects.filter(estado='terminada').count()
    actividades_detenidas = Actividad.objects.filter(estado='detenida').count()
    
    # Actividades recientes
    actividades_recientes = Actividad.objects.all()[:10]
    
    # Trabajadores
    trabajadores = PerfilUsuario.objects.filter(tipo='trabajador')
    
    context = {
        'perfil': perfil,
        'total_actividades': total_actividades,
        'actividades_en_proceso': actividades_en_proceso,
        'actividades_terminadas': actividades_terminadas,
        'actividades_detenidas': actividades_detenidas,
        'actividades_recientes': actividades_recientes,
        'trabajadores': trabajadores,
    }
    
    return render(request, 'mantto/admin/dashboard.html', context)


@login_required
def admin_calendario(request):
    """Vista de calendario para administrador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividades = Actividad.objects.all()
    trabajadores = PerfilUsuario.objects.filter(tipo='trabajador')
    
    context = {
        'perfil': perfil,
        'actividades': actividades,
        'trabajadores': trabajadores,
        'fecha_actual': timezone.now(),
    }
    
    return render(request, 'mantto/admin/calendario.html', context)


@login_required
def admin_clonar_actividades(request):
    """Vista para clonar actividades de un rango de fechas a otro"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    if request.method == 'POST':
        fecha_inicio_origen = request.POST.get('fecha_inicio_origen')
        fecha_fin_origen = request.POST.get('fecha_fin_origen')
        fecha_inicio_destino = request.POST.get('fecha_inicio_destino')
        
        if not all([fecha_inicio_origen, fecha_fin_origen, fecha_inicio_destino]):
            messages.error(request, 'Por favor completa todos los campos')
            return redirect('admin_clonar_actividades')
        
        try:
            fecha_inicio_origen = datetime.strptime(fecha_inicio_origen, '%Y-%m-%d').date()
            fecha_fin_origen = datetime.strptime(fecha_fin_origen, '%Y-%m-%d').date()
            fecha_inicio_destino = datetime.strptime(fecha_inicio_destino, '%Y-%m-%d').date()
            
            # Calcular la diferencia de días
            dias_diferencia = (fecha_inicio_destino - fecha_inicio_origen).days
            fecha_fin_destino = fecha_fin_origen + timedelta(days=dias_diferencia)
            
            # Obtener actividades del rango origen - mejorado el filtro
            # Buscamos actividades que se solapen con el rango seleccionado
            # Convertir fechas a datetime para comparación correcta
            fecha_inicio_origen_dt = timezone.make_aware(datetime.combine(fecha_inicio_origen, datetime.min.time()))
            fecha_fin_origen_dt = timezone.make_aware(datetime.combine(fecha_fin_origen, datetime.max.time()))
            
            actividades_origen = Actividad.objects.filter(
                fecha_inicio__lte=fecha_fin_origen_dt,
                fecha_fin__gte=fecha_inicio_origen_dt
            ).exclude(nombre__icontains='(Clonada)')  # Evitar clonar actividades ya clonadas
            
            if not actividades_origen.exists():
                messages.warning(request, f'No se encontraron actividades en el rango de fechas seleccionado ({fecha_inicio_origen} al {fecha_fin_origen})')
                return redirect('admin_clonar_actividades')
            
            actividades_clonadas = 0
            errores = []
            
            for actividad_original in actividades_origen:
                try:
                    # Calcular nuevas fechas manteniendo la duración original
                    fecha_inicio_orig = actividad_original.fecha_inicio.date()
                    fecha_fin_orig = actividad_original.fecha_fin.date()
                    dias_duracion = (fecha_fin_orig - fecha_inicio_orig).days
                    
                    nueva_fecha_inicio = fecha_inicio_orig + timedelta(days=dias_diferencia)
                    nueva_fecha_fin = nueva_fecha_inicio + timedelta(days=dias_duracion)
                    
                    # Obtener hora original
                    hora_inicio_orig = actividad_original.fecha_inicio.time()
                    hora_fin_orig = actividad_original.fecha_fin.time()
                    
                    # Crear nueva actividad clonada
                    actividad_clonada = Actividad(
                        nombre=f"{actividad_original.nombre} (Clonada)",
                        descripcion=actividad_original.descripcion or '',
                        fecha_inicio=timezone.make_aware(
                            datetime.combine(nueva_fecha_inicio, hora_inicio_orig)
                        ),
                        fecha_fin=timezone.make_aware(
                            datetime.combine(nueva_fecha_fin, hora_fin_orig)
                        ),
                        estado='iniciada',
                        tipo=actividad_original.tipo,
                        creador=request.user,
                        asignado_a=actividad_original.asignado_a
                    )
                    actividad_clonada.save()  # Guardar primero para obtener el ID
                    
                    # Generar detalles diarios para la actividad clonada
                    actividad_clonada.generar_detalles_diarios()
                    
                    # Clonar insumos si existen
                    for insumo_original in actividad_original.insumos.all():
                        Insumo.objects.create(
                            actividad=actividad_clonada,
                            nombre=insumo_original.nombre,
                            cantidad=insumo_original.cantidad,
                            unidad=insumo_original.unidad,
                            descripcion=insumo_original.descripcion or ''
                        )
                    
                    # Crear historial
                    crear_historial(
                        actividad_clonada,
                        'creacion',
                        f'Actividad clonada desde "{actividad_original.nombre}" (del {fecha_inicio_origen} al {fecha_fin_origen})',
                        request.user
                    )
                    
                    actividades_clonadas += 1
                    
                except Exception as e:
                    errores.append(f"Error al clonar '{actividad_original.nombre}': {str(e)}")
                    continue
            
            if actividades_clonadas > 0:
                mensaje = f'✅ Se clonaron {actividades_clonadas} actividades del {fecha_inicio_origen.strftime("%d/%m/%Y")} al {fecha_fin_origen.strftime("%d/%m/%Y")} hacia el {fecha_inicio_destino.strftime("%d/%m/%Y")} al {fecha_fin_destino.strftime("%d/%m/%Y")}'
                if errores:
                    mensaje += f'<br>⚠️ Errores: {"; ".join(errores)}'
                messages.success(request, mensaje)
            else:
                mensaje = '❌ No se pudo clonar ninguna actividad.'
                if errores:
                    mensaje += f'<br>Errores: {"; ".join(errores)}'
                messages.error(request, mensaje)
            
            return redirect('admin_calendario')
            
        except ValueError as e:
            messages.error(request, f'Error en el formato de fechas: {str(e)}')
            return redirect('admin_clonar_actividades')
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            messages.error(request, f'Error al clonar actividades: {str(e)}<br><small>{error_detail}</small>')
            return redirect('admin_clonar_actividades')
    
    # GET: mostrar formulario
    hoy = timezone.now().date()
    lunes_actual = hoy - timedelta(days=hoy.weekday())
    domingo_actual = lunes_actual + timedelta(days=6)
    
    context = {
        'perfil': perfil,
        'fecha_inicio_sugerida': lunes_actual,
        'fecha_fin_sugerida': domingo_actual,
    }
    
    return render(request, 'mantto/admin/clonar_actividades.html', context)


@login_required
def admin_crear_actividad(request):
    """Crear nueva actividad"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    if request.method == 'POST':
        form = ActividadForm(request.POST)
        if form.is_valid():
            actividad = form.save(commit=False)
            actividad.creador = request.user
            actividad.estado = 'iniciada'  # Estado inicial automático
            actividad.save()
            
            # Generar detalles diarios
            actividad.generar_detalles_diarios()
            
            crear_historial(
                actividad,
                'creacion',
                f'Actividad "{actividad.nombre}" creada con {actividad.total_dias} días',
                request.user,
                datos_nuevos={
                    'nombre': actividad.nombre,
                    'estado': actividad.estado,
                    'fecha_inicio': actividad.fecha_inicio.isoformat(),
                    'fecha_fin': actividad.fecha_fin.isoformat(),
                    'total_dias': actividad.total_dias,
                }
            )
            
            messages.success(request, f'Actividad creada exitosamente con {actividad.total_dias} días programados')
            return redirect('admin_calendario')
    else:
        form = ActividadForm()
    
    context = {
        'perfil': perfil,
        'form': form,
    }
    
    return render(request, 'mantto/admin/crear_actividad.html', context)


@login_required
def admin_editar_actividad(request, actividad_id):
    """Editar actividad existente"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    if request.method == 'POST':
        datos_anteriores = {
            'nombre': actividad.nombre,
            'descripcion': actividad.descripcion,
            'estado': actividad.estado,
            'fecha_inicio': actividad.fecha_inicio.isoformat(),
            'fecha_fin': actividad.fecha_fin.isoformat(),
            'asignado_a': actividad.asignado_a.id if actividad.asignado_a else None,
        }
        
        form = ActividadForm(request.POST, instance=actividad)
        if form.is_valid():
            # Verificar si las fechas cambiaron
            fecha_inicio_anterior = actividad.fecha_inicio.date()
            fecha_fin_anterior = actividad.fecha_fin.date()
            
            actividad = form.save()
            
            # Si las fechas cambiaron, regenerar los detalles
            if (actividad.fecha_inicio.date() != fecha_inicio_anterior or 
                actividad.fecha_fin.date() != fecha_fin_anterior):
                actividad.generar_detalles_diarios()
            
            datos_nuevos = {
                'nombre': actividad.nombre,
                'descripcion': actividad.descripcion,
                'estado': actividad.estado,
                'fecha_inicio': actividad.fecha_inicio.isoformat(),
                'fecha_fin': actividad.fecha_fin.isoformat(),
                'asignado_a': actividad.asignado_a.id if actividad.asignado_a else None,
                'total_dias': actividad.total_dias,
            }
            
            crear_historial(
                actividad,
                'actualizacion',
                f'Actividad "{actividad.nombre}" actualizada',
                request.user,
                datos_anteriores=datos_anteriores,
                datos_nuevos=datos_nuevos
            )
            
            messages.success(request, 'Actividad actualizada exitosamente')
            return redirect('admin_calendario')
    else:
        form = ActividadForm(instance=actividad)
    
    context = {
        'perfil': perfil,
        'form': form,
        'actividad': actividad,
    }
    
    return render(request, 'mantto/admin/editar_actividad.html', context)


@login_required
def admin_detalle_actividad(request, actividad_id):
    """Detalle de actividad para administrador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    seguimientos = actividad.seguimientos.all()
    insumos = actividad.insumos.all()
    historial = actividad.historial.all()[:20]
    detalles = actividad.detalles.all().order_by('fecha')
    
    context = {
        'perfil': perfil,
        'actividad': actividad,
        'seguimientos': seguimientos,
        'insumos': insumos,
        'historial': historial,
        'detalles': detalles,
    }
    
    return render(request, 'mantto/admin/detalle_actividad.html', context)


@login_required
def trabajador_dashboard(request):
    """Dashboard del trabajador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    # Actividades asignadas al trabajador
    actividades_asignadas = Actividad.objects.filter(
        Q(asignado_a=request.user) | Q(creador=request.user)
    ).order_by('-fecha_creacion')
    
    # Actividades del día
    hoy = timezone.now().date()
    actividades_hoy = Actividad.objects.filter(
        Q(asignado_a=request.user) | Q(creador=request.user),
        fecha_inicio__date__lte=hoy,
        fecha_fin__date__gte=hoy
    )
    
    # Estadísticas personales
    mis_actividades = Actividad.objects.filter(
        Q(asignado_a=request.user) | Q(creador=request.user)
    )
    en_proceso = mis_actividades.filter(estado='en_proceso').count()
    terminadas = mis_actividades.filter(estado='terminada').count()
    
    context = {
        'perfil': perfil,
        'actividades_asignadas': actividades_asignadas[:10],
        'actividades_hoy': actividades_hoy,
        'en_proceso': en_proceso,
        'terminadas': terminadas,
    }
    
    return render(request, 'mantto/trabajador/dashboard.html', context)


@login_required
def trabajador_mis_actividades(request):
    """Lista de actividades del trabajador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    actividades = Actividad.objects.filter(
        Q(asignado_a=request.user) | Q(creador=request.user)
    ).order_by('-fecha_creacion')
    
    # Filtros
    estado_filter = request.GET.get('estado', '')
    if estado_filter:
        actividades = actividades.filter(estado=estado_filter)
    
    context = {
        'perfil': perfil,
        'actividades': actividades,
        'estado_filter': estado_filter,
    }
    
    return render(request, 'mantto/trabajador/mis_actividades.html', context)


@login_required
def trabajador_detalle_actividad(request, actividad_id):
    """Detalle de actividad para trabajador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar que el trabajador tenga acceso
    if actividad.asignado_a != request.user and actividad.creador != request.user:
        messages.error(request, 'No tienes acceso a esta actividad')
        return redirect('trabajador_dashboard')
    
    seguimientos = actividad.seguimientos.all()
    insumos = actividad.insumos.all()
    detalles = actividad.detalles.all().order_by('fecha')
    
    context = {
        'perfil': perfil,
        'actividad': actividad,
        'seguimientos': seguimientos,
        'insumos': insumos,
        'detalles': detalles,
    }
    
    return render(request, 'mantto/trabajador/detalle_actividad.html', context)


@login_required
def trabajador_crear_actividad(request):
    """Crear actividad adicional (trabajador)"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = ActividadForm(request.POST)
        if form.is_valid():
            actividad = form.save(commit=False)
            actividad.creador = request.user
            actividad.asignado_a = request.user
            actividad.tipo = 'adicional'
            actividad.save()
            
            # Generar detalles diarios
            actividad.generar_detalles_diarios()
            
            crear_historial(
                actividad,
                'creacion',
                f'Tarea adicional "{actividad.nombre}" creada por trabajador con {actividad.total_dias} días',
                request.user,
                datos_nuevos={
                    'nombre': actividad.nombre,
                    'tipo': actividad.tipo,
                    'total_dias': actividad.total_dias,
                }
            )
            
            messages.success(request, f'Tarea adicional creada exitosamente con {actividad.total_dias} días programados')
            return redirect('trabajador_mis_actividades')
    else:
        form = ActividadForm()
    
    context = {
        'perfil': perfil,
        'form': form,
    }
    
    return render(request, 'mantto/trabajador/crear_actividad.html', context)


@login_required
def marcar_dia_completado(request, actividad_id, detalle_id):
    """Marcar un día de actividad como completado o pendiente"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    detalle = get_object_or_404(DetalleActividad, id=detalle_id, actividad=actividad)
    
    # Verificar permisos
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not (actividad.asignado_a == request.user or actividad.creador == request.user or 
            perfil.es_administrador):
        return JsonResponse({'error': 'No tienes permisos'}, status=403)
    
    accion = request.POST.get('accion', 'completar')  # 'completar' o 'pendiente'
    notas = request.POST.get('notas', '')
    
    try:
        if accion == 'completar':
            detalle.marcar_completado(request.user, notas)
            mensaje = f'Día {detalle.fecha.strftime("%d/%m/%Y")} marcado como completado'
        else:
            detalle.marcar_pendiente()
            mensaje = f'Día {detalle.fecha.strftime("%d/%m/%Y")} marcado como pendiente'
        
        # Actualizar el objeto actividad para obtener los nuevos valores
        actividad.refresh_from_db()
        
        # Actualizar estado automáticamente según el porcentaje de avance
        estado_anterior = actividad.estado
        if actividad.porcentaje_avance == 100:
            actividad.estado = 'terminada'
        elif actividad.porcentaje_avance > 0:
            # Solo cambiar a "en_proceso" si no está detenida
            if actividad.estado != 'detenida':
                actividad.estado = 'en_proceso'
        else:
            # Si no hay avance, volver a "iniciada" solo si no está detenida
            if actividad.estado != 'detenida':
                actividad.estado = 'iniciada'
        
        if actividad.estado != estado_anterior:
            actividad.save()
            crear_historial(
                actividad,
                'cambio_estado',
                f'Estado actualizado automáticamente a "{actividad.get_estado_display()}"',
                request.user,
                datos_anteriores={'estado': estado_anterior},
                datos_nuevos={'estado': actividad.estado}
            )
        
        crear_historial(
            actividad,
            'actualizacion',
            mensaje,
            request.user
        )
        
        return JsonResponse({
            'success': True,
            'mensaje': mensaje,
            'completado': detalle.completado,
            'factor_cumplimiento': float(detalle.factor_cumplimiento),
            'porcentaje_avance': actividad.porcentaje_avance,
            'dias_completados': actividad.dias_completados,
            'total_dias': actividad.total_dias,
            'dias_pendientes': actividad.dias_pendientes,
            'estado': actividad.estado,
            'estado_display': actividad.get_estado_display(),
        })
    except Exception as e:
        return JsonResponse({'error': f'Error al actualizar: {str(e)}'}, status=500)


@login_required
def toggle_detener_actividad(request, actividad_id):
    """Alternar el estado de la actividad entre detenida y el estado automático"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar permisos
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not (actividad.asignado_a == request.user or actividad.creador == request.user or 
            perfil.es_administrador):
        return JsonResponse({'error': 'No tienes permisos'}, status=403)
    
    try:
        estado_anterior = actividad.estado
        
        if actividad.estado == 'detenida':
            # Volver al estado automático según el porcentaje de avance
            if actividad.porcentaje_avance == 100:
                actividad.estado = 'terminada'
            elif actividad.porcentaje_avance > 0:
                actividad.estado = 'en_proceso'
            else:
                actividad.estado = 'iniciada'
            mensaje = f'Actividad reanudada. Estado: {actividad.get_estado_display()}'
        else:
            # Cambiar a detenida
            actividad.estado = 'detenida'
            mensaje = 'Actividad detenida'
        
        actividad.save()
        
        crear_historial(
            actividad,
            'cambio_estado',
            mensaje,
            request.user,
            datos_anteriores={'estado': estado_anterior},
            datos_nuevos={'estado': actividad.estado}
        )
        
        return JsonResponse({
            'success': True,
            'mensaje': mensaje,
            'estado': actividad.estado,
            'estado_display': actividad.get_estado_display(),
            'es_detenida': actividad.estado == 'detenida',
        })
    except Exception as e:
        return JsonResponse({'error': f'Error al actualizar: {str(e)}'}, status=500)


@login_required
def agregar_seguimiento(request, actividad_id):
    """Agregar seguimiento a una actividad"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar permisos
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not (actividad.asignado_a == request.user or actividad.creador == request.user or 
            perfil.es_administrador):
        return JsonResponse({'error': 'No tienes permisos'}, status=403)
    
    form = SeguimientoForm(request.POST, request.FILES, actividad=actividad)
    if form.is_valid():
        try:
            seguimiento = form.save(commit=False)
            seguimiento.actividad = actividad
            seguimiento.creado_por = request.user
            seguimiento.save()
            
            # Si se proporcionó una fecha, guardar el texto en las notas del día correspondiente
            fecha_dia = form.cleaned_data.get('fecha_dia')
            if fecha_dia:
                try:
                    detalle = DetalleActividad.objects.get(actividad=actividad, fecha=fecha_dia)
                    # Reemplazar las notas con el texto del seguimiento (registro exacto)
                    detalle.notas = seguimiento.descripcion
                    detalle.save()
                except DetalleActividad.DoesNotExist:
                    # Si no existe el detalle para esa fecha, crearlo
                    detalle = DetalleActividad.objects.create(
                        actividad=actividad,
                        fecha=fecha_dia,
                        notas=seguimiento.descripcion
                    )
            
            crear_historial(
                actividad,
                'seguimiento',
                f'Seguimiento agregado: {seguimiento.descripcion[:50]}...',
                request.user
            )
            
            return JsonResponse({
                'success': True,
                'seguimiento': {
                    'id': seguimiento.id,
                    'descripcion': seguimiento.descripcion,
                    'imagen_url': seguimiento.imagen.url if seguimiento.imagen else None,
                    'fecha': seguimiento.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
                    'creado_por': seguimiento.creado_por.get_full_name() or seguimiento.creado_por.username,
                }
            })
        except Exception as e:
            return JsonResponse({'error': f'Error al guardar: {str(e)}'}, status=500)
    
    # Si el formulario no es válido, devolver los errores
    error_messages = []
    for field, errors in form.errors.items():
        for error in errors:
            error_messages.append(f"{field}: {error}")
    
    return JsonResponse({
        'error': 'Error de validación: ' + ', '.join(error_messages),
        'details': form.errors.as_json() if hasattr(form.errors, 'as_json') else str(form.errors)
    }, status=400)


@login_required
@require_http_methods(["POST"])
def agregar_insumo(request, actividad_id):
    """Agregar insumo a una actividad"""
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar permisos
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not (actividad.asignado_a == request.user or actividad.creador == request.user or 
            perfil.es_administrador):
        return JsonResponse({'error': 'No tienes permisos'}, status=403)
    
    form = InsumoForm(request.POST)
    if form.is_valid():
        insumo = form.save(commit=False)
        insumo.actividad = actividad
        insumo.save()
        
        crear_historial(
            actividad,
            'insumo',
            f'Insumo agregado: {insumo.nombre} - {insumo.cantidad} {insumo.unidad}',
            request.user
        )
        
        return JsonResponse({
            'success': True,
            'insumo': {
                'id': insumo.id,
                'nombre': insumo.nombre,
                'cantidad': str(insumo.cantidad),
                'unidad': insumo.unidad,
            }
        })
    
    return JsonResponse({'error': 'Error al guardar insumo'}, status=400)


@login_required
def estadisticas(request):
    """Vista de estadísticas e historial"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    
    if perfil.es_administrador:
        # Estadísticas globales
        actividades = Actividad.objects.all()
        historial = HistorialActividad.objects.all()[:50]
    else:
        # Estadísticas del trabajador
        actividades = Actividad.objects.filter(
            Q(asignado_a=request.user) | Q(creador=request.user)
        )
        historial = HistorialActividad.objects.filter(
            actividad__in=actividades
        )[:50]
    
    # Calcular estadísticas basadas en detalles diarios
    total_actividades = actividades.count()
    total_dias_programados = sum(act.total_dias for act in actividades)
    total_dias_completados = sum(act.dias_completados for act in actividades)
    total_dias_pendientes = sum(act.dias_pendientes for act in actividades)
    
    porcentaje_promedio = 0
    if total_actividades > 0:
        porcentaje_promedio = sum(act.porcentaje_avance for act in actividades) / total_actividades
    
    # Actividades por estado
    actividades_por_estado = {}
    for estado, _ in Actividad.ESTADO_CHOICES:
        actividades_por_estado[estado] = actividades.filter(estado=estado).count()
    
    # Actividades completadas al 100%
    actividades_completadas = [act for act in actividades if act.porcentaje_avance == 100]
    
    # Actividades en progreso (entre 1% y 99%)
    actividades_en_progreso = [act for act in actividades if 0 < act.porcentaje_avance < 100]
    
    # Actividades sin iniciar (0%)
    actividades_sin_iniciar = [act for act in actividades if act.porcentaje_avance == 0]
    
    context = {
        'perfil': perfil,
        'actividades': actividades,
        'historial': historial,
        'total_actividades': total_actividades,
        'total_dias_programados': total_dias_programados,
        'total_dias_completados': total_dias_completados,
        'total_dias_pendientes': total_dias_pendientes,
        'porcentaje_promedio': round(porcentaje_promedio, 1),
        'actividades_por_estado': actividades_por_estado,
        'actividades_completadas': actividades_completadas,
        'actividades_en_progreso': actividades_en_progreso,
        'actividades_sin_iniciar': actividades_sin_iniciar,
    }
    
    return render(request, 'mantto/estadisticas.html', context)


# ==================== VISTAS DE BONOS (SOLO ADMIN) ====================

@login_required
def admin_asignar_bono(request, actividad_id):
    """Asignar bono fijo a una actividad"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    if request.method == 'POST':
        form = AsignarBonoForm(request.POST)
        if form.is_valid():
            actividad.bono_fijo = form.cleaned_data['bono_fijo']
            actividad.save()
            
            crear_historial(
                actividad,
                'actualizacion',
                f'Bono fijo asignado: ${actividad.bono_fijo}',
                request.user,
                datos_nuevos={'bono_fijo': str(actividad.bono_fijo)}
            )
            
            messages.success(request, f'Bono fijo de ${actividad.bono_fijo} asignado a la actividad "{actividad.nombre}"')
            return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    else:
        form = AsignarBonoForm(initial={'bono_fijo': actividad.bono_fijo or 0})
    
    context = {
        'perfil': perfil,
        'actividad': actividad,
        'form': form,
    }
    
    return render(request, 'mantto/admin/asignar_bono.html', context)


@login_required
def admin_excepcion_bono(request, actividad_id):
    """Crear o eliminar excepción de bono para una actividad"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar si ya existe excepción
    excepcion_existente = getattr(actividad, 'excepcion_bono', None)
    
    if request.method == 'POST':
        if 'eliminar' in request.POST:
            # Eliminar excepción
            if excepcion_existente:
                excepcion_existente.delete()
                messages.success(request, 'Excepción de bono eliminada')
        else:
            # Crear o actualizar excepción
            form = ExcepcionBonoForm(request.POST, instance=excepcion_existente)
            if form.is_valid():
                excepcion = form.save(commit=False)
                excepcion.actividad = actividad
                excepcion.creado_por = request.user
                excepcion.save()
                messages.success(request, 'Excepción de bono creada')
        
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    else:
        form = ExcepcionBonoForm(instance=excepcion_existente)
    
    context = {
        'perfil': perfil,
        'actividad': actividad,
        'form': form,
        'excepcion_existente': excepcion_existente,
    }
    
    return render(request, 'mantto/admin/excepcion_bono.html', context)


@login_required
def admin_generar_bono(request, actividad_id):
    """Generar bono para una actividad completada"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    actividad = get_object_or_404(Actividad, id=actividad_id)
    
    # Verificar que la actividad tenga bono fijo asignado
    if not actividad.bono_fijo or actividad.bono_fijo <= 0:
        messages.error(request, 'Esta actividad no tiene bono fijo asignado')
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    
    # Verificar que no tenga excepción
    if hasattr(actividad, 'excepcion_bono'):
        messages.error(request, 'Esta actividad tiene una excepción de bono activa')
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    
    # Verificar que no se haya generado ya un bono para esta actividad
    bono_existente = BonoGenerado.objects.filter(actividad=actividad).first()
    if bono_existente:
        messages.warning(request, f'Ya existe un bono generado para esta actividad (${bono_existente.monto})')
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    
    # Verificar que tenga trabajador asignado
    if not actividad.asignado_a:
        messages.error(request, 'Esta actividad no tiene trabajador asignado')
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    
    # Calcular bono
    factor = actividad.factor_cumplimiento_promedio
    bono_calculado = actividad.calcular_bono()
    
    if bono_calculado <= 0:
        messages.warning(request, f'El bono calculado es ${bono_calculado} (factor: {factor}). No se generará bono.')
        return redirect('admin_detalle_actividad', actividad_id=actividad.id)
    
    # Crear bono generado
    bono = BonoGenerado.objects.create(
        trabajador=actividad.asignado_a,
        actividad=actividad,
        monto=bono_calculado,
        bono_fijo_original=actividad.bono_fijo,
        factor_cumplimiento_aplicado=factor,
        notas=f'Bono generado automáticamente para actividad "{actividad.nombre}"'
    )
    
    messages.success(
        request, 
        f'Bono de ${bono.monto} generado para {actividad.asignado_a.username} (Factor: {factor}, Bono fijo: ${actividad.bono_fijo})'
    )
    
    return redirect('admin_detalle_actividad', actividad_id=actividad.id)


@login_required
def admin_bonos(request):
    """Lista de bonos generados"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    bonos = BonoGenerado.objects.all().select_related('trabajador', 'actividad')
    
    # Filtros
    trabajador_id = request.GET.get('trabajador')
    pagado = request.GET.get('pagado')
    
    if trabajador_id:
        bonos = bonos.filter(trabajador_id=trabajador_id)
    
    if pagado == 'si':
        bonos = bonos.filter(pagado=True)
    elif pagado == 'no':
        bonos = bonos.filter(pagado=False)
    
    # Estadísticas
    total_bonos = bonos.count()
    total_pendiente = bonos.filter(pagado=False).aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
    total_pagado = bonos.filter(pagado=True).aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
    
    # Trabajadores para filtro
    trabajadores = User.objects.filter(perfilusuario__tipo='trabajador')
    
    context = {
        'perfil': perfil,
        'bonos': bonos,
        'trabajadores': trabajadores,
        'total_bonos': total_bonos,
        'total_pendiente': total_pendiente,
        'total_pagado': total_pagado,
        'trabajador_filtro': int(trabajador_id) if trabajador_id else None,
        'pagado_filtro': pagado,
    }
    
    return render(request, 'mantto/admin/bonos.html', context)


@login_required
def admin_saldos_trabajadores(request):
    """Ver saldos pendientes de bonos por trabajador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    trabajadores = User.objects.filter(perfilusuario__tipo='trabajador')
    
    saldos = []
    for trabajador in trabajadores:
        bonos_pendientes = BonoGenerado.objects.filter(trabajador=trabajador, pagado=False)
        saldo_pendiente = bonos_pendientes.aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
        total_bonos = bonos_pendientes.count()
        
        bonos_pagados = BonoGenerado.objects.filter(trabajador=trabajador, pagado=True)
        total_pagado = bonos_pagados.aggregate(Sum('monto'))['monto__sum'] or Decimal('0.00')
        
        if saldo_pendiente > 0 or total_pagado > 0:
            saldos.append({
                'trabajador': trabajador,
                'saldo_pendiente': saldo_pendiente,
                'total_bonos_pendientes': total_bonos,
                'total_pagado': total_pagado,
                'bonos_pendientes': bonos_pendientes,
            })
    
    # Ordenar por saldo pendiente descendente
    saldos.sort(key=lambda x: x['saldo_pendiente'], reverse=True)
    
    context = {
        'perfil': perfil,
        'saldos': saldos,
        'total_general_pendiente': sum(s['saldo_pendiente'] for s in saldos),
    }
    
    return render(request, 'mantto/admin/saldos_trabajadores.html', context)


@login_required
def admin_registrar_pago(request, trabajador_id=None):
    """Registrar un pago a un trabajador"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    trabajador = None
    if trabajador_id:
        trabajador = get_object_or_404(User, id=trabajador_id)
        if trabajador.perfilusuario.tipo != 'trabajador':
            messages.error(request, 'El usuario seleccionado no es un trabajador')
            return redirect('admin_saldos_trabajadores')
    
    if request.method == 'POST':
        form = PagoTrabajadorForm(request.POST, trabajador=trabajador)
        if form.is_valid():
            pago = form.save(commit=False)
            pago.trabajador = form.cleaned_data['trabajador']
            pago.registrado_por = request.user
            pago.save()
            
            # Guardar bonos aplicados
            form.save_m2m()
            
            # El método save() del modelo ya marca los bonos como pagados
            messages.success(request, f'Pago de ${pago.monto} registrado exitosamente')
            return redirect('admin_saldos_trabajadores')
    else:
        form = PagoTrabajadorForm(trabajador=trabajador)
    
    context = {
        'perfil': perfil,
        'trabajador': trabajador,
        'form': form,
    }
    
    return render(request, 'mantto/admin/registrar_pago.html', context)


def registro(request):
    """Vista de registro de usuarios"""
    if request.method == 'POST':
        form = RegistroForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            perfil = PerfilUsuario.objects.create(
                user=user,
                tipo='trabajador',
                nombre_completo=form.cleaned_data.get('nombre_completo', ''),
                cargo=form.cleaned_data.get('cargo', ''),
                foto=form.cleaned_data.get('foto')
            )
            messages.success(request, 'Usuario creado exitosamente. Por favor inicia sesión.')
            return redirect('login')
    else:
        form = RegistroForm()
    
    return render(request, 'mantto/registro.html', {'form': form})


def clear_cache_view(request):
    """Vista para limpiar Service Workers y caches"""
    return render(request, 'mantto/no_sw.html')

def manifest_view(request):
    """Vista para el manifest.json de PWA"""
    manifest = {
        "name": "Mantto - Seguimiento",
        "short_name": "Mantto",
        "description": "Sistema de Seguimiento de Mantenimiento",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#2196F3",
        "icons": [
            {
                "src": "/static/mantto/images/icon-192.png",
                "sizes": "192x192",
                "type": "image/png"
            },
            {
                "src": "/static/mantto/images/icon-512.png",
                "sizes": "512x512",
                "type": "image/png"
            }
        ]
    }
    return JsonResponse(manifest, content_type='application/manifest+json')


def service_worker_view(request):
    """Service Worker para PWA - NO intercepta HTML, solo recursos estáticos"""
    sw_content = """
    const CACHE_NAME = 'mantto-v3';
    const VERSION = 'v3';
    
    // Limpiar TODOS los caches antiguos al activar
    self.addEventListener('activate', (event) => {
        event.waitUntil(
            caches.keys().then((cacheNames) => {
                return Promise.all(
                    cacheNames.map((cacheName) => {
                        if (cacheName !== CACHE_NAME) {
                            console.log('🗑️ Eliminando cache antiguo:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            }).then(() => {
                console.log('✅ Service Worker activado:', VERSION);
                return self.clients.claim();
            })
        );
    });

    self.addEventListener('install', (event) => {
        console.log('📦 Service Worker instalado:', VERSION);
        self.skipWaiting();
    });

    self.addEventListener('fetch', (event) => {
        const url = new URL(event.request.url);
        const request = event.request;
        
        // CRÍTICO: NUNCA interceptar peticiones HTML
        // Dejar que el navegador las maneje normalmente
        if (request.method === 'GET') {
            const acceptHeader = request.headers.get('accept') || '';
            if (acceptHeader.includes('text/html')) {
                // NO interceptar - dejar pasar directamente al servidor
                return;
            }
        }
        
        // Solo manejar recursos estáticos del mismo origen
        if (url.origin !== location.origin) {
            return;
        }
        
        // Ignorar recursos de otros proyectos
        const pathname = url.pathname.toLowerCase();
        if (pathname.includes('mobile-optimized') || 
            pathname.includes('mobile-bottom-nav') ||
            pathname.includes('logo1') ||
            pathname.includes('panel_definitivo') ||
            pathname.includes('taller') ||
            pathname.includes('pwa-install') ||
            pathname.includes('pull-to-refresh')) {
            // Dejar pasar sin interceptar
            return;
        }
        
        // Solo cachear recursos estáticos válidos de mantto
        if (pathname.includes('/static/mantto/') || 
            pathname.includes('/media/mantto/') ||
            pathname.includes('/media/perfiles/') ||
            pathname.includes('/media/seguimiento/')) {
            
            event.respondWith(
                caches.match(request).then((cachedResponse) => {
                    if (cachedResponse) {
                        return cachedResponse;
                    }
                    
                    return fetch(request).then((response) => {
                        // Solo cachear respuestas exitosas
                        if (response.status === 200) {
                            const responseToCache = response.clone();
                            caches.open(CACHE_NAME).then((cache) => {
                                cache.put(request, responseToCache);
                            });
                        }
                        return response;
                    });
                })
            );
        }
    });
    """
    return HttpResponse(sw_content, content_type='application/javascript')


# ==================== GESTIÓN DE USUARIOS (Solo Administradores) ====================

@login_required
def admin_usuarios(request):
    """Lista todos los usuarios - Solo administradores"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    # Excluir superusuarios de la lista
    usuarios = User.objects.filter(is_superuser=False).select_related('perfilusuario').order_by('-date_joined')
    
    context = {
        'perfil': perfil,
        'usuarios': usuarios,
    }
    
    return render(request, 'mantto/admin/usuarios.html', context)


@login_required
def admin_crear_usuario(request):
    """Crear nuevo usuario - Solo administradores"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    if request.method == 'POST':
        form = UsuarioAdminForm(request.POST, request.FILES)
        if form.is_valid():
            usuario = form.save()
            messages.success(request, f'Usuario "{usuario.username}" creado exitosamente')
            return redirect('admin_usuarios')
    else:
        form = UsuarioAdminForm()
    
    context = {
        'perfil': perfil,
        'form': form,
        'titulo': 'Crear Usuario',
    }
    
    return render(request, 'mantto/admin/form_usuario.html', context)


@login_required
def admin_editar_usuario(request, usuario_id):
    """Editar usuario existente - Solo administradores"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para acceder a esta sección')
        return redirect('trabajador_dashboard')
    
    usuario = get_object_or_404(User, id=usuario_id)
    
    # No permitir que un usuario se edite a sí mismo (por seguridad)
    if usuario.id == request.user.id:
        messages.warning(request, 'No puedes editar tu propio usuario desde aquí. Usa tu perfil.')
        return redirect('admin_usuarios')
    
    if request.method == 'POST':
        form = UsuarioAdminForm(request.POST, request.FILES, instance=usuario)
        if form.is_valid():
            usuario = form.save()
            messages.success(request, f'Usuario "{usuario.username}" actualizado exitosamente')
            return redirect('admin_usuarios')
    else:
        form = UsuarioAdminForm(instance=usuario)
    
    context = {
        'perfil': perfil,
        'form': form,
        'usuario': usuario,
        'titulo': f'Editar Usuario: {usuario.username}',
    }
    
    return render(request, 'mantto/admin/form_usuario.html', context)


@login_required
@require_http_methods(["POST"])
def admin_eliminar_usuario(request, usuario_id):
    """Eliminar usuario - Solo administradores"""
    perfil, created = PerfilUsuario.objects.get_or_create(user=request.user)
    if not perfil.es_administrador:
        messages.error(request, 'No tienes permisos para realizar esta acción')
        return redirect('trabajador_dashboard')
    
    usuario = get_object_or_404(User, id=usuario_id)
    
    # No permitir que un usuario se elimine a sí mismo
    if usuario.id == request.user.id:
        messages.error(request, 'No puedes eliminar tu propio usuario')
        return redirect('admin_usuarios')
    
    # No permitir eliminar si tiene actividades asignadas
    actividades_asignadas = Actividad.objects.filter(asignado_a=usuario).count()
    if actividades_asignadas > 0:
        messages.error(request, f'No se puede eliminar el usuario "{usuario.username}" porque tiene {actividades_asignadas} actividad(es) asignada(s)')
        return redirect('admin_usuarios')
    
    username = usuario.username
    usuario.delete()
    messages.success(request, f'Usuario "{username}" eliminado exitosamente')
    
    return redirect('admin_usuarios')
