import React, { createContext, useContext, useState, useEffect } from 'react';
import { API_BASE, resolveApiUrl } from '../services/api';

const AuthContext = createContext(null);

async function apiRequest(path, options = {}, isGuest = false) {
  const url = resolveApiUrl(path);
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const token = localStorage.getItem('nova_token');
  if (token && !isGuest) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch (netErr) {
    throw new Error(
      `Cannot connect to backend server. If using Vercel, verify VITE_API_BASE_URL is set in project environment variables.`
    );
  }

  if (!response.ok) {
    if (response.status === 405) {
      throw new Error(
        `API returned 405 Method Not Allowed. Please verify VITE_API_BASE_URL is configured in your Vercel project settings to point to your Render backend.`
      );
    }
    // A failed login/register/Google attempt must never wipe an existing
    // session or force a redirect — only real authenticated calls do that.
    const isAuthEndpoint = path.includes('/auth/');
    if (response.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem('nova_token');
      localStorage.removeItem('nova_user');
      window.dispatchEvent(new CustomEvent('nova:auth-error'));
    }
    const error = await response.json().catch(() => ({ error: { message: 'Request failed' } }));
    let msg = 'Request failed';
    if (error.error?.message) {
      msg = error.error.message;
    } else if (error.detail) {
      if (Array.isArray(error.detail)) {
        msg = error.detail.map(d => d.msg || d.message || JSON.stringify(d)).join(', ');
      } else if (typeof error.detail === 'object') {
        msg = error.detail.message || JSON.stringify(error.detail);
      } else {
        msg = error.detail;
      }
    } else if (error.message) {
      msg = error.message;
    }
    throw new Error(msg);
  }

  return response.json();
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('nova_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem('nova_token');
    if (token) {
      apiRequest('/auth/me')
        .then((userData) => {
          const formatted = {
            id: userData.id,
            email: userData.email,
            name: userData.full_name || userData.username,
            username: userData.username,
            role: userData.role,
            isGuest: false,
          };
          setUser(formatted);
          localStorage.setItem('nova_user', JSON.stringify(formatted));
        })
        .catch(() => {
          localStorage.removeItem('nova_token');
          localStorage.removeItem('nova_user');
          setUser(null);
        });
    } else {
      const saved = localStorage.getItem('nova_user');
      if (saved) {
        try {
          const parsed = JSON.parse(saved);
          if (!parsed.isGuest) {
            localStorage.removeItem('nova_user');
            setUser(null);
          }
        } catch {
          setUser(null);
        }
      }
    }

    const handleAuthError = () => {
      setUser(null);
    };
    window.addEventListener('nova:auth-error', handleAuthError);
    return () => window.removeEventListener('nova:auth-error', handleAuthError);
  }, []);

  const login = async (email, password) => {
    setLoading(true);
    setError(null);
    try {
      const cleanEmail = email.trim().toLowerCase();
      const result = await apiRequest('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: cleanEmail, password }),
      });

      localStorage.setItem('nova_token', result.token);
      const userData = {
        id: result.user.id,
        email: result.user.email,
        name: result.user.full_name || result.user.username,
        username: result.user.username,
        role: result.user.role,
        token: result.token,
        isGuest: false,
      };
      setUser(userData);
      localStorage.setItem('nova_user', JSON.stringify(userData));
      setLoading(false);
      return userData;
    } catch (err) {
      setLoading(false);
      setError(err.message);
      throw err;
    }
  };

  const register = async ({ name, email, password, org, role }) => {
    setLoading(true);
    setError(null);
    try {
      const cleanEmail = email.trim().toLowerCase();
      await apiRequest('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          email: cleanEmail,
          username: cleanEmail.split('@')[0],
          password,
          full_name: name,
          organization: org,
          role: role,
        }),
      });

      // Auto-login after registration
      return await login(cleanEmail, password);
    } catch (err) {
      setLoading(false);
      setError(err.message);
      throw err;
    }
  };

  const loginAsGuest = () => {
    const guestUser = {
      email: 'guest@nova.local',
      name: 'Guest User',
      role: 'user',
      token: null,
      isGuest: true,
    };
    setUser(guestUser);
    localStorage.setItem('nova_user', JSON.stringify(guestUser));
    // Don't store a fake token - guest users will be handled differently
    return guestUser;
  };

  const loginWithGoogle = async (credential) => {
    setLoading(true);
    setError(null);
    try {
      const result = await apiRequest('/auth/google', {
        method: 'POST',
        body: JSON.stringify({ credential }),
      });

      localStorage.setItem('nova_token', result.token);
      const userData = {
        id: result.user.id,
        email: result.user.email,
        name: result.user.full_name || result.user.username,
        username: result.user.username,
        role: result.user.role,
        token: result.token,
        avatar_url: result.user.avatar_url,
        provider: result.user.provider,
        isGuest: false,
      };
      setUser(userData);
      localStorage.setItem('nova_user', JSON.stringify(userData));
      setLoading(false);
      return userData;
    } catch (err) {
      setLoading(false);
      setError(err.message);
      throw err;
    }
  };

  const logout = async () => {
    try {
      await apiRequest('/auth/logout', { method: 'POST' });
    } catch {
      // Ignore logout errors
    }
    setUser(null);
    localStorage.removeItem('nova_user');
    localStorage.removeItem('nova_token');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        loading,
        error,
        login,
        register,
        loginWithGoogle,
        loginAsGuest,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
