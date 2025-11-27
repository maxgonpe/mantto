// Sistema de Temas - Claro/Oscuro
// Versión: 1.0

(function() {
    'use strict';

    // Obtener preferencia guardada o usar tema claro por defecto
    const getStoredTheme = () => {
        const stored = localStorage.getItem('theme');
        return stored || 'light'; // Tema claro por defecto
    };

    // Guardar preferencia
    const setStoredTheme = (theme) => {
        localStorage.setItem('theme', theme);
    };

    // Aplicar tema al documento
    const applyTheme = (theme) => {
        const html = document.documentElement;
        
        if (theme === 'dark') {
            html.setAttribute('data-theme', 'dark');
        } else {
            html.removeAttribute('data-theme');
        }
        
        // Actualizar icono y texto del botón
        updateThemeButton(theme);
    };

    // Actualizar botón de tema
    const updateThemeButton = (theme) => {
        const themeIcon = document.getElementById('themeIcon');
        const themeText = document.getElementById('themeText');
        
        if (themeIcon && themeText) {
            if (theme === 'dark') {
                themeIcon.textContent = '☀️';
                themeText.textContent = 'Claro';
            } else {
                themeIcon.textContent = '🌙';
                themeText.textContent = 'Oscuro';
            }
        }
    };

    // Cambiar tema
    const toggleTheme = () => {
        const currentTheme = getStoredTheme();
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        
        applyTheme(newTheme);
        setStoredTheme(newTheme);
    };

    // Inicializar tema al cargar la página
    const initTheme = () => {
        const theme = getStoredTheme();
        applyTheme(theme);
    };

    // Agregar event listeners cuando el DOM esté listo
    document.addEventListener('DOMContentLoaded', function() {
        // Aplicar tema guardado inmediatamente (antes de que se renderice)
        initTheme();
        
        // Agregar listener al botón de tema
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', toggleTheme);
        }
        
        // Si hay múltiples botones (uno en login, otro en navbar), agregar listener a todos
        const themeToggles = document.querySelectorAll('#themeToggle, .theme-toggle');
        themeToggles.forEach(button => {
            button.addEventListener('click', toggleTheme);
        });
    });

    // Aplicar tema inmediatamente (antes de DOMContentLoaded) para evitar flash
    // Esto se ejecuta tan pronto como se carga el script
    const theme = getStoredTheme();
    if (theme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
    }

})();

