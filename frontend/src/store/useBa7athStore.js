// src/store/useBa7athStore.js
import { create } from 'zustand'
import api from '@/api/client'

export const useBa7athStore = create((set, get) => ({
    // --- ÉTAT ---
    stats: {
        raw_pages: 0,
        pending_articles: 0,
        clean_articles: 0,
    },
    logs: [],
    isProcessing: false,
    activeTask: null,
    lastUpdate: null,

    // Action de secours pour forcer le déverrouillage
    stopProcessing: () => set({ isProcessing: false, activeTask: null }),

    // --- ACTIONS ---

    /**
     * Ajoute un log et analyse le contenu pour détecter la fin des tâches.
     */
    addLog: (message) => {
        // 1. Stockage avec limitation de taille (100 lignes max)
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

        // 2. ÉCOUTE INTELLIGENTE DES SIGNAUX DE TERMINAISON
        const msgUpper = message.toUpperCase();
        const isTaskFinished = [
            '[FIN]',
            '[STOP]',
            '[SUCCESS]',
            'ERREUR CRITIQUE',
            'TERMINATED'
        ].some(signal => msgUpper.includes(signal));

        if (isTaskFinished) {
            // Libération de l'interface Nova
            set({ isProcessing: false, activeTask: null })

            // Rafraîchissement des compteurs après 1s (laisse SQLite respirer)
            setTimeout(() => get().fetchStats(), 1000)
        }
    },

    clearLogs: () => set({ logs: [] }),

    /**
     * Récupère les compteurs d'investigation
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
     * Pilote les unités de traitement
     */
    runPipeline: async (taskName) => {
        // Verrouillage préventif
        set({ isProcessing: true, activeTask: taskName })
        get().addLog(`[COMMANDE] Lancement de l'unité : ${taskName}...`)

        try {
            // L'API répond 200 OK immédiatement (BackgroundTask)
            await api.post(`/pipelines/run/${taskName}`)

            // On ne déverrouille rien ici. On attend que addLog() 
            // intercepte le message [FIN] venant du flux SSE.
        } catch (error) {
            const errMsg = `Échec de l'unité ${taskName}`
            console.error(errMsg, error)
            get().addLog(`[ERREUR] ${errMsg}`)

            // Déverrouillage manuel uniquement si l'appel réseau échoue
            set({ isProcessing: false, activeTask: null })
        }
    }
}))