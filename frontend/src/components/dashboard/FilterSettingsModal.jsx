import React, { useState } from 'react';
import { Settings, Save, X, PlusCircle } from 'lucide-react';

export function FilterSettingsModal({ config, onSave, onClose }) {
    const [tempConfig, setTempConfig] = useState(config || {});
    const [newTagName, setNewTagName] = useState('');

    const colors = ['rose', 'amber', 'emerald', 'blue', 'violet', 'zinc'];

    const handleAddCategory = (e) => {
        if (e) e.preventDefault();
        const tag = newTagName.trim();

        if (tag && !tempConfig[tag]) {
            setTempConfig(prev => ({
                [tag]: { color: 'blue', label_ar: '', keywords: [] },
                ...prev
            }));
            setNewTagName('');
        }
    };

    const handleDeleteCategory = (tagToDelete) => {
        setTempConfig(prev => {
            const newConfig = { ...prev };
            delete newConfig[tagToDelete];
            return newConfig;
        });
    };

    return (
        <div className="fixed inset-0 z-[2000] flex items-center justify-center bg-zinc-950/80 backdrop-blur-sm">
            <div className="w-[500px] bg-zinc-900 border border-zinc-800 rounded-xl shadow-2xl p-6 flex flex-col max-h-[90vh]">

                <div className="flex items-center justify-between mb-6 shrink-0">
                    <div className="flex items-center gap-2">
                        <Settings className="text-emerald-500" size={18} />
                        <h2 className="text-sm font-bold uppercase tracking-tight">Configuration des Filtres</h2>
                    </div>
                    <button type="button" onClick={onClose} className="text-zinc-500 hover:text-zinc-100 transition-colors">
                        <X size={18} />
                    </button>
                </div>

                <div className="space-y-4 overflow-y-auto pr-2 scrollbar-hide flex-1">
                    {Object.entries(tempConfig).map(([tag, settings]) => (
                        <div key={tag} className="p-4 bg-zinc-950/50 border border-zinc-800 rounded-lg relative group">

                            {tag !== 'Default' && (
                                <button
                                    type="button"
                                    onClick={() => handleDeleteCategory(tag)}
                                    className="absolute top-3 right-3 text-zinc-600 hover:text-rose-500 opacity-0 group-hover:opacity-100 transition-opacity"
                                    title="Supprimer cette catégorie"
                                >
                                    <X size={14} />
                                </button>
                            )}

                            <div className="flex items-center justify-between mb-4 pr-6">
                                <span className="text-xs font-mono text-emerald-500 bg-emerald-500/10 px-2 py-1 rounded">
                                    {tag}
                                </span>
                                <div className="flex gap-1">
                                    {colors.map(c => (
                                        <button
                                            key={c}
                                            type="button"
                                            onClick={() => setTempConfig({ ...tempConfig, [tag]: { ...settings, color: c } })}
                                            className={`w-4 h-4 rounded-full border transition-all ${settings.color === c ? 'border-white scale-110' : 'border-transparent hover:scale-110'} bg-${c}-500`}
                                            title={`Couleur : ${c}`}
                                        />
                                    ))}
                                </div>
                            </div>

                            <div className="space-y-3">
                                <div>
                                    <label className="text-[10px] text-zinc-500 uppercase font-bold mb-1 block">
                                        Libellé (Interface)
                                    </label>
                                    <input
                                        type="text"
                                        value={settings.label_ar || ''}
                                        onChange={(e) => setTempConfig({ ...tempConfig, [tag]: { ...settings, label_ar: e.target.value } })}
                                        className="w-full bg-zinc-900 border border-zinc-700 focus:border-emerald-500 outline-none rounded p-2 text-xs text-right font-sans text-zinc-200 transition-colors"
                                        dir="rtl"
                                        placeholder="Ex: تنبيه فساد"
                                    />
                                </div>

                                {tag !== 'Default' && (
                                    <div className="pt-2 border-t border-zinc-800">
                                        <label className="text-[10px] text-zinc-500 uppercase font-bold mb-1 block">
                                            Mots-clés déclencheurs (séparés par des virgules)
                                        </label>
                                        <textarea
                                            value={settings.keywords ? settings.keywords.join(', ') : ''}
                                            onChange={(e) => {
                                                // CORRECTION: Intercepte à la fois la virgule latine (,) et la virgule arabe (،)
                                                const words = e.target.value.split(/[,،]/).map(w => w.trim()).filter(w => w !== '');
                                                setTempConfig({
                                                    ...tempConfig,
                                                    [tag]: { ...settings, keywords: words }
                                                });
                                            }}
                                            className="w-full bg-zinc-900 border border-zinc-700 focus:border-emerald-500 outline-none rounded p-2 text-[11px] text-zinc-300 font-mono h-20 resize-none transition-colors"
                                            dir="rtl"
                                            placeholder="ex: فساد، رشوة، استيلاء..."
                                        />
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}
                </div>

                <div className="mt-4 p-3 bg-zinc-900 border border-zinc-700 border-dashed rounded-lg shrink-0">
                    <label className="text-[10px] text-zinc-500 uppercase font-bold mb-2 block">
                        Créer un nouveau traqueur
                    </label>
                    <div className="flex gap-2">
                        <input
                            type="text"
                            value={newTagName}
                            onChange={(e) => setNewTagName(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleAddCategory(e)}
                            className="flex-1 bg-zinc-950 border border-zinc-800 focus:border-emerald-500 outline-none rounded p-2 text-xs font-mono text-zinc-200 transition-colors"
                            placeholder="ex: Cybercrime, Contrebande..."
                        />
                        <button
                            type="button"
                            onClick={handleAddCategory}
                            disabled={!newTagName.trim()}
                            className="px-3 py-2 bg-zinc-800 hover:bg-emerald-600 disabled:opacity-50 disabled:hover:bg-zinc-800 text-white rounded transition-colors flex items-center justify-center"
                            title="Ajouter"
                        >
                            <PlusCircle size={16} />
                        </button>
                    </div>
                </div>

                <button
                    type="button"
                    onClick={() => onSave(tempConfig)}
                    className="w-full mt-4 py-3 bg-emerald-600 hover:bg-emerald-500 text-zinc-950 text-xs font-bold rounded-lg flex items-center justify-center gap-2 transition-all hover:shadow-[0_0_15px_rgba(16,185,129,0.4)] shrink-0"
                >
                    <Save size={14} />
                    APPLIQUER LA CONFIGURATION
                </button>

            </div>
        </div>
    );
}