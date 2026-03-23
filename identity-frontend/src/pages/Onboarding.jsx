import { useState, useEffect } from 'react';
import api from '../api/axios';
import { 
    ArrowRight, User, Globe, Camera, LogOut, CheckCircle, 
    Briefcase, Link as LinkIcon, ArrowLeft, ShieldCheck, Loader2,Fingerprint
} from 'lucide-react';
import { LOCALES } from '../utils/languages';
import toast from 'react-hot-toast';

// Define the steps for the progress bar
const STEPS = [
    { id: 1, label: 'Legal Identity' },
    { id: 2, label: 'Work' },
    { id: 3, label: 'Social & Community' },
    { id: 4, label: 'Photo' }
];

const Onboarding = () => {
    const [step, setStep] = useState(1); 
    const [loading, setLoading] = useState(true);
    const [submitting, setSubmitting] = useState(false);

    // Form Data Structure
    const [formData, setFormData] = useState({
        atomic_names: { 
            given: '', 
            family: '', 
            maiden_name: '',
            honorifics: '',
            nickname: '', 
            professional_alias: '' ,
            religious_name: ''
        },
        gender_identity: '',
        preferences: { 
            name_order: 'family_first', 
            locale: 'en-US', 
            timezone: 'Asia/Singapore', 
            show_email_professional: true 
        },
        nric: '',
        pronouns: 'Not Specified',
        email: '',
        links: [] 
    });

    // Temporary state for the "First Link" input
    const [firstLink, setFirstLink] = useState({ url: '', label: '' });
    const [avatarFile, setAvatarFile] = useState(null);
    const [previewImage, setPreviewImage] = useState(null);

    // 1. Fetch Basic Data
    useEffect(() => {
        const fetchMe = async () => {
            try {
                const res = await api.get('/api/profiles/me/');
                const data = res.data;
                const userTimeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
                
                setFormData(prev => ({
                    ...prev,
                    atomic_names: {
                        given: data.atomic_names?.given || '',
                        family: data.atomic_names?.family || '',
                        nickname: data.atomic_names?.nickname || '',
                        religious_name: data.atomic_names?.religious_name || '',
                        professional_alias: data.atomic_names?.professional_alias || '',
                        maiden_name: data.atomic_names?.maiden_name || '',
                        honorifics: data.atomic_names?.honorifics || ''
                    },
                    preferences: {
                        ...prev.preferences,
                        locale: data.preferences?.locale || 'en-US',
                        timezone:userTimeZone || 'Asia/Singapore',
                        show_email_professional: data.preferences?.show_email_professional ?? true
                    },
                    email: data.email || ''
                }));
            } catch (error) {
                console.error("Fetch error", error);
                toast.error("Failed to load user profile.");
            } finally {
                setLoading(false);
            }
        };
        fetchMe();
    }, []);

    // handler
    const handleTextChange = (section, field, value) => {
        setFormData(prev => ({ 
            ...prev, 
            [section]: { ...prev[section], [field]: value } 
        }));
    };

    const handleRootChange = (field,value) => {
        setFormData(prev => ({ ...prev, [field]: value }));
    };

    const handlePrefChange = (field, value) => {
        setFormData(prev => ({
            ...prev,
            preferences: { ...prev.preferences, [field]: value }
        }));
    };

    const handleFileChange = (e) => {
        const file = e.target.files[0];
        if (file) {
            setAvatarFile(file);
            setPreviewImage(URL.createObjectURL(file));
        }
    };

    const handleFinish = async () => {

        const isConfirmed = window.confirm(
            "⚠️ CRITICAL SECURITY WARNING ⚠️\n\n" +
            "You are about to permanently seal your Legal Identity (Name & NRIC) into the Zero-Trust Vault.\n\n" +
            "Once sealed, these core attributes CANNOT be changed freely. Do you confirm your legal information is 100% accurate?"
        );
        if (!isConfirmed) return;
        
        setSubmitting(true);
        try {
            // Construct Links Payload (If user added one)
            const finalLinks = [];
            if (firstLink.url) {
                finalLinks.push({
                    provider: 'website',
                    url: firstLink.url,
                    label: firstLink.label || 'My Portfolio',
                    context_type: 'public'
                });
            }

            // Prepare Final Payload
            const payload = {
                atomic_names: formData.atomic_names,
                preferences: formData.preferences,
                identity: {
                    nric: formData.nric
                },
                pronouns: formData.pronouns,
                links: finalLinks,
                change_reason: "Initial Onboarding Setup",
                gender_identity: formData.gender_identity
            };

            // Save Text Data (Triggers is_onboarded=True in backend)
            await api.put('/api/profiles/me/', payload);

            // Upload Avatar
            if (avatarFile) {
                const uploadData = new FormData();
                uploadData.append('avatar', avatarFile);
                await api.patch('/api/profiles/me/', uploadData, { 
                    headers: { 'Content-Type': 'multipart/form-data' } 
                });
            }

            toast.success("Profile setup complete!");
            setTimeout(() => {
                window.location.href = '/app';
            }, 1000);
            
        } catch (error) {
            console.error(error);
            toast.error("Setup failed. Please check your inputs.");
            setSubmitting(false);
        }
    };

    // Header Text dynamic based on step
    const getHeaderText = () => {
        switch(step) {
            case 1: return { title: "Legal Verification", sub: "Required for high-trust environments (KYC, LHDN)." };
            case 2: return { title: "Your Professional Persona", sub: "How do you appear to recruiters?" };
            case 3: return { title: "Connect & Socialize", sub: "Where can people find your work?" };
            case 4: return { title: "Put a face to the name", sub: "Upload a photo to build trust." };
            default: return { title: "Welcome", sub: "" };
        }
    };

    if (loading) return (
        <div className="min-h-screen flex items-center justify-center bg-[#F8FAFC]">
            <Loader2 className="animate-spin text-slate-400" size={32} />
        </div>
    );

    const { title, sub } = getHeaderText();

    return (
        <div className="min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center p-6 font-sans relative selection:bg-slate-900 selection:text-white">
            
            <div className="absolute inset-0 z-0 opacity-40" 
                 style={{ backgroundImage: 'radial-gradient(#CBD5E1 1px, transparent 1px)', backgroundSize: '24px 24px' }}>
            </div>

            <div className="absolute top-6 right-6 z-20">
                <button onClick={() => { localStorage.clear(); window.location.href='/login'; }} className="flex items-center gap-2 text-slate-500 hover:text-slate-900 text-sm font-bold transition-colors">
                    <LogOut size={16} /> <span className="hidden sm:inline">Abort Setup</span>
                </button>
            </div>

            <div className="w-full max-w-2xl bg-white rounded-3xl shadow-[0_8px_30px_rgb(0,0,0,0.04)] border border-slate-200 overflow-hidden relative z-10 flex flex-col min-h-[560px] animate-fade-in-up">
                
                <div className="bg-slate-50 border-b border-slate-100 flex flex-col">
                    <div className="px-8 py-4 flex justify-between items-center">
                        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Step {step} of {STEPS.length}</span>
                        <span className="text-[10px] font-bold text-slate-800 uppercase tracking-wider">{STEPS[step-1].label}</span>
                    </div>
                    <div className="w-full h-1 bg-slate-200">
                        <div 
                            className="h-full bg-slate-900 transition-all duration-500 ease-in-out" 
                            style={{ width: `${(step / STEPS.length) * 100}%` }}
                        ></div>
                    </div>
                </div>

                <div className="p-8 md:p-12 flex-1 flex flex-col">
                    <div className="mb-10">
                        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight mb-2">{title}</h1>
                        <p className="text-slate-500">{sub}</p>
                    </div>

                    <div className="flex-1">
                        {/* Step 1: Legal identity */}
                        {step === 1 && (
                            <div className="space-y-6 animate-fade-in">
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Legal Given Name *</label>
                                        <input 
                                            type="text" autoFocus
                                            className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                            placeholder="Jun Hao"
                                            value={formData.atomic_names.given} 
                                            onChange={e => handleTextChange('atomic_names', 'given', e.target.value)}
                                        />
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Legal Family Name *</label>
                                        <input 
                                            type="text" 
                                            className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                            placeholder="Lim"
                                            value={formData.atomic_names.family} 
                                            onChange={e => handleTextChange('atomic_names', 'family', e.target.value)}
                                        />
                                    </div>
                                </div>
                                {/* Identity number */}
                                <div className="space-y-1.5">
                                    <label className="text-xs font-bold flex items-center gap-2 text-slate-700 uppercase tracking-wider">
                                        <Fingerprint size={14} className="text-emerald-600"/> 
                                        NRIC / Identity Number *
                                    </label>
                                    <input 
                                        type="text" 
                                        className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-mono focus:bg-white focus:outline-none focus:border-emerald-600 focus:ring-1 focus:ring-emerald-600 transition-all"
                                        placeholder="990101-14-5555"
                                        value={formData.nric} 
                                        onChange={e => handleRootChange('nric', e.target.value)}
                                    />
                                    <p className="text-[10px] text-slate-400 mt-1">This is encrypted and strictly isolated to 'Legal' contexts.</p>
                                </div>
                                {/* Preference locale */}
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Region / Locale</label>
                                        <div className="relative">
                                            <Globe className="absolute left-4 top-3.5 text-slate-400" size={18} />
                                            <select 
                                                className="w-full pl-12 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl outline-none appearance-none font-medium text-slate-900 focus:bg-white focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                                value={formData.preferences.locale} 
                                                onChange={e => handlePrefChange('locale', e.target.value)}
                                            >
                                                {LOCALES.map(loc => (<option key={loc.code} value={loc.code}>{loc.label}</option>))}
                                            </select>
                                        </div>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Pronouns</label>
                                        <select 
                                            className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl outline-none appearance-none font-medium text-slate-900 focus:bg-white focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                            value={formData.pronouns} 
                                            onChange={e => handleRootChange('pronouns', e.target.value)}
                                        >
                                            <option value="Not Specified">Not Specified</option>
                                            <option value="he/him">he/him</option>
                                            <option value="she/her">she/her</option>
                                            <option value="they/them">they/them</option>
                                        </select>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-700 uppercase">Maiden / Birth Name (Optional)</label>
                                        <input 
                                            type="text" 
                                            placeholder="Leave blank if unchanged"
                                            value={formData.atomic_names.maiden_name} 
                                            onChange={e => setFormData(prev => ({...prev, atomic_names: {...prev.atomic_names, maiden_name: e.target.value}}))}
                                            className="w-full p-3 bg-slate-50 border border-slate-200 rounded-xl outline-none"
                                        />
                                        <p className="text-[10px] text-slate-500">This will be permanently locked into your Legal Context.</p>
                                    </div>

                                    <div className="space-y-1.5 mt-4">
                                        <label className="text-xs font-bold text-slate-700 uppercase">Legal Gender Identity</label>
                                        <select 
                                            value={formData.gender_identity} 
                                            onChange={e => setFormData(prev => ({...prev, gender_identity: e.target.value}))}
                                            className="w-full p-3 bg-slate-50 border border-slate-200 rounded-xl outline-none"
                                        >
                                            <option value="">Select Gender</option>
                                            <option value="Male">Male</option>
                                            <option value="Female">Female</option>
                                            <option value="Non-Binary">Non-Binary</option>
                                            <option value="Prefer not to say">Prefer not to say</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Step 2: Professional identity */}
                        {step === 2 && (
                            <div className="space-y-6 animate-fade-in">
                                <div className="p-5 bg-[#F8FAFC] border border-slate-200 rounded-2xl flex items-start gap-4">
                                    <div className="p-2 bg-white rounded-lg text-slate-700 border border-slate-200 shadow-sm"><Briefcase size={20}/></div>
                                    <div>
                                        <h3 className="font-bold text-slate-900 text-sm">Professional Context</h3>
                                        <p className="text-xs text-slate-500 mt-1 leading-relaxed">This alias is used when generating your identity for recruiters, enterprise platforms, or formal environments.</p>
                                    </div>
                                </div>

                                <div className="space-y-1.5">
                                    <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Job Title / Alias</label>
                                    <input 
                                        type="text" autoFocus
                                        className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                        placeholder="e.g. Senior Software Engineer"
                                        value={formData.atomic_names.professional_alias} 
                                        onChange={e => handleTextChange('atomic_names', 'professional_alias', e.target.value)}
                                    />
                                </div>

                                <div className="space-y-1.5 mt-4">
                                    <label className="text-xs font-bold text-slate-700 uppercase">Professional Honorifics (Optional)</label>
                                    <input 
                                        type="text" 
                                        placeholder="e.g. Dr., Prof., Ir."
                                        value={formData.atomic_names.honorifics} 
                                        onChange={e => setFormData(prev => ({...prev, atomic_names: {...prev.atomic_names, honorifics: e.target.value}}))}
                                        className="w-full p-3 bg-slate-50 border border-slate-200 rounded-xl outline-none"
                                    />
                                </div>

                                <label className="flex items-center gap-3 p-4 border border-slate-200 rounded-xl cursor-pointer hover:bg-slate-50 transition-colors">
                                    <input 
                                        type="checkbox" 
                                        className="w-4 h-4 text-slate-900 rounded border-slate-300 focus:ring-slate-900"
                                        checked={formData.preferences.show_email_professional}
                                        onChange={e => handlePrefChange('show_email_professional', e.target.checked)}
                                    />
                                    <div className="flex-1">
                                        <span className="block text-sm font-bold text-slate-800">Expose Email Address</span>
                                        <span className="block text-xs text-slate-500 mt-0.5">Allow verified professionals to see your primary email.</span>
                                    </div>
                                </label>
                            </div>
                        )}

                        {/* Step 3: Social identity */}
                        {step === 3 && (
                            <div className="space-y-6 animate-fade-in">
                                <div className="space-y-1.5">
                                    <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Social Nickname</label>
                                    <input 
                                        type="text" autoFocus
                                        className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                        placeholder="e.g. Ah Hao"
                                        value={formData.atomic_names.nickname} 
                                        onChange={e => handleTextChange('atomic_names', 'nickname', e.target.value)}
                                    />
                                    <p className="text-[10px] text-slate-400 uppercase tracking-wide mt-1">Hides your legal name in public forums.</p>
                                </div>

                                <div className="space-y-1.5 pt-4">
                                    <label className="text-xs font-bold text-slate-700 uppercase tracking-wider">Religious / Baptism Name (Optional)</label>
                                    <input 
                                        type="text"
                                        className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-slate-900 font-medium focus:bg-white focus:outline-none focus:border-slate-900 focus:ring-1 focus:ring-slate-900 transition-all"
                                        placeholder="e.g. Christian, David, etc."
                                        value={formData.atomic_names.religious_name} 
                                        onChange={e => handleTextChange('atomic_names', 'religious_name', e.target.value)}
                                    />
                                    <p className="text-[10px] text-slate-400 uppercase tracking-wide mt-1">Isolated strictly for Religious contexts.</p>
                                </div>


                                <div className="pt-6 mt-6 border-t border-slate-100">
                                    <label className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-3 flex items-center gap-2">
                                        <LinkIcon size={14}/> Add a Primary Link (Optional)
                                    </label>
                                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                        <input 
                                            type="text" 
                                            className="col-span-1 px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none font-medium focus:bg-white focus:border-slate-900"
                                            placeholder="Label (e.g. GitHub)"
                                            value={firstLink.label}
                                            onChange={e => setFirstLink(prev => ({...prev, label: e.target.value}))}
                                        />
                                        <input 
                                            type="text" 
                                            className="col-span-1 md:col-span-2 px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none font-mono focus:bg-white focus:border-slate-900"
                                            placeholder="https://github.com/..."
                                            value={firstLink.url}
                                            onChange={e => setFirstLink(prev => ({...prev, url: e.target.value}))}
                                        />
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Step 4: Avatar */}
                        {step === 4 && (
                            <div className="space-y-8 animate-fade-in flex flex-col items-center justify-center">
                                <div className="relative inline-block group cursor-pointer mt-4">
                                    <div className="w-36 h-36 rounded-full bg-slate-50 border border-slate-200 shadow-sm overflow-hidden flex items-center justify-center mx-auto transition-transform group-hover:scale-105">
                                        {previewImage ? (
                                            <img src={previewImage} className="w-full h-full object-cover" alt="Avatar" />
                                        ) : (
                                            <User size={48} className="text-slate-300" strokeWidth={1.5} />
                                        )}
                                    </div>
                                    <label className="absolute bottom-2 right-2 p-3 bg-slate-900 text-white rounded-full hover:bg-black transition cursor-pointer shadow-lg">
                                        <Camera size={18} />
                                        <input type="file" className="hidden" accept="image/*" onChange={handleFileChange}/>
                                    </label>
                                </div>
                                
                                <div className="max-w-xs text-center">
                                    <div className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-slate-50 border border-slate-200 mb-3 text-slate-700">
                                        <ShieldCheck size={20} />
                                    </div>
                                    <h3 className="font-bold text-slate-900">Privacy Enabled</h3>
                                    <p className="text-xs text-slate-500 mt-2 leading-relaxed">
                                        Once complete, your data is sealed behind the Context-Aware ABAC firewall. You can edit configurations later.
                                    </p>
                                </div>
                            </div>
                        )}
                    </div>

                    <div className="flex gap-4 mt-10 pt-6 border-t border-slate-100">
                        {step > 1 && (
                            <button 
                                onClick={() => setStep(step - 1)}
                                className="px-6 py-3 bg-white border border-slate-200 text-slate-700 rounded-xl text-sm font-bold hover:bg-slate-50 hover:text-slate-900 transition-colors flex items-center gap-2"
                            >
                                <ArrowLeft size={16} /> Back
                            </button>
                        )}
                        
                        <button 
                            onClick={() => {
                                if (step < 4) setStep(step + 1);
                                else handleFinish();
                            }}
                            disabled={(step === 1 && (!formData.atomic_names.given || !formData.atomic_names.family || !formData.nric)) || submitting}
                            className="flex-1 py-3 bg-slate-900 text-white rounded-xl text-sm font-bold hover:bg-black transition-all flex items-center justify-center gap-2 shadow-md disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            {submitting ? <Loader2 className="animate-spin w-4 h-4" /> : step === 4 ? 'Seal Identity Vault' : 'Continue'} 
                            {!submitting && (step === 4 ? <CheckCircle size={16} /> : <ArrowRight size={16} />)}
                        </button>
                    </div>

                </div>
            </div>
            
        </div>
    );
};

export default Onboarding;