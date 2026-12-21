// frontend/src/components/layout/AppLayout.tsx

import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Compass,
  LayoutDashboard,
  Map,
  UserRound,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useState } from "react";
import { useAuth } from "../../context/AuthContext";

export default function AppLayout() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  function logout() {
    signOut();
    navigate("/login");
  }

  const links = [
    { to: "/", label: "Overview", icon: LayoutDashboard },
    { to: "/trips", label: "My trips", icon: Map },
    { to: "/profile", label: "Profile", icon: UserRound },
  ];

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Compass size={23} /></div>
          <div>
            <strong>IslandPath</strong>
            <span>Sri Lanka Travel AI</span>
          </div>
          <button className="mobile-close" onClick={() => setMenuOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="nav-caption">YOUR SPACE</div>
        <nav className="side-nav">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}
            >
              <Icon size={19} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="avatar">
              {(user?.email?.[0] ?? "T").toUpperCase()}
            </div>
            <div className="sidebar-user-info">
              <strong>{user?.email?.split("@")[0] ?? "Traveller"}</strong>
              <span>Traveller account</span>
            </div>
          </div>
          <button className="logout-button" onClick={logout}>
            <LogOut size={17} /> Sign out
          </button>
        </div>
      </aside>

      {menuOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMenuOpen(true)}>
            <Menu size={21} />
          </button>
          <div className="topbar-label">Your Sri Lanka journey</div>
          <div className="topbar-right">
            <span className="online-indicator" />
            <span>Travel workspace</span>
          </div>
        </header>
        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}