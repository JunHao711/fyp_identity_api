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
import TestClient from './pages/ThirdPartyApp/TestClient';
import Authorize from './pages/Authorize';
import TestShop from './pages/ThirdPartyApp/TestShop';

const PublicRoute = () => {
  const isAuthenticated = !!localStorage.getItem('accessToken')
  return isAuthenticated ? <Navigate to="/" replace /> : <Outlet />;
}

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
  if (status === 'error') return <div className="flex h-screen items-center justify-center text-red-500">Failed to load profile. Please check your connection or login again.</div>;
  
  // if without onboard, go onboard
  if (status === 'newbie') return <Navigate to="/onboarding" replace />;
  
  
  // pass validation go to dashboard
  return <Outlet />;
};

function App() {
  return (
    <BrowserRouter>
      <Toaster position="top-center" reverseOrder={false} />
      <Routes>

        <Route path="/test-client" element={<TestClient />} />
        <Route path="/test-shop" element={<TestShop />} />
        <Route path="/oauth/authorize" element={<Authorize />} />
        
        {/* === Public Routes (No Layout) === */}
        <Route element={<PublicRoute />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
        
        {/* === Protected Routes (Wrapped in Layout) === */}
        <Route element={<ProtectedRoute />}>
          
           {/* Redirect to login if not authenticated */}
           <Route path="/onboarding" element={<Onboarding />} />
           <Route element={<OnboardingGuard />}>
              <Route element={<Layout/>}>
                  <Route path="/" element={<Dashboard />} />
                  <Route path="/history" element={<History />} />
                  <Route path="/edit-profile" element={<EditProfile />} />
                  <Route path="/profile/:id" element={<OtherProfile />} />
              </Route>
           </Route>
           <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;