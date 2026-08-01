import api from './axiosClient';

export const uploadContract = (file) => {
  const form = new FormData();
  form.append('file', file);
  return api.post('/contracts/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

export const listContracts = () => api.get('/contracts/');
export const getContract = (id) => api.get(`/contracts/${id}`);
export const getContractWorkspaceSummary = (id) => api.get(`/contracts/${id}/workspace-summary`);
export const getTaskStatus = (taskId) => api.get(`/contracts/tasks/${taskId}/status`);
export const downloadRedline = (id) =>
  api.get(`/contracts/${id}/redline`, { responseType: 'blob' });
export const downloadRevisedDraft = (id) =>
  api.get(`/contracts/${id}/revised-draft`, { responseType: 'blob' });
export const listNegotiationRounds = (id) => api.get(`/contracts/${id}/rounds`);
export const createNegotiationRound = (id, data) => api.post(`/contracts/${id}/rounds`, data);
export const listShareLinks = (id) => api.get(`/contracts/${id}/shares`);
export const createShareLink = (id, data) => api.post(`/contracts/${id}/shares`, data);
export const getSharedContractReport = (token) => api.get(`/contracts/shared/${token}`);
export const listClauseComments = (contractId, clauseIndex) =>
  api.get(`/contracts/${contractId}/clauses/${clauseIndex}/comments`);
export const createClauseComment = (contractId, clauseIndex, data) =>
  api.post(`/contracts/${contractId}/clauses/${clauseIndex}/comments`, data);
export const listClauseDecisions = (contractId, clauseIndex) =>
  api.get(`/contracts/${contractId}/clauses/${clauseIndex}/decisions`);
export const createClauseDecision = (contractId, clauseIndex, data) =>
  api.post(`/contracts/${contractId}/clauses/${clauseIndex}/decisions`, data);
export const getClauseDraft = (contractId, clauseIndex) =>
  api.get(`/contracts/${contractId}/clauses/${clauseIndex}/draft`);
export const saveClauseDraft = (contractId, clauseIndex, data) =>
  api.put(`/contracts/${contractId}/clauses/${clauseIndex}/draft`, data);
export const resetClauseDraft = (contractId, clauseIndex) =>
  api.delete(`/contracts/${contractId}/clauses/${clauseIndex}/draft`);
export const listSharedClauseComments = (token, clauseIndex) =>
  api.get(`/contracts/shared/${token}/clauses/${clauseIndex}/comments`);
export const createSharedClauseComment = (token, clauseIndex, data) =>
  api.post(`/contracts/shared/${token}/clauses/${clauseIndex}/comments`, data);
export const getSharedClauseDraft = (token, clauseIndex) =>
  api.get(`/contracts/shared/${token}/clauses/${clauseIndex}/draft`);
export const saveSharedClauseDraft = (token, clauseIndex, data) =>
  api.put(`/contracts/shared/${token}/clauses/${clauseIndex}/draft`, data);
