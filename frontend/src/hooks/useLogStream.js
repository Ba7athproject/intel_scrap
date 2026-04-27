// src/hooks/useLogStream.js
import { useEffect } from 'react'
import { useBa7athStore } from '@/store/useBa7athStore'

export function useLogStream() {
    const addLog = useBa7athStore((state) => state.addLog)
    const stopProcessing = useBa7athStore((state) => state.stopProcessing) // On récupère l'action

    useEffect(() => {
        const eventSource = new EventSource('http://localhost:8000/api/pipelines/stream')

        eventSource.onmessage = (event) => {
            if (event.data) {
                // SI ON REÇOIT LE SIGNAL DE FIN
                if (event.data === "___FIN_PROCESSUS___") {
                    stopProcessing() // On débloque l'UI
                } else {
                    addLog(event.data) // Sinon, on affiche le log normalement
                }
            }
        }

        eventSource.onerror = () => {
            eventSource.close()
            stopProcessing() // Sécurité : on libère l'UI si la connexion crash
        }

        return () => eventSource.close()
    }, [addLog, stopProcessing])
}