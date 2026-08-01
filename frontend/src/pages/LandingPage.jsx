import { Link } from 'react-router-dom';
import { HiOutlineShieldCheck, HiOutlineLightningBolt, HiOutlineScale } from 'react-icons/hi';

const features = [
  {
    icon: <HiOutlineShieldCheck className="text-3xl text-brand-400" />,
    title: 'AI Risk Analysis',
    desc: 'A 7-node pipeline scores every clause, explains risk in plain language, and highlights what actually matters.',
  },
  {
    icon: <HiOutlineLightningBolt className="text-3xl text-brand-400" />,
    title: 'Instant Redlining',
    desc: 'Generate a redlined Word document with negotiation-ready language your team can review and send with confidence.',
  },
  {
    icon: <HiOutlineScale className="text-3xl text-brand-400" />,
    title: 'Negotiation Workspace',
    desc: 'Track review rounds, benchmark positions, and founder playbooks in one contract command center.',
  },
];

export default function LandingPage() {
  return (
    <div className="relative overflow-hidden">
      <div className="absolute -top-40 -left-40 h-[500px] w-[500px] rounded-full bg-brand-600/20 blur-3xl pointer-events-none" />
      <div className="absolute top-20 right-0 h-[400px] w-[400px] rounded-full bg-risk-low/10 blur-3xl pointer-events-none" />

      <section className="relative max-w-6xl mx-auto px-6 pt-28 pb-20 text-center animate-fade-up">
        <span className="inline-block rounded-full bg-brand-600/20 px-3 py-1 text-xs font-semibold tracking-wide text-brand-400 mb-6">
          BUILT FOR INDIAN STARTUP FOUNDERS
        </span>
        <h1 className="text-4xl md:text-6xl font-extrabold leading-tight">
          Review, redline, and negotiate contracts with
          <span className="block bg-gradient-to-r from-brand-400 to-brand-200 bg-clip-text text-transparent">
            founder-grade AI leverage
          </span>
        </h1>
        <p className="mt-5 max-w-3xl mx-auto text-lg text-gray-400">
          Clause turns dense legal PDFs into a structured negotiation workflow with risk scoring,
          plain-English explanations, benchmark guidance, and redlined output your team can act on.
        </p>
        <div className="mt-8 flex flex-col sm:flex-row gap-4 justify-center">
          <Link
            to="/register"
            className="rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-6 py-3 font-semibold text-white shadow-lg shadow-brand-600/30 transition-all hover:-translate-y-0.5 hover:shadow-brand-500/50"
          >
            Try the Pilot
          </Link>
          <Link
            to="/login?demo=1"
            className="rounded-xl border border-brand-500/30 bg-brand-500/10 px-6 py-3 font-semibold text-brand-200 transition-colors hover:bg-brand-500/20"
          >
            Try Demo
          </Link>
          <Link
            to="/login"
            className="rounded-xl border border-white/10 px-6 py-3 text-gray-300 transition-colors hover:bg-white/5"
          >
            Sign In
          </Link>
        </div>
      </section>

      <section className="max-w-6xl mx-auto px-6 pb-24 grid gap-6 md:grid-cols-3">
        {features.map((feature, index) => (
          <div
            key={feature.title}
            className="glass rounded-2xl p-6 transition-colors hover:border-brand-500/30 animate-fade-up"
            style={{ animationDelay: `${index * 120}ms` }}
          >
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600/15">
              {feature.icon}
            </div>
            <h3 className="mb-2 text-lg font-semibold">{feature.title}</h3>
            <p className="text-sm leading-relaxed text-gray-400">{feature.desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
