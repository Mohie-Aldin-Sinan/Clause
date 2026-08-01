import api from './axiosClient';

export const listAuditEvents = (params = {}) => api.get('/audit/events', { params });
