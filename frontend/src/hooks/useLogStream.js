// src/hooks/useLogStream.js
import { useEffect } from 'react'
import { useBa7athStore } from '@/store/useBa7athStore' // Assure-toi que le chemin d'import est correct

export function useLogStream() {
    const addLog = useBa7athStore((state) => state.addLog)
    const stopProcessing = useBa7athStore((state) => state.stopProcessing)

    useEffect(() => {
        // CORRECTION 1 : On aligne strictement le domaine sur celui du serveur (127.0.0.1)
        const eventSource = new EventSource('http://127.0.0.1:8000/api/pipelines/stream')

        // Ajout d'un log pour confirmer la connexion côté navigateur
        eventSource.onopen = () => {
            console.log("✅ Ba7ath API : Canal de télémesure SSE ouvert.");
        }

        eventSource.onmessage = (event) => {
            if (event.data) {
                // CORRECTION 2 : On écoute le signal exact émis par pipelines.py
                if (event.data === "___PIPELINE_END___") {
                    stopProcessing() // On libère les boutons de l'UI
                } else if (event.data !== "ba7ath-heartbeat") {
                    // On évite d'afficher le signal de maintien de connexion (s'il existe)
                    addLog(event.data)
                }
            }
        }

        eventSource.onerror = (err) => {
            console.error("⚠️ Ba7ath API : Interruption du flux SSE.", err)
            // CORRECTION 3 : On ne ferme plus brutalement (on retire eventSource.close())
            // On laisse le navigateur gérer les tentatives de reconnexion automatique.
            stopProcessing() // Par sécurité, on déverrouille l'UI en cas de coupure
        }

        // Nettoyage propre au démontage du composant
        return () => {
            console.log("🔌 Ba7ath API : Fermeture du canal SSE.");
            eventSource.close()
        }
    }, [addLog, stopProcessing])
}