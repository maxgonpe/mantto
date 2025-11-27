// Version: 2 - Updated API URLs
// Main JavaScript for PWA functionality

// Handle form submissions with loading states
document.addEventListener('DOMContentLoaded', function() {
    // Add loading state to buttons on form submit
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="loading"></span> Guardando...';
            }
        });
    });

    // Handle image preview
    const imageInputs = document.querySelectorAll('input[type="file"][accept*="image"]');
    imageInputs.forEach(input => {
        input.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    // Create preview
                    let preview = input.parentElement.querySelector('.image-preview');
                    if (!preview) {
                        preview = document.createElement('div');
                        preview.className = 'image-preview';
                        input.parentElement.appendChild(preview);
                    }
                    preview.innerHTML = `<img src="${e.target.result}" alt="Preview" style="max-width: 200px; border-radius: 8px; margin-top: 10px;">`;
                };
                reader.readAsDataURL(file);
            }
        });
    });

    // Handle camera capture on mobile
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const cameraInputs = document.querySelectorAll('input[type="file"][capture]');
        cameraInputs.forEach(input => {
            input.addEventListener('click', function() {
                // Mobile devices will automatically open camera
                console.log('Camera capture enabled');
            });
        });
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
});

// Add slideOut animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Handle AJAX form submissions for seguimiento and insumos
function agregarSeguimiento(actividadId) {
    const form = document.getElementById('seguimiento-form');
    const formData = new FormData(form);
    
    // Obtener el CSRF token del formulario o de la cookie
    const csrftoken = form.querySelector('[name=csrfmiddlewaretoken]')?.value || getCookie('csrftoken');
    
    if (!csrftoken) {
        alert('Error: No se pudo obtener el token CSRF. Por favor, recarga la página.');
        return;
    }
    
    // Mostrar loading
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = 'Guardando...';
    
    fetch(`/api/actividad/${actividadId}/seguimiento/`, {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': csrftoken
        },
        credentials: 'same-origin'
    })
    .then(response => {
        // Intentar parsear la respuesta como JSON
        return response.json().then(data => {
            if (!response.ok) {
                throw new Error(data.error || data.details || `Error HTTP: ${response.status}`);
            }
            return data;
        }).catch(err => {
            // Si no es JSON, devolver el error
            if (!response.ok) {
                throw new Error(`Error HTTP: ${response.status} - ${response.statusText}`);
            }
            throw err;
        });
    })
    .then(data => {
        if (data.success) {
            // Reload page or update UI
            location.reload();
        } else {
            alert('Error: ' + (data.error || 'Error desconocido'));
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        }
    })
    .catch(error => {
        console.error('Error completo:', error);
        alert('Error al guardar seguimiento: ' + error.message);
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
    });
}

function agregarInsumo(actividadId) {
    const form = document.getElementById('insumo-form');
    const formData = new FormData(form);
    
    fetch(`/api/actividad/${actividadId}/insumo/`, {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': getCookie('csrftoken')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        } else {
            alert('Error: ' + data.error);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Error al guardar insumo');
    });
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

