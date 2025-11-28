from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Actividad, Seguimiento, Insumo, PerfilUsuario, ExcepcionBonoActividad, BonoGenerado, PagoTrabajador


class RegistroForm(UserCreationForm):
    nombre_completo = forms.CharField(max_length=200, required=False, label='Nombre Completo')
    email = forms.EmailField(required=True, label='Correo Electrónico')
    cargo = forms.CharField(max_length=200, required=False, label='Cargo', help_text='Cargo o puesto de trabajo (opcional)')
    foto = forms.ImageField(
        required=False, 
        label='Foto de Perfil', 
        help_text='Sube una foto para tu perfil (opcional)',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'})
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'nombre_completo', 'cargo', 'password1', 'password2')


class ActividadForm(forms.ModelForm):
    fecha_inicio = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        label='Fecha y Hora de Inicio'
    )
    fecha_fin = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        label='Fecha y Hora de Fin'
    )
    
    class Meta:
        model = Actividad
        fields = ['nombre', 'descripcion', 'fecha_inicio', 'fecha_fin', 'estado', 'asignado_a', 'bono_fijo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'asignado_a': forms.Select(attrs={'class': 'form-control'}),
            'bono_fijo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }
        labels = {
            'nombre': 'Nombre de la Actividad',
            'descripcion': 'Descripción',
            'estado': 'Estado',
            'asignado_a': 'Asignar a',
            'bono_fijo': 'Bono Fijo ($)',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrar solo trabajadores para asignación
        trabajadores = User.objects.filter(perfilusuario__tipo='trabajador')
        self.fields['asignado_a'].queryset = trabajadores
        self.fields['asignado_a'].required = False


class SeguimientoForm(forms.ModelForm):
    fecha_dia = forms.DateField(
        required=False,
        label='Asociar a día específico',
        help_text='Selecciona un día para guardar este seguimiento en las notas de ese día (opcional)',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    class Meta:
        model = Seguimiento
        fields = ['descripcion', 'imagen']
        widgets = {
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe el avance o situación...'}),
            'imagen': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*', 'capture': 'environment'}),
        }
        labels = {
            'descripcion': 'Descripción del Seguimiento',
            'imagen': 'Imagen (opcional)',
        }
    
    def __init__(self, *args, actividad=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Asegurar que la descripción sea requerida
        self.fields['descripcion'].required = True
        # La imagen es opcional
        self.fields['imagen'].required = False
        
        # Si se proporciona una actividad, podemos limitar las fechas disponibles
        if actividad:
            self.actividad = actividad


class InsumoForm(forms.ModelForm):
    class Meta:
        model = Insumo
        fields = ['nombre', 'cantidad', 'unidad', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Pintura, Herramientas, etc.'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'unidad': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: litros, unidades, kg'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Descripción adicional (opcional)'}),
        }
        labels = {
            'nombre': 'Nombre del Insumo',
            'cantidad': 'Cantidad',
            'unidad': 'Unidad',
            'descripcion': 'Descripción',
        }


class AsignarBonoForm(forms.Form):
    """Formulario para asignar bono fijo a una actividad"""
    bono_fijo = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        label='Bono Fijo ($)',
        help_text='Monto fijo que se multiplicará por el factor de cumplimiento promedio',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'})
    )


class ExcepcionBonoForm(forms.ModelForm):
    """Formulario para crear excepción de bono"""
    class Meta:
        model = ExcepcionBonoActividad
        fields = ['motivo']
        widgets = {
            'motivo': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Explica por qué esta actividad no debe generar bonos...'}),
        }
        labels = {
            'motivo': 'Motivo de la Excepción',
        }


class PagoTrabajadorForm(forms.ModelForm):
    """Formulario para registrar un pago a un trabajador"""
    trabajador = forms.ModelChoiceField(
        queryset=User.objects.filter(perfilusuario__tipo='trabajador'),
        label='Trabajador',
        widget=forms.Select(attrs={'class': 'form-control'}),
        required=True
    )
    
    class Meta:
        model = PagoTrabajador
        fields = ['trabajador', 'monto', 'metodo_pago', 'fecha_pago', 'notas', 'bonos_aplicados']
        widgets = {
            'monto': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-control'}),
            'fecha_pago': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'notas': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'bonos_aplicados': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'monto': 'Monto Pagado ($)',
            'metodo_pago': 'Método de Pago',
            'fecha_pago': 'Fecha de Pago',
            'notas': 'Notas',
            'bonos_aplicados': 'Bonos a Pagar',
        }
    
    def __init__(self, *args, trabajador=None, **kwargs):
        super().__init__(*args, **kwargs)
        if trabajador:
            # Establecer trabajador inicial
            self.fields['trabajador'].initial = trabajador
            self.fields['trabajador'].widget = forms.HiddenInput()
            # Filtrar solo bonos pendientes del trabajador
            self.fields['bonos_aplicados'].queryset = BonoGenerado.objects.filter(
                trabajador=trabajador,
                pagado=False
            )
        else:
            # Si no hay trabajador específico, mostrar todos los bonos pendientes
            self.fields['bonos_aplicados'].queryset = BonoGenerado.objects.filter(pagado=False)
        
        # Hacer que bonos_aplicados sea opcional pero mostrar todos los disponibles
        self.fields['bonos_aplicados'].required = False


class UsuarioAdminForm(forms.ModelForm):
    """Formulario para crear/editar usuarios desde el panel de administración"""
    password1 = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
        help_text='Dejar en blanco si no deseas cambiar la contraseña'
    )
    password2 = forms.CharField(
        label='Confirmar Contraseña',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False
    )
    nombre_completo = forms.CharField(
        max_length=200,
        required=False,
        label='Nombre Completo',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    telefono = forms.CharField(
        max_length=20,
        required=False,
        label='Teléfono',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    cargo = forms.CharField(
        max_length=200,
        required=False,
        label='Cargo',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    tipo = forms.ChoiceField(
        choices=PerfilUsuario.TIPO_CHOICES,
        label='Tipo de Usuario',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    foto = forms.ImageField(
        required=False,
        label='Foto de Perfil',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'})
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'is_active')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'username': 'Nombre de Usuario',
            'email': 'Correo Electrónico',
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'is_active': 'Usuario Activo',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            # Si es edición, cargar datos del perfil
            try:
                perfil = self.instance.perfilusuario
                self.fields['nombre_completo'].initial = perfil.nombre_completo
                self.fields['telefono'].initial = perfil.telefono
                self.fields['cargo'].initial = perfil.cargo
                self.fields['tipo'].initial = perfil.tipo
            except PerfilUsuario.DoesNotExist:
                pass
        else:
            # Si es creación, establecer valores por defecto
            self.fields['password1'].required = True
            self.fields['password2'].required = True
            self.fields['tipo'].initial = 'trabajador'
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        # Si es nuevo usuario, las contraseñas son requeridas
        if not self.instance.pk:
            if not password1 or not password2:
                raise forms.ValidationError('Las contraseñas son requeridas para nuevos usuarios')
            if password1 != password2:
                raise forms.ValidationError('Las contraseñas no coinciden')
        else:
            # Si es edición, solo validar si se proporcionó una contraseña
            if password1 or password2:
                if password1 != password2:
                    raise forms.ValidationError('Las contraseñas no coinciden')
        
        return cleaned_data
    
    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Si se proporcionó una contraseña, establecerla
        password = self.cleaned_data.get('password1')
        if password:
            user.set_password(password)
        
        if commit:
            user.save()
            
            # Crear o actualizar perfil
            perfil, created = PerfilUsuario.objects.get_or_create(user=user)
            perfil.nombre_completo = self.cleaned_data.get('nombre_completo', '')
            perfil.telefono = self.cleaned_data.get('telefono', '')
            perfil.cargo = self.cleaned_data.get('cargo', '')
            perfil.tipo = self.cleaned_data.get('tipo', 'trabajador')
            
            # Guardar foto si se proporcionó
            foto = self.cleaned_data.get('foto')
            if foto:
                perfil.foto = foto
            
            perfil.save()
        
        return user

