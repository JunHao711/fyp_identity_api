import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import api from '../api/axios';
import { Shield, Check, AlertTriangle, User, Globe, FileText, Fingerprint, Lock } from 'lucide-react';


const Authorize = () => {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const [loading, setLoading] = useState(true);
    const [user, setUser] = useState(null);

    // get request scope and client id
    const scope = searchParams.get('scope') || 'public'; 
    const clientId = searchParams.get('client_id') || 'Unknown App';

    // check if user authenticated
    useEffect(() => {
        const token = localStorage.getItem('accessToken');

        if (window.location.pathname === '/login') {
            return;
        }

        if (!token) {
            
            // if without token, go back to login
            const currentUrl = window.location.pathname + window.location.search;
            navigate(`/login?redirect=${encodeURIComponent(currentUrl)}`, { replace: true });
            return;
        }
        
        const checkSession = async () => {
            try {
                // let user know the preview data
                const res = await api.get('/api/profiles/me/', {
                    headers: { 'X-Context-Identity': scope } 
                });
                setUser(res.data);
                setLoading(false);
            } catch (err) {
                navigate(`/login?redirect=${encodeURIComponent(window.location.pathname + window.location.search)}`);
            }
        };
        checkSession();
    }, [navigate, scope]);

    const handleApprove = async() => {
        try
        {
            await api.post('/api/profiles/consents/', {
                app_name: clientId,
                client_id: clientId,
                scope: scope
            });
            const mockAuthCode = "lim_auth_" + Math.random().toString(36).substr(2, 9);
            navigate(`/sandbox?success=true&code=${mockAuthCode}&uuid=${user.id}&granted_scope=${scope}`);
        }catch(err)
        {
            console.error("Failed to record consent", err)
            const mockAuthCode = "lim_auth_" + Math.random().toString(36).substr(2, 9);
            navigate(`/sandbox?success=true&code=${mockAuthCode}&uuid=${user.id}&granted_scope=${scope}`);
        }
    };

    const handleDeny = () => {
        navigate('/sandbox?error=access_denied');
    };

    if (loading) return (
        <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center font-mono">
            <Fingerprint className="text-emerald-500 animate-pulse mb-4" size={48} />
            <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">Intercepting Auth Request...</span>
        </div>
    )

    return (
        <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-6 font-sans">
            
            <div className="w-full max-w-lg bg-white rounded-3xl shadow-2xl overflow-hidden border border-slate-200 animate-fade-in-up">
                
                {/* Header (Branded) */}
                <div className="bg-slate-950 p-8 text-center relative overflow-hidden">
                    <div className="absolute top-0 left-0 w-full h-1 bg-emerald-500"></div>
                    <div className="w-14 h-14 bg-white rounded-2xl flex items-center justify-center mx-auto mb-5 shadow-lg relative z-10">
                        <Fingerprint size={28} className="text-slate-900" />
                    </div>
                    <h2 className="text-2xl font-bold text-white tracking-tight">Authorization Request</h2>
                    <p className="text-slate-400 text-sm mt-2">
                        <span className="text-white font-bold">{clientId}</span> wants to access your LIMitless ID.
                    </p>
                </div>

                {/* Scope Warning */}
                <div className="p-6 bg-amber-50/50 border-b border-amber-100 flex gap-4 items-start">
                    <AlertTriangle className="text-amber-600 shrink-0 mt-0.5" size={20} />
                    <div>
                        <h4 className="text-xs font-bold text-amber-800 uppercase tracking-widest">Requested Context: {scope}</h4>
                        <p className="text-sm text-amber-700/80 mt-1 leading-relaxed">
                            This application is requesting detailed access to your <strong>{scope}</strong> profile attributes. 
                            Review the payload before approving.
                        </p>
                    </div>
                </div>

                {/* Data Preview */}
                <div className="p-8">
                    <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-3">Payload Preview</p>
                    <div className="bg-slate-50 p-5 rounded-2xl border border-slate-200 space-y-4 shadow-inner">
                        <div className="flex justify-between items-center border-b border-slate-200/60 pb-3">
                            <span className="text-xs font-bold text-slate-500 uppercase flex items-center gap-2"><User size={14}/> Resolved Name</span>
                            <span className="text-sm font-bold text-slate-900">{user.identity?.full_name || user.atomic_names?.nickname || user.username}</span>
                        </div>
                        {scope === 'legal' && (
                            <div className="flex justify-between items-center border-b border-slate-200/60 pb-3">
                                <span className="text-xs font-bold text-rose-600 uppercase flex items-center gap-2"><FileText size={14}/> NRIC / ID</span>
                                <span className="text-sm font-bold text-rose-700 font-mono bg-rose-50 px-2 py-0.5 rounded border border-rose-100">{user.identity?.nric || 'Not Set'}</span>
                            </div>
                        )}
                        <div className="flex justify-between items-center">
                            <span className="text-xs font-bold text-slate-500 uppercase flex items-center gap-2"><Globe size={14}/> Email Route</span>
                            <span className="text-sm font-bold text-slate-700">{user.email || '******@***.com'}</span>
                        </div>
                    </div>
                    
                    <div className="mt-6 flex items-start gap-3">
                        <Lock size={14} className="text-slate-400 shrink-0 mt-0.5" />
                        <p className="text-[10px] text-slate-500 uppercase tracking-wider font-bold">
                            By approving, this transaction will be immutably recorded in your Audit Trail.
                        </p>
                    </div>
                </div>

                {/* Actions */}
                <div className="p-8 pt-0 flex gap-4">
                    <button onClick={handleDeny} className="flex-1 py-3.5 bg-white text-slate-700 border border-slate-200 rounded-xl font-bold hover:bg-slate-50 transition-colors shadow-sm">
                        Deny Access
                    </button>
                    <button onClick={handleApprove} className="flex-1 py-3.5 bg-emerald-500 text-white rounded-xl font-bold hover:bg-emerald-600 transition-colors flex items-center justify-center gap-2 shadow-md">
                        Approve <Check size={18} />
                    </button>
                </div>
            </div>
            
            <p className="mt-8 text-[10px] font-mono font-bold text-slate-400 uppercase tracking-widest">
                Protected by LIMitless ID
            </p>
        </div>
    );
};

export default Authorize;