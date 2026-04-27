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
    logs: [], // Stockage des messages SSE
    isProcessing: false,
    activeTask: null,
    lastUpdate: null,

    // --- ACTIONS ---

    /**
     * Ajoute un log à la console et ne garde que les 100 derniers messages
     * pour maintenir la fluidité de l'interface Nova.
     * INCLUS : Analyseur sémantique pour synchroniser l'interface.
     */
    addLog: (message) => {
        // 1. On stocke le message
        set((state) => ({
            logs: [
                ...state.logs.slice(-100), // Garde les 100 dernières entrées
                {
                    id: Date.now() + Math.random(),
                    text: message,
                    time: new Date().toLocaleTimeString()
                }
            ]
        }))

        // 2. ÉCOUTE INTELLIGENTE DES SIGNAUX DE FIN
        // On analyse le texte reçu depuis le flux SSE de Python
        const msgUpper = message.toUpperCase();
        if (msgUpper.includes('[FIN]') || msgUpper.includes('[STOP]') || msgUpper.includes('ERREUR CRITIQUE')) {
            // La tâche est réellement terminée côté serveur
            set({ isProcessing: false, activeTask: null })

            // On attend 1 seconde que la DB finalise ses transactions, puis on met à jour les stats
            setTimeout(() => get().fetchStats(), 1000)
        }
    },

    /**
     * Vide la console de logs
     */
    clearLogs: () => set({ logs: [] }),

    /**
     * Récupère les statistiques depuis l'API FastAPI
     */
    fetchStats: async () => {
        try {
            const response = await api.get('/stats')
            set({
                stats: response.data,
                lastUpdate: new Date().toLocaleTimeString()
            })
        } catch (error) {
            console.error("Erreur lors de la récupération des stats ba7ath:", error)
        }
    },

    /**
     * Lance une unité de traitement (Crawl, Discover, Distill)
     */
    runPipeline: async (taskName) => {
        // On verrouille l'interface immédiatement
        set({ isProcessing: true, activeTask: taskName })

        // On prévient l'utilisateur dans les logs
        get().addLog(`[COMMANDE] Lancement de l'unité : ${taskName}...`)

        try {
            await api.post(`/pipeline/run/${taskName}`)
            // ATTENTION : On ne déverrouille PAS l'interface ici.
            // On laisse l'analyseur de logs (addLog) repérer le mot [FIN] pour le faire.
        } catch (error) {
            const errMsg = `Erreur sur l'unité ${taskName}`
            console.error(errMsg, error)
            get().addLog(`[ERREUR] ${errMsg}`)
            // En cas d'erreur réseau immédiate (API injoignable), on déverrouille manuellement
            set({ isProcessing: false, activeTask: null })
        }
    }
}))