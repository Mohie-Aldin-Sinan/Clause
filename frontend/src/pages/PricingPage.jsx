import { HiOutlineCheck } from 'react-icons/hi';
import { createCheckoutSession } from '../api/paymentsApi';
import useAuthStore from '../store/authStore';

const plans = [
  {
    name: 'Free',
    price: 'INR 0',
    period: 'forever',
    features: ['1 contract review', 'Basic risk report', 'No redrafting'],
    cta: 'Current Plan',
    disabled: true,
    value: 'free',
  },
  {
    name: 'Founder',
    price: 'INR 999',
    period: '/month',
    features: [
      'Unlimited reviews',
      'Redrafting and redline DOCX',
      'Personal playbook',
      'Negotiation rounds',
      'Date monitoring and email alerts',
      'Community benchmarks',
    ],
    cta: 'Upgrade to Founder',
    popular: true,
    value: 'founder',
  },
  {
    name: 'Growth',
    price: 'INR 2,999',
    period: '/month',
    features: [
      'Everything in Founder',
      'Team collaboration',
      'Other-party portal',
      'Playbook sharing',
      'Advanced analytics',
      'Priority support',
    ],
    cta: 'Upgrade to Growth',
    value: 'growth',
  },
];

export default function PricingPage() {
  const token = useAuthStore((state) => state.token);

  const handleCheckout = async (planValue) => {
    if (!token) {
      window.location.href = '/register';
      return;
    }

    try {
      const { data } = await createCheckoutSession(planValue);
      window.location.href = data.checkout_url;
    } catch {
      window.alert('Could not create checkout session');
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-6 py-16 animate-fade-up">
      <div className="mb-12 text-center">
        <h1 className="text-3xl font-bold">Simple, transparent pricing</h1>
        <p className="mt-2 text-gray-400">Start free and upgrade when your negotiation workflow gets serious.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {plans.map((plan) => (
          <div
            key={plan.name}
            className={`glass flex flex-col rounded-2xl p-7 ${
              plan.popular ? 'ring-1 ring-brand-500/20 border-brand-500/40' : ''
            }`}
          >
            {plan.popular && (
              <span className="mb-3 self-start rounded-full bg-brand-600/30 px-3 py-0.5 text-[10px] font-bold uppercase tracking-wider text-brand-400">
                Most Popular
              </span>
            )}
            <h2 className="text-xl font-bold">{plan.name}</h2>
            <div className="mt-2 mb-5">
              <span className="text-3xl font-extrabold">{plan.price}</span>
              <span className="text-sm text-gray-500">{plan.period}</span>
            </div>
            <ul className="mb-6 flex-1 space-y-2.5">
              {plan.features.map((feature) => (
                <li key={feature} className="flex items-start gap-2 text-sm text-gray-300">
                  <HiOutlineCheck className="mt-0.5 shrink-0 text-brand-400" />
                  {feature}
                </li>
              ))}
            </ul>
            <button
              disabled={plan.disabled}
              onClick={() => handleCheckout(plan.value)}
              className={`w-full rounded-xl py-2.5 text-sm font-semibold transition-all ${
                plan.popular
                  ? 'bg-gradient-to-r from-brand-600 to-brand-500 text-white shadow-lg shadow-brand-600/25 hover:shadow-brand-500/40'
                  : plan.disabled
                    ? 'cursor-not-allowed bg-white/5 text-gray-500'
                    : 'border border-white/10 text-gray-300 hover:bg-white/5'
              }`}
            >
              {plan.cta}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
