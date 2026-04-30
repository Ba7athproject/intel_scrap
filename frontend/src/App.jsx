import React, { useState, useEffect, useCallback } from 'react'
import DashboardMap from './components/features/map/DashboardMap'
import { PipelineCard } from './components/dashboard/PipelineCard'
import { LogsConsole } from './components/terminal/LogsConsole'
import { FilterSettingsModal } from './components/dashboard/FilterSettingsModal'
import PurifiedArticlesList from './components/dashboard/PurifiedArticlesList' // Nouvel import
import { useLogStream } from './hooks/useLogStream'
import { useBa7athStore } from './store/useBa7athStore'
import { Activity, Database, Search, FileText, RefreshCw, Globe, Settings, Map as MapIcon } from 'lucide-react'
import api from './api/client'

function App() {
    useLogStream()

    const [geoData, setGeoData] = useState(null)
    const [isSettingsOpen, setIsSettingsOpen] = useState(false)
    // --- NOUVEAU : État pour gérer la vue active (carte ou base de données) ---
    const [viewMode, setViewMode] = useState('map') // 'map' | 'database'

    const {
        fetchStats,
        stats,
        lastUpdate,
        fetchFilterConfig,
        filterConfig,
        updateFilterConfig
    } = useBa7athStore()

    // --- FONCTION DE CHARGEMENT DE LA CARTE ---
    const fetchMapData = useCallback(async () => {
        try {
            console.log("🔄 Ba7ath Engine : Requête de la nouvelle carte envoyée...");
            const res = await api.get(`/map-data?t=${Date.now()}`)
            console.log(`✅ Ba7ath Engine : Données reçues du serveur -> ${res.data?.features?.length || 0} points`);
            setGeoData(res.data)
        } catch (err) {
            console.error("❌ Erreur GeoJSON API:", err)
        }
    }, [])

    // --- GESTION DE LA CONFIGURATION DES FILTRES ---
    const handleSaveConfig = async (newConfig) => {
        await updateFilterConfig(newConfig)
        setIsSettingsOpen(false)
    }

    useEffect(() => {
        // Chargements initiaux
        fetchMapData()
        fetchStats()
        fetchFilterConfig()

        // ÉCOUTEUR DE SIGNAL : Refresh de la carte
        window.addEventListener('ba7ath-map-refresh', fetchMapData)

        // Rafraîchissement auto des compteurs (30s)
        const interval = setInterval(fetchStats, 30000)

        return () => {
            clearInterval(interval)
            window.removeEventListener('ba7ath-map-refresh', fetchMapData)
        }
    }, [fetchStats, fetchMapData, fetchFilterConfig])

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

            {/* --- MODAL DE CONFIGURATION --- */}
            {isSettingsOpen && (
                <FilterSettingsModal
                    config={filterConfig}
                    onSave={handleSaveConfig}
                    onClose={() => setIsSettingsOpen(false)}
                />
            )}

            <aside className="w-96 border-r border-zinc-800 bg-zinc-900/50 flex flex-col shadow-xl z-10">
                <div className="p-6 border-b border-zinc-800 bg-zinc-950/20">
                    <div className="flex items-center justify-between mb-1">
                        <div className="flex items-center gap-3">
                            <Activity className="text-emerald-500" size={22} />
                            <h1 className="text-lg font-bold tracking-tighter uppercase">ba7ath Engine</h1>
                        </div>

                        <div className="flex items-center gap-2">
                            {/* BOUTON DE CONFIGURATION DES FILTRES */}
                            <button
                                onClick={() => setIsSettingsOpen(true)}
                                className="p-1.5 bg-zinc-900 hover:bg-zinc-800 text-zinc-500 hover:text-emerald-500 rounded-md transition-all border border-zinc-800"
                                title="Gérer les filtres"
                            >
                                <Settings size={13} />
                            </button>

                            {/* BOUTON DE DIAGNOSTIC MANUEL */}
                            <button
                                onClick={fetchMapData}
                                className="p-1.5 bg-zinc-800 hover:bg-emerald-500 text-zinc-400 hover:text-zinc-950 rounded-md transition-all border border-zinc-700 hover:border-emerald-500"
                                title="Forcer la récupération API"
                            >
                                <RefreshCw size={13} />
                            </button>
                        </div>
                    </div>
                    <p className="text-[10px] text-zinc-500 font-mono tracking-widest uppercase text-right mt-2">
                        OSINT & Asset Recovery Unit
                    </p>
                </div>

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

                <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-hide">
                    <div className="space-y-4">
                        <h2 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                            Unités de traitement
                        </h2>

                        <PipelineCard title="Media Source" description="Identifier les rubriques actives" taskName="crawl-media" icon={Globe} />
                        <PipelineCard title="Discovery" description="Scanner les rubriques de presse" taskName="discover" icon={Search} />
                        <PipelineCard title="Crawler" description="Extraction massive" taskName="crawl-articles" icon={Database} />
                        <PipelineCard title="Distiller" description="Scoring sémantique & IA" taskName="distill" icon={FileText} />
                    </div>

                    <div className="pt-2">
                        <h2 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-3">
                            Flux de données temps réel
                        </h2>
                        <LogsConsole />
                    </div>
                </div>

                <div className="p-4 border-t border-zinc-800 bg-zinc-950/50 text-[10px] flex justify-between items-center text-zinc-500 font-mono">
                    <div className="flex items-center gap-2">
                        <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                        <span>API CONNECTED</span>
                    </div>
                    <span>SYNC: {lastUpdate || '--:--'}</span>
                </div>
            </aside>

            <main className="flex-1 relative bg-zinc-900 flex flex-col">

                {/* --- NAVIGATION FLOTTANTE (Map vs Data) --- */}
                <div className="absolute top-4 left-1/2 -translate-x-1/2 z-[500]">
                    <div className="flex bg-zinc-950/80 backdrop-blur-md border border-zinc-800 rounded-lg p-1 shadow-2xl">
                        <button
                            onClick={() => setViewMode('map')}
                            className={`px-4 py-1.5 rounded-md text-xs font-bold uppercase tracking-wider flex items-center gap-2 transition-colors ${viewMode === 'map' ? 'bg-zinc-800 text-emerald-500' : 'text-zinc-500 hover:text-zinc-300'}`}
                        >
                            <MapIcon size={14} /> Carte Spatiale
                        </button>
                        <button
                            onClick={() => setViewMode('database')}
                            className={`px-4 py-1.5 rounded-md text-xs font-bold uppercase tracking-wider flex items-center gap-2 transition-colors ${viewMode === 'database' ? 'bg-zinc-800 text-emerald-500' : 'text-zinc-500 hover:text-zinc-300'}`}
                        >
                            <Database size={14} /> Base OSINT
                        </button>
                    </div>
                </div>

                {/* --- AFFICHAGE CONDITIONNEL --- */}
                {viewMode === 'map' ? (
                    <>
                        <DashboardMap data={geoData} config={filterConfig} />
                        <div className="absolute top-4 right-4 z-[400] pointer-events-none">
                            <div className="bg-zinc-950/80 backdrop-blur-md border border-zinc-800 p-2 px-4 rounded-full shadow-2xl">
                                <p className="text-[10px] font-mono text-zinc-400">
                                    COORD_SYNC: <span className="text-zinc-100 tracking-tighter">NORTH_AFRICA_TN</span>
                                </p>
                            </div>
                        </div>
                    </>
                ) : (
                    <div className="flex-1 overflow-hidden p-6 pt-20 bg-zinc-900">
                        <PurifiedArticlesList />
                    </div>
                )}
            </main>
        </div>
    )
}

export default App;