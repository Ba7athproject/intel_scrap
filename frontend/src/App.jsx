import React, { useState, useEffect } from 'react'
import DashboardMap from './components/DashboardMap'
import { PipelineCard } from './components/dashboard/PipelineCard'
import { LogsConsole } from './components/terminal/LogsConsole'
import { useLogStream } from './hooks/useLogStream'
import { useBa7athStore } from './store/useBa7athStore'
import { Activity, Database, Search, FileText, RefreshCw, Globe } from 'lucide-react'
import api from './api/client'

function App() {
    // Activation du flux de données SSE (Real-time logs)
    useLogStream()

    const [geoData, setGeoData] = useState(null)
    const { fetchStats, stats, lastUpdate } = useBa7athStore()

    useEffect(() => {
        // 1. Charger les données cartographiques depuis l'API ba7ath
        api.get('/map-data')
            .then(res => setGeoData(res.data))
            .catch(err => console.error("Erreur GeoJSON API:", err))

        // 2. Charger les statistiques initiales
        fetchStats()

        // Rafraîchissement automatique des stats toutes les 30s
        const interval = setInterval(fetchStats, 30000)
        return () => clearInterval(interval)
    }, [fetchStats])

    // Écran de chargement professionnel (Look SaaS)
    if (!geoData) return (
        <div className="h-screen w-screen flex flex-col gap-4 items-center justify-center bg-zinc-950 text-zinc-500">
            <RefreshCw className="animate-spin text-zinc-400" size={32} />
            <p className="font-medium animate-pulse tracking-widest uppercase text-[10px]">
                Initialisation du protocole ba7ath...
            </p>
        </div>
    )

    return (
        <div className="flex h-screen w-full bg-zinc-950 text-zinc-100 overflow-hidden font-sans">

            {/* --- SIDEBAR DE CONTRÔLE (ZINC/SLATE) --- */}
            <aside className="w-96 border-r border-zinc-800 bg-zinc-900/50 flex flex-col shadow-xl z-10">

                {/* Header : Identité visuelle Ba7ath */}
                <div className="p-6 border-b border-zinc-800 bg-zinc-950/20">
                    <div className="flex items-center gap-3 mb-1">
                        <Activity className="text-emerald-500" size={22} />
                        <h1 className="text-lg font-bold tracking-tighter uppercase">ba7ath Engine</h1>
                    </div>
                    <p className="text-[10px] text-zinc-500 font-mono tracking-widest uppercase">
                        OSINT & Asset Recovery Unit
                    </p>
                </div>

                {/* Section : KPIs (Données Purifiées vs Brutes) */}
                <div className="p-6 grid grid-cols-2 gap-3 border-b border-zinc-800/50">
                    <div className="bg-zinc-800/40 p-3 rounded-lg border border-zinc-700/30">
                        <p className="text-[10px] text-zinc-500 uppercase font-bold mb-1">Brut</p>
                        <p className="text-xl font-mono text-zinc-300">{stats.raw_pages || 0}</p>
                    </div>
                    <div className="bg-zinc-800/40 p-3 rounded-lg border border-emerald-900/30">
                        <p className="text-[10px] text-emerald-500/70 uppercase font-bold mb-1">Purifiés</p>
                        <p className="text-xl font-mono text-emerald-500">{stats.clean_articles || 0}</p>
                    </div>
                </div>

                {/* Section : Commandes & Terminal */}
                <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-hide">

                    <div className="space-y-4">
                        <h2 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                            Unités de traitement
                        </h2>

                        {/* --- ÉTAPE 1 : SOURCE --- */}
                        <PipelineCard
                            title="Media Source"
                            description="Identifier les rubriques actives"
                            taskName="crawl-media"
                            icon={Globe}
                        />

                        {/* --- ÉTAPE 2 : DISCOVERY --- */}
                        <PipelineCard
                            title="Discovery"
                            description="Scanner les rubriques de presse"
                            taskName="discover"
                            icon={Search}
                        />

                        {/* --- ÉTAPE 3 : CRAWLER --- */}
                        <PipelineCard
                            title="Crawler"
                            description="Extraction massive"
                            taskName="crawl-articles"
                            icon={Database}
                        />

                        {/* --- ÉTAPE 4 : DISTILLER --- */}
                        <PipelineCard
                            title="Distiller"
                            description="Scoring sémantique & IA"
                            taskName="distill"
                            icon={FileText}
                        />
                    </div>

                    {/* --- CONSOLE DE LOGS EN DIRECT --- */}
                    <div className="pt-2">
                        <h2 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-3">
                            Flux de données temps réel
                        </h2>
                        <LogsConsole />
                    </div>
                </div>

                {/* Footer Status : Santé de l'API */}
                <div className="p-4 border-t border-zinc-800 bg-zinc-950/50 text-[10px] flex justify-between items-center text-zinc-500 font-mono">
                    <div className="flex items-center gap-2">
                        <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                        <span>API CONNECTED</span>
                    </div>
                    <span>SYNC: {lastUpdate || '--:--'}</span>
                </div>
            </aside>

            {/* --- ZONE PRINCIPALE (CARTOGRAPHIE) --- */}
            <main className="flex-1 relative bg-zinc-900">
                <DashboardMap data={geoData} />

                {/* Overlay UI discret pour l'immersion */}
                <div className="absolute top-4 right-4 z-[500] pointer-events-none">
                    <div className="bg-zinc-950/80 backdrop-blur-md border border-zinc-800 p-2 px-4 rounded-full shadow-2xl">
                        <p className="text-[10px] font-mono text-zinc-400">
                            COORD_SYNC: <span className="text-zinc-100 tracking-tighter">NORTH_AFRICA_TN</span>
                        </p>
                    </div>
                </div>
            </main>
        </div>
    )
}

export default App