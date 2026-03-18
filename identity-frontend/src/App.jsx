import React from 'react';
import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';
import Register from './pages/Register'; 
import History from './pages/History';
import EditProfile from './pages/EditProfile'; 
import OtherProfile from './pages/OtherProfile';
import Onboarding from './pages/Onboarding';
import api from './api/axios';
import { Toaster } from 'react-hot-toast';
import NotFound from './pages/NotFound';
import Authorize from './pages/Authorize';
import OAuthSandbox from './pages/OAuthSandbox';
import Landing from './pages/Landing';
import DeveloperKeys from './pages/DeveloperKeys';

// if authenticated, access Login/Register will auto go Dashboard
const PublicRoute = () => {
  const isAuthenticated = !!localStorage.getItem('accessToken')
  return isAuthenticated ? <Navigate to="/app" replace /> : <Outlet />;
}

// if not authenticated, access Dashboard will go to Login/Register
const ProtectedRoute = () => {
  const isAuthenticated = !!localStorage.getItem('accessToken'); 
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
}

const OnboardingGuard = () => {
  const [status, setStatus] = React.useState('loading'); // 'loading' | 'onboarded' | 'newbie'

  React.useEffect(() => {
    const checkStatus = async () => {
      try {
        
        const res = await api.get('/api/profiles/me/');
        if (res.data.is_onboarded) {
            setStatus('onboarded');
        } else {
            setStatus('newbie');
        }

      } catch (e) {
        setStatus('error'); 
      }
    };
    checkStatus();
  }, []);

  if (status === 'loading') return <div className="p-10 text-center">Checking Profile...</div>;
  if (status === 'error') return <div className="flex h-screen flex-col items-center justify-center gap-4 text-center bg-white">
        <div className="w-16 h-16 bg-rose-100 text-rose-600 rounded-full flex items-center justify-center">
            <XCircle size={32} />
        </div>
        <div className="font-bold text-slate-900">Authentication Failure</div>
        <p className="text-sm text-slate-500 max-w-xs">Failed to sync profile with Identity Server. Please ensure your token hasn't expired.</p>
        <button onClick={() => { localStorage.clear(); window.location.href='/login' }} className="px-4 py-2 bg-slate-900 text-white rounded-lg text-xs font-bold">Return to Sign In</button>
    </div>;  
  // if without onboard, go onboard
  if (status === 'newbie') return <Navigate to="/app/onboarding" replace />;
  
  
  // pass validation go to dashboard
  return <Outlet />;
};

function App() {
  return (
    <BrowserRouter>
      <Toaster position="top-center" reverseOrder={false} toastOptions={{ duration: 3000 }}/>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/sandbox" element={<OAuthSandbox />} />
        <Route path="/oauth/authorize" element={<Authorize />} />
      
        {/* Public Routes (if have token, skip here) */}
        <Route element={<PublicRoute />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          
        </Route>
        
        {/* Protected Routes (Wrapped in Layout) */}
        <Route path="/app" element={<ProtectedRoute />}>

           {/* Redirect to login if not authenticated */}
           <Route path="onboarding" element={<Onboarding />} />

           <Route element={<OnboardingGuard />}>
              <Route element={<Layout/>}>
                  <Route index element={<Dashboard />} />
                  <Route path="history" element={<History />} />
                  <Route path="edit-profile" element={<EditProfile />} />
                  <Route path="profile/:id" element={<OtherProfile />} />
                  <Route path="developer" element={<DeveloperKeys />} />
              </Route>
           </Route>

           <Route path="*" element={<NotFound />} />
        </Route>
        <Route path="*" element={<Navigate to="/app" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;