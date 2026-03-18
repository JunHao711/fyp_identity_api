import { useState, useEffect } from 'react';
import api from '../api/axios';
import { useNavigate } from 'react-router-dom';
import { 
    Save, Upload, User, Globe, Briefcase, Shield, ArrowLeft, 
    Camera, Trash2, Plus, Lock, AlertTriangle, X
} from 'lucide-react';
import { LANGUAGES, LOCALES, CONTEXT_TYPES } from '../utils/languages';
import toast from 'react-hot-toast';

const EditProfile = () => {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('general'); 
    const [authorizedApps, setAuthorizedApps] = useState([]);
    
    // Delete Account Modal State
    const [showDeleteModal, setShowDeleteModal] = useState(false);
    const [deletePassword, setDeletePassword] = useState('');
    const [deleteLoading, setDeleteLoading] = useState(false);
    
    const [formData, setFormData] = useState({
        atomic_names: { given: '', family: '', nickname: '', professional_alias: '', native: {} },
        preferences: { name_order: 'family_first', locale: 'en-US', timezone: 'UTC', currency: 'USD', show_email_professional: true },
        identity: { nric: '' }, 
        gender_identity: '',
        links: [], 
        email: '',
    });

    // fetch consents list
    const fetchConsents = async () => {
        try {
            const res = await api.get('/api/profiles/consents/');
            setAuthorizedApps(res.data.results || res.data);
        } catch (err) {
            console.error("Failed to fetch connected apps", err);
        }
    };
    
    const [avatarFiles, setAvatarFiles] = useState({});
    const [previewImages, setPreviewImages] = useState({}); 

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [legalRes, socialRes, proRes, relRes, publicRes] = await Promise.all([
                    api.get('/api/profiles/me/', { headers: { 'X-Context-Identity': 'legal' } }),
                    api.get('/api/profiles/me/', { headers: { 'X-Context-Identity': 'social' } }),
                    api.get('/api/profiles/me/', { headers: { 'X-Context-Identity': 'professional' } }),
                    api.get('/api/profiles/me/', { headers: { 'X-Context-Identity': 'religious' } }),
                    api.get('/api/profiles/me/', { headers: { 'X-Context-Identity': 'public' } })
                ]);

                const data = legalRes.data;
                const timestamp = new Date().getTime();
                const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
                const getUrl = (avatarPath) => avatarPath ? (avatarPath.startsWith('http') ? avatarPath : `${baseUrl}${avatarPath}`) : null;

                setFormData({
                    atomic_names: { 
                        given: data.atomic_names?.given || '', 
                        family: data.atomic_names?.family || '', 
                        maiden_name: data.atomic_names?.maiden_name || '',
                        honorifics: data.atomic_names?.honorifics || '',
                        nickname: data.atomic_names?.nickname || '', 
                        professional_alias: data.atomic_names?.professional_alias || '',
                        native: data.atomic_names?.native || {},
                        email: legalRes.data.email || '',
                    },
                    preferences: {
                        name_order: data.preferences?.name_order || 'family_first',
                        locale: data.preferences?.locale || 'en-US',
                        currency: data.preferences?.currency || 'USD',
                        timezone: data.preferences?.timezone || 'Asia/Singapore',
                        show_email_professional: data.preferences?.show_email_professional ?? true,
                    },
                    identity: { nric: data.identity?.nric || '' },
                    gender_identity: data.gender_info?.identity || '',
                    links: data.links || []
                });
                
                const getDefault = (name) => `https://ui-avatars.com/api/?name=${name || 'User'}&background=random&size=150`;
                
                setPreviewImages({
                    default: getUrl(publicRes.data.avatar) ? `${getUrl(publicRes.data.avatar)}?t=${timestamp}` : getDefault('Public'),
                    social: getUrl(socialRes.data.avatar) ? `${getUrl(socialRes.data.avatar)}?t=${timestamp}` : getDefault('Social'),
                    professional: getUrl(proRes.data.avatar) ? `${getUrl(proRes.data.avatar)}?t=${timestamp}` : getDefault('Pro'),
                    religious: getUrl(relRes.data.avatar) ? `${getUrl(relRes.data.avatar)}?t=${timestamp}` : getDefault('Rel'),
                    legal: getUrl(legalRes.data.avatar) ? `${getUrl(legalRes.data.avatar)}?t=${timestamp}` : getDefault('Legal')
                });

            } catch (error) {
                if(error.response?.status === 401) navigate('/login');
            } finally {
                setLoading(false);
            }
        };
        fetchConsents();
        fetchData();
    }, [navigate]);

    const handleRevokeApp = async (consentId) => {
        try {
            await api.delete(`/api/profiles/consents/${consentId}/`);
            setAuthorizedApps(prev => prev.filter(app => app.id !== consentId));
            toast.success("Access revoked successfully. The application has been severed from your ID.");
        } catch (err) {
            toast.error("Failed to revoke access.");
        }
    };

    const handleTextChange = (section, field, value) => {
        setFormData(prev => ({ ...prev, [section]: { ...prev[section], [field]: value } }));
    };

    const handleNativeChange = (lang, value) => {
        setFormData(prev => ({...prev, atomic_names: {...prev.atomic_names, native: {...prev.atomic_names.native, [lang]: value}}}));
    };

    const handleAddLink = () => {
        setFormData(prev => ({...prev, links: [...prev.links, { provider: 'website', url: '', label: '', context_type: 'public' }]}));
    };

    const handleRemoveLink = (index) => {
        const newLinks = [...formData.links];
        newLinks.splice(index, 1);
        setFormData(prev => ({ ...prev, links: newLinks }));
    };

    const handleLinkChange = (index, field, value) => {
        const newLinks = [...formData.links];
        newLinks[index] = { ...newLinks[index], [field]: value };
        setFormData(prev => ({ ...prev, links: newLinks }));
    };
    
    const removeNativeName = (lang) => {
        const newNative = { ...formData.atomic_names.native };
        delete newNative[lang];
        setFormData(prev => ({ ...prev, atomic_names: { ...prev.atomic_names, native: newNative } }));
    };

    const handleFileChange = (e, context) => {
        const file = e.target.files[0];
        if (file) {
            setAvatarFiles(prev => ({ ...prev, [context]: file }));
            setPreviewImages(prev => ({ ...prev, [context]: URL.createObjectURL(file) }));
        }
    };

    const handleSaveText = async () => {
        try {
            // request with change_reason for audit log
            await api.put('/api/profiles/me/', {
                ...formData,
                change_reason: "User updated profile attributes via Settings"
            });
            toast.success('Settings saved securely.');
            navigate('/app');
        } catch (error) {
            toast.error('Save failed: ' + JSON.stringify(error.response?.data));
        }
    };

    const handleUploadPhotos = async () => {
        const data = new FormData();
        Object.keys(avatarFiles).forEach(key => {
            const backendKey = key === 'default' ? 'avatar' : `avatar_${key}`;
            data.append(backendKey, avatarFiles[key]);
        });
        if([...data.entries()].length === 0) return toast.error("No new photos selected.");
        try {
            await api.patch('/api/profiles/me/', data, { headers: { 'Content-Type': 'multipart/form-data' } });
            toast.success('Avatars updated!');
            window.location.reload();
        } catch (error) { toast.error('Upload failed.'); }
    };

    const handleDeleteAccount = async () => {
        if(!deletePassword) return toast.error("Please enter your password to confirm.");
        setDeleteLoading(true);
        try {
            await api.delete('/api/profiles/delete/', { data: { password: deletePassword } });
            localStorage.clear();
            toast.success("Account permanently deleted.");
            navigate('/login');
        } catch (error) {
            toast.error(error.response?.data?.error || "Deletion failed. Check your password.");
        } finally {
            setDeleteLoading(false);
            setShowDeleteModal(false);
        }
    };

    if (loading) return <div className="p-10 text-center text-slate-400 font-mono">Decrypting Settings Vault...</div>;

    const TabButton = ({ id, label, icon: Icon }) => (
        <button onClick={() => setActiveTab(id)}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-bold transition-all
                ${activeTab === id ? 'bg-slate-900 text-white shadow-md' : 'text-slate-500 hover:bg-slate-100 hover:text-slate-700'}`}>
            <Icon size={18} /> {label}
        </button>
    );

    return (
        <div className="w-full max-w-6xl mx-auto p-6 md:p-8 font-sans animate-fade-in text-slate-800 relative pb-20">
            
            <div className="flex items-center gap-4 mb-8">
                <button onClick={() => navigate('/app')} className="p-2.5 bg-white border border-slate-200 hover:bg-slate-50 rounded-xl transition text-slate-500">
                    <ArrowLeft size={20} />
                </button>
                <div>
                    <h1 className="text-2xl font-bold text-slate-900">Security & Preferences</h1>
                    <p className="text-slate-500 text-sm">Manage your core identity, contexts, and access levels.</p>
                </div>
            </div>

            <div className="flex flex-col lg:flex-row gap-8">
                <div className="w-full lg:w-64 flex-shrink-0 space-y-2">
                    <TabButton id="general" label="Core Identity" icon={Shield} />
                    <TabButton id="identities" label="Context Aliases" icon={User} />
                    <TabButton id="photos" label="Context Avatars" icon={Camera} />
                    <TabButton id="apps" label="Connected Apps" icon={Globe} />
                    <TabButton id="security" label="Danger Zone" icon={AlertTriangle} />
                </div>

                <div className="flex-1 bg-white rounded-2xl border border-slate-200 shadow-sm p-6 md:p-8 min-h-[600px]">
                    
                    {/* Core identity */}
                    {activeTab === 'general' && (
                         <div className="space-y-8 animate-fade-in">
                            <div>
                                <h2 className="text-xl font-bold text-slate-900 mb-1 flex items-center gap-2">
                                    <Shield size={20} className="text-emerald-600"/> Legal Assets Vault
                                </h2>
                                <p className="text-sm text-slate-500 mb-6">These core attributes are cryptographically sealed to ensure trust. They cannot be changed manually.</p>
                                
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 p-6 bg-slate-50 border border-slate-200 rounded-2xl">
                                    <div className="space-y-1.5 md:col-span-2">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5">
                                            <Lock size={12}/> Primary Email
                                        </label>
                                        <input type="email" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-medium cursor-not-allowed" value={formData.atomic_names.email} readOnly disabled/>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5"><Lock size={12}/> Legal Given Name</label>
                                        <input type="text" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-medium cursor-not-allowed" value={formData.atomic_names.given} readOnly disabled/>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5"><Lock size={12}/> Legal Family Name</label>
                                        <input type="text" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-medium cursor-not-allowed" value={formData.atomic_names.family} readOnly disabled/>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5"><Lock size={12}/> Maiden / Birth Name</label>
                                        <input type="text" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-medium cursor-not-allowed" value={formData.atomic_names.maiden_name || 'N/A'} readOnly disabled/>
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5"><Lock size={12}/> Legal Gender</label>
                                        <input type="text" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-medium cursor-not-allowed" value={formData.gender_identity || 'N/A'} readOnly disabled/>
                                    </div>
                                    <div className="space-y-1.5 md:col-span-2">
                                        <label className="text-xs font-bold text-slate-400 uppercase flex items-center gap-1.5"><Lock size={12}/> National ID (NRIC)</label>
                                        <input type="text" className="w-full p-3 bg-slate-100/50 border border-slate-200 text-slate-500 rounded-xl font-mono cursor-not-allowed" value={formData.identity.nric} readOnly disabled/>
                                    </div>
                                </div>
                            </div>

                            <div className="pt-6 border-t border-slate-100">
                                <h3 className="text-lg font-bold text-slate-900 mb-4">Localization Preferences</h3>
                                <div className="space-y-1.5 max-w-md">
                                    <label className="text-xs font-bold text-slate-500 uppercase">Locale / Region</label>
                                    <select className="w-full p-3 bg-white border border-slate-200 rounded-xl outline-none focus:ring-2 focus:ring-slate-900" value={formData.preferences.locale} onChange={e => handleTextChange('preferences', 'locale', e.target.value)}>
                                        {LOCALES.map(loc => (<option key={loc.code} value={loc.code}>{loc.label}</option>))}
                                    </select>
                                </div>
                            </div>

                            <div className="pt-6 border-t border-slate-100 flex justify-end">
                                <button onClick={handleSaveText} className="flex items-center gap-2 px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition"><Save size={18} /> Update Preferences</button>
                            </div>
                        </div>
                    )}

                    {/* Identities */}
                    {activeTab === 'identities' && (
                        <div className="space-y-8 animate-fade-in">
                             <div>
                                <h2 className="text-xl font-bold text-slate-900 mb-1">Context Aliases</h2>
                                <p className="text-sm text-slate-500 mb-6">These aliases dynamically replace your Legal Name based on the viewer's context permission.</p>
                                <div className="space-y-5">
                                    <div className="p-5 bg-violet-50 rounded-xl border border-violet-100 focus-within:ring-2 ring-violet-200 transition-all">
                                        <div className="flex items-center gap-2 mb-2 text-violet-700 font-bold text-sm"><User size={16}/> Social Nickname (Low Clearance)</div>
                                        <input type="text" className="w-full p-3 bg-white border border-violet-200 rounded-xl outline-none" placeholder="e.g. DragonSlayer" value={formData.atomic_names.nickname} onChange={e => handleTextChange('atomic_names', 'nickname', e.target.value)}/>
                                    </div>
                                    <div className="p-5 bg-blue-50 rounded-xl border border-blue-100 focus-within:ring-2 ring-blue-200 transition-all">
                                        <div className="flex items-center gap-2 mb-2 text-blue-700 font-bold text-sm"><Briefcase size={16}/> Professional Title (Medium Clearance)</div>
                                        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
                                            <div className="md:col-span-4">
                                                <label className="text-[10px] font-bold text-blue-500 uppercase">Honorific / Title</label>
                                                <input type="text" className="w-full mt-1 p-3 bg-white border border-blue-200 rounded-xl outline-none text-sm" placeholder="e.g. Dr., Prof." value={formData.atomic_names.honorifics} onChange={e => handleTextChange('atomic_names', 'honorifics', e.target.value)}/>
                                            </div>
                                            <div className="md:col-span-8">
                                                <label className="text-[10px] font-bold text-blue-500 uppercase">Job Title / Alias</label>
                                                <input type="text" className="w-full mt-1 p-3 bg-white border border-blue-200 rounded-xl outline-none text-sm" placeholder="e.g. Senior Software Engineer" value={formData.atomic_names.professional_alias} onChange={e => handleTextChange('atomic_names', 'professional_alias', e.target.value)}/>
                                            </div>
                                        </div>
                                        <label className="flex items-center gap-2 mt-3 cursor-pointer"><input type="checkbox" className="w-4 h-4 text-blue-600 rounded" checked={formData.preferences.show_email_professional} onChange={e => setFormData(prev => ({...prev, preferences: {...prev.preferences, show_email_professional: e.target.checked}}))}/><span className="text-xs text-slate-500 font-medium">Expose Primary Email to Verified Professionals</span></label>
                                    </div>
                                </div>
                            </div>

                            <div className="pt-8 border-t border-slate-100">
                                <div className="flex items-center justify-between mb-4">
                                    <div>
                                        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                                            <Globe size={18}/> Contextual Links
                                        </h2>
                                    </div>
                                    <button onClick={handleAddLink} className="flex items-center gap-2 px-3 py-1.5 bg-slate-100 text-slate-700 rounded-lg text-xs font-bold hover:bg-slate-200 transition"><Plus size={14} /> Add Route</button>
                                </div>

                                <div className="space-y-3">
                                    {formData.links.length === 0 && <div className="p-6 text-center border border-dashed border-slate-300 rounded-xl text-slate-400 text-sm">No external routes configured.</div>}
                                    {formData.links.map((link, index) => (
                                        <div key={index} className="p-4 bg-slate-50 border border-slate-200 rounded-xl flex flex-col md:flex-row gap-3 items-start md:items-center">
                                            <div className="flex-1 w-full grid grid-cols-1 md:grid-cols-12 gap-3">
                                                <div className="md:col-span-3 space-y-1"><label className="text-[10px] font-bold text-slate-400 uppercase">Label</label><input type="text" placeholder="e.g. GitHub" value={link.label} onChange={(e) => handleLinkChange(index, 'label', e.target.value)} className="w-full p-2 bg-white border border-slate-200 rounded-lg text-sm outline-none focus:border-slate-400"/></div>
                                                <div className="md:col-span-6 space-y-1"><label className="text-[10px] font-bold text-slate-400 uppercase">Endpoint URL</label><input type="text" placeholder="https://..." value={link.url} onChange={(e) => handleLinkChange(index, 'url', e.target.value)} className="w-full p-2 bg-white border border-slate-200 rounded-lg text-sm outline-none focus:border-slate-400 font-mono text-xs"/></div>
                                                <div className="md:col-span-3 space-y-1"><label className="text-[10px] font-bold text-slate-400 uppercase">Context Binding</label><select value={link.context_type} onChange={(e) => handleLinkChange(index, 'context_type', e.target.value)} className="w-full p-2 bg-white border border-slate-200 rounded-lg text-sm outline-none focus:border-slate-400">{CONTEXT_TYPES.map(type => (<option key={type.value} value={type.value}>{type.label}</option>))}</select></div>
                                            </div>
                                            <button onClick={() => handleRemoveLink(index)} className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition" title="Destroy Route"><Trash2 size={18} /></button>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            <div className="pt-8 border-t border-slate-100">
                                <h2 className="text-lg font-bold text-slate-900 mb-4 flex items-center gap-2"><Globe size={18}/> Native Scripts (Legal Context Only)</h2>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                                    {Object.entries(formData.atomic_names.native).map(([langCode, name]) => (
                                        <div key={langCode} className="flex items-center gap-2 p-3 bg-slate-50 rounded-xl border border-slate-200 group">
                                            <div className="flex-1"><p className="text-[10px] font-bold text-slate-400 uppercase mb-1">{langCode}</p><input type="text" value={name} onChange={(e) => handleNativeChange(langCode, e.target.value)} className="w-full bg-transparent outline-none font-serif text-slate-800"/></div>
                                            <button onClick={() => removeNativeName(langCode)} className="p-2 text-slate-300 hover:text-red-500 hover:bg-red-50 rounded-lg transition"><Trash2 size={16}/></button>
                                        </div>
                                    ))}
                                </div>
                                <div className="flex gap-2">
                                    <select id="newLangSelect" className="p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none max-w-[200px]">{LANGUAGES.map(lang => (<option key={lang.code} value={lang.code}>{lang.name}</option>))}</select>
                                    <button type="button" onClick={() => {const lang = document.getElementById('newLangSelect').value; if (formData.atomic_names.native[lang]) { toast.error("Already added!"); return; } handleNativeChange(lang, ''); }} className="flex items-center gap-2 px-4 py-2.5 bg-white border border-slate-300 rounded-xl text-sm font-bold hover:bg-slate-50"><Plus size={16}/> Attach Script</button>
                                </div>
                            </div>
                            <div className="pt-6 border-t border-slate-100 flex justify-end"><button onClick={handleSaveText} className="flex items-center gap-2 px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition"><Save size={18} /> Seal Alias Configuration</button></div>
                        </div>
                    )}

                    {/* Photo */}
                    {activeTab === 'photos' && (
                        <div className="space-y-8 animate-fade-in">
                            <div>
                                <h2 className="text-xl font-bold text-slate-900 mb-1">Contextual Avatars</h2>
                                <p className="text-sm text-slate-500 mb-6">Assign visual identities bound to specific clearance levels.</p>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                    {[
                                        { id: 'default', label: 'Public Fallback', desc: 'Visible to unauthenticated entities' },
                                        { id: 'social', label: 'Social Mask', desc: 'Visible in peer networks' },
                                        { id: 'professional', label: 'Professional Headshot', desc: 'Visible to enterprise platforms' },
                                        { id: 'religious', label: 'Community Image', desc: 'Visible to bounded groups' },
                                        { id: 'legal', label: 'Verified ID Photo', desc: 'Secure view only (KYC/AML)' },
                                    ].map((ctx) => (
                                        <div key={ctx.id} className="flex items-center gap-4 p-4 rounded-2xl border border-slate-200 bg-slate-50/50">
                                            <div className="relative w-16 h-16 rounded-full bg-slate-200 overflow-hidden flex-shrink-0 border border-slate-100">
                                                <img src={previewImages[ctx.id]} className="w-full h-full object-cover" onError={(e) => {e.target.src=`https://ui-avatars.com/api/?name=User&background=random`}}/>
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <h4 className="text-sm font-bold text-slate-800">{ctx.label}</h4>
                                                <p className="text-[10px] uppercase tracking-wide text-slate-500 mb-2">{ctx.desc}</p>
                                                <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-bold text-slate-600 hover:bg-slate-50 transition"><Upload size={12}/> Inject Image<input type="file" className="hidden" accept="image/*" onChange={(e) => handleFileChange(e, ctx.id)}/></label>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                            <div className="pt-6 border-t border-slate-100 flex justify-end"><button onClick={handleUploadPhotos} className="flex items-center gap-2 px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition"><Upload size={18} /> Push Media Payloads</button></div>
                        </div>
                    )}
                    {/* Connected Apps */}
                    {activeTab === 'apps' && (
                        <div className="space-y-8 animate-fade-in">
                            <div>
                                <h2 className="text-xl font-bold text-slate-900 mb-1">Connected Applications</h2>
                                <p className="text-sm text-slate-500 mb-6">Manage third-party services that have access to your LIMitless ID contexts.</p>
                                
                                {authorizedApps.length === 0 ? (
                                    <div className="p-10 border-2 border-dashed border-slate-200 rounded-2xl text-center">
                                        <Globe size={32} className="mx-auto text-slate-300 mb-3" />
                                        <h3 className="text-sm font-bold text-slate-700">No Apps Connected</h3>
                                        <p className="text-xs text-slate-500 mt-1">You haven't authorized any external applications yet.</p>
                                    </div>
                                ) : (
                                    <div className="space-y-4">
                                        {authorizedApps.map(app => (
                                            <div key={app.id} className="p-5 bg-white border border-slate-200 rounded-2xl shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                                                <div className="flex items-start gap-4">
                                                    <div className="w-12 h-12 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-center shrink-0">
                                                        <Globe size={20} className="text-slate-600" />
                                                    </div>
                                                    <div>
                                                        <h4 className="font-bold text-slate-900 text-base">{app.app_name}</h4>
                                                        <p className="text-xs text-slate-500 mt-0.5">Authorized on {new Date(app.created_at).toLocaleDateString()}</p>
                                                        <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-100 border border-slate-200 text-[10px] font-bold text-slate-600 uppercase tracking-widest">
                                                            Scope: {app.scope}
                                                        </div>
                                                    </div>
                                                </div>
                                                <button 
                                                    onClick={() => handleRevokeApp(app.id)}
                                                    className="px-4 py-2 bg-white border border-red-200 text-red-600 rounded-lg text-xs font-bold hover:bg-red-50 transition-colors whitespace-nowrap"
                                                >
                                                    Revoke Access
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* Danger Zone */}
                    {activeTab === 'security' && (
                        <div className="space-y-8 animate-fade-in">
                            <div>
                                <h2 className="text-xl font-bold text-red-600 mb-1 flex items-center gap-2"><AlertTriangle size={20}/> Danger Zone</h2>
                                <p className="text-sm text-slate-500 mb-8">Irreversible destruction of your cryptographic identity.</p>

                                <div className="p-6 rounded-2xl border border-red-200 bg-red-50 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
                                    <div>
                                        <p className="text-base font-bold text-red-700">Right to Erasure (Article 17)</p>
                                        <p className="text-sm text-red-600/80 mt-1 max-w-lg">Execute a hard delete of your profile, relational data, and linked attributes. Audit logs will be sanitized.</p>
                                    </div>
                                    <button 
                                        onClick={() => setShowDeleteModal(true)} 
                                        className="px-6 py-3 bg-red-600 text-white rounded-xl text-sm font-bold hover:bg-red-700 transition shadow-sm whitespace-nowrap flex items-center gap-2"
                                    >
                                        <Trash2 size={16} /> Execute Deletion
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Delete modal */}
            {showDeleteModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in">
                    <div className="bg-white rounded-3xl shadow-2xl max-w-md w-full p-8 relative border border-red-100">
                        <button onClick={() => setShowDeleteModal(false)} className="absolute top-5 right-5 text-slate-400 hover:text-slate-600">
                            <X size={20} />
                        </button>

                        <div className="flex flex-col items-center text-center mb-6">
                            <div className="w-14 h-14 bg-red-50 text-red-600 rounded-full flex items-center justify-center mb-4">
                                <Trash2 size={28} />
                            </div>
                            <h3 className="text-2xl font-bold text-slate-900">Final Confirmation</h3>
                            <p className="text-sm text-slate-500 mt-2 leading-relaxed">
                                Enter your master password to authorize the complete destruction of this identity node.
                            </p>
                        </div>

                        <div className="space-y-6">
                            <input 
                                type="password" 
                                autoFocus
                                value={deletePassword}
                                onChange={(e) => setDeletePassword(e.target.value)}
                                className="w-full p-4 bg-slate-50 border border-slate-200 rounded-xl outline-none focus:ring-2 focus:ring-red-500 font-medium"
                                placeholder="Master Password"
                            />
                            
                            <div className="flex gap-3">
                                <button onClick={() => setShowDeleteModal(false)} className="flex-1 py-3.5 bg-slate-100 text-slate-700 rounded-xl font-bold text-sm hover:bg-slate-200 transition">
                                    Abort
                                </button>
                                <button onClick={handleDeleteAccount} disabled={deleteLoading || !deletePassword} className="flex-1 py-3.5 bg-red-600 text-white rounded-xl font-bold text-sm hover:bg-red-700 transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2">
                                    {deleteLoading ? "Purging..." : "Confirm Purge"}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default EditProfile;