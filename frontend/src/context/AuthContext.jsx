import { createContext, useContext, useState } from "react";
import { authApi } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("dr_access_token"));
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("dr_user");
    try {
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const login = async (email, password) => {
    const data = await authApi.login(email, password);
    localStorage.setItem("dr_access_token", data.access_token);
    localStorage.setItem("dr_user", JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      if (token) await authApi.logout();
    } catch {
      // Ignore network error on logout; always clear local credentials
    } finally {
      localStorage.removeItem("dr_access_token");
      localStorage.removeItem("dr_user");
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ token, user, isAuthenticated: Boolean(token), login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
