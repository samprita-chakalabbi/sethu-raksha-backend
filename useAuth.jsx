import { createContext, useContext, useState, useCallback } from "react";
import { api } from "../services/api";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("sr_user")) || null; } catch { return null; }
  });
  const login = useCallback(async (email, password) => {
    const res = await api.login(email, password);
    localStorage.setItem("sr_token", res.access_token);
    localStorage.setItem("sr_user", JSON.stringify(res.user));
    setUser(res.user);
  }, []);
  const logout = useCallback(() => {
    localStorage.removeItem("sr_token");
    localStorage.removeItem("sr_user");
    setUser(null);
  }, []);
  return <Ctx.Provider value={{ user, login, logout }}>{children}</Ctx.Provider>;
}
