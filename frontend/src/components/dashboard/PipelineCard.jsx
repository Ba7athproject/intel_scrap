import React from 'react'
import { useBa7athStore } from '@/store/useBa7athStore'
import { Play, Loader2, CheckCircle2 } from 'lucide-react'

export function PipelineCard({ title, description, taskName, icon: Icon }) {
    // Récupération de l'état global du moteur
    const runPipeline = useBa7athStore((state) => state.runPipeline)
    const activeTask = useBa7athStore((state) => state.activeTask)
    const isProcessing = useBa7athStore((state) => state.isProcessing)

    // Détermine si cette carte spécifique est en train de tourner
    const isRunning = activeTask === taskName

    return (
        <div className={`p-4 rounded-lg border transition-all duration-300 ${isRunning
                ? "bg-zinc-800/80 border-emerald-500/50 shadow-[0_0_15px_rgba(16,185,129,0.1)]"
                : "bg-zinc-900/40 border-zinc-800/80 hover:bg-zinc-800/60 hover:border-zinc-700"
            }`}>
            <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-md ${isRunning ? "bg-emerald-500/20 text-emerald-400" : "bg-zinc-800 text-zinc-400"}`}>
                        <Icon size={18} />
                    </div>
                    <div>
                        <h3 className="text-sm font-bold text-zinc-200">{title}</h3>
                        <p className="text-[10px] text-zinc-500 uppercase tracking-wider">{description}</p>
                    </div>
                </div>

                <button
                    onClick={() => runPipeline(taskName)}
                    disabled={isProcessing}
                    className={`flex items-center justify-center w-8 h-8 rounded-full transition-all ${isRunning
                            ? "bg-emerald-500 text-zinc-950"
                            : isProcessing
                                ? "bg-zinc-800 text-zinc-600 cursor-not-allowed"
                                : "bg-zinc-100 text-zinc-900 hover:bg-emerald-400 hover:text-zinc-950"
                        }`}
                    title={isRunning ? "Traitement en cours..." : "Lancer l'unité"}
                >
                    {isRunning ? (
                        <Loader2 size={14} className="animate-spin" />
                    ) : (
                        <Play size={14} className="ml-0.5" />
                    )}
                </button>
            </div>

            {/* Barre de progression visuelle (Indéterminée) */}
            {isRunning && (
                <div className="mt-4 h-0.5 w-full bg-zinc-800 overflow-hidden rounded-full">
                    <div className="h-full bg-emerald-500 w-1/3 animate-pulse rounded-full"
                        style={{ animation: 'slide 1.5s infinite linear' }} />
                </div>
            )}
        </div>
    )
}