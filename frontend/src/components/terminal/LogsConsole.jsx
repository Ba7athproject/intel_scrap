import React, { useEffect, useRef } from 'react'
import { ScrollArea } from "@/components/ui/scroll-area"
import { Terminal, Trash2 } from "lucide-react"
import { useBa7athStore } from "@/store/useBa7athStore" // Import du store

export function LogsConsole() {
    // On récupère les logs et la fonction de nettoyage du store global
    const logs = useBa7athStore((state) => state.logs)
    const clearLogs = useBa7athStore((state) => state.clearLogs)
    const scrollRef = useRef(null)

    // Auto-scroll vers le bas à chaque nouveau log
    useEffect(() => {
        const viewport = scrollRef.current?.querySelector('[data-radix-scroll-area-viewport]');
        if (viewport) {
            viewport.scrollTop = viewport.scrollHeight;
        }
    }, [logs])

    return (
        <div className="flex flex-col h-80 bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden font-mono text-[11px] shadow-2xl">
            <div className="flex items-center justify-between px-4 py-2 bg-zinc-900/80 border-b border-zinc-800 backdrop-blur-sm">
                <div className="flex items-center gap-2 text-zinc-400">
                    <Terminal size={14} className="text-emerald-500" />
                    <span className="uppercase tracking-widest font-bold text-[9px]">Unité de Traitement Direct</span>
                </div>
                <button
                    onClick={clearLogs}
                    className="text-zinc-600 hover:text-zinc-400 transition-colors"
                    title="Effacer la console"
                >
                    <Trash2 size={13} />
                </button>
            </div>

            <ScrollArea className="flex-1 p-4" ref={scrollRef}>
                <div className="space-y-1.5">
                    {logs.length === 0 && (
                        <div className="text-zinc-700 italic">En attente de transmission...</div>
                    )}
                    {logs.map((log) => (
                        <div key={log.id} className="flex gap-2 leading-relaxed animate-in fade-in slide-in-from-left-1">
                            <span className="text-zinc-600 shrink-0">[{log.time}]</span>
                            <span className="text-zinc-300 break-all">
                                {log.text}
                            </span>
                        </div>
                    ))}
                </div>
            </ScrollArea>
        </div>
    )
}