import React, { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../api'
import toast from 'react-hot-toast'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, BarChart, Bar, Cell
} from 'recharts'

// ── API helpers ──────────────────────────────────────────────────────────────
const plannerAPI = {
  getTasks:       (uid)     => api.get(`/planner/tasks/${uid}`),
  generateTasks:  (data)    => api.post('/planner/tasks/generate', data),
  addTask:        (data)    => api.post('/planner/tasks/add', data),
  updateStatus:   (uid, id, status) => api.patch(`/planner/tasks/${uid}/${id}/status`, { status }),
  deleteTask:     (uid, id) => api.delete(`/planner/tasks/${uid}/${id}`),
  logSleep:       (data)    => api.post('/planner/sleep/log', data),
  sleepHistory:   (uid)     => api.get(`/planner/sleep/history/${uid}`),
  liveScreen:     ()        => api.get('/planner/screen-time/live'),
  logScreen:      (data)    => api.post('/planner/screen-time/log', data),
  getScreen:      (uid)     => api.get(`/planner/screen-time/${uid}`),
  summary:        (uid)     => api.get(`/planner/daily-summary/${uid}`),
  registerEmail: (data)     => api.post('/planner/email/register', data),
  emailSettings: (uid)      => api.get(`/planner/email/settings/${uid}`),
  emailSendNow: (uid)       => api.post(`/planner/email/send-now/${uid}`),
  emailUnsubscribe: (uid)   => api.delete(`/planner/email/unsubscribe/${uid}`),
}

// ── Sub-components ─────────────────────────────────────────────────────────
const PRIORITY_COLORS = { high:'#ef4444', medium:'#f59e0b', low:'#10b981' }
const STATUS_COLORS   = { pending:'#475569', in_progress:'#6366f1', done:'#10b981', skipped:'#374151' }
const CATEGORY_EMOJI  = { coding:'💻', ml:'🤖', career:'🎯', planning:'📋', focus:'🎯', health:'💚', wellbeing:'🧘', reading:'📖', general:'📌' }

function TaskCard({ task, userId, onRefresh }) {
  const [loading, setLoading] = useState(false)

  const setStatus = async (status) => {
    setLoading(true)
    try {
      await plannerAPI.updateStatus(userId, task.id, status)
      onRefresh()
    } catch { toast.error('Failed to update task') }
    finally { setLoading(false) }
  }

  const del = async () => {
    try { await plannerAPI.deleteTask(userId, task.id); onRefresh() }
    catch { toast.error('Delete failed') }
  }

  const isDone = task.status === 'done'
  const isActive = task.status === 'in_progress'
  const statusColor = STATUS_COLORS[task.status] || '#475569'

  return (
    <div style={{
      display:'flex', alignItems:'flex-start', gap:14, padding:'14px 16px',
      background: isDone ? 'rgba(16,185,129,0.06)' : isActive ? 'rgba(99,102,241,0.08)' : 'var(--surface)',
      borderRadius:12, border:`1px solid ${isDone ? 'rgba(16,185,129,0.25)' : isActive ? 'rgba(99,102,241,0.3)' : 'var(--border)'}`,
      transition:'all 0.2s', opacity: task.status === 'skipped' ? 0.5 : 1
    }}>
      {/* Checkbox */}
      <button onClick={() => setStatus(isDone ? 'pending' : 'done')}
        style={{
          width:22, height:22, borderRadius:6, border:`2px solid ${isDone ? 'var(--accent-green)' : '#475569'}`,
          background: isDone ? 'var(--accent-green)' : 'transparent',
          display:'flex', alignItems:'center', justifyContent:'center',
          cursor:'pointer', flexShrink:0, marginTop:2
        }}>
        {isDone && <span style={{ color:'white', fontSize:12 }}>✓</span>}
      </button>

      {/* Content */}
      <div style={{ flex:1, minWidth:0 }}>
        <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:4, flexWrap:'wrap' }}>
          <span style={{ fontSize:13, fontWeight: isDone ? 500 : 700,
            textDecoration: isDone ? 'line-through' : 'none',
            color: isDone ? 'var(--text-muted)' : 'var(--text-primary)'
          }}>
            {CATEGORY_EMOJI[task.category] || '📌'} {task.task}
          </span>
        </div>
        <div style={{ display:'flex', gap:8, flexWrap:'wrap', alignItems:'center' }}>
          {task.duration_mins > 0 && (
            <span style={{ fontSize:11, color:'var(--text-muted)' }}>⏱ {task.duration_mins}min</span>
          )}
          <span style={{ fontSize:11, padding:'2px 8px', borderRadius:10,
            background:`${PRIORITY_COLORS[task.priority] || '#475569'}22`,
            color: PRIORITY_COLORS[task.priority] || '#475569'}}>
            {task.priority}
          </span>
          {task.auto_assigned && (
            <span style={{ fontSize:10, color:'var(--accent-cyan)', background:'rgba(6,182,212,0.1)', padding:'2px 8px', borderRadius:10 }}>
              🤖 AI
            </span>
          )}
          {task.reason && (
            <span style={{ fontSize:11, color:'var(--text-muted)', fontStyle:'italic' }} title={task.reason}>
              {task.reason.length > 35 ? task.reason.slice(0,35) + '…' : task.reason}
            </span>
          )}
        </div>
      </div>

      {/* Actions */}
      <div style={{ display:'flex', gap:6, flexShrink:0 }}>
        {task.status !== 'in_progress' && task.status !== 'done' && (
          <button onClick={() => setStatus('in_progress')} title="Start task"
            style={{ padding:'4px 10px', borderRadius:8, fontSize:11, fontWeight:600,
              background:'rgba(99,102,241,0.15)', color:'var(--primary)', border:'1px solid rgba(99,102,241,0.3)', cursor:'pointer' }}>
            ▶
          </button>
        )}
        {task.status !== 'skipped' && !isDone && (
          <button onClick={() => setStatus('skipped')} title="Skip"
            style={{ padding:'4px 8px', borderRadius:8, fontSize:11,
              background:'rgba(71,85,105,0.2)', color:'var(--text-muted)', border:'1px solid var(--border)', cursor:'pointer' }}>
            ⏭
          </button>
        )}
        <button onClick={del} title="Delete"
          style={{ padding:'4px 8px', borderRadius:8, fontSize:11,
            background:'rgba(239,68,68,0.1)', color:'var(--accent-red)', border:'1px solid rgba(239,68,68,0.2)', cursor:'pointer' }}>
          ✕
        </button>
      </div>
    </div>
  )
}

// ── MAIN PAGE ────────────────────────────────────────────────────────────────
export default function PlannerPage() {
  const { user } = useAuth()
  const uid = user?.id || 'demo'
  const [tab, setTab]           = useState('tasks')   // tasks | sleep | screen
  const [tasks, setTasks]       = useState([])
  const [taskMeta, setTaskMeta] = useState({})
  const [sleepData, setSleepData] = useState(null)
  const [sleepHistory, setSleepHistory] = useState([])
  const [screenData, setScreenData] = useState(null)
  const [loading, setLoading]   = useState(false)

  // Generate form state
  const [genForm, setGenForm] = useState({
    goals: '',
    sleep_hours: 7,
    available_study_hours: 6,
    productivity_score: 70
  })
  // Sleep log form
  const [sleepForm, setSleepForm] = useState({
    sleep_hours: 7,
    productivity_score: 70,
    study_hours: 4,
    screen_time_hours: 5
  })
  // Add task form
  const [newTask, setNewTask]   = useState({ task:'', duration_mins:30, priority:'medium', category:'general' })
  const [showAddForm, setShowAddForm] = useState(false)
  const [emailForm, setEmailForm] = useState({ email:'', user_name: user?.name || 'Student', field:'' })
  const [emailStatus, setEmailStatus] = useState(null)
  const [emailBusy, setEmailBusy] = useState(false)

  const loadTasks = useCallback(async () => {
    try {
      const r = await plannerAPI.getTasks(uid)
      setTasks(r.data.data.tasks || [])
      setTaskMeta(r.data.data)
    } catch {}
  }, [uid])

  const loadSleepHistory = useCallback(async () => {
    try {
      const r = await plannerAPI.sleepHistory(uid)
      setSleepHistory(r.data.data || [])
    } catch {}
  }, [uid])

  const loadEmailStatus = useCallback(async () => {
    try {
      const r = await plannerAPI.emailSettings(uid)
      const data = r.data?.data || null
      setEmailStatus(data)
      if (data) {
        setEmailForm(prev => ({
          ...prev,
          email: data.email || prev.email,
          user_name: data.user_name || prev.user_name,
          field: data.field || prev.field,
        }))
      }
    } catch {
      setEmailStatus(null)
    }
  }, [uid])

  useEffect(() => {
    loadTasks()
    loadSleepHistory()
    loadEmailStatus()
  }, [loadTasks, loadSleepHistory, loadEmailStatus])

  const handleEmailRegister = async () => {
    if (!emailForm.email.trim()) return toast.error('Enter email address first')
    setEmailBusy(true)
    try {
      const payload = {
        user_id: uid,
        email: emailForm.email.trim(),
        user_name: emailForm.user_name?.trim() || user?.name || 'Student',
        field: emailForm.field?.trim() || '',
      }
      await plannerAPI.registerEmail(payload)
      toast.success('Daily plan email enabled at 07:00 IST')
      await loadEmailStatus()
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Email registration failed')
    } finally {
      setEmailBusy(false)
    }
  }

  const handleEmailSendNow = async () => {
    setEmailBusy(true)
    try {
      await plannerAPI.emailSendNow(uid)
      toast.success('Daily plan sent to email')
      await loadEmailStatus()
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Email send failed')
    } finally {
      setEmailBusy(false)
    }
  }

  const handleEmailUnsubscribe = async () => {
    setEmailBusy(true)
    try {
      await plannerAPI.emailUnsubscribe(uid)
      setEmailStatus(null)
      toast.success('Daily plan email disabled')
    } catch (e) {
      toast.error(e?.response?.data?.detail || 'Email unsubscribe failed')
    } finally {
      setEmailBusy(false)
    }
  }

  // Auto-generate tasks
  const handleGenerate = async () => {
    if (!genForm.goals.trim()) return toast.error('Enter at least one goal')
    setLoading(true)
    try {
      const goals = genForm.goals.split(',').map(g => g.trim()).filter(Boolean)
      const r = await plannerAPI.generateTasks({ ...genForm, goals, user_id: uid })
      toast.success(`✅ ${r.data.data.count} tasks auto-generated by AI!`)
      await loadTasks()
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Generation failed')
    } finally { setLoading(false) }
  }

  // Log sleep
  const handleLogSleep = async () => {
    setLoading(true)
    try {
      const r = await plannerAPI.logSleep({ ...sleepForm, user_id: uid })
      setSleepData(r.data.data)
      toast.success('Sleep logged & analyzed! 🛏️')
      await loadSleepHistory()
    } catch { toast.error('Failed to log sleep') }
    finally { setLoading(false) }
  }

  // Fetch live screen time
  const handleFetchScreen = async () => {
    setLoading(true)
    try {
      const r = await plannerAPI.liveScreen()
      setScreenData(r.data.data)
      // Auto-log it
      await plannerAPI.logScreen({ user_id: uid, apps: { 'System': r.data.data.screen_time_estimate_hours } })
      toast.success('Screen time fetched from system! 🖥️')
    } catch { toast.error('Could not read screen time') }
    finally { setLoading(false) }
  }

  // Add task manually
  const handleAddTask = async () => {
    if (!newTask.task.trim()) return toast.error('Enter task description')
    try {
      await plannerAPI.addTask({ ...newTask, user_id: uid })
      toast.success('Task added!')
      setNewTask({ task:'', duration_mins:30, priority:'medium', category:'general' })
      setShowAddForm(false)
      loadTasks()
    } catch { toast.error('Failed to add task') }
  }

  const donePct = taskMeta.completion_pct || 0
  const sleepChartData = sleepHistory.map((s, i) => ({
    day: s.date?.slice(5) || `Day ${i+1}`,
    hours: s.sleep_hours,
    quality: s.analysis?.quality_score || 0
  }))

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">📅 Smart Daily Planner</h1>
        <p className="page-subtitle">AI-generated tasks, sleep optimizer, and automatic screen time tracking</p>
      </div>

      {/* Tabs */}
      <div className="tabs mb-24 fade-up delay-1" style={{ maxWidth:560 }}>
        {[['tasks','📋 Tasks'],['sleep','🛏️ Sleep'],['screen','🖥️ Screen']].map(([id, label]) => (
          <div key={id} className={`tab ${tab===id?'active':''}`} onClick={() => setTab(id)}>{label}</div>
        ))}
      </div>

      {/* ══════ TASKS TAB ══════ */}
      {tab === 'tasks' && (
        <div className="fade-in">
          <div className="grid-2 mb-24">
            {/* AI Generate panel */}
            <div className="card">
              <div className="section-title mb-16">🤖 Auto-Generate Daily Plan</div>
              <div className="flex flex-col gap-14">
                <div className="input-group">
                  <label className="input-label">Your Goals (comma-separated)</label>
                  <input className="input" placeholder="e.g. coding, machine learning, career"
                    value={genForm.goals} onChange={e => setGenForm({...genForm, goals: e.target.value})} />
                </div>

                <div>
                  <div style={{ display:'flex', justifyContent:'space-between', marginBottom:6 }}>
                    <label className="input-label">Sleep Last Night</label>
                    <span style={{ fontWeight:800, color:'var(--primary)' }}>{genForm.sleep_hours}h</span>
                  </div>
                  <input type="range" min={3} max={12} step={0.5} value={genForm.sleep_hours}
                    onChange={e => setGenForm({...genForm, sleep_hours: parseFloat(e.target.value)})}
                    style={{ width:'100%', accentColor:'var(--primary)' }} />
                </div>

                <div>
                  <div style={{ display:'flex', justifyContent:'space-between', marginBottom:6 }}>
                    <label className="input-label">Available Study Hours</label>
                    <span style={{ fontWeight:800, color:'var(--accent-cyan)' }}>{genForm.available_study_hours}h</span>
                  </div>
                  <input type="range" min={1} max={12} step={0.5} value={genForm.available_study_hours}
                    onChange={e => setGenForm({...genForm, available_study_hours: parseFloat(e.target.value)})}
                    style={{ width:'100%', accentColor:'var(--accent-cyan)' }} />
                </div>

                <div>
                  <div style={{ display:'flex', justifyContent:'space-between', marginBottom:6 }}>
                    <label className="input-label">Current Productivity Level</label>
                    <span style={{ fontWeight:800, color:'var(--accent-green)' }}>{genForm.productivity_score}%</span>
                  </div>
                  <input type="range" min={10} max={100} value={genForm.productivity_score}
                    onChange={e => setGenForm({...genForm, productivity_score: parseInt(e.target.value)})}
                    style={{ width:'100%', accentColor:'var(--accent-green)' }} />
                </div>

                <button className="btn btn-primary" style={{ justifyContent:'center' }}
                  onClick={handleGenerate} disabled={loading}>
                  {loading ? <><div className="spinner" style={{ width:16, height:16, borderWidth:2 }} /> Generating...</>
                    : '🤖 Generate My Daily Plan'}
                </button>
              </div>
            </div>

            {/* Progress panel */}
            <div className="card">
              <div className="section-title mb-16">📊 Today's Progress</div>
              {/* Ring progress */}
              <div style={{ textAlign:'center', marginBottom:20 }}>
                <div style={{ position:'relative', width:120, height:120, margin:'0 auto' }}>
                  <svg width="120" height="120">
                    <circle cx="60" cy="60" r="50" fill="none" stroke="var(--bg-600)" strokeWidth="10" />
                    <circle cx="60" cy="60" r="50" fill="none"
                      stroke={donePct >= 80 ? '#10b981' : donePct >= 50 ? '#6366f1' : '#f59e0b'}
                      strokeWidth="10" strokeLinecap="round"
                      strokeDasharray={`${2 * Math.PI * 50 * donePct / 100} ${2 * Math.PI * 50}`}
                      transform="rotate(-90 60 60)"
                      style={{ transition:'stroke-dasharray 0.8s ease' }}
                    />
                  </svg>
                  <div style={{ position:'absolute', inset:0, display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center' }}>
                    <div style={{ fontSize:24, fontWeight:900, fontFamily:'Outfit,sans-serif', color: donePct >= 80 ? 'var(--accent-green)' : 'var(--primary)' }}>
                      {donePct}%
                    </div>
                    <div style={{ fontSize:11, color:'var(--text-muted)' }}>done</div>
                  </div>
                </div>
              </div>

              <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:12, textAlign:'center', marginBottom:20 }}>
                {[
                  { label:'Done', val: taskMeta.done || 0, color:'var(--accent-green)' },
                  { label:'Pending', val: taskMeta.total - taskMeta.done || 0, color:'var(--accent-orange)' },
                  { label:'Total', val: taskMeta.total || 0, color:'var(--primary)' }
                ].map(s => (
                  <div key={s.label} style={{ background:'var(--surface)', borderRadius:10, padding:12 }}>
                    <div style={{ fontSize:22, fontWeight:900, fontFamily:'Outfit,sans-serif', color:s.color }}>{s.val}</div>
                    <div style={{ fontSize:11, color:'var(--text-muted)' }}>{s.label}</div>
                  </div>
                ))}
              </div>

              {/* Add task */}
              <button className="btn btn-secondary w-full" style={{ justifyContent:'center', marginBottom:8 }}
                onClick={() => setShowAddForm(!showAddForm)}>
                {showAddForm ? '✕ Cancel' : '+ Add Custom Task'}
              </button>
              {showAddForm && (
                <div className="flex flex-col gap-8 fade-in" style={{ marginTop:8 }}>
                  <input className="input" placeholder="Task description..." value={newTask.task}
                    onChange={e => setNewTask({...newTask, task: e.target.value})} />
                  <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:8 }}>
                    <select className="select" value={newTask.priority}
                      onChange={e => setNewTask({...newTask, priority: e.target.value})}>
                      <option value="high">🔴 High</option>
                      <option value="medium">🟡 Medium</option>
                      <option value="low">🟢 Low</option>
                    </select>
                    <input className="input" type="number" placeholder="Mins" value={newTask.duration_mins}
                      onChange={e => setNewTask({...newTask, duration_mins: parseInt(e.target.value)})} />
                  </div>
                  <button className="btn btn-primary btn-sm" onClick={handleAddTask}>Add Task</button>
                </div>
              )}
            </div>
          </div>

          <div className="card mb-24">
            <div className="section-title mb-16">📧 Daily Plan On Email (07:00 IST)</div>
            <div className="grid-2" style={{ marginBottom: 12 }}>
              <div className="input-group">
                <label className="input-label">Email Address</label>
                <input
                  className="input"
                  placeholder="you@example.com"
                  value={emailForm.email}
                  onChange={e => setEmailForm({ ...emailForm, email: e.target.value })}
                />
              </div>
              <div className="input-group">
                <label className="input-label">Name</label>
                <input
                  className="input"
                  placeholder="Your name"
                  value={emailForm.user_name}
                  onChange={e => setEmailForm({ ...emailForm, user_name: e.target.value })}
                />
              </div>
            </div>

            <div className="input-group" style={{ marginBottom: 12 }}>
              <label className="input-label">Primary Field / Goal (optional)</label>
              <input
                className="input"
                placeholder="coding, machine learning, career"
                value={emailForm.field}
                onChange={e => setEmailForm({ ...emailForm, field: e.target.value })}
              />
            </div>

            <div style={{ display:'flex', gap:10, flexWrap:'wrap' }}>
              <button className="btn btn-primary" onClick={handleEmailRegister} disabled={emailBusy}>
                {emailBusy ? 'Saving...' : 'Enable Daily Email Plan'}
              </button>
              <button className="btn btn-secondary" onClick={handleEmailSendNow} disabled={emailBusy || !emailStatus}>
                Send Test Email
              </button>
              <button className="btn btn-ghost" onClick={handleEmailUnsubscribe} disabled={emailBusy || !emailStatus}>
                Disable
              </button>
            </div>

            <div style={{ marginTop:12, fontSize:13, color:'var(--text-secondary)' }}>
              {emailStatus
                ? `Enabled for ${emailStatus.email} • Last result: ${emailStatus.last_result || 'pending'}`
                : 'Not enabled yet. Register once to receive your daily plan by email automatically.'}
            </div>
          </div>

          {/* Task list */}
          {tasks.length === 0 ? (
            <div className="card" style={{ textAlign:'center', padding:'48px', opacity:0.6 }}>
              <div style={{ fontSize:48, marginBottom:12 }}>📋</div>
              <div style={{ fontWeight:700, marginBottom:6 }}>No tasks yet</div>
              <div style={{ color:'var(--text-muted)', fontSize:14 }}>Enter your goals above and click "Generate My Daily Plan"</div>
            </div>
          ) : (
            <div className="card">
              <div className="flex items-center justify-between mb-16">
                <div className="section-title">📋 Today's Tasks — {new Date().toLocaleDateString('en-US', { weekday:'long', month:'long', day:'numeric' })}</div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>{tasks.length} tasks</div>
              </div>
              <div className="flex flex-col gap-10">
                {tasks.map(t => (
                  <TaskCard key={t.id} task={t} userId={uid} onRefresh={loadTasks} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ══════ SLEEP TAB ══════ */}
      {tab === 'sleep' && (
        <div className="fade-in">
          <div className="grid-2 mb-24">
            {/* Sleep log form */}
            <div className="card">
              <div className="section-title mb-20">🛏️ Log Last Night's Sleep</div>
              <div className="flex flex-col gap-18">
                {[
                  { label:'Sleep Hours', key:'sleep_hours', min:2, max:12, step:0.5, unit:'h', color:'var(--primary)' },
                  { label:'Productivity Score', key:'productivity_score', min:0, max:100, step:1, unit:'%', color:'var(--accent-green)' },
                  { label:'Study Hours Yesterday', key:'study_hours', min:0, max:14, step:0.5, unit:'h', color:'var(--accent-cyan)' },
                  { label:'Screen Time Yesterday', key:'screen_time_hours', min:0, max:16, step:0.5, unit:'h', color:'var(--accent-orange)' },
                ].map(s => (
                  <div key={s.key}>
                    <div style={{ display:'flex', justifyContent:'space-between', marginBottom:8 }}>
                      <label className="input-label">{s.label}</label>
                      <span style={{ fontWeight:800, color:s.color }}>{sleepForm[s.key]}{s.unit}</span>
                    </div>
                    <input type="range" min={s.min} max={s.max} step={s.step}
                      value={sleepForm[s.key]}
                      onChange={e => setSleepForm({...sleepForm, [s.key]: parseFloat(e.target.value)})}
                      style={{ width:'100%', accentColor: s.color }} />
                  </div>
                ))}
                <button className="btn btn-primary" style={{ justifyContent:'center' }}
                  onClick={handleLogSleep} disabled={loading}>
                  {loading ? 'Analyzing...' : '🔍 Analyze Sleep & Get Recommendations'}
                </button>
              </div>
            </div>

            {/* Sleep analysis result */}
            {sleepData ? (
              <div className="card fade-in">
                <div className="section-title mb-16">🧠 Sleep Analysis</div>
                {/* Quality score */}
                <div style={{ textAlign:'center', marginBottom:20, padding:'20px', background:'var(--surface)', borderRadius:14 }}>
                  <div style={{ fontSize:48, marginBottom:8 }}>
                    {sleepData.quality_score >= 90 ? '😴' : sleepData.quality_score >= 70 ? '🙂' : sleepData.quality_score >= 50 ? '😐' : '😩'}
                  </div>
                  <div style={{ fontSize:32, fontWeight:900, fontFamily:'Outfit,sans-serif',
                    color: sleepData.quality_score >= 80 ? 'var(--accent-green)' : sleepData.quality_score >= 60 ? 'var(--accent-orange)' : 'var(--accent-red)' }}>
                    {sleepData.quality_score}/100
                  </div>
                  <div style={{ fontWeight:700, fontSize:15, margin:'6px 0' }}>{sleepData.sleep_quality}</div>
                  <div style={{ fontSize:13, color:'var(--text-muted)' }}>Ideal: {sleepData.ideal_range}</div>
                </div>

                {/* Metrics row */}
                <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:10, marginBottom:16 }}>
                  {[
                    { label:'Memory Impact', val: sleepData.memory_impact, color: sleepData.memory_impact==='High' ? 'var(--accent-green)' : 'var(--accent-orange)' },
                    { label:'Energy Forecast', val: sleepData.energy_forecast, color: sleepData.energy_forecast==='High' ? 'var(--accent-green)' : 'var(--accent-orange)' },
                    { label:'Sleep Debt', val: `${sleepData.sleep_debt_hours}h`, color:'var(--accent-red)' },
                    { label:'Target Tonight', val: `${sleepData.target_tonight}h`, color:'var(--primary)' },
                  ].map(m => (
                    <div key={m.label} style={{ background:'var(--surface)', borderRadius:10, padding:'10px 14px' }}>
                      <div style={{ fontSize:11, color:'var(--text-muted)', marginBottom:4 }}>{m.label}</div>
                      <div style={{ fontWeight:800, color:m.color }}>{m.val}</div>
                    </div>
                  ))}
                </div>

                {/* Action */}
                <div className="alert alert-info" style={{ marginBottom:12 }}>
                  <span>🎯</span><span style={{ fontWeight:600 }}>{sleepData.action}</span>
                </div>

                {/* Recommendations */}
                <div className="flex flex-col gap-8">
                  {sleepData.recommendations.map((r, i) => (
                    <div key={i} className="alert alert-warning" style={{ fontSize:13 }}>
                      <span>💡</span><span>{r}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="card" style={{ display:'flex', alignItems:'center', justifyContent:'center', flexDirection:'column', gap:16, opacity:0.5 }}>
                <div style={{ fontSize:64 }}>🛏️</div>
                <div style={{ textAlign:'center', color:'var(--text-muted)' }}>Log your sleep to get AI recommendations</div>
              </div>
            )}
          </div>

          {/* Sleep history chart */}
          {sleepHistory.length > 0 && (
            <div className="card fade-in">
              <div className="section-title mb-16">📈 Sleep History (Last 7 Days)</div>
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={sleepChartData}>
                  <defs>
                    <linearGradient id="sleepGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="day" tick={{ fill:'#475569', fontSize:12 }} />
                  <YAxis domain={[0,12]} tick={{ fill:'#475569', fontSize:12 }} />
                  <Tooltip contentStyle={{ background:'#1a2235', border:'1px solid rgba(255,255,255,0.08)', borderRadius:8, color:'#f1f5f9' }}
                    formatter={(v, n) => [n === 'hours' ? `${v}h` : `${v}%`, n === 'hours' ? 'Sleep' : 'Quality']} />
                  <Area type="monotone" dataKey="hours" stroke="#6366f1" fill="url(#sleepGrad)" strokeWidth={2.5}
                    dot={{ fill:'#6366f1', r:4 }} />
                </AreaChart>
              </ResponsiveContainer>
              {/* 7h reference line note */}
              <div style={{ fontSize:12, color:'var(--text-muted)', textAlign:'center', marginTop:8 }}>
                🎯 Target: 7–8.5 hours nightly for peak cognitive performance
              </div>
            </div>
          )}
        </div>
      )}

      {/* ══════ SCREEN TIME TAB ══════ */}
      {tab === 'screen' && (
        <div className="fade-in">
          {/* Fetch button */}
          <div className="card mb-24" style={{ textAlign:'center', padding:'32px', background:'linear-gradient(135deg, rgba(6,182,212,0.08), rgba(99,102,241,0.04))' }}>
            <div style={{ fontSize:52, marginBottom:12 }}>🖥️</div>
            <h3 style={{ fontFamily:'Outfit,sans-serif', fontSize:22, fontWeight:800, marginBottom:8 }}>Automatic Screen Time Detection</h3>
            <p style={{ color:'var(--text-secondary)', fontSize:14, marginBottom:20, maxWidth:500, margin:'0 auto 20px' }}>
              Reads your PC's running processes and system uptime via the backend (psutil). 
              For precise per-app time, run the background watcher agent.
            </p>
            <button className="btn btn-primary btn-xl" style={{ justifyContent:'center' }}
              onClick={handleFetchScreen} disabled={loading}>
              {loading ? <><div className="spinner" style={{ width:20, height:20, borderWidth:2.5 }} /> Reading system...</>
                : '🔍 Fetch My Screen Time Now'}
            </button>
          </div>

          {screenData && (
            <div className="fade-in">
              {/* Overview cards */}
              <div className="grid-3 mb-24">
                {[
                  { label:'System Uptime', val:`${screenData.system_uptime_hours}h`, icon:'⏱️', color:'var(--primary)' },
                  { label:'Est. Screen Time', val:`${screenData.screen_time_estimate_hours}h`, icon:'🖥️', color:'var(--accent-cyan)' },
                  { label:'CPU Usage', val:`${screenData.cpu_percent}%`, icon:'⚙️',
                    color: screenData.cpu_percent > 70 ? 'var(--accent-red)' : 'var(--accent-green)' },
                ].map(s => (
                  <div key={s.label} className="stat-card">
                    <div className="stat-icon" style={{ background:`${s.color}22`, fontSize:24 }}>{s.icon}</div>
                    <div>
                      <div className="stat-label">{s.label}</div>
                      <div className="stat-value" style={{ color:s.color }}>{s.val}</div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Active app categories */}
              <div className="grid-2 mb-24">
                <div className="card">
                  <div className="section-title mb-16">📱 Detected App Categories</div>
                  <div className="flex flex-col gap-10">
                    {Object.entries(screenData.active_categories || {}).map(([cat, active]) => (
                      <div key={cat} style={{ display:'flex', alignItems:'center', justifyContent:'space-between',
                        padding:'10px 14px', background:'var(--surface)', borderRadius:10 }}>
                        <span style={{ fontSize:14, fontWeight:600, textTransform:'capitalize' }}>
                          {{ browser:'🌐 Browser', coding:'💻 Coding / IDE', communication:'💬 Communication', media:'🎵 Media' }[cat] || cat}
                        </span>
                        <span style={{ fontWeight:700, color: active ? 'var(--accent-green)' : 'var(--text-muted)' }}>
                          {active ? '● Active' : '○ Not running'}
                        </span>
                      </div>
                    ))}
                  </div>

                  {/* AI insight based on categories */}
                  <div style={{ marginTop:16 }}>
                    {screenData.active_categories?.coding && (
                      <div className="alert alert-success" style={{ fontSize:13 }}>
                        <span>💻</span><span>Coding environment detected — great focus session!</span>
                      </div>
                    )}
                    {screenData.active_categories?.communication && !screenData.active_categories?.coding && (
                      <div className="alert alert-warning" style={{ fontSize:13 }}>
                        <span>⚠️</span><span>High communication app usage — consider a distraction-free focus block.</span>
                      </div>
                    )}
                    {screenData.screen_time_estimate_hours > 8 && (
                      <div className="alert alert-warning" style={{ fontSize:13, marginTop:8 }}>
                        <span>👁️</span><span>High screen time detected. Take a 20-min break and use blue-light glasses tonight.</span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Top processes */}
                <div className="card">
                  <div className="section-title mb-16">⚙️ Top Running Processes</div>
                  <div className="flex flex-col gap-8">
                    {screenData.top_processes?.slice(0, 8).map((proc, i) => (
                      <div key={i} style={{ display:'flex', alignItems:'center', justifyContent:'space-between',
                        padding:'8px 12px', background:'var(--surface)', borderRadius:8 }}>
                        <span style={{ fontSize:13, fontFamily:'monospace', color:'var(--text-secondary)' }}>
                          {proc.name}
                        </span>
                        <div style={{ display:'flex', gap:12, fontSize:12 }}>
                          <span style={{ color:'var(--accent-orange)' }}>CPU {proc.cpu}%</span>
                          <span style={{ color:'var(--primary)' }}>RAM {proc.memory}%</span>
                        </div>
                      </div>
                    ))}
                  </div>
                  <div style={{ marginTop:12, fontSize:12, color:'var(--text-muted)' }}>
                    📌 Boot time: {screenData.boot_time} • Platform: {screenData.platform}
                  </div>
                </div>
              </div>

              {/* AI task suggestions based on screen time */}
              <div className="card">
                <div className="section-title mb-16">🤖 AI Recommendations from Screen Data</div>
                <div className="flex flex-col gap-10">
                  {screenData.screen_time_estimate_hours > 6 && (
                    <div className="alert alert-info">
                      <span>💡</span>
                      <span>Based on {screenData.screen_time_estimate_hours}h screen time — consider splitting into 90-min deep work blocks with 10-min movement breaks.</span>
                    </div>
                  )}
                  {screenData.active_categories?.coding && (
                    <div className="alert alert-success">
                      <span>🚀</span>
                      <span>Coding session detected! Log this in your productivity tracker to build your streak.</span>
                    </div>
                  )}
                  {!screenData.active_categories?.coding && (
                    <div className="alert alert-warning">
                      <span>⚡</span>
                      <span>No coding tools detected. Open your IDE and start a focused 45-min coding session — this is your most valuable skill-building time.</span>
                    </div>
                  )}
                  <div className="alert alert-info">
                    <span>🛏️</span>
                    <span>Based on your screen usage, switch to night mode and wind down by {Math.max(21, 23 - Math.round(screenData.screen_time_estimate_hours / 2))}:00 to protect sleep quality.</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {!screenData && (
            <div className="card" style={{ textAlign:'center', padding:'48px', opacity:0.5 }}>
              <div style={{ fontSize:48, marginBottom:12 }}>🔍</div>
              <div style={{ color:'var(--text-muted)' }}>Click "Fetch My Screen Time" to analyze your current PC usage</div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
