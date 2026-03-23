import axios from "axios";
import toast from 'react-hot-toast';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
    headers:{
        'Content-Type':'application/json'
    },
});

// Intercept request
// Before send any request, check and get if have a token
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('accessToken');
        if(token)
        {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
)

// Intercept response
// Log out if 401 Unauthorized
api.interceptors.response.use(
    (response) => {
        const traceId = response.headers['x-trace-id'];
        return response;
    },
    async(error) => {
        // get original axios error config
        const originalRequest = error.config 

        // if error like 401 403 404 500
        if(error.response){
            // get status code 
            const status = error.response.status;
            // get trace id
            const traceId = error.response.headers['x-trace-id'] || error.response.data?.request_id || 'N/A';
            
            // 401 unauthorized
            if(status === 401 && !originalRequest._retry){
                if (originalRequest.url.includes('/login/')) {
                    return Promise.reject(error);
                }
                console.warn(`401 Unauthorized (Trace: ${traceId}). Wiping tokens...`);
                localStorage.removeItem('accessToken');
                localStorage.removeItem('refreshToken');
                window.location.href = '/login'; 
                return Promise.reject(error);
            }
            // 403 forbidden
            if (status == 403){
                console.error(`ABAC Violation intercepted! Trace ID: ${traceId}`, error.response.data);
                toast.error(error.response.data.message || "Access Denied: Context restriction.");
            }
        }
        return Promise.reject(error);
    }
);

export default api;