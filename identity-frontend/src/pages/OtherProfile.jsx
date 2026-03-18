import React, { useState, useEffect } from "react";
import api from "../api/axios";
import { useParams, useNavigate } from "react-router-dom";
import { 
    Users, Globe, Briefcase, ArrowLeft, Shield, Moon, 
    Link as LinkIcon, Mail, CheckCircle, Lock, ServerCrash, Hash, Activity, AlertOctagon
} from 'lucide-react';

// Define context design
const CONTEXT_CONFIG = {
    public: { 
        icon: Globe, label: "Public Identity", 
        textColor: "text-slate-700", border: "border-slate-200", badge: "bg-slate-100 text-slate-700 border-slate-200"
    },
    social: { 
        icon: Users, label: "Social Persona", 
        textColor: "text-violet-700", border: "border-violet-200", badge: "bg-violet-50 text-violet-700 border-violet-200"
    },
    professional: { 
        icon: Briefcase, label: "Professional Profile", 
        textColor: "text-blue-700", border: "border-blue-200", badge: "bg-blue-50 text-blue-700 border-blue-200"
    },
    religious: { 
        icon: Moon, label: "Religious Context", 
        textColor: "text-amber-700", border: "border-amber-200", badge: "bg-amber-50 text-amber-700 border-amber-200"
    },
    legal: { 
        icon: Shield, label: "Verified Legal Vault", 
        textColor: "text-rose-700", border: "border-rose-200", badge: "bg-rose-50 text-rose-700 border-rose-200"
    }
};

const OtherProfile = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    
    const [profile, setProfile] = useState(null);
    const [scope, setScope] = useState('public'); 
    const [loading, setLoading] = useState(true);
    const [status, setStatus] = useState('loading'); 

    const activeConfig = CONTEXT_CONFIG[scope] || CONTEXT_CONFIG.public;
    const ContextIcon = activeConfig.icon === Moon ? Moon : activeConfig.icon;

    const fullName = profile?.identity?.full_name || profile?.atomic_names?.nickname || profile?.username || "Anonymous";
    const userEmail = profile?.email || "******@***.com";
    const userLinks = profile?.links || [];
    const username = profile?.username || "User";
    const avatarPath = profile?.avatar;

    useEffect(() => {
        const fetchProfile = async () => {
            setLoading(true);
            setStatus('loading');
            try {
                const response = await api.get(`/api/profiles/${id}/`, {
                    headers: { 'X-Context-Identity': scope }
                });
                setProfile(response.data);
                setStatus('success');
            } catch (err) {
                if (err.response?.status === 403) setStatus('forbidden');
                else if (err.response?.status === 404) setStatus('not_found');
                else setStatus('error');
            } finally {
                setLoading(false);
            }
        };
        if (id) fetchProfile();
    }, [id, scope]);

    const getAvatarUrl = (url, username) => {
        if (!url) return `https://ui-avatars.com/api/?name=${encodeURIComponent(username || 'User')}&background=f8fafc&color=0f172a&size=200&bold=true`;
        const baseUrl = import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
        return `${url.startsWith('http') ? url : `${baseUrl}${url}`}?t=${new Date().getTime()}`;
    };

    // 403 interceptor
    if (status === 'forbidden') {
        return (
            <div className="min-h-screen bg-[#FAFAFA] flex flex-col items-center justify-center p-6 font-sans selection:bg-rose-900 selection:text-white relative overflow-hidden">
                <div className="w-full max-w-2xl bg-white border border-rose-200 rounded-3xl p-8 md:p-10 relative z-10 shadow-xl animate-fade-in-up">
                    
                    <div className="flex items-center gap-5 border-b border-slate-100 pb-6 mb-6">
                        <div className="w-14 h-14 bg-rose-50 border border-rose-100 text-rose-600 rounded-2xl flex items-center justify-center shrink-0">
                            <AlertOctagon size={28} />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Access Denied</h1>
                            <p className="text-xs font-bold text-rose-600 uppercase tracking-widest mt-1">HTTP 403: ABAC Policy Violation</p>
                        </div>
                    </div>

                    <div className="bg-slate-50 border border-slate-200 rounded-xl p-6 mb-8 font-mono text-sm shadow-inner">
                        <div className="space-y-4">
                            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center pb-3 border-b border-slate-200/60 gap-1">
                                <span className="text-slate-400 uppercase tracking-widest text-[10px] font-bold">Target Node UUID</span> 
                                <span className="text-slate-700 font-medium break-all">{id}</span>
                            </div>
                            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center pb-3 border-b border-slate-200/60 gap-1">
                                <span className="text-slate-400 uppercase tracking-widest text-[10px] font-bold">Requested Context</span> 
                                <span className="text-rose-600 font-bold bg-rose-50 px-2 py-0.5 rounded border border-rose-100">{scope.toUpperCase()}</span>
                            </div>
                            <div className="pt-2">
                                <span className="text-slate-400 uppercase tracking-widest text-[10px] font-bold block mb-2">System Diagnostics</span>
                                <p className="leading-relaxed text-slate-600 text-xs font-sans">
                                    Your current clearance attributes do not satisfy the required <span className="font-semibold text-slate-800">Context-Aware ABAC matrix</span> for this identity fragment. The Zero-Trust engine has blocked the request and logged this attempt to the owner's audit trail.
                                </p>
                            </div>
                        </div>
                    </div>

                    <div className="flex flex-col sm:flex-row gap-3 w-full sm:justify-end">
                        <button onClick={() => setScope('public')} className="px-6 py-2.5 bg-white text-slate-700 hover:bg-slate-50 rounded-xl transition-colors font-bold text-sm border border-slate-300 shadow-sm">
                            Downgrade to Public
                        </button>
                        <button onClick={() => navigate('/app')} className="px-6 py-2.5 bg-slate-900 text-white hover:bg-black rounded-xl transition-colors font-bold text-sm shadow-md">
                            Exit Node
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    // 404 Not found
    if (status === 'not_found' || status === 'error') {
        return (
            <div className="min-h-screen bg-[#FAFAFA] flex flex-col items-center justify-center p-6 font-sans selection:bg-black selection:text-white pb-20">
                 <div className="w-20 h-20 bg-white border border-slate-200 shadow-sm text-slate-400 rounded-3xl flex items-center justify-center mb-6">
                    <ServerCrash size={32} />
                </div>
                <h3 className="text-xl font-bold text-slate-900 tracking-tight">Identity Offline</h3>
                <p className="text-sm text-slate-500 mt-2 max-w-[280px] text-center">Node does not exist or has been permanently erased from the network.</p>
                <button onClick={() => navigate('/app')} className="mt-8 px-6 py-3 bg-slate-900 text-white rounded-xl text-sm font-semibold hover:bg-black transition-colors shadow-md">
                    Return to Dashboard
                </button>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-[#FAFAFA] font-sans relative selection:bg-black selection:text-white pb-20">
            
            

            {/* Top Navigation & Context Switcher */}
            <header className="bg-white px-6 py-4 border-b border-slate-200 flex flex-col md:flex-row justify-between items-center gap-4 sticky top-0 z-40 shadow-sm">
                 <button onClick={() => navigate('/app')} className="flex items-center gap-2 px-4 py-2 bg-white hover:bg-slate-50 border border-slate-200 text-slate-600 rounded-lg text-xs font-bold uppercase tracking-widest transition-all self-start md:self-auto shadow-sm">
                    <ArrowLeft size={16} /> Back
                </button>

                <div className="flex bg-slate-50 border border-slate-200 p-1 rounded-xl w-full md:w-auto overflow-x-auto no-scrollbar shadow-inner">
                    {['public', 'social', 'professional', 'legal'].map((ctx) => (
                        <button 
                            key={ctx} 
                            onClick={() => setScope(ctx)}
                            className={`flex-1 md:flex-none px-6 py-2 rounded-lg text-[10px] font-bold uppercase tracking-widest transition-all whitespace-nowrap
                                ${scope === ctx ? 'bg-white text-slate-900 shadow-sm border border-slate-200' : 'text-slate-400 hover:text-slate-700 hover:bg-slate-100/50'}`}
                        >
                            {ctx}
                        </button>
                    ))}
                </div>
            </header>

            {/* Main Content Container */}
            <main className="max-w-4xl mx-auto px-4 sm:px-6 relative z-10 pt-10">
                
                <div className="bg-white rounded-3xl shadow-sm border border-slate-200 overflow-hidden animate-fade-in-up">
                    
                    <div className="px-8 md:px-12 py-10 flex flex-col md:flex-row items-center md:items-start gap-8 border-b border-slate-100 bg-white">
                        <div className="shrink-0">
                            {loading ? (
                                <div className="w-32 h-32 md:w-40 md:h-40 rounded-2xl bg-slate-100 animate-pulse border border-slate-200 shadow-sm"></div>
                            ) : (
                                <div className="w-32 h-32 md:w-40 md:h-40 rounded-2xl border border-slate-200 shadow-md bg-white overflow-hidden p-1">
                                    <img 
                                        src={getAvatarUrl(avatarPath, username)} 
                                        className="w-full h-full object-cover rounded-xl"
                                        alt="Avatar"
                                    />
                                </div>
                            )}
                        </div>

                        <div className="flex-1 text-center md:text-left pt-2 flex flex-col justify-center h-full">
                            {loading ? (
                                <div className="space-y-3">
                                    <div className="h-10 bg-slate-100 rounded-lg w-64 mx-auto md:mx-0 animate-pulse"></div>
                                    <div className="h-4 bg-slate-100 rounded-md w-32 mx-auto md:mx-0 animate-pulse"></div>
                                </div>
                            ) : (
                                <div className="space-y-4">
                                    <div>
                                        <h1 className="text-4xl md:text-5xl font-extrabold text-slate-900 tracking-tight leading-none mb-2">{fullName}</h1>
                                        <p className="text-sm font-medium text-slate-400 flex items-center justify-center md:justify-start gap-1.5 font-mono">
                                            <Hash size={14} /> {username}
                                        </p>
                                    </div>
                                    
                                    <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-[10px] uppercase tracking-widest font-bold border shrink-0 mx-auto md:mx-0 ${activeConfig.badge}`}>
                                        <ContextIcon size={14} />
                                        {activeConfig.label}
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>

                    <div className="p-8 md:p-12 bg-slate-50/50">
                        {loading ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                {[1,2,3,4].map(i => <div key={i} className="h-24 bg-white border border-slate-200 rounded-2xl animate-pulse shadow-sm"></div>)}
                            </div>
                        ) : (
                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                                
                                <div className="space-y-6">
                                    <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                                        <div className="flex items-center justify-between mb-4">
                                            <h3 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest flex items-center gap-2">
                                                <Mail size={14}/> Communication Route
                                            </h3>
                                            {userEmail.includes('*') ? 
                                                <Lock size={12} className="text-slate-400" /> : 
                                                <CheckCircle size={12} className="text-emerald-500" />
                                            }
                                        </div>
                                        <p className={`text-base font-mono ${userEmail.includes('*') ? 'text-slate-400' : 'text-slate-900 font-bold'} break-all`}>
                                            {userEmail}
                                        </p>
                                    </div>

                                    {scope === 'legal' && (
                                        <div className="bg-white p-6 rounded-2xl border border-rose-200 shadow-sm relative overflow-hidden">
                                            <div className="absolute top-0 left-0 w-1 h-full bg-rose-500"></div>
                                            <div className="flex items-center justify-between mb-3 border-b border-slate-100 pb-3">
                                                <h3 className="text-[10px] font-bold text-rose-600 uppercase tracking-widest flex items-center gap-2">
                                                    <Shield size={14}/> NRIC / National ID
                                                </h3>
                                                <CheckCircle size={12} className="text-rose-600"/>
                                            </div>
                                            <p className="text-xl font-mono font-bold text-slate-900 tracking-widest">
                                                {profile.identity?.nric || "N/A"}
                                            </p>
                                        </div>
                                    )}

                                    {scope === 'legal' && Object.keys(profile.atomic_names?.native || {}).length > 0 && (
                                        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                                            <h3 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-4 flex items-center gap-2">
                                                <Globe size={14}/> Native Scripts
                                            </h3>
                                            <div className="space-y-3">
                                                {Object.entries(profile.atomic_names.native).map(([lang, name]) => (
                                                    <div key={lang} className="flex justify-between items-center pb-3 border-b border-slate-50 last:border-0 last:pb-0">
                                                        <span className="text-[10px] font-bold text-slate-400 uppercase font-mono">{lang}</span>
                                                        <span className="font-serif text-lg text-slate-900 font-medium">{name}</span>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </div>

                                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm h-full flex flex-col">
                                    <h3 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-6 flex items-center gap-2">
                                        <LinkIcon size={14}/> Verified Endpoints
                                    </h3>
                                    
                                    {userLinks.length > 0 ? (
                                        <div className="flex flex-col gap-3 flex-1">
                                            {userLinks.map((link, idx) => (
                                                <a key={idx} href={link.url} target="_blank" rel="noreferrer" 
                                                    className="flex items-center gap-4 p-3 rounded-xl border border-slate-100 hover:border-slate-300 hover:bg-slate-50 group transition-all">
                                                    <div className="w-10 h-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-400 group-hover:text-slate-700 transition-colors shrink-0">
                                                        <LinkIcon size={16}/>
                                                    </div>
                                                    <div className="flex-1 min-w-0">
                                                        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest truncate mb-0.5">{link.provider || 'URL'}</p>
                                                        <p className="text-sm font-semibold text-slate-800 truncate group-hover:text-black transition-colors">{link.label || 'View Endpoint'}</p>
                                                    </div>
                                                </a>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="flex flex-col items-center justify-center flex-1 border-2 border-dashed border-slate-200 rounded-xl bg-slate-50/50 min-h-[160px]">
                                            <p className="text-sm font-medium text-slate-500">No endpoints visible.</p>
                                            <p className="text-[10px] text-slate-400 mt-1 uppercase tracking-widest font-bold">Restricted by Policy</p>
                                        </div>
                                    )}
                                </div>

                            </div>
                        )}
                    </div>
                </div>

                <div className="mt-8 text-center pb-8 animate-fade-in">
                    <p className="text-[10px] font-mono font-bold text-slate-400 uppercase tracking-widest">
                        LIMitless ID
                    </p>
                </div>
            </main>
        </div>
    );
};

export default OtherProfile;