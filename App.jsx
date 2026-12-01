import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./hooks/useAuth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Transactions from "./pages/Transactions";
import Engine from "./pages/Engine";
import Network from "./pages/Network";
import Cases from "./pages/Cases";
import Analytics from "./pages/Analytics";
import Simulation from "./pages/Simulation";

function Protected({ children }) {
  const { user } = useAuth();
  return user && localStorage.getItem("sr_token") ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="transactions" element={<Transactions />} />
        <Route path="engine" element={<Engine />} />
        <Route path="network" element={<Network />} />
        <Route path="cases" element={<Cases />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="simulation" element={<Simulation />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
