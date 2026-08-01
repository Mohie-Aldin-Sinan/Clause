import api from './axiosClient';

export const listPlaybookRules = () => api.get('/playbook/');
export const createPlaybookRule = (data) => api.post('/playbook/', data);
export const updatePlaybookRule = (id, data) => api.put(`/playbook/${id}`, data);
export const deletePlaybookRule = (id) => api.delete(`/playbook/${id}`);
export const listPlaybookSuggestions = () => api.get('/playbook/suggestions');
