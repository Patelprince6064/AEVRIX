import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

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

  const login = async (email, password) => {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 650));
    const userData = {
      email,
      name: email.split('@')[0].toUpperCase(),
      role: 'SYSTEM OPERATOR',
      nodeId: 'NODE-' + Math.floor(1000 + Math.random() * 9000),
      token: 'nova_jwt_' + Math.random().toString(36).substring(2),
      isGuest: false,
    };
    setUser(userData);
    localStorage.setItem('nova_user', JSON.stringify(userData));
    setLoading(false);
    return userData;
  };

  const register = async ({ name, email, org, role }) => {
    setLoading(true);
    await new Promise((r) => setTimeout(r, 750));
    const userData = {
      email,
      name: name || email.split('@')[0],
      org: org || 'Autonomous Systems Lab',
      role: role || 'AI ARCHITECT',
      nodeId: 'NODE-' + Math.floor(1000 + Math.random() * 9000),
      token: 'nova_jwt_' + Math.random().toString(36).substring(2),
      isGuest: false,
    };
    setUser(userData);
    localStorage.setItem('nova_user', JSON.stringify(userData));
    setLoading(false);
    return userData;
  };

  const loginAsGuest = () => {
    const guestUser = {
      email: 'guest.operator@nova.local',
      name: 'GUEST OPERATOR',
      role: 'EXPLORER',
      nodeId: 'GUEST-01',
      token: 'nova_guest_token',
      isGuest: true,
    };
    setUser(guestUser);
    localStorage.setItem('nova_user', JSON.stringify(guestUser));
    return guestUser;
  };

  const logout = () => {
    setUser(null);
    localStorage.removeItem('nova_user');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        loading,
        login,
        register,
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
