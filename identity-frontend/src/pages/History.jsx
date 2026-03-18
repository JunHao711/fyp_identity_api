import React, { useState, useEffect } from 'react';
import api from '../api/axios';
import { 
    Clock, AlertTriangle, CheckCircle, 
    ArrowLeft, Loader2, ChevronLeft, ChevronRight,
    ChevronDown, ChevronUp, Filter, Hash
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const History = () => {
    const [logs, setLogs] = useState([]);
    const [loading, setLoading] = useState(true);
    
    // Pagination States
    const [nextUrl, setNextUrl] = useState(null);
    const [prevUrl, setPrevUrl] = useState(null);
    const [totalCount, setTotalCount] = useState(0);

    // Filter & UI States
    const [filterContext, setFilterContext] = useState('ALL');
    const [filterStatus, setFilterStatus] = useState('ALL');
    const [expandedLogId, setExpandedLogId] = useState(null); 

    const navigate = useNavigate();

    // fetch history audit log
    const fetchHistory = async (url = '/api/profiles/me/history/') => {
        setLoading(true);
        try {
            const targetUrl = url.replace(import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000', '');
            const response = await api.get(targetUrl);
            
            if (response.data && response.data.results) {
                setLogs(response.data.results);
                setNextUrl(response.data.next);
                setPrevUrl(response.data.previous);
                setTotalCount(response.data.count);
            } else {
                setLogs(response.data);
                setNextUrl(null);
                setPrevUrl(null);
                setTotalCount(response.data.length || 0);
            }
        } catch (error) {
            console.error("Failed to load history", error);
            if (error.response?.status === 401) navigate('/login');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchHistory();
    }, [navigate]);

    const filteredLogs = logs.filter(log => {
        const matchContext = filterContext === 'ALL' || (log.context_accessed || '').toLowerCase() === filterContext.toLowerCase();
        const matchStatus = filterStatus === 'ALL' || log.status === filterStatus;
        return matchContext && matchStatus;
    });

    const toggleExpand = (id) => {
        setExpandedLogId(prev => prev === id ? null : id);
    };

    return (
        <div className="min-h-screen bg-[#FAFAFA] font-sans selection:bg-black selection:text-white pb-20">
            
            <header className="bg-white border-b border-slate-200 sticky top-0 z-40">
                <div className="max-w-6xl mx-auto px-6 h-16 flex items-center gap-4">
                    <button onClick={() => navigate('/app')} className="p-2 text-slate-400 hover:text-black transition-colors rounded-lg hover:bg-slate-50">
                        <ArrowLeft size={20} />
                    </button>
                    <div className="h-6 w-px bg-slate-200 mx-2"></div>
                    <h1 className="font-bold text-slate-900 tracking-tight">Access Audit Trail</h1>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-6 mt-8 animate-fade-in">
                
                <div className="mb-8 flex flex-col md:flex-row md:items-end justify-between gap-6">
                    <div>
                        <h2 className="text-2xl font-bold text-slate-900 tracking-tight mb-2">System Transparency Log</h2>
                        <p className="text-sm text-slate-500 max-w-2xl">
                            Immutable cryptographic record of all cross-entity queries directed at your identity endpoints.
                        </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                        <div className="flex items-center bg-white border border-slate-200 rounded-lg px-3 py-2 shadow-sm hover:border-slate-300 transition-colors">
                            <Filter size={14} className="text-slate-400 mr-2" />
                            <select 
                                className="bg-transparent outline-none text-[10px] font-bold uppercase tracking-widest text-slate-700 cursor-pointer appearance-none"
                                value={filterContext}
                                onChange={(e) => setFilterContext(e.target.value)}
                            >
                                <option value="ALL">ALL CONTEXTS</option>
                                <option value="PUBLIC">PUBLIC</option>
                                <option value="SOCIAL">SOCIAL</option>
                                <option value="PROFESSIONAL">PROFESSIONAL</option>
                                <option value="RELIGIOUS">RELIGIOUS</option>
                                <option value="LEGAL">LEGAL</option>
                            </select>
                        </div>
                        <div className="flex items-center bg-white border border-slate-200 rounded-lg px-3 py-2 shadow-sm hover:border-slate-300 transition-colors">
                            <select 
                                className="bg-transparent outline-none text-[10px] font-bold uppercase tracking-widest text-slate-700 cursor-pointer appearance-none"
                                value={filterStatus}
                                onChange={(e) => setFilterStatus(e.target.value)}
                            >
                                <option value="ALL">ALL STATUS</option>
                                <option value="SUCCESS">GRANTED ONLY</option>
                                <option value="DENIED">BLOCKED ONLY</option>
                            </select>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden flex flex-col relative min-h-[400px]">
                    
                    {loading && (
                        <div className="absolute inset-0 z-10 bg-white/60 backdrop-blur-sm flex items-center justify-center">
                            <Loader2 className="w-8 h-8 text-slate-400 animate-spin" />
                        </div>
                    )}

                    <div className="hidden md:grid grid-cols-12 gap-4 px-8 py-4 border-b border-slate-100 bg-slate-50/50 text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                        <div className="col-span-3">Timestamp</div>
                        <div className="col-span-3">Target Actor</div>
                        <div className="col-span-3">Requested Context</div>
                        <div className="col-span-2">Resolution Status</div>
                        <div className="col-span-1 text-right">Details</div>
                    </div>

                    <div className="flex-1">
                        {filteredLogs.length === 0 && !loading ? (
                            <div className="p-16 text-center flex flex-col items-center justify-center h-full">
                                <Clock size={32} className="text-slate-300 mb-4" />
                                <p className="text-sm font-medium text-slate-500">No data matches your current filters.</p>
                            </div>
                        ) : (
                            <div className="divide-y divide-slate-100">
                                {filteredLogs.map((log) => {
                                    const ctx = log.context_accessed?.toLowerCase();
                                    let ctxColor = "bg-slate-50 text-slate-600 border-slate-200";
                                    if (ctx === 'legal') ctxColor = "bg-rose-50 text-rose-700 border-rose-200";
                                    else if (ctx === 'professional') ctxColor = "bg-blue-50 text-blue-700 border-blue-200";
                                    else if (ctx === 'social') ctxColor = "bg-violet-50 text-violet-700 border-violet-200";
                                    else if (ctx === 'religious') ctxColor = "bg-amber-50 text-amber-700 border-amber-200";

                                    const actorName = log.actor_username || log.actor__username || log.actor || "Unknown";
                                    const isExpanded = expandedLogId === log.id;

                                    return (
                                        <div key={log.id} className={`flex flex-col transition-colors ${isExpanded ? 'bg-slate-50/50' : 'hover:bg-slate-50/50'}`}>
                                            <div 
                                                className="grid grid-cols-1 md:grid-cols-12 gap-4 px-6 md:px-8 py-5 cursor-pointer items-center"
                                                onClick={() => toggleExpand(log.id)}
                                            >
                                                <div className="md:col-span-3 flex md:block items-center justify-between">
                                                    <span className="md:hidden text-[10px] font-bold text-slate-400 uppercase tracking-widest">Time</span>
                                                    <span className="text-xs font-mono text-slate-500">
                                                        {new Date(log.timestamp).toLocaleString('en-US', { 
                                                            month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' 
                                                        })}
                                                    </span>
                                                </div>
                                                <div className="md:col-span-3 flex md:block items-center justify-between mt-2 md:mt-0">
                                                    <span className="md:hidden text-[10px] font-bold text-slate-400 uppercase tracking-widest">Actor</span>
                                                    <div className="flex items-center gap-2">
                                                        <div className="w-6 h-6 rounded-full bg-white flex items-center justify-center border border-slate-200 shadow-sm">
                                                            <span className="text-[10px] font-bold text-slate-600">
                                                                {actorName[0].toUpperCase()}
                                                            </span>
                                                        </div>
                                                        <span className="font-semibold text-sm text-slate-900">{actorName}</span>
                                                    </div>
                                                </div>
                                                <div className="md:col-span-3 flex md:block items-center justify-between mt-2 md:mt-0">
                                                    <span className="md:hidden text-[10px] font-bold text-slate-400 uppercase tracking-widest">Context</span>
                                                    <span className={`px-2.5 py-1 rounded text-[10px] font-bold uppercase tracking-widest border ${ctxColor}`}>
                                                        {log.context_accessed}
                                                    </span>
                                                </div>
                                                <div className="md:col-span-2 flex md:block items-center justify-between mt-2 md:mt-0">
                                                    <span className="md:hidden text-[10px] font-bold text-slate-400 uppercase tracking-widest">Status</span>
                                                    <div className="flex items-center gap-2">
                                                        {log.status === 'SUCCESS' ? (
                                                            <>
                                                                <CheckCircle size={14} className="text-emerald-500" />
                                                                <span className="text-xs font-bold text-emerald-600">GRANTED</span>
                                                            </>
                                                        ) : (
                                                            <>
                                                                <AlertTriangle size={14} className="text-red-500" />
                                                                <span className="text-xs font-bold text-red-600">BLOCKED</span>
                                                            </>
                                                        )}
                                                    </div>
                                                </div>
                                                <div className="md:col-span-1 hidden md:flex justify-end text-slate-400">
                                                    <div className={`p-1.5 rounded-md transition-colors ${isExpanded ? 'bg-slate-200 text-slate-700' : 'hover:bg-slate-200'}`}>
                                                        {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                                                    </div>
                                                </div>
                                            </div>

                                            {/* Log detail */}
                                            {isExpanded && (
                                                <div className="px-6 md:px-8 pb-6 animate-fade-in-up">
                                                    <div className="bg-slate-50/80 rounded-xl p-5 border border-slate-200 shadow-sm">
                                                        <h4 className="text-[10px] text-slate-500 font-bold uppercase tracking-widest mb-4 flex items-center gap-2">
                                                            <Hash size={12}/> Cryptographic Payload & Request Trace
                                                        </h4>
                                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-5">
                                                            <div className="space-y-1.5">
                                                                <span className="block text-[10px] text-slate-400 font-bold uppercase tracking-wider">Trace ID</span>
                                                                <span className="block text-xs text-slate-700 font-mono break-all">{log.trace_id || 'N/A'}</span>
                                                            </div>
                                                            <div className="space-y-1.5">
                                                                <span className="block text-[10px] text-slate-400 font-bold uppercase tracking-wider">Client IP Address</span>
                                                                <span className="block text-xs text-slate-700 font-mono">{log.ip_address || 'N/A'}</span>
                                                            </div>
                                                            <div className="space-y-1.5">
                                                                <span className="block text-[10px] text-slate-400 font-bold uppercase tracking-wider">Target API Endpoint</span>
                                                                <span className="block text-xs text-slate-700 font-mono break-all">{log.path || 'N/A'}</span>
                                                            </div>
                                                            <div className="space-y-1.5">
                                                                <span className="block text-[10px] text-slate-400 font-bold uppercase tracking-wider">System Event Hook</span>
                                                                <span className="block text-xs text-slate-700 font-medium">{log.reason || 'N/A'}</span>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    );
                                })}
                            </div>
                        )}
                    </div>

                    <div className="border-t border-slate-100 bg-slate-50/50 px-6 py-4 flex flex-col sm:flex-row items-center justify-between gap-4 mt-auto">
                        <p className="text-xs font-bold text-slate-400 uppercase tracking-widest">
                            Page Records: <span className="text-slate-900 font-mono ml-1">{filteredLogs.length}</span>
                            <span className="mx-2">|</span> 
                            Total Server Records: <span className="text-slate-900 font-mono ml-1">{totalCount}</span>
                        </p>
                        
                        <div className="flex items-center gap-2">
                            <button 
                                onClick={() => fetchHistory(prevUrl)}
                                disabled={!prevUrl || loading}
                                className="flex items-center gap-1 px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-bold text-slate-700 hover:bg-slate-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                <ChevronLeft size={16} /> Prev
                            </button>
                            <button 
                                onClick={() => fetchHistory(nextUrl)}
                                disabled={!nextUrl || loading}
                                className="flex items-center gap-1 px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-bold text-slate-700 hover:bg-slate-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                Next <ChevronRight size={16} />
                            </button>
                        </div>
                    </div>

                </div>
            </main>
        </div>
    );
};

export default History;