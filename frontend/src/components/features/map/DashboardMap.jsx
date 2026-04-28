import React, { useState, useMemo } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import MarkerClusterGroup from 'react-leaflet-cluster';
import { AlertTriangle, MapPin, ExternalLink, Filter, Plus, Minus, Focus } from 'lucide-react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix pour les icônes Leaflet
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
    iconUrl: markerIcon,
    shadowUrl: markerShadow,
    iconSize: [25, 41],
    iconAnchor: [12, 41]
});
L.Marker.prototype.options.icon = DefaultIcon;

// --- LE MOTEUR VISUEL DES CLUSTERS BA7ATH ---
const createClusterCustomIcon = function (cluster) {
    const count = cluster.getChildCount();

    let colorClass = 'bg-emerald-500/20 border-emerald-500 text-emerald-400 shadow-[0_0_10px_rgba(16,185,129,0.3)]';
    let sizeClass = 'w-10 h-10 text-sm';

    if (count >= 5 && count < 15) {
        colorClass = 'bg-amber-500/20 border-amber-500 text-amber-400 shadow-[0_0_15px_rgba(245,158,11,0.4)]';
        sizeClass = 'w-12 h-12 text-base';
    }
    else if (count >= 15) {
        colorClass = 'bg-rose-500/20 border-rose-500 text-rose-400 shadow-[0_0_20px_rgba(244,63,94,0.5)]';
        sizeClass = 'w-14 h-14 text-lg font-extrabold';
    }

    return L.divIcon({
        html: `<div class="flex items-center justify-center rounded-full border-2 backdrop-blur-md transition-all ${sizeClass} ${colorClass} font-mono">
                ${count}
               </div>`,
        className: 'custom-cluster-icon',
        iconSize: L.point(40, 40, true),
    });
};

// --- LE CONTRÔLEUR TACTIQUE DE LA CARTE ---
const MapController = () => {
    const map = useMap();

    const handleReset = () => {
        map.setView([34.0, 9.5], 7, {
            animate: true,
            duration: 0.5
        });
    };

    return (
        <div className="absolute top-6 left-6 z-[1000] flex flex-col gap-2">
            <div className="flex flex-col bg-zinc-900/80 border border-zinc-800 rounded-lg overflow-hidden shadow-2xl backdrop-blur-sm">
                <button
                    onClick={() => map.zoomIn()}
                    className="p-2.5 text-zinc-400 hover:bg-zinc-800 hover:text-emerald-400 border-b border-zinc-800 transition-colors"
                    title="Zoomer"
                >
                    <Plus size={16} />
                </button>
                <button
                    onClick={() => map.zoomOut()}
                    className="p-2.5 text-zinc-400 hover:bg-zinc-800 hover:text-emerald-400 transition-colors"
                    title="Dézoomer"
                >
                    <Minus size={16} />
                </button>
            </div>

            <button
                onClick={handleReset}
                className="mt-2 p-2.5 bg-zinc-900/80 border border-zinc-800 rounded-lg text-zinc-400 hover:bg-emerald-500/20 hover:text-emerald-400 hover:border-emerald-500/50 shadow-2xl backdrop-blur-sm transition-all"
                title="Recadrer sur la Tunisie"
            >
                <Focus size={16} />
            </button>
        </div>
    );
};


const DashboardMap = ({ data }) => {
    const [filter, setFilter] = useState(null);

    // --- CORRECTION DU TRI PAR DATE ---
    const features = useMemo(() => {
        const rawFeatures = data?.features || [];
        // On crée une copie et on trie par date descendante (les plus récents en premier)
        return [...rawFeatures].sort((a, b) =>
            new Date(b.properties.date) - new Date(a.properties.date)
        );
    }, [data]);

    const filteredFeatures = useMemo(() => {
        return filter
            ? features.filter(f => f.properties.risk_tag === filter)
            : features;
    }, [features, filter]);

    // --- CLÉ DE FORCE (KEY-SWAP) ---
    const forceUpdateKey = useMemo(() => {
        return `map-${JSON.stringify(features).length}-${filter || 'all'}`;
    }, [features, filter]);

    return (
        <div className="flex h-full w-full bg-zinc-950 text-zinc-100 font-sans">
            <main className="flex-1 relative order-1">
                <MapContainer
                    key={forceUpdateKey}
                    center={[34.0, 9.5]}
                    zoom={7}
                    className="h-full w-full z-0 bg-zinc-900"
                    zoomControl={false}
                >
                    <TileLayer
                        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                        attribution='&copy; CartoDB'
                    />

                    <MapController />

                    <MarkerClusterGroup
                        chunkedLoading
                        maxClusterRadius={40}
                        spiderfyOnMaxZoom={true}
                        iconCreateFunction={createClusterCustomIcon}
                    >
                        {filteredFeatures.map((feature, idx) => (
                            <Marker
                                key={`${feature.properties.url}-${idx}`}
                                position={[feature.geometry.coordinates[1], feature.geometry.coordinates[0]]}
                            >
                                <Popup className="ba7ath-popup">
                                    <div className="direction-rtl text-right font-sans p-1 min-w-[200px]">
                                        <div className="flex items-center justify-end gap-2 mb-2">
                                            <span className="text-[10px] font-bold text-rose-500 uppercase tracking-widest">
                                                {feature.properties.risk_tag || 'SIGNALÉ'}
                                            </span>
                                            <AlertTriangle size={14} className="text-rose-500" />
                                        </div>

                                        <h3 className="text-sm font-bold text-zinc-900 leading-tight mb-3">
                                            {feature.properties.title}
                                        </h3>

                                        <div className="flex items-center justify-end gap-1 text-[10px] text-zinc-500 mb-4">
                                            <span>{feature.properties.city}</span>
                                            <MapPin size={12} />
                                        </div>

                                        <a
                                            href={feature.properties.url}
                                            target="_blank"
                                            rel="noreferrer"
                                            className="flex items-center justify-center gap-2 w-full py-2 bg-zinc-900 text-white text-[10px] font-bold rounded uppercase hover:bg-emerald-600 transition-colors"
                                        >
                                            <ExternalLink size={12} />
                                            <span>Ouvrir l'enquête</span>
                                        </a>
                                    </div>
                                </Popup>
                            </Marker>
                        ))}
                    </MarkerClusterGroup>
                </MapContainer>

                <div className="absolute bottom-6 left-6 z-[1000] pointer-events-none">
                    <div className="bg-zinc-900/80 border border-zinc-800 p-2 rounded shadow-2xl backdrop-blur-sm text-[9px] text-zinc-500 font-mono uppercase tracking-tighter">
                        Geo_Sync: Active ({features.length} pts)
                    </div>
                </div>
            </main>

            <aside className="w-72 border-l border-zinc-800 bg-zinc-900/50 p-5 flex flex-col z-[1000] order-2">
                <div className="flex items-center gap-2 mb-6">
                    <Filter className="text-emerald-500" size={18} />
                    <h2 className="text-sm font-bold tracking-widest uppercase text-zinc-400">Filtres Géo</h2>
                </div>

                <div className="space-y-6">
                    <div className="flex flex-col gap-2">
                        <button
                            onClick={() => setFilter(null)}
                            className={`text-left px-3 py-2 text-xs rounded-md border transition-all ${!filter ? 'bg-emerald-500/10 border-emerald-500/50 text-emerald-400' : 'bg-zinc-800/50 border-zinc-700 text-zinc-400 hover:border-zinc-500'}`}
                        >
                            Tous les signaux ({features.length})
                        </button>

                        <button
                            onClick={() => setFilter('Corruption')}
                            className={`flex items-center justify-between px-3 py-2 text-xs rounded-md border transition-all ${filter === 'Corruption' ? 'bg-rose-500/10 border-rose-500/50 text-rose-400' : 'bg-zinc-800/50 border-zinc-700 text-zinc-500 hover:border-rose-900/50'}`}
                        >
                            <span className="bg-rose-500 h-1.5 w-1.5 rounded-full animate-pulse" />
                            <span>Alerte Corruption</span>
                        </button>

                        <button
                            onClick={() => setFilter('GCT')}
                            className={`flex items-center justify-between px-3 py-2 text-xs rounded-md border transition-all ${filter === 'GCT' ? 'bg-amber-500/10 border-amber-500/50 text-amber-400' : 'bg-zinc-800/50 border-zinc-700 text-zinc-500 hover:border-amber-900/50'}`}
                        >
                            <span className="bg-amber-500 h-1.5 w-1.5 rounded-full" />
                            <span>Suivi GCT / Pollution</span>
                        </button>
                    </div>

                    <div className="pt-6 border-t border-zinc-800">
                        <h3 className="text-[10px] font-bold uppercase tracking-widest text-zinc-500 mb-4">
                            Dernières détections
                        </h3>
                        <div className="space-y-2 overflow-y-auto max-h-[40vh] pr-2 scrollbar-hide">
                            {/* Désormais trié par date décroissante */}
                            {filteredFeatures.slice(0, 8).map((f, i) => (
                                <div key={i} className="p-3 bg-zinc-950/50 border border-zinc-800 rounded-lg group hover:border-emerald-500/30 transition-colors cursor-pointer text-right">
                                    <div className="flex items-center justify-end gap-2 text-emerald-500 mb-1">
                                        <span className="text-[10px] font-bold uppercase">{f.properties.city || 'Tunisie'}</span>
                                        <MapPin size={10} />
                                    </div>
                                    <div className="text-[11px] text-zinc-300 leading-tight line-clamp-2 group-hover:text-zinc-100">
                                        {f.properties.title}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>

                <div className="mt-auto pt-6 text-[9px] text-zinc-600 font-mono text-center uppercase tracking-tighter">
                    Ba7ath Intelligence System // TN-OSINT-26
                </div>
            </aside>
        </div>
    );
};

export default DashboardMap;