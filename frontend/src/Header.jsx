import { useNavigate } from "react-router-dom";

export default function Header({ title }) {
  const nav = useNavigate();
  const user = JSON.parse(localStorage.getItem("user") || "null");
  const logout = () => {
    localStorage.clear();
    nav("/");
  };
  return (
    <header className="header">
      <h1>{title}</h1>
      <div>
        <span className="muted">{user?.name} ({user?.role})</span>
        <button onClick={logout}>Logout</button>
      </div>
    </header>
  );
}