import { createContext, useContext, useEffect, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("attrisense_user");
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState(true);
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("attrisense_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get("/api/auth/me")
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("attrisense_user", JSON.stringify(res.data));
      })
      .catch(() => {
        localStorage.removeItem("attrisense_token");
        localStorage.removeItem("attrisense_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const onExpired = () => {
      setUser(null);
      setSessionExpired(true);
    };
    window.addEventListener("attrisense:session-expired", onExpired);
    return () => window.removeEventListener("attrisense:session-expired", onExpired);
  }, []);

  const login = async (email, password) => {
    const res = await api.post("/api/auth/login", { email, password });
    localStorage.setItem("attrisense_token", res.data.access_token);
    localStorage.setItem("attrisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    setSessionExpired(false);
    return res.data.user;
  };

  const register = async (name, email, password, role) => {
    const res = await api.post("/api/auth/register", { name, email, password, role });
    localStorage.setItem("attrisense_token", res.data.access_token);
    localStorage.setItem("attrisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    setSessionExpired(false);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem("attrisense_token");
    localStorage.removeItem("attrisense_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, sessionExpired, setSessionExpired, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
