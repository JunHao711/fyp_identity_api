import { useState, useEffect } from 'react';
import Login from './Login';
import api from './api';
import './App.css'; // You can use standard CSS for now

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(!!localStorage.getItem('access_token'));
  const [profile, setProfile] = useState(null);
  const [context, setContext] = useState('public'); // Default to public
  const [loading, setLoading] = useState(false);

  // Function to fetch data based on selected context
  const fetchProfile = async (selectedContext) => {
    setLoading(true);
    setContext(selectedContext); // Update UI state
    
    try {
      const response = await api.get('profiles/me/', {
        headers: {
            'X-Context-Identity': selectedContext 
        }
      });
      setProfile(response.data);
    } catch (error) {
      if (error.response && error.response.status === 401) {
        console.log("Token expired. Logging out...");
        logout(); // Auto logout if token expires
        return;
      }
      alert("Error: " + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setIsLoggedIn(false);
      setProfile(null);
  };

  // Initial load
  useEffect(() => {
    fetchProfile('public');
  }, []);

  if (!isLoggedIn) {
      return <Login onLoginSuccess={() => setIsLoggedIn(true)} />;
  }

  return (
    <div className="container">
      <div style={{display: 'flex', justifyContent: 'space-between'}}>
        <h1>Identity Dashboard</h1>
        <button onClick={logout} style={{backgroundColor: '#333'}}>Logout</button>
      </div>
      
      {/* 1. The Context Switcher */}
      <div className="switcher">
        <button onClick={() => fetchProfile('legal')} className={context === 'legal' ? 'active' : ''}>
          🏛️ Legal Context
        </button>
        <button onClick={() => fetchProfile('social')} className={context === 'social' ? 'active' : ''}>
          🥳 Social Context
        </button>
        <button onClick={() => fetchProfile('public')} className={context === 'public' ? 'active' : ''}>
          🌐 Public View
        </button>
      </div>

      {/* 2. The Dynamic Profile Card */}
      <div className={`card ${context}`}>
        {loading ? <p>Loading...</p> : (
            profile && (
              <div>
                <p className="badge">Current View: <strong>{profile.context.toUpperCase()}</strong></p>
                
                {/* RENDER DIFFERENTLY BASED ON CONTEXT */}
                
                {profile.context === 'legal' && (
                    <div className="legal-info">
                        <h2>{profile.data.full_legal_name}</h2>
                        <p>Native Script: {profile.data.native_script}</p>
                        <p className="sensitive">ID: {profile.data.legal_id_last4}</p>
                    </div>
                )}

                {profile.context === 'social' && (
                    <div className="social-info">
                        <h2>{profile.data.display_name}</h2>
                        {/* If you have an avatar URL, show it here */}
                        <div className="avatar-placeholder">Avatar</div>
                    </div>
                )}

                {profile.context === 'public' && (
                    <div className="public-info">
                        <p>🔒 {profile.info}</p>
                    </div>
                )}
              </div>
            )
        )}
      </div>
    </div>
  );
}

export default App;