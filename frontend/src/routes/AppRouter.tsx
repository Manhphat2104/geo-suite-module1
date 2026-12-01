import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "../components/layout/AppLayout";
import { FanoutPage } from "../pages/FanoutPage";

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/fanout" element={<FanoutPage />} />
          <Route path="*" element={<Navigate to="/fanout" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
