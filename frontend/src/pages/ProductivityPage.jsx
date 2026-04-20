import React, { useState, useEffect } from 'react'
import { productivityAPI } from '../api'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts'

const Slider = ({ label, name, value, min, max, unit, onChange, color }) => (
  <div>
    <div style={{ display:'flex', justifyContent:'space-between', marginBottom:8 }}>
      <label style={{ fontSize:14, fontWeight:600, color:'var(--text-secondary)' }}>{label}</label>
      <span style={{ fontSize:16, fontWeight:800, color }}>{value}{unit}</span>
    </div>
    <input
      type="range" min={min} max={max}
      value={value} onChange={e => onChange(name, Number(e.target.value))}
      style={{ width:'100%', accentColor: color, cursor:'pointer', height:6 }}
    />
    <div style={{ display:'flex', justifyContent:'space-between', fontSize:11, color:'var(--text-muted)', marginTop:4 }}>
      <span>{min}{unit}</span><span>{max}{unit}</span>
    </div>
  </div>
)

export default function ProductivityPage() {
  const { user } = useAuth()
  const [form, setForm] = useState({
    study_hours: 6,
    tasks_completed: 5,
    break_time: 30,
    focus_score: 70,
    consistency_days: 5
  })
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [leaderboard, setLeaderboard] = useState([])

  useEffect(() => {
    productivityAPI.leaderboard().then(r => setLeaderboard(r.data.data)).catch(() => {})
  }, [])

  const setValue = (key, val) => setForm(f => ({...f, [key]: val}))

  const handlePredict = async () => {
    setLoading(true)
    try {
      const res = await productivityAPI.predict({ ...form, user_id: user?.id || 'demo' })
      setResult(res.data.data)
      toast.success(`Productivity Score: ${res.data.data.productivity_score}/100 ⚡`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setLoading(false)
    }
  }

  const credibilityColor = {
    'Authentic': 'var(--accent-green)',
    'Slightly Suspicious': 'var(--accent-orange)',
    'Suspicious': 'var(--accent-red)',
    'Likely Fabricated': '#dc2626'
  }

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">⚡ Productivity Predictor</h1>
        <p className="page-subtitle">UPROS AI — Track, predict and improve your daily productivity with self-deception detection</p>
      </div>

      <div className="grid-1-2 mb-24">
        {/* Input sliders */}
        <div className="card fade-up delay-1">
          <div className="section-title mb-24">📊 Log Today's Activity</div>
          <div className="flex flex-col gap-24">
            <Slider label="Study / Work Hours" name="study_hours" value={form.study_hours}
              min={0} max={12} unit="h" onChange={setValue} color="var(--primary)" />
            <Slider label="Tasks Completed" name="tasks_completed" value={form.tasks_completed}
              min={0} max={20} unit="" onChange={setValue} color="var(--accent-cyan)" />
            <Slider label="Break Time" name="break_time" value={form.break_time}
              min={0} max={120} unit=" min" onChange={setValue} color="var(--accent-green)" />
            <Slider label="Focus Score" name="focus_score" value={form.focus_score}
              min={0} max={100} unit="%" onChange={setValue} color="var(--accent-orange)" />
            <Slider label="Consistency Streak" name="consistency_days" value={form.consistency_days}
              min={1} max={30} unit=" days" onChange={setValue} color="var(--accent-pink)" />
          </div>

          <button
            id="predict-productivity-btn"
            className="btn btn-primary btn-lg w-full mt-24"
            style={{ justifyContent:'center' }}
            onClick={handlePredict}
            disabled={loading}
          >
            {loading
              ? <><div className="spinner" style={{ width:18, height:18, borderWidth:2 }} /> Predicting...</>
              : '🧠 Predict Productivity Score'}
          </button>
        </div>

        {/* Results */}
        {result && (
          <div className="flex flex-col gap-20 fade-in">
            {/* Main score */}
            <div className="card" style={{ background:'linear-gradient(135deg, rgba(99,102,241,0.1), rgba(139,92,246,0.06))', textAlign:'center', padding:'32px 24px' }}>
              <div style={{ fontSize:72, fontWeight:900, fontFamily:'Outfit,sans-serif', color: result.color, lineHeight:1 }}>
                {result.productivity_score}
              </div>
              <div style={{ fontSize:14, color:'var(--text-muted)', margin:'8px 0 4px' }}>/ 100 Productivity Score</div>
              <div style={{ display:'inline-block', padding:'6px 20px', borderRadius:20, fontSize:16, fontWeight:700,
                background:`${result.color}22`, color: result.color, border:`1px solid ${result.color}44` }}>
                {result.label}
              </div>
              <div style={{ marginTop:16, fontSize:14, color:'var(--text-secondary)' }}>{result.weekly_trend}</div>
            </div>

            {/* Deception analysis */}
            <div className="card">
              <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:16 }}>
                <div className="section-title" style={{ fontSize:15 }}>🔍 Self-Deception Check</div>
                <span style={{ fontWeight:700, color: credibilityColor[result.deception_analysis?.credibility] }}>
                  {result.deception_analysis?.credibility}
                </span>
              </div>
              {result.deception_analysis?.flags?.length > 0 && (
                <div className="flex flex-col gap-8">
                  {result.deception_analysis.flags.map((f, i) => (
                    <div key={i} className="alert alert-warning" style={{ fontSize:12 }}>
                      <span>⚠️</span><span>{f}</span>
                    </div>
                  ))}
                </div>
              )}
              {result.deception_analysis?.flags?.length === 0 && (
                <div className="alert alert-success"><span>✅</span><span>Data looks authentic and realistic!</span></div>
              )}
            </div>

            {/* Component scores */}
            <div className="card">
              <div className="section-title mb-16" style={{ fontSize:15 }}>📈 Score Breakdown</div>
              <div className="flex flex-col gap-12">
                {Object.entries(result.components || {}).map(([key, val]) => {
                  const label = key.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase())
                  const colors = { 'Study Efficiency':'#6366f1', 'Task Completion':'#06b6d4', 'Focus Quality':'#f59e0b', 'Break Management':'#10b981', 'Consistency Bonus':'#ec4899' }
                  const color = colors[label] || '#6366f1'
                  return (
                    <div key={key}>
                      <div style={{ display:'flex', justifyContent:'space-between', marginBottom:6, fontSize:13 }}>
                        <span style={{ color:'var(--text-secondary)' }}>{label}</span>
                        <span style={{ fontWeight:700, color }}>{val}%</span>
                      </div>
                      <div className="progress-bar">
                        <div className="progress-fill" style={{ width:`${val}%`, background:`linear-gradient(90deg, ${color}, ${color}88)` }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Insights */}
            {result.insights?.length > 0 && (
              <div className="card">
                <div className="section-title mb-12" style={{ fontSize:15 }}>💡 AI Insights</div>
                <div className="flex flex-col gap-8">
                  {result.insights.map((ins, i) => (
                    <div key={i} className="alert alert-info" style={{ fontSize:13 }}>
                      <span>💡</span><span>{ins}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Placeholder when no result */}
        {!result && (
          <div className="card fade-up delay-2" style={{ display:'flex', alignItems:'center', justifyContent:'center', minHeight:300, flexDirection:'column', gap:16, opacity:0.5 }}>
            <div style={{ fontSize:64 }}>⚡</div>
            <div style={{ color:'var(--text-muted)', textAlign:'center' }}>
              <div style={{ fontWeight:600, marginBottom:4 }}>Awaiting your data</div>
              <div style={{ fontSize:13 }}>Adjust the sliders and click Predict</div>
            </div>
          </div>
        )}
      </div>

      {/* Weekly trend chart */}
      {result?.weekly_trend_data && (
        <div className="card mb-24 fade-in">
          <div className="section-title mb-16">📅 Simulated Weekly Trend</div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={result.weekly_trend_data}>
              <defs>
                <linearGradient id="wkGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="day" tick={{ fill:'#475569', fontSize:12 }} />
              <YAxis domain={[0,100]} tick={{ fill:'#475569', fontSize:12 }} />
              <Tooltip contentStyle={{ background:'#1a2235', border:'1px solid rgba(255,255,255,0.08)', borderRadius:8, color:'#f1f5f9' }} />
              <Area type="monotone" dataKey="score" stroke="#6366f1" fill="url(#wkGrad)" strokeWidth={2.5} dot={{ fill:'#6366f1', strokeWidth:0, r:4 }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Leaderboard */}
      <div className="card fade-up delay-3">
        <div className="section-title mb-20">🏆 Productivity Leaderboard</div>
        <div style={{ display:'grid', gap:10 }}>
          {leaderboard.slice(0,8).map((entry, i) => (
            <div key={i} style={{ display:'flex', alignItems:'center', gap:16, padding:'12px 16px',
              background:'var(--surface)', borderRadius:10,
              border: i < 3 ? `1px solid ${['#f59e0b','#94a3b8','#cd7c2d'][i]}44` : '1px solid transparent' }}>
              <div style={{ width:28, height:28, borderRadius:'50%', display:'flex', alignItems:'center', justifyContent:'center',
                fontSize:14, fontWeight:800,
                background: i === 0 ? '#f59e0b22' : i === 1 ? '#94a3b822' : i === 2 ? '#cd7c2d22' : 'var(--surface-hover)',
                color: i === 0 ? '#f59e0b' : i === 1 ? '#94a3b8' : i === 2 ? '#cd7c2d' : 'var(--text-muted)' }}>
                {i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : entry.rank}
              </div>
              <span style={{ flex:1, fontWeight:600 }}>{entry.name}</span>
              <span style={{ fontSize:13, color:'var(--accent-orange)' }}>🔥 {entry.streak}d streak</span>
              <span style={{ fontWeight:800, fontFamily:'Outfit,sans-serif', color:'var(--primary)', minWidth:50, textAlign:'right' }}>{entry.score}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
