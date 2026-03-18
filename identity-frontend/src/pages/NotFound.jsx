import { useNavigate } from 'react-router-dom';
import { AlertTriangle } from 'lucide-react';

const NotFound = () => {
    const navigate = useNavigate();
    return (
        <div className="h-screen flex flex-col items-center justify-center bg-slate-50 text-center p-6">
            <div className="w-20 h-20 bg-amber-100 text-amber-500 rounded-full flex items-center justify-center mb-6">
                <AlertTriangle size={40} />
            </div>
            <h1 className="text-4xl font-extrabold text-slate-900 mb-2">404</h1>
            <p className="text-slate-500 mb-8">Oops! The page you're looking for doesn't exist.</p>
            <button 
                onClick={() => navigate('/app')}
                className="px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition"
            >
                Return Home
            </button>
        </div>
    );
};

export default NotFound;