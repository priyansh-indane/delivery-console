import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./Login";
import Admin from "./Admin";
import Rider from "./Rider";

const getUser = () => {
  try {
    return JSON.parse(localStorage.getItem("user"));
  } catch {
    return null;
  }
};

function Guard({ role, children }) {
  const user = getUser();
  if (!user || !localStorage.getItem("token")) return <Navigate to="/" replace />;
  if (user.role !== role) return <Navigate to={user.role === "admin" ? "/admin" : "/rider"} replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Login />} />
      <Route path="/admin" element={<Guard role="admin"><Admin /></Guard>} />
      <Route path="/rider" element={<Guard role="rider"><Rider /></Guard>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}