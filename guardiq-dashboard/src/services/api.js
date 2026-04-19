import axios from 'axios';

const API_KEY = import.meta.env.VITE_API_KEY || 'dev_secret_key_12345';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'X-API-Key': API_KEY
  }
});

export const fetchDecisions = () => api.get('/api/v1/decisions');
export const fetchStats = () => api.get('/api/v1/stats');
export const fetchAccuracy = () => api.get('/api/v1/stats/accuracy');
export const simulateAttack = () => api.post('/api/v1/simulate');
export const overrideDecision = (id, data) => api.post(`/api/v1/decisions/${id}/override`, data);
export const checkBankBridge = (msisdn) => api.get(`/api/v1/swap-check?msisdn=${msisdn}`);

export default api;
