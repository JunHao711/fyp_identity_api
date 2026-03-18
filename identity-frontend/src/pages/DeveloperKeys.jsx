import React, { useState, useEffect } from 'react';
import { Key, RefreshCw, Copy, CheckCircle, Eye, EyeOff, AlertTriangle, Terminal, Code } from 'lucide-react';
import api from '../api/axios';
import toast from 'react-hot-toast';

const DeveloperKeys = () => {
    const [apiKey, setApiKey] = useState(null);
    const [created, setCreated] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showKey, setShowKey] = useState(false);
    const [copied, setCopied] = useState(false);
    const baseUrl = import.meta.env.VITE_API_BASE_URL || 'https://limitless-id.dev';
    const displayKey = showKey && apiKey ? apiKey : '<YOUR_API_KEY>';

    useEffect(() => {
        const fetchKey = async () => {
            try {
                const res = await api.get('/api/profiles/developer/key/');
                if (res.data.api_key) {
                    setApiKey(res.data.api_key);
                    setCreated(res.data.created);
                }
            } catch (err) {
                console.error("Failed to fetch API key");
            } finally {
                setLoading(false);
            }
        };
        fetchKey();
    }, []);

    const generateKey = async () => {
        if (apiKey && !window.confirm("Warning: Rolling your API Key will instantly break any applications currently using it. Continue?")) {
            return;
        }
        setLoading(true);
        try {
            const res = await api.post('/api/profiles/developer/key/');
            setApiKey(res.data.api_key);
            setCreated(res.data.created);
            setShowKey(true);
            toast.success("API Key successfully generated.");
        } catch (err) {
            toast.error("Failed to generate API Key.");
        } finally {
            setLoading(false);
        }
    };

    const copyToClipboard = () => {
        if (apiKey) {
            navigator.clipboard.writeText(apiKey);
            setCopied(true);
            toast.success("Copied to clipboard");
            setTimeout(() => setCopied(false), 2000);
        }
    };

    if (loading) return (
        <div className="h-full flex items-center justify-center p-20">
            <RefreshCw className="animate-spin text-slate-400" />
        </div>
    );

    return (
        <div className="max-w-4xl mx-auto p-6 md:p-8 animate-fade-in">
            <div className="mb-10">
                <div className="flex items-center gap-3 mb-2">
                    <div className="p-2 bg-emerald-500/10 rounded-lg">
                        <Code className="text-emerald-600" size={24} />
                    </div>
                    <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Developer Access</h1>
                </div>
                <p className="text-slate-500 text-sm">
                    Manage your secret keys and integrate LIMitless ID into your third-party applications.
                </p>
            </div>

            <div className="grid grid-cols-1 gap-8">
                {/* API Credentials */}
                <div className="bg-slate-900 rounded-3xl border border-slate-800 p-8 shadow-2xl relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-64 h-64 bg-emerald-500/5 rounded-full blur-3xl pointer-events-none"></div>

                    <div className="relative z-10">
                        <div className="flex items-start justify-between mb-8">
                            <div>
                                <h3 className="text-xl font-bold text-white flex items-center gap-2">
                                    <Terminal size={20} className="text-emerald-500" /> API Credentials
                                </h3>
                                <p className="text-xs text-slate-400 mt-1 max-w-sm">
                                    Authenticate server-side requests by including this key in the <code className="text-emerald-400 bg-emerald-500/10 px-1 rounded">Authorization</code> header.
                                </p>
                            </div>
                        </div>

                        {!apiKey ? (
                            <div className="bg-slate-950/50 border border-dashed border-slate-800 rounded-2xl p-12 text-center flex flex-col items-center">
                                <Key size={40} className="text-slate-700 mb-4" />
                                <h4 className="text-base font-bold text-white mb-1">No API Key Found</h4>
                                <p className="text-xs text-slate-500 mb-8 max-w-[260px]">
                                    You need an API key to communicate with our identity gateway programmatically.
                                </p>
                                <button 
                                    onClick={generateKey}
                                    className="px-8 py-3 bg-emerald-500 text-slate-950 font-bold text-sm rounded-xl hover:bg-emerald-400 transition-all hover:scale-105 active:scale-95 shadow-[0_0_20px_rgba(16,185,129,0.2)]"
                                >
                                    Generate New API Key
                                </button>
                            </div>
                        ) : (
                            <div className="space-y-6">
                                <div className="bg-[#0D1117] border border-slate-800 rounded-2xl p-6">
                                    <div className="flex items-center justify-between mb-4">
                                        <span className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em]">Production Key</span>
                                        {created && <span className="text-[10px] text-slate-600 font-mono">Issued: {new Date(created).toLocaleDateString()}</span>}
                                    </div>
                                    
                                    <div className="flex items-center gap-3">
                                        <div className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-4 flex items-center shadow-inner group">
                                            <code className="flex-1 font-mono text-sm text-emerald-400 break-all select-all">
                                                {showKey ? apiKey : '••••••••••••••••••••••••••••••••••••••••'}
                                            </code>
                                        </div>
                                        <div className="flex gap-2">
                                            <button onClick={() => setShowKey(!showKey)} className="p-3.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl transition-colors border border-slate-700 shadow-sm" title={showKey ? "Hide Secret" : "Show Secret"}>
                                                {showKey ? <EyeOff size={18} /> : <Eye size={18} />}
                                            </button>
                                            <button onClick={copyToClipboard} className="p-3.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl transition-colors border border-slate-700 shadow-sm" title="Copy to Clipboard">
                                                {copied ? <CheckCircle size={18} className="text-emerald-500" /> : <Copy size={18} />}
                                            </button>
                                        </div>
                                    </div>
                                </div>

                                <div className="flex items-start gap-4 p-5 bg-rose-500/5 border border-rose-500/10 rounded-2xl">
                                    <AlertTriangle size={20} className="text-rose-500 shrink-0 mt-0.5" />
                                    <div className="flex-1">
                                        <h4 className="text-xs font-bold text-rose-500 uppercase tracking-wider">Security Protocol</h4>
                                        <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">
                                            This key grants full access to your identity data across all authorized contexts. 
                                            <strong> Never share this key</strong> or commit it to version control.
                                        </p>
                                    </div>
                                    <button onClick={generateKey} className="shrink-0 flex items-center gap-2 px-4 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-500 rounded-lg text-[10px] font-bold uppercase tracking-widest transition-colors">
                                        <RefreshCw size={12} /> Roll Key
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Quick Integration Guidelines */}
                <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-900 mb-6 flex items-center gap-2">
                        <Terminal size={18} className="text-slate-400" /> Quick Integration
                    </h3>
                    <div className="bg-slate-50 rounded-2xl p-6 border border-slate-100">
                        <p className="text-xs font-bold text-slate-500 uppercase mb-4 tracking-widest">Example cURL Request</p>
                        <pre className="text-[11px] font-mono text-slate-700 bg-white p-4 rounded-xl border border-slate-200 overflow-x-auto leading-relaxed shadow-inner">
                            {`curl -X GET "${baseUrl}/api/profiles/me/" -H "Authorization: Token ${displayKey}" -H "X-Context-Identity: social" -H "Accept-Language: zh"`}
                        </pre>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DeveloperKeys;