// Script para limpiar Service Workers y caches
(function() {
    console.log('🧹 Iniciando limpieza de Service Workers...');
    
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.getRegistrations().then(function(registrations) {
            console.log('📋 Service Workers encontrados:', registrations.length);
            for(let registration of registrations) {
                registration.unregister().then(function(success) {
                    if (success) {
                        console.log('✅ Service Worker desregistrado:', registration.scope);
                    } else {
                        console.log('❌ Error al desregistrar:', registration.scope);
                    }
                });
            }
        });
    }
    
    if ('caches' in window) {
        caches.keys().then(function(cacheNames) {
            console.log('📋 Caches encontrados:', cacheNames.length);
            return Promise.all(
                cacheNames.map(function(cacheName) {
                    console.log('🗑️ Eliminando cache:', cacheName);
                    return caches.delete(cacheName);
                })
            );
        }).then(function() {
            console.log('✅ Todos los caches eliminados');
            console.log('🔄 Recargando página en 1 segundo...');
            setTimeout(function() {
                window.location.reload(true);
            }, 1000);
        });
    } else {
        console.log('⚠️ Caches API no disponible');
        setTimeout(function() {
            window.location.reload(true);
        }, 1000);
    }
})();




