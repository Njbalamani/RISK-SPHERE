import type { ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  BookOpen,
  BriefcaseBusiness,
  CheckSquare,
  ChevronDown,
  ClipboardList,
  FileText,
  Gauge,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  ScrollText,
  Settings,
  ShieldCheck,
  TriangleAlert,
  Workflow,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { get } from "../api/client";
import { useAuth } from "../contexts/AuthContext";
import { resources, sections } from "../config/resources";

const sectionIcons: Record<string, ReactNode> = {
  "Risk Management": <TriangleAlert size={17} />,
  Compliance: <ShieldCheck size={17} />,
  Assurance: <ClipboardList size={17} />,
  Policies: <BookOpen size={17} />,
  "Third Party Risk": <BriefcaseBusiness size={17} />,
  Incidents: <Activity size={17} />,
  Actions: <CheckSquare size={17} />,
  Workflows: <Workflow size={17} />,
  Workspace: <Network size={17} />,
};

const titles: Record<string, string> = {
  "/": "Executive dashboard",
  "/analytics": "Analytics and reporting",
  "/my-work": "My work",
  "/profile": "User profile",
};

export function Layout({ children }: { children: ReactNode }) {
  const { user, organization, organizations, role, logout, switchOrganization } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [orgMenu, setOrgMenu] = useState(false);
  const [userMenu, setUserMenu] = useState(false);
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    get<{ summary: Record<string, number> }>("/analytics/workload/")
      .then((response) => setUnread(response.summary.unread_notifications || 0))
      .catch(() => setUnread(0));
  }, [organization?.slug]);

  const title =
    titles[location.pathname] ||
    location.pathname.split("/").filter(Boolean).map((part) =>
      part.replaceAll("-", " ").replace(/\b\w/g, (letter) => letter.toUpperCase()),
    ).join(" / ");

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar${sidebarOpen ? " open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">RS</div>
          <div>
            <strong>RiskSphere</strong>
            <span>Enterprise GRC</span>
          </div>
          <button className="mobile-close" type="button" onClick={() => setSidebarOpen(false)}>
            <X size={18} />
          </button>
        </div>
        <nav className="nav-scroll">
          <NavLink
            className={({ isActive }) => `nav-primary${isActive ? " active" : ""}`}
            to="/"
            end
            onClick={() => setSidebarOpen(false)}
          >
            <LayoutDashboard size={18} /> Dashboard
          </NavLink>
          <NavLink
            className={({ isActive }) => `nav-primary${isActive ? " active" : ""}`}
            to="/analytics"
            onClick={() => setSidebarOpen(false)}
          >
            <Gauge size={18} /> Analytics
          </NavLink>
          <NavLink
            className={({ isActive }) => `nav-primary${isActive ? " active" : ""}`}
            to="/my-work"
            onClick={() => setSidebarOpen(false)}
          >
            <Workflow size={18} /> My work
            {unread > 0 ? <span className="nav-count">{unread}</span> : null}
          </NavLink>
          <NavLink
            className={({ isActive }) => `nav-primary${isActive ? " active" : ""}`}
            to="/notifications"
            onClick={() => setSidebarOpen(false)}
          >
            <Bell size={18} /> Notifications
          </NavLink>
          <div className="nav-links">
            {sections.map((section) => (
              <div key={section} className="nav-group">
                <div className="nav-group-title">
                  {sectionIcons[section] || <FileText size={16} />}
                  <span>{section}</span>
                </div>
                <NavLinks section={section} onNavigate={() => setSidebarOpen(false)} />
              </div>
            ))}
          </div>
        </nav>
        <div className="sidebar-footer">
          <Link to="/profile" onClick={() => setSidebarOpen(false)}>
            <Settings size={16} /> Profile & security
          </Link>
          <span>RiskSphere supports compliance monitoring and does not certify compliance.</span>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <button className="menu-button" type="button" onClick={() => setSidebarOpen(true)}>
            <Menu size={20} />
          </button>
          <div className="topbar-title">
            <span>Workspace</span>
            <strong>{title}</strong>
          </div>
          <div className="workspace-status">
            <span className="status-dot" />
            Secure workspace
          </div>
          <div className="topbar-actions">
            <div className="dropdown">
              <button className="org-switcher" type="button" onClick={() => setOrgMenu((open) => !open)}>
                <span className="org-badge">{organization?.name?.slice(0, 2).toUpperCase() || "RS"}</span>
                <span className="org-copy">
                  <strong>{organization?.name || "Select organization"}</strong>
                  <small>{role?.replaceAll("_", " ") || "No role"}</small>
                </span>
                <ChevronDown size={16} />
              </button>
              {orgMenu ? (
                <div className="dropdown-menu">
                  {organizations.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      className={item.slug === organization?.slug ? "active" : ""}
                      onClick={() => {
                        void switchOrganization(item.slug);
                        setOrgMenu(false);
                      }}
                    >
                      <span>{item.name}</span>
                      <small>{item.role.replaceAll("_", " ")}</small>
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
            <div className="dropdown">
              <button className="avatar-button" type="button" onClick={() => setUserMenu((open) => !open)}>
                {user?.full_name?.slice(0, 1) || "U"}
              </button>
              {userMenu ? (
                <div className="dropdown-menu right">
                  <div className="dropdown-profile">
                    <strong>{user?.full_name}</strong>
                    <small>{user?.email}</small>
                  </div>
                  <button type="button" onClick={() => { navigate("/profile"); setUserMenu(false); }}>
                    <ScrollText size={15} /> Profile & password
                  </button>
                  <button type="button" onClick={() => void handleLogout()}>
                    <LogOut size={15} /> Sign out
                  </button>
                </div>
              ) : null}
            </div>
          </div>
        </header>
        <main className="content">{children}</main>
      </div>
      {sidebarOpen ? <div className="sidebar-overlay" onClick={() => setSidebarOpen(false)} /> : null}
    </div>
  );
}

function NavLinks({ section, onNavigate }: { section: string; onNavigate: () => void }) {
  return (
    <>
      {resources
        .filter((resource) => resource.section === section)
        .map((resource) => (
          <NavLink
            key={resource.key}
            className={({ isActive }) => (isActive ? "active" : "")}
            to={`/${resource.key}`}
            onClick={onNavigate}
          >
            {sectionIcons[resource.section] || <FileText size={15} />} {resource.label}
          </NavLink>
        ))}
    </>
  );
}
