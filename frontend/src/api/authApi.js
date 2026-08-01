import api from './axiosClient';

export const register = (data) => api.post('/auth/register', data);
export const login = (data) =>
  api.post('/auth/login', new URLSearchParams(data), {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  });
export const getMe = () => api.get('/auth/me');
export const updateMe = (data) => api.put('/auth/me', data);
