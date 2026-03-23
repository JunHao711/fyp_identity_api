import { useState } from 'react';
import api from '../api/axios';
import { useNavigate, Link } from 'react-router-dom';
import { Loader2, Fingerprint, ShieldCheck } from 'lucide-react';
import toast from 'react-hot-toast';

const Register = () => {
    const [formData, setFormData] = useState({
        username: '',
        password: '',
        email: '',
        confirmPassword: ''
    });
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value
        });
    };

    // Calculate password strength (0-5)
    const getStrength = (pass) => {
        let strength = 0;
        if (pass.length > 5) strength += 1;
        if (pass.length > 7) strength += 1;
        if (/[A-Z]/.test(pass)) strength += 1;
        if (/[0-9]/.test(pass)) strength += 1;
        if (/[^A-Za-z0-9]/.test(pass)) strength += 1;
        return strength; 
    };

    const handleRegister = async (e) => {
        e.preventDefault();

        // username cannot contain space or special char
        const usernameRegex = /^[a-zA-Z0-9_]+$/;
        if (!usernameRegex.test(formData.username)) {
            toast.error("Username can only contain letters, numbers, and underscores (no spaces).");
            return;
        }

        // the password length should be at least 8
        if (formData.password.length < 8) {
            toast.error("Password must be at least 8 characters long.");
            return;
        }

        // password should be match with confirmpassword
        if (formData.password !== formData.confirmPassword) {
            toast.error("Passwords do not match.");
            return;
        }
        

        setLoading(true);

        try {
            await api.post('/api/profiles/register/', {
                username: formData.username,
                email: formData.email,
                password: formData.password
            });

            // Success feedback and redirect
            toast.success("Account created successfully! Please sign in.");
            navigate('/login');

        } catch (err) {
            console.error("Full Error:", err.response);
            
            if (err.response && err.response.data) {
                const data = err.response.data;

                if (data.username) {
                    toast.error(`Username error: ${data.username[0]}`);
                    return;
                }

                if (data.email) {
                    toast.error(`Email error: ${data.email[0]}`);
                    return;
                }

                if (data.password) {
                    toast.error(`Password error: ${data.password[0]}`);
                    return;
                }

                if (data.errors) {
                    if (data.errors.username) return toast.error(`Username: ${data.errors.username[0]}`);
                    if (data.errors.email) return toast.error(`Email: ${data.errors.email[0]}`);
                    if (data.errors.password) return toast.error(`Password: ${data.errors.password[0]}`);
                }

                const errorMessages = [];
                for (const key in data) {
                    if (Array.isArray(data[key])) {
                        const formattedKey = key.charAt(0).toUpperCase() + key.slice(1);
                        errorMessages.push(`${formattedKey}: ${data[key][0]}`);
                    }
                }

                if (errorMessages.length > 0) {
                    toast.error(errorMessages[0]);
                    return;
                }
            }
            
            toast.error("Registration failed. Please check your inputs and try again.");
        } finally {
            setLoading(false);
        }
    };

    const strengthScore = getStrength(formData.password);

    return (
        <div className="min-h-screen flex w-full font-sans selection:bg-slate-900 selection:text-white">
            
            {/* * LEFT SIDE: Brand Presentation (Dark Mode)
              * Mirroring the Login page for consistency.
              */}
            <div className="hidden lg:flex w-1/2 bg-slate-950 p-12 flex-col justify-between relative overflow-hidden">
                <div className="absolute top-0 left-0 w-full h-full overflow-hidden z-0">
                    <div className="absolute -top-[20%] -left-[10%] w-[70%] h-[70%] rounded-full bg-slate-800/30 blur-3xl"></div>
                    <div className="absolute bottom-[10%] right-[10%] w-[50%] h-[50%] rounded-full bg-slate-900/50 blur-3xl"></div>
                </div>

                <div className="relative z-10 flex items-center gap-3 text-white">
                    <div className="p-2 bg-white/10 rounded-xl backdrop-blur-sm border border-white/10">
                        <Fingerprint size={24} />
                    </div>
                    <span className="text-xl font-bold tracking-tight">LIMitless ID</span>
                </div>

                <div className="relative z-10 max-w-md">
                    <h1 className="text-4xl font-extrabold text-white leading-tight mb-4">
                        Secure Your Digital Footprint.
                    </h1>
                    <p className="text-slate-400 leading-relaxed text-sm">
                        Create an account to gain full control over how different applications access your fragmented identity.
                    </p>
                </div>

                <div className="relative z-10 flex items-center gap-2 text-slate-500 text-sm font-medium">
                    <ShieldCheck size={18} className="text-emerald-500" />
                    Enterprise-Grade Privacy
                </div>
            </div>

            {/* * RIGHT SIDE: Registration Form Area (The Canvas)
              * Utilizing the same Dot Grid and floating card as the Login page.
              */}
            <div className="w-full lg:w-1/2 flex items-center justify-center bg-[#F8FAFC] relative px-6 py-12 lg:px-12">
                
                {/* Dot Grid Background */}
                <div className="absolute inset-0 z-0 opacity-40" 
                     style={{ backgroundImage: 'radial-gradient(#CBD5E1 1px, transparent 1px)', backgroundSize: '24px 24px' }}>
                </div>

                {/* Registration Card */}
                <div className="w-full max-w-[420px] bg-white p-8 sm:p-10 rounded-3xl border border-slate-200 shadow-[0_8px_30px_rgb(0,0,0,0.04)] relative z-10 animate-fade-in-up">
                    
                    {/* Mobile Logo */}
                    <div className="lg:hidden flex items-center gap-2 mb-8 text-slate-900 justify-center">
                        <div className="p-2 bg-slate-900 text-white rounded-xl">
                            <Fingerprint size={20} />
                        </div>
                        <span className="text-xl font-bold tracking-tight">LIMitless ID</span>
                    </div>

                    <div className="mb-8 text-center lg:text-left">
                        <h2 className="text-2xl font-extrabold text-slate-900 tracking-tight">Create an account</h2>
                        <p className="text-sm text-slate-500 mt-2">Join the secure identity network.</p>
                    </div>
                    
                    <form onSubmit={handleRegister} className="space-y-4">
                        
                        {/* Username Input */}
                        <div className="space-y-1.5">
                            <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Username</label>
                            <input 
                                name="username"
                                type="text" 
                                value={formData.username} 
                                onChange={handleChange}
                                required
                                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                placeholder="Choose a unique username"
                            />
                        </div>

                        {/* Email Input */}
                        <div className="space-y-1.5">
                            <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Email Address</label>
                            <input 
                                name="email"
                                type="email" 
                                value={formData.email} 
                                onChange={handleChange}
                                required
                                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                placeholder="name@domain.com"
                            />
                        </div>
                        
                        {/* Password Input & Strength Meter */}
                        <div className="space-y-1.5">
                            <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Password</label>
                            <input 
                                name="password"
                                type="password" 
                                value={formData.password} 
                                onChange={handleChange}
                                required
                                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                placeholder="Create a strong password"
                            />
                            
                            {/* Password Strength Indicator */}
                            {formData.password && (
                                <div className="pt-2 animate-fade-in">
                                    <div className="flex gap-1 h-1.5">
                                        {[...Array(5)].map((_, i) => (
                                            <div 
                                                key={i}
                                                className={`h-full flex-1 rounded-full transition-all duration-300 ${
                                                    i < strengthScore 
                                                        ? (strengthScore < 3 ? 'bg-rose-500' : strengthScore < 4 ? 'bg-amber-400' : 'bg-emerald-500') 
                                                        : 'bg-slate-100'
                                                }`}
                                            />
                                        ))}
                                    </div>
                                    <p className={`text-[10px] text-right mt-1.5 font-bold uppercase tracking-wider ${
                                        strengthScore < 3 ? 'text-rose-500' : 
                                        strengthScore < 4 ? 'text-amber-500' : 'text-emerald-600'
                                    }`}>
                                        {['Very Weak', 'Weak', 'Fair', 'Good', 'Strong', 'Secure'][strengthScore]}
                                    </p>
                                </div>
                            )}
                        </div>

                        {/* Confirm Password Input */}
                        <div className="space-y-1.5">
                            <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Confirm Password</label>
                            <input 
                                name="confirmPassword"
                                type="password" 
                                value={formData.confirmPassword} 
                                onChange={handleChange}
                                required
                                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                placeholder="Verify your password"
                            />
                        </div>

                        {/* Submit Button */}
                        <button 
                            type="submit" 
                            disabled={loading} 
                            className="w-full flex items-center justify-center gap-2 py-3 px-4 mt-6 bg-slate-900 text-white rounded-xl text-sm font-bold hover:bg-black focus:outline-none focus:ring-4 focus:ring-slate-200 transition-all disabled:opacity-70 disabled:cursor-not-allowed shadow-md"
                        >
                            {loading ? <Loader2 className="animate-spin w-5 h-5" /> : 'Create Account'}
                        </button>
                    </form>

                    {/* Footer */}
                    <div className="mt-8 pt-6 border-t border-slate-100 text-center">
                        <p className="text-sm text-slate-500">
                            Already have an account?{' '}
                            <Link to="/login" className="font-bold text-slate-900 hover:text-slate-700 transition-colors">
                                Sign in here
                            </Link>
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Register;