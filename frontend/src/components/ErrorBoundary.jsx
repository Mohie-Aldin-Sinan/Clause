import React from 'react';

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Frontend runtime error:', error, errorInfo);
  }

  render() {
    if (this.state.error) {
      return (
        <div
          style={{
            minHeight: '100vh',
            padding: '40px 24px',
            background: '#0b1020',
            color: '#f8fafc',
            fontFamily: 'system-ui, sans-serif',
          }}
        >
          <div
            style={{
              maxWidth: 960,
              margin: '0 auto',
              background: 'rgba(15, 23, 42, 0.88)',
              border: '1px solid rgba(239, 68, 68, 0.35)',
              borderRadius: 16,
              padding: 24,
            }}
          >
            <h1 style={{ margin: 0, fontSize: 28 }}>Something interrupted this view</h1>
            <p style={{ marginTop: 12, color: '#cbd5e1' }}>
              The page could not finish rendering. Refresh the page to continue your review session.
            </p>
            <div
              style={{
                marginTop: 20,
                display: 'flex',
                gap: 12,
                flexWrap: 'wrap',
              }}
            >
              <button
                onClick={() => window.location.reload()}
                style={{
                  border: 0,
                  borderRadius: 12,
                  padding: '12px 18px',
                  background: '#2563eb',
                  color: '#fff',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Refresh page
              </button>
              <a
                href="/dashboard"
                style={{
                  borderRadius: 12,
                  padding: '12px 18px',
                  border: '1px solid rgba(148, 163, 184, 0.25)',
                  color: '#e2e8f0',
                  textDecoration: 'none',
                }}
              >
                Return to dashboard
              </a>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
