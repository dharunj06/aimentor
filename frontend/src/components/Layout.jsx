import React from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'

const NAV_ITEMS = [
  { path:'/dashboard',    icon:'🏠', label:'Dashboard',       section:'main' },
  { path:'/weekly-test',  icon:'🧪', label:'Weekly Test',     section:'main' },
  { path:'/opportunities', icon:'💼', label:'Jobs/Internships', section:'main' },
  { path:'/planner',      icon:'📅', label:'Daily Planner',   section:'main' },
  { path:'/resume',       icon:'📄', label:'Resume Analyzer', section:'ai' },
  { path:'/github',       icon:'🐙', label:'GitHub Insights', section:'ai' },
  { path:'/productivity', icon:'⚡', label:'Productivity',    section:'ai' },
  { path:'/career',       icon:'🎯', label:'Career Path',     section:'ai' },
  { path:'/games',        icon:'🎮', label:'Cognitive Games', section:'games' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate  = useNavigate()

  const handleLogout = () => {
    logout()
    toast.success('Logged out successfully')
    navigate('/login')
  }

  const sections = {
    main:  NAV_ITEMS.filter(i => i.section === 'main'),
    ai:    NAV_ITEMS.filter(i => i.section === 'ai'),
    games: NAV_ITEMS.filter(i => i.section === 'games'),
  }

  const currentPage = NAV_ITEMS.find(i => i.path === location.pathname)

  const isItemActive = (itemPath) => location.pathname === itemPath

  return (
    <div className="app-layout">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        {/* Logo */}
        <div className="sidebar-logo">
          <div className="logo-icon">🚀</div>
          <div>
            <div className="logo-text grad-text">UPROS-X</div>
            <div className="logo-sub">AI PLATFORM</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {/* Overview */}
          <div className="nav-section-label">Overview</div>
          {sections.main.map(item => (
            <div key={item.path}
              className={`nav-item ${isItemActive(item.path) ? 'active' : ''}`}
              onClick={() => navigate(item.path)}>
              <span className="nav-icon">{item.icon}</span>
              {item.label}
              {item.path === '/planner' && (
                <span style={{ marginLeft:'auto', fontSize:10, background:'rgba(6,182,212,0.2)',
                  color:'var(--accent-cyan)', padding:'2px 7px', borderRadius:8, fontWeight:700 }}>NEW</span>
              )}
            </div>
          ))}

          {/* AI Modules */}
          <div className="nav-section-label">AI Modules</div>
          {sections.ai.map(item => (
            <div key={item.path}
              className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              onClick={() => navigate(item.path)}>
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </div>
          ))}

          {/* Cognitive */}
          <div className="nav-section-label">Cognitive</div>
          {sections.games.map(item => (
            <div key={item.path}
              className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              onClick={() => navigate(item.path)}>
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="sidebar-footer">
          <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:12 }}>
            <img
              src={user?.avatar || `https://api.dicebear.com/7.x/avataaars/svg?seed=${user?.name}`}
              alt="avatar"
              style={{ width:36, height:36, borderRadius:'50%', border:'2px solid var(--primary)' }}
            />
            <div>
              <div style={{ fontSize:13, fontWeight:700 }}>{user?.name}</div>
              <div style={{ fontSize:11, color:'var(--text-muted)', textTransform:'capitalize' }}>{user?.role}</div>
            </div>
          </div>
          <button className="btn btn-ghost"
            style={{ width:'100%', justifyContent:'flex-start', gap:8, fontSize:13 }}
            onClick={handleLogout}>
            <span>🚪</span> Logout
          </button>
        </div>
      </aside>

      {/* ── Main content ── */}
      <div className="main-content">
        {/* Topbar */}
        <header className="topbar">
          <div style={{ display:'flex', alignItems:'center', gap:8, fontSize:14 }}>
            <span style={{ color:'var(--text-muted)' }}>{currentPage?.icon}</span>
            <span style={{ color:'var(--text-muted)' }}>/</span>
            <span style={{ fontWeight:700, color:'var(--text-primary)' }}>
              {currentPage?.label || 'Dashboard'}
            </span>
          </div>
          <div style={{ display:'flex', alignItems:'center', gap:12 }}>
            {/* Live clock */}
            <LiveClock />
            <div style={{ fontSize:12, color:'var(--text-muted)', background:'var(--surface)',
              padding:'4px 12px', borderRadius:20, border:'1px solid var(--border)' }}>
              ✨ AI-Powered
            </div>
            <img
              src={user?.avatar || `https://api.dicebear.com/7.x/avataaars/svg?seed=${user?.name}`}
              alt="avatar"
              style={{ width:32, height:32, borderRadius:'50%', border:'2px solid var(--primary)', cursor:'pointer' }}
              title={user?.name}
            />
          </div>
        </header>

        <div className="page-content">
          <Outlet />
        </div>
      </div>
    </div>
  )
}

/* Small live clock component for topbar */
function LiveClock() {
  const [time, setTime] = React.useState(new Date())
  React.useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(t)
  }, [])
  return (
    <div style={{ fontSize:13, color:'var(--text-secondary)', fontWeight:600,
      background:'var(--surface)', padding:'4px 12px', borderRadius:20, border:'1px solid var(--border)',
      fontVariantNumeric:'tabular-nums' }}>
      🕐 {time.toLocaleTimeString('en-US', { hour:'2-digit', minute:'2-digit', second:'2-digit' })}
    </div>
  )
}
