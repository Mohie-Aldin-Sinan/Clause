import api from './axiosClient';

export const getReport = (id) => api.get(`/reports/${id}`);
export const getReportByContract = (contractId) =>
  api.get(`/reports/contract/${contractId}`);
