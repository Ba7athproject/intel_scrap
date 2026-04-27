import React, { useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import { AlertTriangle, MapPin, ExternalLink, Activity } from 'lucide-react';
import L from 'leaflet';

// إصلاح مشكلة أيقونات Leaflet الافتراضية في React
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

let DefaultIcon = L.icon({
    iconUrl: markerIcon,
    shadowUrl: markerShadow,
    iconSize: [25, 41],
    iconAnchor: [12, 41]
});
L.Marker.prototype.options.icon = DefaultIcon;

const DashboardMap = ({ data }) => {
    const [filter, setFilter] = useState(null);

    // تصفية البيانات بناءً على التنبيهات
    const filteredFeatures = filter
        ? data.features.filter(f => f.properties.alerts.includes(filter))
        : data.features;

    return (
        <div className="flex h-screen bg-white text-slate-900 font-sans">
            {/* Sidebar - Design Zinc/Slate Professional */}
            <aside className="w-80 border-r border-slate-200 bg-slate-50/50 p-6 flex flex-col">
                <div className="flex items-center gap-2 mb-8">
                    <Activity className="text-slate-900" size={24} />
                    <h1 className="text-xl font-bold tracking-tight text-slate-950">ba7ath OSINT</h1>
                </div>

                <div className="space-y-6">
                    <div>
                        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
                            رصد التنبيهات
                        </h2>
                        <div className="flex flex-col gap-2">
                            <button
                                onClick={() => setFilter(null)}
                                className={`text-right px-3 py-2 text-sm rounded-md transition-colors ${!filter ? 'bg-slate-200 font-bold' : 'hover:bg-slate-100'}`}
                            >
                                كل المقالات ({data.features.length})
                            </button>
                            <button
                                onClick={() => setFilter('Corruption')}
                                className={`flex items-center justify-between px-3 py-2 text-sm rounded-md transition-colors ${filter === 'Corruption' ? 'bg-rose-100 text-rose-900 font-bold' : 'hover:bg-rose-50 text-rose-700'}`}
                            >
                                <span className="bg-rose-600 h-2 w-2 rounded-full" />
                                تنبيه فساد
                            </button>
                            <button
                                onClick={() => setFilter('Economy')}
                                className={`flex items-center justify-between px-3 py-2 text-sm rounded-md transition-colors ${filter === 'Economy' ? 'bg-blue-100 text-blue-900 font-bold' : 'hover:bg-blue-50 text-blue-700'}`}
                            >
                                <span className="bg-blue-600 h-2 w-2 rounded-full" />
                                اقتصاد
                            </button>
                        </div>
                    </div>

                    <div className="pt-6 border-t border-slate-200">
                        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
                            آخر المواقع المرصودة
                        </h2>
                        <div className="space-y-2">
                            {filteredFeatures.slice(0, 5).map((f, i) => (
                                <div key={i} className="text-xs p-2 bg-white border border-slate-100 rounded shadow-sm">
                                    <div className="font-bold text-slate-800">{f.properties.city}</div>
                                    <div className="text-slate-500 truncate">{f.properties.title}</div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>

                <div className="mt-auto pt-6 text-[10px] text-slate-400 text-center">
                    مشروع بحث لصحافة الاستقصاء - 2026
                </div>
            </aside>

            {/* Main Map Area */}
            <main className="flex-1 relative">
                <MapContainer
                    center={[34.0, 9.5]}
                    zoom={7}
                    className="h-full w-full z-0"
                >
                    <TileLayer
                        url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
                        attribution='&copy; OpenStreetMap'
                    />
                    {filteredFeatures.map((feature, idx) => (
                        <Marker
                            key={idx}
                            position={[feature.geometry.coordinates[1], feature.geometry.coordinates[0]]}
                        >
                            <Popup>
                                <div className="direction-rtl text-right font-sans">
                                    <div className="flex items-center gap-1 mb-1">
                                        <AlertTriangle size={14} className="text-rose-600" />
                                        <span className="text-[10px] font-bold text-rose-600 uppercase">
                                            {feature.properties.alerts.join(' / ') || 'تقرير عام'}
                                        </span>
                                    </div>
                                    <h3 className="text-sm font-bold leading-tight mb-2">{feature.properties.title}</h3>
                                    <div className="flex items-center gap-1 text-xs text-slate-500 mb-2">
                                        <MapPin size={12} />
                                        <span>{feature.properties.city}</span>
                                    </div>
                                    <a
                                        href={feature.properties.url}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="flex items-center justify-center gap-1 w-full py-1 bg-slate-900 text-white text-[10px] rounded hover:bg-slate-800 transition-colors"
                                    >
                                        <ExternalLink size={10} />
                                        فتح المصدر
                                    </a>
                                </div>
                            </Popup>
                        </Marker>
                    ))}
                </MapContainer>
            </main>
        </div>
    );
};

// هذا هو السطر الحاسم الذي يحل المشكلة
export default DashboardMap;