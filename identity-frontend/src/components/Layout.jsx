import React, { useState, useEffect } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, History, LogOut, Globe, Settings, Fingerprint, Terminal, Menu, X } from 'lucide-react';
import api from '../api/axios';

const Layout = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [myId, setMyId] = useState(null);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  // fetch user uuid for profile preview
  useEffect(() => {
      const fetchMyId = async () => {
          try {
              const res = await api.get('/api/profiles/me/');
              setMyId(res.data.id);
          } catch (e) {
              console.error("Failed to fetch UUID for navigation", e);
          }
      };
      fetchMyId();
  }, []);

  useEffect(() => {
    setIsMobileMenuOpen(false);
  }, [location]);

  const isActive = (path) => {
      if (path.startsWith('/profile/') && location.pathname.startsWith('/profile/')) return true;
      return location.pathname === path;
  };

  const navItems = [
    { icon: LayoutDashboard, label: 'Control Center', path: '/app' },
    { icon: Globe, label: 'Identity Passport', path: myId ? `/app/profile/${myId}` : '#' },
    { icon: History, label: 'Audit Trail', path: '/app/history' },
    { icon: Settings, label: 'Security & Settings', path: '/app/edit-profile' },
    { icon: Terminal, label: 'OAuth Sandbox', path: '/sandbox' },
    { icon: Terminal, label: 'Developer Access', path: '/app/developer' }
    
  ];

  return (
    <div className="flex h-screen w-full bg-[#FAFAFA] font-sans overflow-hidden selection:bg-slate-900 selection:text-white">
        
       {isMobileMenuOpen && (
           <div 
               className="fixed inset-0 bg-black/60 z-40 md:hidden transition-opacity duration-300"
               onClick={() => setIsMobileMenuOpen(false)}
           />
       )}

       {/* Sidebar */}
      <aside className={`
          ${isMobileMenuOpen ? 'translate-x-0' : '-translate-x-full'} 
          md:translate-x-0 
          fixed md:relative inset-y-0 left-0 
          w-72 md:w-64 
          bg-slate-950 text-white 
          flex flex-col flex-shrink-0 
          z-50 md:z-20 
          shadow-2xl md:shadow-none
          transition-transform duration-300 ease-in-out
      `}>           
           
           {/* Logo Section */}
           <div className="h-20 flex items-center justify-between gap-3 px-6 border-b border-white/10 bg-slate-950">
               <div className="flex items-center gap-3">
                    <div className="w-8 h-8 bg-white rounded-lg flex items-center justify-center shadow-sm">
                        <Fingerprint size={18} className="text-slate-900" />
                    </div>
                    <h1 className="font-bold text-lg tracking-widest uppercase">LIMitless<span className="text-slate-500 font-medium">ID</span></h1>
               </div>
               <button onClick={() => setIsMobileMenuOpen(false)} className="md:hidden text-slate-500 hover:text-white">
                   <X size={20} />
               </button>
           </div>

           {/* Navigation Links */}
           <nav className="flex-1 py-8 px-4 space-y-2 overflow-y-auto custom-scrollbar">
               {navItems.map((item) => {
                 if (item.path === '#') return null;

                 const active = isActive(item.path);
                 return (
                     <button 
                        key={item.path}
                        onClick={() => navigate(item.path)}
                        className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-bold transition-all duration-200
                          ${active 
                            ? 'bg-white text-slate-900 shadow-sm' 
                            : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
                     >
                         <item.icon size={18} className={active ? "text-slate-900" : "text-slate-400"} />
                         <span>{item.label}</span>
                     </button>
                 );
               })}
           </nav>

           {/* User Status & Logout */}
           <div className="p-4 border-t border-white/10 bg-slate-950">
               <button 
                onClick={() => { localStorage.clear(); navigate('/login'); }}
                className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors text-sm font-bold mt-2"
               >
                   <LogOut size={16} />
                   <span>Sign Out</span>
               </button>
           </div>
       </aside>

       {/* Main Content Area */}
       <main className="flex-1 relative flex flex-col min-w-0 overflow-hidden bg-[#FAFAFA]">
            <header className="h-16 border-b border-slate-200 bg-white flex items-center justify-between px-4 flex-shrink-0 md:hidden sticky top-0 z-30">
                <div className="flex items-center gap-2">
                    <div className="w-7 h-7 bg-slate-950 rounded-lg flex items-center justify-center shadow-sm">
                        <Fingerprint size={16} className="text-white" />
                    </div>
                    <h1 className="font-bold text-base tracking-widest uppercase text-slate-950">LIMitless<span className="text-slate-500 font-medium">ID</span></h1>
                </div>
                <button 
                    onClick={() => setIsMobileMenuOpen(true)}
                    className="p-2 rounded-lg bg-slate-100 text-slate-900 hover:bg-slate-200"
                >
                    <Menu size={20} />
                </button>
            </header>

            {/* Content Outlet */}
            <div className="flex-1 overflow-y-auto custom-scrollbar">
                <Outlet />
            </div>
       </main>
    </div>
  );
};

export default Layout;