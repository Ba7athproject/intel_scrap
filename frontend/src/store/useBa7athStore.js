// src/store/useBa7athStore.js
import { create } from 'zustand'
import api from '@/api/client'

export const useBa7athStore = create((set, get) => ({
    // --- ÉTAT INITIAL ---
    stats: {
        raw_pages: 0,
        pending_articles: 0,
        clean_articles: 0,
    },
    logs: [],
    filterConfig: {}, // Stockage de la configuration dynamique des tags
    isProcessing: false,
    activeTask: null,
    lastUpdate: null,

    // Action de secours pour forcer le déverrouillage manuel de l'UI
    stopProcessing: () => set({ isProcessing: false, activeTask: null }),

    // --- ACTIONS ---

    /**
     * Ajoute un log et analyse les messages SSE pour piloter l'interface.
     * Déclenche la mise à jour de la carte si un signal de fin est détecté.
     */
    addLog: (message) => {
        // 1. Mise à jour de la console (Buffer de 100 messages max)
        set((state) => ({
            logs: [
                ...state.logs.slice(-100),
                {
                    id: Date.now() + Math.random(),
                    text: message,
                    time: new Date().toLocaleTimeString()
                }
            ]
        }))

        // 2. ANALYSE SÉMANTIQUE DES SIGNAUX DE FIN
        const msgUpper = message.toUpperCase();
        const isTaskFinished = [
            '[FIN]',
            '[STOP]',
            '[SUCCESS]',
            'ERREUR CRITIQUE',
            'TERMINATED',
            '___PIPELINE_END___'
        ].some(signal => msgUpper.includes(signal));

        if (isTaskFinished) {
            // Déverrouillage des boutons du Dashboard
            set({ isProcessing: false, activeTask: null })

            // Rafraîchissement des données après un délai de sécurité (écriture disque)
            setTimeout(() => {
                // Mise à jour des compteurs (KPIs)
                get().fetchStats();

                // DÉCLENCHEUR DE LA CARTE : Signal intercepté par App.jsx
                console.log("📢 Ba7ath Engine : Signal de rafraîchissement cartographique...");
                window.dispatchEvent(new CustomEvent('ba7ath-map-refresh'));
            }, 1500);
        }
    },

    /**
     * Nettoyage de la console de logs
     */
    clearLogs: () => set({ logs: [] }),

    /**
     * Récupère les statistiques de la base de données via FastAPI
     */
    fetchStats: async () => {
        try {
            const response = await api.get('/stats')
            set({
                stats: response.data,
                lastUpdate: new Date().toLocaleTimeString()
            })
        } catch (error) {
            console.error("Erreur stats ba7ath:", error)
        }
    },

    /**
     * GESTION DES FILTRES : Récupère la config JSON du serveur
     */
    fetchFilterConfig: async () => {
        try {
            const response = await api.get('/config/filters')
            set({ filterConfig: response.data })
        } catch (error) {
            console.error("Erreur chargement config filtres:", error)
        }
    },

    /**
     * GESTION DES FILTRES : Sauvegarde la config et rafraîchit l'UI
     */
    updateFilterConfig: async (newConfig) => {
        try {
            await api.post('/config/filters', newConfig)
            set({ filterConfig: newConfig })

            // On force un rafraîchissement global pour appliquer les nouvelles couleurs/labels
            window.dispatchEvent(new CustomEvent('ba7ath-map-refresh'))
            console.log("✅ Configuration des filtres synchronisée.")
        } catch (error) {
            console.error("Erreur sauvegarde config filtres:", error)
        }
    },

    /**
     * Lance une unité de traitement et verrouille l'interface
     */
    runPipeline: async (taskName) => {
        // Verrouillage immédiat pour éviter les lancements multiples
        set({ isProcessing: true, activeTask: taskName })
        get().addLog(`[COMMANDE] Lancement de l'unité : ${taskName}...`)

        try {
            // Appel à l'API (FastAPI traite cela en BackgroundTask)
            await api.post(`/pipelines/run/${taskName}`)

            // On ne déverrouille rien ici. 
            // On attend que le flux SSE envoie [FIN] pour que addLog() libère l'UI.
        } catch (error) {
            const errMsg = `Échec de l'unité ${taskName}`
            console.error(errMsg, error)
            get().addLog(`[ERREUR] ${errMsg}`)

            // En cas d'erreur réseau (API injoignable), on libère l'interface
            set({ isProcessing: false, activeTask: null })
        }
    }
}))