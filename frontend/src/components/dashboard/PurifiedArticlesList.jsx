import React, { useState, useEffect, useMemo } from 'react';
import { Search, Filter, ExternalLink, Database, AlertCircle } from 'lucide-react';

export default function PurifiedArticlesList() {
    const [articles, setArticles] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // --- NOUVEAUX ÉTATS POUR LES FILTRES ---
    const [searchQuery, setSearchQuery] = useState("");
    const [selectedSource, setSelectedSource] = useState("all");

    useEffect(() => {
        fetch('http://127.0.0.1:8000/api/dossiers/purified')
            .then(res => {
                if (!res.ok) throw new Error('Erreur de connexion au serveur API');
                return res.json();
            })
            .then(data => {
                setArticles(data.articles || []);
                setLoading(false);
            })
            .catch(err => {
                console.error("Erreur API:", err);
                setError(err.message);
                setLoading(false);
            });
    }, []);

    // --- LOGIQUE DE FILTRAGE (Moteur de recherche & Catégories) ---
    // 1. Extraire la liste unique des médias pour le menu déroulant
    const uniqueSources = useMemo(() => {
        const sources = articles.map(art => art.source);
        return [...new Set(sources)].filter(Boolean); // Retire les valeurs nulles
    }, [articles]);

    // 2. Filtrer les articles affichés en temps réel
    const filteredArticles = useMemo(() => {
        return articles.filter(art => {
            // Recherche par mot-clé (dans le titre ou l'URL)
            const matchesSearch =
                (art.title && art.title.toLowerCase().includes(searchQuery.toLowerCase())) ||
                (art.url && art.url.toLowerCase().includes(searchQuery.toLowerCase()));

            // Filtrage par source
            const matchesSource = selectedSource === "all" || art.source === selectedSource;

            return matchesSearch && matchesSource;
        });
    }, [articles, searchQuery, selectedSource]);

    // --- RENDUS DE CHARGEMENT ET ERREUR ---
    if (loading) {
        return (
            <div className="flex flex-col items-center justify-center h-full min-h-[400px] border border-zinc-800 rounded-lg bg-zinc-900/50">
                <div className="h-8 w-8 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin mb-4"></div>
                <p className="text-zinc-500 font-mono text-sm tracking-widest uppercase animate-pulse">Extraction des archives...</p>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-6 bg-red-950/30 border border-red-900/50 rounded-lg w-full text-red-500 flex items-center gap-3">
                <AlertCircle size={20} />
                <span className="font-mono text-sm">Échec de la connexion : {error}</span>
            </div>
        );
    }

    return (
        <div className="bg-zinc-900 border border-zinc-800 shadow-2xl rounded-lg w-full h-full flex flex-col overflow-hidden">

            {/* HEADER & CONTROLES */}
            <div className="p-4 border-b border-zinc-800 bg-zinc-950/50 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                <h2 className="text-lg font-bold text-zinc-100 flex items-center gap-2 tracking-tight">
                    <Database className="text-emerald-500" size={18} />
                    Base OSINT
                    <span className="text-zinc-500 font-normal text-sm ml-2">
                        ({filteredArticles.length} résultats)
                    </span>
                </h2>

                <div className="flex flex-col sm:flex-row items-center gap-3 w-full md:w-auto">
                    {/* BARRE DE RECHERCHE */}
                    <div className="relative w-full sm:w-64">
                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                            <Search size={14} className="text-zinc-500" />
                        </div>
                        <input
                            type="text"
                            placeholder="Rechercher un dossier..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            className="w-full pl-9 pr-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded-md text-sm text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all"
                        />
                    </div>

                    {/* SÉLECTEUR DE MÉDIA (CATÉGORIES) */}
                    <div className="relative w-full sm:w-48">
                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                            <Filter size={14} className="text-zinc-500" />
                        </div>
                        <select
                            value={selectedSource}
                            onChange={(e) => setSelectedSource(e.target.value)}
                            className="w-full pl-9 pr-8 py-1.5 bg-zinc-950 border border-zinc-800 rounded-md text-sm text-zinc-200 focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 appearance-none capitalize transition-all"
                        >
                            <option value="all">Toutes les sources</option>
                            {uniqueSources.map(source => (
                                <option key={source} value={source}>{source}</option>
                            ))}
                        </select>
                    </div>
                </div>
            </div>

            {/* TABLE DES DONNÉES */}
            <div className="flex-1 overflow-y-auto scrollbar-hide">
                <table className="min-w-full divide-y divide-zinc-800">
                    <thead className="bg-zinc-950/80 sticky top-0 z-10 backdrop-blur-sm">
                        <tr>
                            <th className="px-4 py-3 text-left text-xs font-bold text-zinc-500 uppercase tracking-wider w-24">Score</th>
                            <th className="px-4 py-3 text-left text-xs font-bold text-zinc-500 uppercase tracking-wider w-28">Date</th>
                            <th className="px-4 py-3 text-left text-xs font-bold text-zinc-500 uppercase tracking-wider w-32">Média</th>
                            <th className="px-4 py-3 text-left text-xs font-bold text-zinc-500 uppercase tracking-wider">Titre</th>
                            <th className="px-4 py-3 text-right text-xs font-bold text-zinc-500 uppercase tracking-wider w-32">Action</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-800/50 bg-zinc-900/50">
                        {filteredArticles.length === 0 ? (
                            <tr>
                                <td colSpan="5" className="px-6 py-12 text-center text-zinc-500 font-mono text-sm">
                                    <Search size={24} className="mx-auto mb-3 text-zinc-700 opacity-50" />
                                    Aucun dossier ne correspond à ces critères.
                                </td>
                            </tr>
                        ) : (
                            filteredArticles.map((art) => (
                                <tr key={art.id} className="hover:bg-zinc-800/50 transition-colors group">
                                    <td className="px-4 py-3 whitespace-nowrap">
                                        <span className="px-2 py-0.5 inline-flex text-[11px] font-bold rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                            {art.score} pts
                                        </span>
                                    </td>
                                    <td className="px-4 py-3 whitespace-nowrap text-xs font-mono text-zinc-500">
                                        {art.date}
                                    </td>
                                    <td className="px-4 py-3 whitespace-nowrap text-xs font-semibold text-zinc-400 capitalize">
                                        {art.source}
                                    </td>
                                    <td className="px-4 py-3 text-sm font-medium text-zinc-200 max-w-md truncate group-hover:text-emerald-400 transition-colors" title={art.title}>
                                        {art.title}
                                    </td>
                                    <td className="px-4 py-3 whitespace-nowrap text-right text-sm font-medium">
                                        <a
                                            href={art.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="text-zinc-500 hover:text-emerald-400 flex items-center justify-end gap-1.5 transition-colors"
                                            title="Ouvrir la source"
                                        >
                                            <span className="text-xs">Lire</span>
                                            <ExternalLink size={14} />
                                        </a>
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
}