import api from './axiosClient';

export const createCheckoutSession = (planType) =>
  api.post('/payments/checkout-session', { plan_type: planType });
