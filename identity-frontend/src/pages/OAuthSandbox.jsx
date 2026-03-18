import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { 
    Activity, Shield, Briefcase, Users, Globe, 
    Terminal, CheckCircle, XCircle, Loader2, ArrowRight
} from 'lucide-react';
import api from '../api/axios';
import { LANGUAGES } from '../utils/languages';

const MOCK_APPS = [
    { id: 'App_Legal', name: 'MediSecure Health', scope: 'legal', icon: Shield, color: 'text-rose-500', bg: 'bg-rose-50', border: 'border-rose-200', desc: 'Requires NRIC and real identity for medical records.' },
    { id: 'App_Pro', name: 'TechCorp Jobs', scope: 'professional', icon: Briefcase, color: 'text-blue-500', bg: 'bg-blue-50', border: 'border-blue-200', desc: 'Requires professional alias and email for recruitment.' },
    { id: 'App_Social', name: 'GamersNexus', scope: 'social', icon: Users, color: 'text-violet-500', bg: 'bg-violet-50', border: 'border-violet-200', desc: 'Requires social nickname to join communities.' },
    { id: 'App_Public', name: 'Local News Reader', scope: 'public', icon: Globe, color: 'text-slate-500', bg: 'bg-slate-100', border: 'border-slate-300', desc: 'Minimal public profile for comments.' },
];

const OAuthSandbox = () => {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    
    const [authStatus, setAuthStatus] = useState('idle'); // idle | loading | success | error
    const [payloadData, setPayloadData] = useState(null);
    const [activeScope, setActiveScope] = useState(null);

    const [acceptLanguage, setAcceptLanguage] = useState('en');
    const [currentUuid, setCurrentUuid] = useState(null);

    // Fetch OAuth Callback
    useEffect(() => {
        const success = searchParams.get('success');
        const error = searchParams.get('error');
        const uuid = searchParams.get('uuid');
        const grantedScope = searchParams.get('granted_scope');

        if (error === 'access_denied') {
            setAuthStatus('error');
            return;
        }

        if (success === 'true' && uuid && grantedScope) {
            setAuthStatus('loading');
            setActiveScope(grantedScope);
            setCurrentUuid(uuid);
            fetchIdentityPayload(uuid, grantedScope, acceptLanguage);
        }
    }, [searchParams]);

    useEffect(() => {
        if (currentUuid && activeScope) {
            fetchIdentityPayload(currentUuid, activeScope, acceptLanguage);
        }
    }, [acceptLanguage]);

    const fetchIdentityPayload = async (uuid, scope, lang) => {
        try {
            setAuthStatus('loading');
            const res = await api.get(`/api/profiles/${uuid}/`, { 
                headers: { 'X-Context-Identity': scope, 'Accept-Language': lang },
            });
            setPayloadData(res.data);
            setAuthStatus('success');
        } catch (e) {
            console.error("Payload request blocked by ABAC", e);
            setAuthStatus('error');
            setPayloadData({ error: "Restricted Access", message: "ABAC Rules prevented data retrieval." });
        }
    };

    const handleSimulateLogin = (appId, scope) => {
        setAuthStatus('idle');
        setPayloadData(null);
        setCurrentUuid(null); 
        navigate(`/oauth/authorize?scope=${scope}&client_id=${appId}`);
    };

    const clearTerminal = () => {
        setAuthStatus('idle');
        setPayloadData(null);
        setActiveScope(null);
        setCurrentUuid(null);
        navigate('/sandbox');
    };

    return (
        <div className="min-h-screen bg-slate-950 font-sans text-slate-300 selection:bg-emerald-500 selection:text-white pb-20">
            
            {/* Header */}
            <header className="bg-slate-900 border-b border-slate-800 px-6 py-4 sticky top-0 z-10 shadow-lg">
                <div className="max-w-6xl mx-auto flex flex-col md:flex-row md:justify-between items-start md:items-center gap-4">
                    <div className="flex items-center gap-3">
                        <Activity className="text-emerald-500" size={24} />
                        <div>
                            <h1 className="text-lg font-bold text-white tracking-widest uppercase">Sandbox</h1>
                            <p className="text-[10px] text-slate-400 font-mono">LimitLess ID Testing Environment</p>
                        </div>
                    </div>
                    
                    <div className="flex items-center gap-3 w-full md:w-auto">
                        <div className="flex items-center bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 flex-1 md:flex-none">
                            <Globe size={12} className="text-slate-400 mr-2" />
                            <select 
                                className="bg-transparent outline-none text-xs font-mono font-bold text-emerald-400 cursor-pointer appearance-none w-full"
                                value={acceptLanguage}
                                onChange={(e) => setAcceptLanguage(e.target.value)}
                                title="HTTP Accept-Language Header"
                            >
                                {LANGUAGES.map((lang) => (
                                    <option key={lang.code} value={lang.code}>
                                        Header: Accept-Language ({lang.code.toUpperCase()}) - {lang.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <button onClick={() => navigate('/app')} className="text-xs font-bold bg-slate-800 hover:bg-slate-700 text-white px-4 py-2 rounded-lg transition-colors border border-slate-700 shrink-0">
                            Exit Sandbox
                        </button>
                    </div>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-6 mt-10 grid grid-cols-1 lg:grid-cols-12 gap-8">
                
                <div className="lg:col-span-7 space-y-6">
                    <div>
                        <h2 className="text-xl font-bold text-white mb-2">Simulators</h2>
                        <p className="text-sm text-slate-400 mb-6">Select a mock application to initiate an authorization request. Observe how the IdP handles different context scopes.</p>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        {MOCK_APPS.map((app) => {
                            const Icon = app.icon;
                            return (
                                <div key={app.id} className="bg-slate-900 border border-slate-800 p-5 rounded-2xl hover:border-slate-600 transition-colors flex flex-col h-full group">
                                    <div className="flex items-center gap-3 mb-3">
                                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${app.bg} ${app.color} border ${app.border}`}>
                                            <Icon size={18} />
                                        </div>
                                        <div>
                                            <h3 className="font-bold text-white text-sm">{app.name}</h3>
                                            <span className="text-[10px] uppercase tracking-widest font-mono font-bold text-slate-500">Scope: {app.scope}</span>
                                        </div>
                                    </div>
                                    <p className="text-xs text-slate-400 flex-1 mb-5">{app.desc}</p>
                                    
                                    <button 
                                        onClick={() => handleSimulateLogin(app.name, app.scope)}
                                        className="w-full py-2.5 bg-slate-800 text-white rounded-lg text-xs font-bold hover:bg-emerald-600 transition-colors flex items-center justify-center gap-2 group-hover:shadow-lg mt-auto"
                                    >
                                        Simulate Request <ArrowRight size={14} />
                                    </button>
                                </div>
                            );
                        })}
                    </div>
                </div>

                {/* Terminal Result */}
                <div className="lg:col-span-5 flex flex-col">
                    <div className="flex items-center justify-between mb-2">
                        <h2 className="text-sm font-bold text-white uppercase tracking-widest flex items-center gap-2">
                            <Terminal size={16} className="text-emerald-500"/> Payload 
                        </h2>
                        {authStatus !== 'idle' && (
                            <button onClick={clearTerminal} className="text-[10px] text-slate-500 hover:text-white uppercase tracking-widest font-bold transition-colors">
                                Clear Console
                            </button>
                        )}
                    </div>

                    <div className="bg-[#0D1117] border border-slate-800 rounded-2xl flex-1 relative overflow-hidden flex flex-col min-h-[500px] shadow-2xl">
                        {/* Terminal Header */}
                        <div className="bg-slate-900/50 px-4 py-2 border-b border-slate-800 flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-rose-500/20 border border-rose-500/50"></div>
                            <div className="w-3 h-3 rounded-full bg-amber-500/20 border border-amber-500/50"></div>
                            <div className="w-3 h-3 rounded-full bg-emerald-500/20 border border-emerald-500/50"></div>
                            <span className="ml-2 text-[10px] font-mono text-slate-500">bash — sandbox_receiver</span>
                        </div>

                        {/* Terminal Body */}
                        <div className="p-5 font-mono text-xs overflow-y-auto flex-1">
                            
                            {authStatus === 'idle' && (
                                <div className="text-slate-600 h-full flex items-center justify-center flex-col gap-3">
                                    <Terminal size={32} className="opacity-20" />
                                    <p>Waiting for callback...</p>
                                </div>
                            )}

                            {authStatus === 'loading' && (
                                <div className="text-emerald-500 flex flex-col gap-2">
                                    <p>{'>'} Applying Headers: X-Context=[{activeScope}], Accept-Language=[{acceptLanguage}]</p>
                                    <p className="flex items-center gap-2"><Loader2 size={12} className="animate-spin" /> Fetching payload from Identity Server...</p>
                                </div>
                            )}

                            {authStatus === 'error' && (
                                <div className="text-rose-500 flex flex-col gap-2">
                                    <p>{'>'} Error: Authorization denied or Policy Blocked.</p>
                                    <p className="flex items-center gap-2 text-rose-400"><XCircle size={14}/> {payloadData?.message || "Handshake terminated."}</p>
                                </div>
                            )}

                            {authStatus === 'success' && payloadData && (
                                <div className="animate-fade-in text-slate-300 space-y-3">
                                    <p className="text-emerald-400 flex items-center gap-2">
                                        <CheckCircle size={14} /> 200 OK: Payload received via API
                                    </p>
                                    <div className="bg-slate-900 p-4 rounded-lg border border-slate-800 overflow-x-auto">
                                        <pre className="text-[10px] leading-relaxed text-emerald-300">
                                            {JSON.stringify(payloadData, null, 2)}
                                        </pre>
                                    </div>
                                </div>
                            )}

                        </div>
                    </div>
                </div>

            </main>
        </div>
    );
};

export default OAuthSandbox;