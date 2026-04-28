// frontend/src/api/client.js
import axios from 'axios';

const api = axios.create({
    baseURL: 'http://127.0.0.1:8000/api',
    headers: {
        'Content-Type': 'application/json',
        // 1. En-têtes stricts pour interdire la mise en cache par le navigateur
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Pragma': 'no-cache',
        'Expires': '0',
    },
});

// 2. L'arme fatale : L'Intercepteur (Cache-Busting global)
// Avant que la requête ne parte, on modifie discrètement l'URL
api.interceptors.request.use((config) => {
    // On n'applique le cache-busting que sur les requêtes GET (lecture)
    if (config.method === 'get') {
        config.params = {
            ...config.params,
            // Ajoute un paramètre `_t=1714324200000` unique à chaque milliseconde.
            // L'URL étant toujours nouvelle, le cache est totalement neutralisé.
            _t: new Date().getTime(),
        };
    }
    return config;
}, (error) => {
    return Promise.reject(error);
});

export default api;