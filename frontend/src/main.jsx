import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import { ErrorBoundary } from './components/common/ErrorBoundary.jsx';
import { API_BASE } from './services/api';
import './index.css';

// Automatically forward any relative /api fetch calls to API_BASE when hosted externally (e.g. Vercel)
if (API_BASE && API_BASE !== '/api') {
  const originalFetch = window.fetch;
  window.fetch = function (input, init) {
    if (typeof input === 'string') {
      if (input.startsWith('/api/') || input === '/api') {
        input = input.replace(/^\/api/, API_BASE);
      }
    } else if (input instanceof Request) {
      if (input.url && (input.url.includes('/api/') || input.url.endsWith('/api'))) {
        try {
          const u = new URL(input.url);
          if (u.pathname.startsWith('/api')) {
            const rewritten = input.url.replace(`${u.origin}/api`, API_BASE);
            return originalFetch.call(this, new Request(rewritten, input), init);
          }
        } catch {
          // fallback to original input
        }
      }
    }
    return originalFetch.call(this, input, init);
  };
} else if (typeof window !== 'undefined' && window.location.hostname.endsWith('vercel.app')) {
  console.warn(
    '[AEVRIX Warning] VITE_API_BASE_URL is not set on Vercel! Requests to /api/* will return 405 Method Not Allowed. Set VITE_API_BASE_URL in Vercel Project Settings to your Render backend URL (e.g. https://<service>.onrender.com/api).'
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>,
);
