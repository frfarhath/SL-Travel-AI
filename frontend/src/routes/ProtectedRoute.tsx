// frontend/src/routes/ProtectedRoute.tsx

import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute() {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="screen-loading">Preparing your journey...</div>;
  }

  return user ? <Outlet /> : <Navigate to="/login" replace />;
}