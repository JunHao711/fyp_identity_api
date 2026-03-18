import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Terminal, Shield, Zap, BookOpen, Key, Fingerprint, ArrowRight, Github } from 'lucide-react';

const Landing = () => {
    const navigate = useNavigate();
    // 动态获取你的后端地址，用于跳转 Swagger 文档
    const apiUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

    return (
        <div className="min-h-screen bg-slate-950 font-sans text-slate-300 selection:bg-emerald-500 selection:text-white overflow-x-hidden">
            
            {/* 顶栏 Navigation */}
            <nav className="fixed top-0 w-full z-50 bg-slate-950/80 backdrop-blur-md border-b border-white/5">
                <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 bg-white rounded-lg flex items-center justify-center shadow-[0_0_15px_rgba(255,255,255,0.2)]">
                            <Fingerprint size={18} className="text-slate-900" />
                        </div>
                        <span className="font-bold text-lg text-white tracking-widest uppercase">
                            LIMitless<span className="text-slate-500">ID</span>
                        </span>
                    </div>
                    
                    <div className="hidden md:flex items-center gap-8 text-sm font-bold text-slate-400">
                        <a href={`${apiUrl}/api/docs/`} target="_blank" rel="noreferrer" className="hover:text-white transition-colors flex items-center gap-2">
                            <BookOpen size={16} /> API Docs (Swagger)
                        </a>
                        <button onClick={() => navigate('/sandbox')} className="hover:text-white transition-colors flex items-center gap-2">
                            <Terminal size={16} /> OAuth Sandbox
                        </button>
                    </div>

                    <div className="flex items-center gap-4">
                        <button onClick={() => navigate('/login')} className="text-sm font-bold text-slate-300 hover:text-white transition-colors">
                            Sign In
                        </button>
                        <button onClick={() => navigate('/register')} className="text-sm font-bold bg-white text-slate-900 px-4 py-2 rounded-lg hover:bg-slate-200 transition-colors shadow-[0_0_15px_rgba(255,255,255,0.1)]">
                            Get API Key
                        </button>
                    </div>
                </div>
            </nav>

            {/* 英雄区 Hero Section */}
            <main className="max-w-7xl mx-auto px-6 pt-32 pb-20 grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
                
                {/* 左侧 Copywriting */}
                <div className="space-y-8 relative z-10">
                    <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-mono font-bold uppercase tracking-wider">
                        <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                        v1.0 Production Ready
                    </div>
                    
                    <h1 className="text-5xl md:text-6xl font-extrabold text-white leading-tight">
                        Identity infrastructure for <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-cyan-400">modern platforms.</span>
                    </h1>
                    
                    <p className="text-lg text-slate-400 max-w-xl leading-relaxed">
                        A zero-trust, industrial-grade OAuth 2.0 Identity Provider. Integrate secure authentication, role-based access control, and user profile management into your app in minutes.
                    </p>

                    <div className="flex flex-wrap items-center gap-4 pt-4">
                        <button onClick={() => navigate('/register')} className="flex items-center gap-2 bg-emerald-500 text-slate-950 px-6 py-3 rounded-xl font-bold hover:bg-emerald-400 transition-all shadow-[0_0_20px_rgba(16,185,129,0.3)]">
                            Start Integrating <ArrowRight size={18} />
                        </button>
                        <button onClick={() => navigate('/sandbox')} className="flex items-center gap-2 bg-slate-900 border border-slate-700 text-white px-6 py-3 rounded-xl font-bold hover:bg-slate-800 transition-all">
                            Test in Sandbox
                        </button>
                    </div>
                </div>

                {/* 右侧 Code Mockup */}
                <div className="relative">
                    <div className="absolute inset-0 bg-gradient-to-tr from-emerald-500/20 to-blue-500/20 blur-3xl -z-10 rounded-full"></div>
                    <div className="bg-[#0D1117] border border-slate-800 rounded-2xl shadow-2xl overflow-hidden">
                        <div className="bg-slate-900/80 px-4 py-3 border-b border-slate-800 flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-rose-500"></div>
                            <div className="w-3 h-3 rounded-full bg-amber-500"></div>
                            <div className="w-3 h-3 rounded-full bg-emerald-500"></div>
                            <span className="ml-2 text-xs font-mono text-slate-500">POST /api/auth/token/</span>
                        </div>
                        <div className="p-6 overflow-x-auto text-xs font-mono leading-relaxed">
                            <span className="text-rose-400">curl</span> <span className="text-emerald-300">-X POST</span> <span className="text-blue-300">https://limitless-id.dev/api/auth/token/</span> \ <br/>
                            <span className="text-slate-400">  -H</span> <span className="text-amber-300">"Content-Type: application/json"</span> \ <br/>
                            <span className="text-slate-400">  -d</span> <span className="text-amber-300">'{'{'}'</span><br/>
                            <span className="text-blue-300">    "client_id"</span>: <span className="text-amber-300">"your_client_id"</span>,<br/>
                            <span className="text-blue-300">    "client_secret"</span>: <span className="text-amber-300">"your_client_secret"</span>,<br/>
                            <span className="text-blue-300">    "grant_type"</span>: <span className="text-amber-300">"authorization_code"</span>,<br/>
                            <span className="text-blue-300">    "code"</span>: <span className="text-amber-300">"auth_code_from_sandbox"</span><br/>
                            <span className="text-amber-300">  {'}'}'</span><br/><br/>
                            <span className="text-slate-500"># Response: 200 OK</span><br/>
                            <span className="text-slate-300">{'{'}</span><br/>
                            <span className="text-blue-300">  "access_token"</span>: <span className="text-amber-300">"eyJhbGciOiJIUzI1..."</span>,<br/>
                            <span className="text-blue-300">  "token_type"</span>: <span className="text-amber-300">"Bearer"</span>,<br/>
                            <span className="text-blue-300">  "expires_in"</span>: <span className="text-rose-400">3600</span><br/>
                            <span className="text-slate-300">{'}'}</span>
                        </div>
                    </div>
                </div>
            </main>

            {/* 功能亮点 Features */}
            <section className="border-t border-white/5 bg-slate-900/50 py-20">
                <div className="max-w-7xl mx-auto px-6 grid grid-cols-1 md:grid-cols-3 gap-8">
                    <div className="bg-slate-950 border border-slate-800 p-6 rounded-2xl">
                        <Shield className="text-blue-400 mb-4" size={32} />
                        <h3 className="text-lg font-bold text-white mb-2">Zero-Trust Architecture</h3>
                        <p className="text-sm text-slate-400">JWT-based stateless authentication with strict CORS policies and secure HTTP-only cookie handling.</p>
                    </div>
                    <div className="bg-slate-950 border border-slate-800 p-6 rounded-2xl">
                        <Key className="text-amber-400 mb-4" size={32} />
                        <h3 className="text-lg font-bold text-white mb-2">OAuth 2.0 Compliant</h3>
                        <p className="text-sm text-slate-400">Fully standard Authorization Code flows. Seamless integration with Google and custom third-party clients.</p>
                    </div>
                    <div className="bg-slate-950 border border-slate-800 p-6 rounded-2xl">
                        <Zap className="text-emerald-400 mb-4" size={32} />
                        <h3 className="text-lg font-bold text-white mb-2">High Performance</h3>
                        <p className="text-sm text-slate-400">Powered by Django REST Framework and PostgreSQL, containerized with Docker for sub-millisecond local routing.</p>
                    </div>
                </div>
            </section>
        </div>
    );
};

export default Landing;