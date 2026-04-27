// src/hooks/useLogStream.js
import { useEffect } from 'react'
import { useBa7athStore } from '@/store/useBa7athStore'

export function useLogStream() {
    const addLog = useBa7athStore((state) => state.addLog)

    useEffect(() => {
        // CORRECTION : L'URL doit correspondre au préfixe du routeur backend
        const eventSource = new EventSource('http://localhost:8000/api/pipelines/stream')

        eventSource.onmessage = (event) => {
            if (event.data) {
                addLog(event.data)
            }
        }

        eventSource.onerror = () => {
            eventSource.close()
        }

        return () => eventSource.close()
    }, [addLog])
}