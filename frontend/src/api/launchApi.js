import api from './axiosClient';

export const getLaunchReadiness = () => api.get('/launch/readiness');
