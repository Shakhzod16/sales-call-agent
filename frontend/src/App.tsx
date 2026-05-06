import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Agents from "./pages/Agents";
import Dashboard from "./pages/Dashboard";
import Result from "./pages/Result";
import SendCall from "./pages/SendCall";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/send" element={<SendCall />} />
        <Route path="/result/:callId" element={<Result />} />
        <Route path="/agents" element={<Agents />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

function NotFound() {
  return (
    <div className="flex h-full items-center justify-center">
      <div className="text-center">
        <p className="text-6xl font-bold text-slate-300">404</p>
        <p className="mt-2 text-slate-600">Sahifa topilmadi</p>
      </div>
    </div>
  );
}
