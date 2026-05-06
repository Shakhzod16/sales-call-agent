import { NavLink } from "react-router-dom";

const navItems = [
  { to: "/", icon: "📊", label: "Dashboard" },
  { to: "/send", icon: "📞", label: "Qo'ng'iroq yuborish" },
  { to: "/agents", icon: "👥", label: "Sotuvchilar" },
];

export default function Sidebar() {
  return (
    <aside className="flex w-64 flex-col border-r border-slate-200 bg-white">
      <div className="flex items-center gap-3 border-b border-slate-200 px-5 py-5">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-600 text-lg text-white">
          🎯
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-900">Sales Call AI</p>
          <p className="text-xs text-slate-500">Sotuv tahlil agenti</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              [
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition",
                isActive
                  ? "bg-indigo-50 text-indigo-700"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900",
              ].join(" ")
            }
          >
            <span className="text-base">{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-4 text-xs text-slate-400">
        v1.0.0 · MOCK rejim
      </div>
    </aside>
  );
}
