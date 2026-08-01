import api from './axiosClient';

export const getAnalyticsOverview = () => api.get('/analytics/overview');
