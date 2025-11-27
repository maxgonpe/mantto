from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import os


def upload_to_perfil(instance, filename):
    """Función para determinar la ruta de guardado de las fotos de perfil"""
    return f'perfiles/{instance.user.username}/{filename}'


class PerfilUsuario(models.Model):
    TIPO_CHOICES = [
        ('admin', 'Administrador'),
        ('trabajador', 'Trabajador/Supervisor'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='trabajador')
    nombre_completo = models.CharField(max_length=200, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    cargo = models.CharField(max_length=200, blank=True, null=True, verbose_name='Cargo')
    foto = models.ImageField(upload_to=upload_to_perfil, blank=True, null=True, verbose_name='Foto de Perfil')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_tipo_display()}"
    
    @property
    def es_administrador(self):
        return self.tipo == 'admin'
    
    def get_foto_url(self):
        """Retorna la URL de la foto o una imagen por defecto"""
        if self.foto:
            return self.foto.url
        return '/static/mantto/images/default-avatar.png'


class Actividad(models.Model):
    ESTADO_CHOICES = [
        ('iniciada', 'Iniciada'),
        ('en_proceso', 'En Proceso'),
        ('detenida', 'Detenida'),
        ('terminada', 'Terminada'),
    ]
    
    TIPO_CHOICES = [
        ('predeterminada', 'Tarea Predeterminada'),
        ('adicional', 'Tarea Adicional'),
    ]
    
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='iniciada')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='predeterminada')
    
    # Relaciones
    creador = models.ForeignKey(User, on_delete=models.CASCADE, related_name='actividades_creadas')
    asignado_a = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='actividades_asignadas')
    
    # Bonos
    bono_fijo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        null=True,
        blank=True,
        verbose_name='Bono Fijo',
        help_text='Monto fijo asignado para esta actividad. Se multiplicará por el factor de cumplimiento promedio.'
    )
    
    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Actividades"
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"{self.nombre} - {self.get_estado_display()}"
    
    def generar_detalles_diarios(self):
        """Genera los registros diarios para esta actividad"""
        from datetime import timedelta
        
        fecha_inicio = self.fecha_inicio.date()
        fecha_fin = self.fecha_fin.date()
        
        # Eliminar detalles existentes
        self.detalles.all().delete()
        
        # Generar un registro por cada día
        fecha_actual = fecha_inicio
        while fecha_actual <= fecha_fin:
            DetalleActividad.objects.create(
                actividad=self,
                fecha=fecha_actual
            )
            fecha_actual += timedelta(days=1)
    
    @property
    def total_dias(self):
        """Retorna el total de días de la actividad"""
        return self.detalles.count()
    
    @property
    def dias_completados(self):
        """Retorna el número de días completados"""
        return self.detalles.filter(completado=True).count()
    
    @property
    def porcentaje_avance(self):
        """Retorna el porcentaje de avance (0-100)"""
        total = self.total_dias
        if total == 0:
            return 0
        return int((self.dias_completados / total) * 100)
    
    @property
    def dias_pendientes(self):
        """Retorna el número de días pendientes"""
        return self.total_dias - self.dias_completados
    
    @property
    def factor_cumplimiento_promedio(self):
        """Calcula el factor de cumplimiento promedio de todos los detalles completados"""
        detalles_completados = self.detalles.filter(completado=True)
        if not detalles_completados.exists():
            return 0.00
        
        from django.db.models import Avg
        promedio = detalles_completados.aggregate(Avg('factor_cumplimiento'))['factor_cumplimiento__avg']
        return round(promedio or 0.00, 2)
    
    @property
    def bono_calculado(self):
        """
        Calcula el bono basado en el bono_fijo y el factor de cumplimiento promedio.
        Si el factor es 1.0, el bono es 100% del monto fijo.
        Si el factor es menor, el bono se reduce proporcionalmente.
        Si el factor es negativo, el bono puede ser 0 o negativo (según política).
        """
        if not self.bono_fijo or self.bono_fijo <= 0:
            return 0.00
        
        # Verificar si hay excepción de bono
        try:
            if hasattr(self, 'excepcion_bono') and self.excepcion_bono:
                return 0.00
        except:
            pass
        
        factor = self.factor_cumplimiento_promedio
        
        # Si no hay detalles completados, no hay bono
        if factor == 0.00:
            return 0.00
        
        # Calcular bono: bono_fijo * factor
        # Si factor es negativo, el bono puede ser 0 (política: no bonos negativos)
        bono_calculado = float(self.bono_fijo) * float(factor)
        
        # No permitir bonos negativos
        return max(0.00, round(bono_calculado, 2))
    
    def calcular_bono(self):
        """Método para compatibilidad, retorna la propiedad"""
        return self.bono_calculado


def upload_to_seguimiento(instance, filename):
    return f'seguimiento/{instance.actividad.id}/{filename}'


class DetalleActividad(models.Model):
    """Registro diario de una actividad"""
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='detalles')
    fecha = models.DateField()
    completado = models.BooleanField(default=False)
    fecha_completado = models.DateTimeField(null=True, blank=True)
    completado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='dias_completados')
    notas = models.TextField(blank=True, verbose_name='Notas del día')
    factor_cumplimiento = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=0.00,
        verbose_name='Factor de Cumplimiento',
        help_text='Factor que mide el cumplimiento del horario asignado (1.0 = perfecto, 0.0 = fuera de tiempo, negativo = muy tardío)'
    )
    
    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Detalles de Actividades"
        ordering = ['fecha']
        unique_together = ['actividad', 'fecha']  # Un solo registro por actividad y fecha
    
    def __str__(self):
        estado = "✓" if self.completado else "○"
        return f"{estado} {self.actividad.nombre} - {self.fecha.strftime('%d/%m/%Y')}"
    
    def calcular_factor_cumplimiento(self):
        """
        Calcula el factor de cumplimiento basado en la fecha/hora de completado
        vs la fecha/hora asignada de la actividad.
        
        Fórmula mejorada:
        - Si se completa en el día y hora correctos (margen 30 min): 1.0 (perfecto)
        - Si se completa el mismo día pero fuera del horario: 1.0 - (horas_retraso * 0.05), mínimo 0.5
        - Si se completa días después: 0.5 - (dias_retraso * 0.1), mínimo -2.0
        - Si se completa antes del horario: 0.95 (pequeña penalización)
        """
        if not self.completado or not self.fecha_completado:
            return 0.00
        
        from django.utils import timezone
        from datetime import datetime, timedelta
        
        # Obtener la fecha/hora esperada para este día
        # Usamos la fecha del detalle y la hora de fin de la actividad
        hora_fin_actividad = self.actividad.fecha_fin.time()
        
        # Crear datetime esperado para este día del detalle
        fecha_esperada_naive = datetime.combine(self.fecha, hora_fin_actividad)
        
        # Convertir a timezone aware usando el timezone de la actividad
        if timezone.is_aware(self.actividad.fecha_fin):
            fecha_esperada = timezone.make_aware(
                fecha_esperada_naive,
                timezone.get_current_timezone()
            )
        else:
            fecha_esperada = timezone.make_aware(fecha_esperada_naive)
        
        fecha_completado = self.fecha_completado
        
        # Asegurar que ambas fechas estén en el mismo timezone
        if timezone.is_aware(fecha_completado) and timezone.is_aware(fecha_esperada):
            # Ambas son aware, calcular diferencia directamente
            diferencia = fecha_completado - fecha_esperada
        else:
            # Convertir a aware si es necesario
            if not timezone.is_aware(fecha_completado):
                fecha_completado = timezone.make_aware(fecha_completado)
            if not timezone.is_aware(fecha_esperada):
                fecha_esperada = timezone.make_aware(fecha_esperada)
            diferencia = fecha_completado - fecha_esperada
        
        horas_diferencia = diferencia.total_seconds() / 3600
        dias_diferencia = diferencia.days
        
        # Si se completó antes del horario esperado (máximo 2 horas antes = 0.95)
        if horas_diferencia < 0:
            horas_antes = abs(horas_diferencia)
            if horas_antes <= 2:
                return 0.95  # Completado un poco antes, penalización mínima
            else:
                # Si es mucho antes, también penalizar
                return max(0.80, round(0.95 - (horas_antes - 2) * 0.02, 2))
        
        # Si se completó exactamente en el horario o muy cerca (margen de 30 minutos)
        if abs(horas_diferencia) <= 0.5:
            return 1.0
        
        # Si se completó el mismo día pero fuera del horario
        if dias_diferencia == 0:
            factor = 1.0 - (horas_diferencia * 0.05)
            return max(0.5, round(factor, 2))  # Mínimo 0.5 si es el mismo día
        
        # Si se completó días después
        if dias_diferencia > 0:
            factor = 0.5 - (dias_diferencia * 0.1)
            # Penalización adicional por horas extra en el último día
            horas_extra = horas_diferencia - (dias_diferencia * 24)
            if horas_extra > 0:
                factor -= (horas_extra * 0.05)
            return max(-2.0, round(factor, 2))  # Mínimo -2.0
        
        # Si se completó días antes (no debería pasar, pero por si acaso)
        return 0.80
    
    def marcar_completado(self, usuario, notas=''):
        """Marca este día como completado y calcula el factor de cumplimiento"""
        from django.utils import timezone
        self.completado = True
        self.fecha_completado = timezone.now()
        self.completado_por = usuario
        if notas:
            self.notas = notas
        
        # Calcular factor de cumplimiento
        self.factor_cumplimiento = self.calcular_factor_cumplimiento()
        
        self.save()
    
    def marcar_pendiente(self):
        """Marca este día como pendiente y resetea el factor"""
        self.completado = False
        self.fecha_completado = None
        self.completado_por = None
        self.factor_cumplimiento = 0.00
        self.save()


class Seguimiento(models.Model):
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='seguimientos')
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to=upload_to_seguimiento, blank=True, null=True)
    creado_por = models.ForeignKey(User, on_delete=models.CASCADE)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Seguimientos"
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Seguimiento de {self.actividad.nombre} - {self.fecha_creacion.strftime('%d/%m/%Y %H:%M')}"


class Insumo(models.Model):
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='insumos')
    nombre = models.CharField(max_length=200)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    unidad = models.CharField(max_length=50, default='unidad')
    descripcion = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Insumos"
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"{self.nombre} - {self.cantidad} {self.unidad}"


class HistorialActividad(models.Model):
    TIPO_CAMBIO_CHOICES = [
        ('creacion', 'Creación'),
        ('actualizacion', 'Actualización'),
        ('cambio_estado', 'Cambio de Estado'),
        ('asignacion', 'Asignación'),
        ('seguimiento', 'Seguimiento Agregado'),
        ('insumo', 'Insumo Agregado'),
    ]
    
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='historial')
    tipo_cambio = models.CharField(max_length=20, choices=TIPO_CAMBIO_CHOICES)
    descripcion = models.TextField()
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    fecha = models.DateTimeField(auto_now_add=True)
    datos_anteriores = models.JSONField(default=dict, blank=True)
    datos_nuevos = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name_plural = "Historial de Actividades"
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.get_tipo_cambio_display()} - {self.actividad.nombre} - {self.fecha.strftime('%d/%m/%Y %H:%M')}"


class ExcepcionBonoActividad(models.Model):
    """
    Permite excluir actividades específicas del sistema de bonos.
    Útil cuando el administrador decide que una actividad no debe generar bonos.
    """
    actividad = models.OneToOneField(
        Actividad,
        on_delete=models.CASCADE,
        related_name='excepcion_bono',
        verbose_name="Actividad"
    )
    motivo = models.TextField(
        verbose_name="Motivo de la Excepción",
        help_text="Razón por la cual esta actividad no genera bonos"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Creado por"
    )
    
    class Meta:
        verbose_name = "Excepción de Bono por Actividad"
        verbose_name_plural = "Excepciones de Bonos por Actividad"
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Excepción - {self.actividad.nombre}"


class BonoGenerado(models.Model):
    """
    Historial de bonos generados cuando se completa una actividad.
    Representa el saldo a favor del trabajador.
    """
    trabajador = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bonos_generados',
        verbose_name="Trabajador"
    )
    actividad = models.ForeignKey(
        Actividad,
        on_delete=models.CASCADE,
        related_name='bonos_generados',
        verbose_name="Actividad"
    )
    monto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Monto del Bono"
    )
    bono_fijo_original = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Bono Fijo Original"
    )
    factor_cumplimiento_aplicado = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Factor de Cumplimiento Aplicado"
    )
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    pagado = models.BooleanField(
        default=False,
        verbose_name="Pagado",
        help_text="Indica si este bono ya fue pagado"
    )
    fecha_pago = models.DateTimeField(null=True, blank=True)
    notas = models.TextField(blank=True, null=True, verbose_name="Notas")
    
    class Meta:
        verbose_name = "Bono Generado"
        verbose_name_plural = "Bonos Generados"
        ordering = ['-fecha_generacion']
        indexes = [
            models.Index(fields=['trabajador', 'pagado']),
            models.Index(fields=['fecha_generacion']),
        ]
    
    def __str__(self):
        estado = "Pagado" if self.pagado else "Pendiente"
        return f"Bono {self.trabajador.username} - {self.actividad.nombre} - ${self.monto} ({estado})"


class PagoTrabajador(models.Model):
    """
    Registro de pagos realizados a trabajadores.
    Estos pagos descuentan del saldo pendiente del trabajador.
    """
    METODOS_PAGO = [
        ('efectivo', 'Efectivo'),
        ('transferencia', 'Transferencia'),
        ('cheque', 'Cheque'),
        ('otro', 'Otro'),
    ]
    
    trabajador = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='pagos',
        verbose_name="Trabajador"
    )
    monto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Monto Pagado"
    )
    metodo_pago = models.CharField(
        max_length=20,
        choices=METODOS_PAGO,
        default='efectivo',
        verbose_name="Método de Pago"
    )
    fecha_pago = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de Pago"
    )
    bonos_aplicados = models.ManyToManyField(
        'BonoGenerado',
        related_name='pagos',
        verbose_name="Bonos Aplicados",
        help_text="Bonos que se están pagando con este pago"
    )
    notas = models.TextField(
        blank=True,
        null=True,
        verbose_name="Notas",
        help_text="Notas adicionales sobre este pago"
    )
    registrado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='pagos_registrados',
        verbose_name="Registrado por"
    )
    
    class Meta:
        verbose_name = "Pago a Trabajador"
        verbose_name_plural = "Pagos a Trabajadores"
        ordering = ['-fecha_pago']
        indexes = [
            models.Index(fields=['trabajador', 'fecha_pago']),
        ]
    
    def __str__(self):
        return f"Pago {self.trabajador.username} - ${self.monto} - {self.fecha_pago.strftime('%d/%m/%Y')}"
    
    def save(self, *args, **kwargs):
        """
        Al guardar un pago, marca los bonos aplicados como pagados.
        """
        super().save(*args, **kwargs)
        
        # Marcar bonos como pagados
        if self.pk:
            bonos = self.bonos_aplicados.all()
            for bono in bonos:
                bono.pagado = True
                bono.fecha_pago = self.fecha_pago
                bono.save()
