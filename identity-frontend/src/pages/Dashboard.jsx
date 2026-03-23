import React, { useState, useEffect } from "react";
import api from "../api/axios";
import { 
    User, Shield, Briefcase, Users, Globe, 
    CheckCircle, Lock, Mail, MapPin, Fingerprint,
    Link as LinkIcon, Moon, Loader2,
    Download
} from 'lucide-react';
import { useNavigate } from "react-router-dom";
import toast from 'react-hot-toast';

// define context design
const CONTEXT_CONFIG = {
    public: {
         icon: Globe, 
         color: "text-slate-500", 
         level: "LOW", 
         indicator: "bg-slate-300" 
        },
    social: { 
        icon: Users,
        color: "text-violet-500", 
        level: "MEDIUM", 
        indicator: "bg-violet-500" 
    },
    professional: { 
        icon: Briefcase, 
        color: "text-blue-500", 
        level: "MEDIUM", 
        indicator: "bg-blue-500" 
    },
    religious: { 
        icon: Moon, 
        color: "text-amber-500", 
        level: "HIGH", 
        indicator: "bg-amber-500" 
    },
    legal: { 
        icon: Shield, 
        color: "text-rose-500", 
        level: "CRITICAL", 
        indicator: "bg-rose-500" 
    },
};

const Dashboard = () => {
    const [profile, setProfile] = useState(null);
    const [scope, setScope] = useState('social');
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();
    
    const getAvatarUrl = (avatarPath, username) => {
        if (!avatarPath){
            // if without avatar, use default
            return `https://ui-avatars.com/api/?name=${encodeURIComponent(username)}&background=000&color=fff&size=200`;
        } 
        const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
        const fullUrl = avatarPath.startsWith('http') ? avatarPath : `${baseUrl}${avatarPath}`;
        
        return `${fullUrl}?t=${new Date().getTime()}`;
    };

    // get profile based on different scope
    useEffect(() => {
        const fetchProfile = async () => {
            setLoading(true);
            try {
                const response = await api.get('/api/profiles/me/', { 
                    headers: { 'X-Context-Identity': scope } 
                });                
                setProfile(response.data);
            } catch (error) { 
                if (error.response?.status === 401) navigate('/login'); 
            } finally { setLoading(false); }
        };
        fetchProfile();
    }, [scope, navigate]);

    // Export JSON data
    const handleExportData = async () => {
        const toastId = toast.loading('Compiling GDPR data package...');
        try {
            const res = await api.get('/api/profiles/export/');
            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(res.data, null, 2));
            const downloadAnchorNode = document.createElement('a');
            downloadAnchorNode.setAttribute("href", dataStr);
            downloadAnchorNode.setAttribute("download", `limitless_id_${profile.username}_export.json`);
            document.body.appendChild(downloadAnchorNode);
            downloadAnchorNode.click();
            downloadAnchorNode.remove();
            toast.success('Export complete. Audit logged.', { id: toastId });
        } catch (error) {
            console.error(error);
            toast.error('Export failed.', { id: toastId });
        }
    };

    if (loading && !profile) return (
        <div className="h-screen flex flex-col items-center justify-center bg-[#FAFAFA]">
            <Loader2 className="w-6 h-6 text-slate-400 animate-spin mb-4" />
            <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">Resolving Identity...</span>
        </div>
    );
    if (!profile) return null;

    const activeConfig = CONTEXT_CONFIG[scope];
    const ContextIcon = activeConfig.icon === Moon ? Moon : activeConfig.icon;
    
    const atomic = profile.atomic_names || {};
    const legalName = profile.identity?.full_name || profile.username;
    
    const getPreviewName = () => {
        switch(scope) {
            case 'social': return atomic.nickname || legalName;
            case 'professional': return atomic.professional_alias || legalName;
            case 'public': return atomic.nickname || legalName;
            case 'religious': return atomic.religious_name || legalName;
            default: return legalName;
        }
    };

    const getPreviewEmail = () => {
        if (scope === 'legal' || scope === 'religious') return profile.email || "No Email";
        if (scope === 'professional' && profile.preferences?.show_email_professional) return profile.email || "No Email";
        return "••••••@••••.com";
    };

    const nativeNames = atomic.native || {};
    const privacyMatrix = [
        { label: "Avatar Image", allowed: true },
        { label: "Display Name", allowed: true },
        { label: "Primary Email", allowed: scope === 'legal' || scope === 'religious' || (scope === 'professional' && profile.preferences?.show_email_professional) },
        { label: "Legal Gender", allowed: scope === 'legal' },
        { label: "Native Scripts", allowed: scope === 'legal' },
        { label: "National ID (NRIC)", allowed: scope === 'legal' },
    ];

    return (
        <div className="min-h-screen bg-[#FAFAFA] font-sans selection:bg-black selection:text-white pb-20 relative">
            <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-sm">
                <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 bg-black rounded-lg flex items-center justify-center text-white">
                            <Fingerprint size={18} />
                        </div>
                        <span className="font-bold text-slate-900 tracking-tight">Identity Hub</span>
                    </div>
                </div>

                <div className="max-w-6xl mx-auto px-6 flex gap-6 overflow-x-auto no-scrollbar border-t border-slate-50">
                    {Object.keys(CONTEXT_CONFIG).map((ctx) => {
                        const isActive = scope === ctx;
                        return (
                            <button key={ctx} onClick={() => setScope(ctx)}
                                className={`py-4 text-sm font-semibold capitalize transition-all relative whitespace-nowrap
                                    ${isActive ? 'text-black' : 'text-slate-400 hover:text-slate-600'}`}>
                                {ctx} View
                                {isActive && <div className="absolute bottom-0 left-0 w-full h-0.5 bg-black" />}
                            </button>
                        )
                    })}
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-6 mt-8 grid grid-cols-1 lg:grid-cols-12 gap-10">
                
                {/* Left side : Profile card*/}
                <aside className="lg:col-span-4 flex flex-col gap-6 lg:sticky lg:top-36 h-fit">
                    <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col items-center text-center shadow-sm">
                        
                        <div className="relative mb-5">
                            <img 
                                src={getAvatarUrl(profile.avatar, profile.username)}
                                className="w-32 h-32 rounded-full border border-slate-100 object-cover"
                                alt="Avatar"
                            />
                            <div className={`absolute bottom-2 right-2 w-4 h-4 rounded-full border-2 border-white ${activeConfig.indicator}`}></div>
                        </div>

                        <h2 className="text-2xl font-bold text-slate-900 tracking-tight">{getPreviewName()}</h2>
                        <p className="text-xs text-slate-500 font-bold uppercase tracking-widest mt-1">
                             {scope === 'professional' ? 'Professional Alias' :
                              scope === 'social' ? 'Social Nickname' : 
                              scope === 'religious' ? 'Religious/Baptism Name' :
                              scope === 'public' ? 'Public Identity' : 'Verified Legal Name'}
                        </p>

                        <div className="w-full mt-6 space-y-4 text-left">
                            <div className="flex items-center gap-3 text-sm text-slate-600 border-b border-slate-50 pb-3">
                                <Mail size={16} className={getPreviewEmail().includes('*') ? "text-amber-500" : "text-slate-400"}/>
                                <span className={`font-mono text-xs ${getPreviewEmail().includes('*') ? 'text-slate-400' : 'text-slate-900 font-bold'}`}>
                                    {getPreviewEmail()}
                                </span>
                            </div>
                            <div className="flex items-center gap-3 text-sm text-slate-600 border-b border-slate-50 pb-3">
                                <MapPin size={16} className="text-slate-400"/>
                                <span>{profile.preferences?.timezone || "Restricted by Context"}</span>
                            </div>
                            <div className="flex items-center gap-3 text-sm text-slate-600 pb-2">
                                <User size={16} className="text-slate-400"/>
                                <span>{scope === 'legal' ? (profile.gender_info?.identity || "Not specified") : "Restricted by Policy"}</span>
                            </div>
                        </div>
                    </div>

                    {/* Digital Card UUID */}
                    <div className="bg-transparent border border-slate-200 border-dashed rounded-2xl p-5 relative overflow-hidden group">
                        <div className="relative z-10">
                            <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">Public Router ID (UUID)</p>
                            <p className="text-xs font-mono text-slate-600 bg-slate-100 px-2 py-1 rounded inline-block">{profile.id}</p>
                            <p className="text-[10px] text-slate-400 mt-2">Share this UUID with client apps.</p>
                        </div>
                    </div>
                </aside>

                {/* Right : DATA */}
                <div className="lg:col-span-8 space-y-6">
                    
                    {/* Security Clearance Header */}
                    <div className="bg-white rounded-2xl border border-slate-200 p-6 flex items-center justify-between shadow-sm">
                        <div className="flex items-center gap-3">
                            <div className={`p-2 rounded-lg bg-slate-50 border border-slate-100 ${activeConfig.color}`}>
                                <ContextIcon size={20} />
                            </div>
                            <div>
                                <h3 className="font-bold text-slate-900 text-sm">Active Context: {scope}</h3>
                                <p className="text-xs text-slate-500 mt-0.5">Security Level: <span className="font-bold text-black">{activeConfig.level}</span></p>
                            </div>
                        </div>
                        {scope === 'legal' ? (
                            <span className="px-3 py-1 bg-red-50 text-red-600 text-[10px] font-bold uppercase tracking-widest rounded-full border border-red-100">Highly Sensitive</span>
                        ) : (
                            <span className="px-3 py-1 bg-green-50 text-green-700 text-[10px] font-bold uppercase tracking-widest rounded-full border border-green-100">Filtered</span>
                        )}
                    </div>

                    {/* Protected Vault Data*/}
                    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
                        <div className="px-6 py-4 border-b border-slate-100 bg-slate-50/50 flex justify-between items-center">
                            <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
                                <Shield size={14} className="text-slate-400"/> Vault Data
                            </h3>
                            {scope !== 'legal' && <Lock size={14} className="text-slate-400"/>}
                        </div>
                        
                        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className={`p-5 rounded-xl border ${scope === 'legal' ? 'border-slate-200 bg-white' : 'border-slate-200 border-dashed bg-slate-50'}`}>
                                <span className="block text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">National ID (NRIC)</span>
                                <span className={`font-mono text-lg tracking-widest ${scope === 'legal' ? 'text-black font-bold' : 'text-slate-300'}`}>
                                    {scope === 'legal' ? (profile.identity?.nric || "N/A") : "••••••••••••"}
                                </span>
                            </div>

                            <div className={`p-5 rounded-xl border ${scope === 'legal' ? 'border-slate-200 bg-white' : 'border-slate-200 border-dashed bg-slate-50'}`}>
                                <span className="block text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Native Script</span>
                                {Object.keys(nativeNames).length > 0 ? (
                                    <div className="space-y-2">
                                         {Object.entries(nativeNames).map(([lang, name]) => (
                                            <div key={lang} className="flex justify-between items-center">
                                                <span className="text-xs font-bold text-slate-400 uppercase">{lang}</span>
                                                <span className={`font-serif text-base ${scope === 'legal' ? 'text-black font-medium' : 'text-slate-300 select-none'}`}>
                                                    {scope === 'legal' ? name : '••••••••'}
                                                </span>
                                            </div>
                                         ))}
                                    </div>
                                ) : (
                                    <span className="text-sm text-slate-400 italic">No scripts added</span>
                                )}
                            </div>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {/* Context Matrix */}
                        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col">
                            <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-4 flex items-center gap-2">
                                <CheckCircle size={14} className="text-slate-400"/> Context Matrix
                            </h3>
                            <div className="flex-1 flex flex-col justify-center space-y-3.5">
                                {privacyMatrix.map((item, idx) => (
                                    <div key={idx} className="flex justify-between items-center">
                                        <span className="text-sm font-medium text-slate-600">{item.label}</span>
                                        {item.allowed 
                                            ? <span className="text-xs font-bold text-slate-900 bg-slate-100 px-2 py-0.5 rounded">Visible</span>
                                            : <span className="text-xs font-bold text-slate-400 border border-slate-200 border-dashed px-2 py-0.5 rounded">Hidden</span>
                                        }
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/*  */}
                        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col">
                            <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-4 flex items-center gap-2">
                                <Lock size={14} className="text-slate-400"/> GDPR Controls
                            </h3>
                            <p className="text-xs text-slate-500 mb-6">
                                Manage your data portability
                            </p>
                            <div className="space-y-3 mt-auto">
                                <button onClick={handleExportData} className="w-full flex items-center justify-between p-3 rounded-xl border border-slate-200 hover:border-slate-400 hover:bg-slate-50 transition-all group">
                                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
                                        <Download size={16} className="text-slate-400 group-hover:text-black"/> Export Identity JSON
                                    </div>
                                </button>
                            </div>
                        </div>
                    </div>

                </div>
            </main>
        </div>
    );
};

export default Dashboard;