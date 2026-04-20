import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { dashboardAPI } from '../api'
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

const StatCard = ({ icon, label, value, change, color, delay }) => (
  <div className={`stat-card fade-up delay-${delay}`}>
    <div className="stat-icon" style={{ background: `${color}22`, border: `1px solid ${color}44` }}>
      {icon}
    </div>
    <div>
      <div className="stat-label">{label}</div>
      <div className="stat-value" style={{ color }}>{value}</div>
      {change && <div className="stat-change positive">↑ {change}</div>}
    </div>
  </div>
)

export default function DashboardPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [, setLoading] = useState(true)

  useEffect(() => {
    const userId = user?.id || 'demo'
    dashboardAPI.summary(userId)
      .then((res) => setData(res.data.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [user?.id])

  const radarData = data ? [
    { subject: 'Productivity', A: data.overview.productivity_score },
    { subject: 'Resume ATS', A: data.overview.ats_score },
    { subject: 'GitHub', A: data.overview.github_score },
    { subject: 'Career', A: data.overview.career_readiness },
    { subject: 'Cognitive', A: data.overview.cognitive_score },
  ] : []

  const QUICK_ACTIONS = [
    { icon: '📄', label: 'Analyze Resume', path: '/resume', color: '#6366f1' },
    { icon: '🐙', label: 'GitHub Score', path: '/github', color: '#06b6d4' },
    { icon: '⚡', label: 'Log Productivity', path: '/productivity', color: '#f59e0b' },
    { icon: '🎯', label: 'Career Path', path: '/career', color: '#10b981' },
    { icon: '🎮', label: 'Play Games', path: '/games', color: '#ec4899' },
  ]

  return (
    <div>
      {/* Header */}
      <div className="page-header fade-up">
        <h1 className="page-title">
          Good {new Date().getHours() < 12 ? 'Morning' : new Date().getHours() < 17 ? 'Afternoon' : 'Evening'},&nbsp;
          {user?.name?.split(' ')[0]} 👋
        </h1>
        <p className="page-subtitle">
          Here's your AI-powered career & productivity overview for today.
        </p>
      </div>

      {/* Motivational quote */}
      {data?.motivational_quote && (
        <div className="card-gradient mb-24 fade-up delay-1" style={{ padding:'16px 24px', display:'flex', alignItems:'center', gap:12 }}>
          <span style={{ fontSize:24 }}>💡</span>
          <p style={{ color:'var(--text-secondary)', fontStyle:'italic', fontSize:15 }}>
            "{data.motivational_quote}"
          </p>
        </div>
      )}

      {/* Stat cards */}
      <div className="grid-4 mb-24">
        <StatCard icon="⚡" label="Productivity" value={`${data?.overview.productivity_score ?? '--'}%`} change="3.2%" color="#6366f1" delay="1" />
        <StatCard icon="📄" label="ATS Score" value={`${data?.overview.ats_score ?? '--'}%`} change="5.1%" color="#06b6d4" delay="2" />
        <StatCard icon="🐙" label="GitHub Score" value={`${data?.overview.github_score ?? '--'}%`} change="2.8%" color="#10b981" delay="3" />
        <StatCard icon="🎯" label="Career Ready" value={`${data?.overview.career_readiness ?? '--'}%`} color="#f59e0b" delay="4" />
      </div>

      {/* Charts row */}
      <div className="grid-2 mb-24">
        {/* Weekly activity chart */}
        <div className="card fade-up delay-1">
          <div className="section-header">
            <div className="section-title">📈 Weekly Activity</div>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={data?.weekly_activity || []}>
              <defs>
                <linearGradient id="colorProd" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="day" tick={{ fill: '#475569', fontSize: 12 }} />
              <YAxis tick={{ fill: '#475569', fontSize: 12 }} domain={[0,100]} />
              <Tooltip
                contentStyle={{ background:'#1a2235', border:'1px solid rgba(255,255,255,0.08)', borderRadius:8, color:'#f1f5f9' }}
              />
              <Area type="monotone" dataKey="productivity" stroke="#6366f1" fill="url(#colorProd)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Radar chart */}
        <div className="card fade-up delay-2">
          <div className="section-header">
            <div className="section-title">🕸️ Performance Radar</div>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="rgba(255,255,255,0.08)" />
              <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Radar name="Score" dataKey="A" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card mb-24 fade-up delay-2">
        <div className="section-title mb-20">⚡ Quick Actions</div>
        <div className="grid-4" style={{ gridTemplateColumns:'repeat(5,1fr)' }}>
          {QUICK_ACTIONS.map(a => (
            <button key={a.path} onClick={() => navigate(a.path)}
              style={{
                background:`${a.color}11`, border:`1px solid ${a.color}33`,
                borderRadius:14, padding:'20px 12px', cursor:'pointer',
                display:'flex', flexDirection:'column', alignItems:'center', gap:10,
                transition:'all 0.2s', color:'var(--text-primary)'
              }}
              onMouseEnter={e => { e.currentTarget.style.transform='translateY(-3px)'; e.currentTarget.style.boxShadow=`0 8px 24px ${a.color}33` }}
              onMouseLeave={e => { e.currentTarget.style.transform=''; e.currentTarget.style.boxShadow='' }}
            >
              <span style={{ fontSize:32 }}>{a.icon}</span>
              <span style={{ fontSize:13, fontWeight:600 }}>{a.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Bottom row */}
      <div className="grid-2">
        {/* Recent achievements */}
        <div className="card fade-up delay-3">
          <div className="section-title mb-16">🏆 Recent Achievements</div>
          <div className="flex flex-col gap-12">
            {(data?.recent_achievements || []).map((ach, i) => (
              <div key={i} style={{ display:'flex', alignItems:'center', gap:12, padding:'12px', background:'var(--surface)', borderRadius:10 }}>
                <div style={{ fontSize:20 }}>
                  {ach.type === 'streak' ? '🔥' : ach.type === 'resume' ? '📄' : ach.type === 'game' ? '🎮' : '🎯'}
                </div>
                <div>
                  <div style={{ fontWeight:600, fontSize:14 }}>{ach.title}</div>
                  <div style={{ fontSize:12, color:'var(--text-muted)' }}>{ach.date}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Skills */}
        <div className="card fade-up delay-4">
          <div className="section-title mb-16">💎 Top Skills</div>
          <div className="skill-tags mb-20">
            {(data?.top_skills || ['Python','React','SQL']).map(s => (
              <span key={s} className="skill-tag">{s}</span>
            ))}
          </div>
          <div className="section-title mb-12" style={{ fontSize:14, color:'var(--accent-red)' }}>⚠️ Skill Gaps</div>
          <div className="skill-tags">
            {(data?.skill_gaps || ['Kubernetes','GraphQL']).map(s => (
              <span key={s} className="skill-tag gap">{s}</span>
            ))}
          </div>
        </div>
      </div>

    </div>
  )
}
