import React, { useState } from 'react'
import { githubAPI } from '../api'
import toast from 'react-hot-toast'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

const ScoreBar = ({ label, value, max = 30, color }) => (
  <div>
    <div style={{ display:'flex', justifyContent:'space-between', marginBottom:6 }}>
      <span style={{ fontSize:13, color:'var(--text-secondary)' }}>{label}</span>
      <span style={{ fontSize:13, fontWeight:700, color }}>{value}/{max}</span>
    </div>
    <div className="progress-bar">
      <div className="progress-fill" style={{ width:`${(value/max)*100}%`, background:`linear-gradient(90deg, ${color}, ${color}cc)` }} />
    </div>
  </div>
)

export default function GitHubPage() {
  const [githubInput, setGithubInput] = useState('')
  const [accessToken, setAccessToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState(null)

  const resolveProfileUrl = (value) => {
    const raw = (value || '').trim()
    if (!raw) return ''
    if (raw.includes('github.com')) {
      const withScheme = /^https?:\/\//i.test(raw) ? raw : `https://${raw}`
      return withScheme
    }
    const username = raw.replace(/^@/, '').split('/')[0].split('?')[0].split('#')[0]
    return username ? `https://github.com/${username}` : ''
  }

  const handleAnalyze = async () => {
    if (!githubInput.trim()) return toast.error('Enter GitHub username or profile URL')
    setLoading(true)
    setData(null)
    try {
      const res = await githubAPI.analyze(githubInput.trim(), accessToken.trim())
      setData(res.data.data)
      toast.success(`GitHub profile analyzed! Score: ${res.data.data.github_score}/100 🐙`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to fetch GitHub profile')
    } finally {
      setLoading(false)
    }
  }

  const scoreColor = (score) => {
    if (score >= 75) return 'var(--accent-green)'
    if (score >= 50) return 'var(--primary)'
    if (score >= 30) return 'var(--accent-orange)'
    return 'var(--accent-red)'
  }

  const strengthColor = { Outstanding:'var(--accent-green)', Strong:'var(--primary)', Moderate:'var(--accent-orange)', Beginner:'var(--text-muted)' }

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">🐙 GitHub Profile Analyzer</h1>
        <p className="page-subtitle">AI-powered GitHub scoring, language analysis & project recommendations</p>
      </div>

      {/* Input */}
      <div className="card mb-24 fade-up delay-1">
        <div className="section-title mb-16">Enter GitHub Username Or Profile URL</div>
        <div style={{ display:'flex', gap:12, alignItems:'center' }}>
          <div style={{ position:'relative', flex:1 }}>
            <span style={{ position:'absolute', left:14, top:'50%', transform:'translateY(-50%)', fontSize:18 }}>🐙</span>
            <input
              id="github-username-input"
              className="input"
              style={{ paddingLeft:44 }}
              placeholder="e.g. torvalds or https://github.com/torvalds"
              value={githubInput}
              onChange={e => setGithubInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleAnalyze()}
            />
          </div>
          <button
            id="github-analyze-btn"
            className="btn btn-primary"
            style={{ minWidth:160, justifyContent:'center', height:46 }}
            onClick={handleAnalyze}
            disabled={loading}
          >
            {loading
              ? <><div className="spinner" style={{ width:16, height:16, borderWidth:2 }} /> Fetching...</>
              : '🔍 Analyze Profile'}
          </button>
        </div>

        <div style={{ marginTop:10, display:'flex', gap:10, alignItems:'center', flexWrap:'wrap' }}>
          <input
            className="input"
            type="password"
            placeholder="Optional: GitHub token (for private profile/rate limit)"
            value={accessToken}
            onChange={e => setAccessToken(e.target.value)}
            style={{ flex:'1 1 320px' }}
          />
          <a
            href={resolveProfileUrl(githubInput) || '#'}
            target="_blank"
            rel="noreferrer"
            className="btn btn-ghost"
            style={{ border:'1px solid var(--border)' }}
            onClick={(e) => {
              if (!resolveProfileUrl(githubInput)) {
                e.preventDefault()
                toast.error('Enter URL or username first')
              }
            }}
          >
            Open Given GitHub URL
          </a>
        </div>
        <div style={{ marginTop:6, fontSize:12, color:'var(--text-muted)' }}>
          Uses real-time GitHub API data. Add token only if GitHub asks auth/rate-limit.
        </div>

        <div style={{ marginTop:12, display:'flex', gap:8, flexWrap:'wrap' }}>
          <span style={{ fontSize:12, color:'var(--text-muted)' }}>Try:</span>
          {['torvalds', 'gvanrossum', 'https://github.com/octocat', '@sindresorhus'].map(u => (
            <button key={u} className="btn btn-ghost" style={{ padding:'2px 10px', fontSize:12, border:'1px solid var(--border)', borderRadius:6 }}
              onClick={() => { setGithubInput(u) }}>
              {u}
            </button>
          ))}
        </div>
      </div>

      {/* Loading state */}
      {loading && (
        <div className="card loading-overlay fade-in">
          <div className="spinner" style={{ width:48, height:48 }} />
          <p>Fetching GitHub data & running AI analysis...</p>
        </div>
      )}

      {/* Results */}
      {data && (
        <div className="fade-in">
          {/* Profile header */}
          <div className="card mb-24" style={{ background:'linear-gradient(135deg, rgba(6,182,212,0.08), rgba(99,102,241,0.04))' }}>
            <div style={{ display:'flex', alignItems:'center', gap:24, flexWrap:'wrap' }}>
              <img
                src={data.avatar_url}
                alt={data.username}
                style={{ width:90, height:90, borderRadius:'50%', border:'3px solid var(--accent-cyan)', boxShadow:'var(--glow-cyan)' }}
              />
              <div style={{ flex:1 }}>
                <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:6 }}>
                  <h2 style={{ fontSize:24, fontWeight:800 }}>{data.name || data.username}</h2>
                  <span className="badge badge-cyan">@{data.username}</span>
                  {data.data_source === 'live_github_api' && (
                    <span className="badge badge-green">Live GitHub API</span>
                  )}
                  <span style={{
                    padding:'4px 12px', borderRadius:20, fontSize:13, fontWeight:700,
                    color: strengthColor[data.profile_strength] || 'var(--primary)',
                    background: `${strengthColor[data.profile_strength] || 'var(--primary)'}22`
                  }}>{data.profile_strength}</span>
                </div>
                {data.bio && <p style={{ color:'var(--text-secondary)', fontSize:14, marginBottom:12 }}>{data.bio}</p>}
                {data.profile_url && (
                  <div style={{ marginBottom:10 }}>
                    <a href={data.profile_url} target="_blank" rel="noreferrer" className="btn btn-ghost" style={{ padding:'4px 10px', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }}>
                      Open Real GitHub Profile
                    </a>
                  </div>
                )}
                <div style={{ display:'flex', gap:20, flexWrap:'wrap' }}>
                  {[
                    { label:'Repos', value: data.total_repos },
                    { label:'Stars', value: data.total_stars },
                    { label:'Forks', value: data.total_forks },
                    { label:'Followers', value: data.followers },
                    { label:'Following', value: data.following },
                  ].map(s => (
                    <div key={s.label} style={{ textAlign:'center' }}>
                      <div style={{ fontSize:18, fontWeight:800, fontFamily:'Outfit,sans-serif', color:'var(--accent-cyan)' }}>{s.value}</div>
                      <div style={{ fontSize:11, color:'var(--text-muted)' }}>{s.label}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div style={{ textAlign:'center' }}>
                <div style={{ fontSize:52, fontWeight:900, fontFamily:'Outfit,sans-serif', color: scoreColor(data.github_score) }}>
                  {data.github_score}
                </div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>GitHub Score / 100</div>
                <div style={{ marginTop:8, fontSize:13, color:'var(--accent-cyan)', fontWeight:600 }}>
                  {data.commit_frequency}
                </div>
              </div>
            </div>
          </div>

          <div className="grid-2 mb-24">
            {/* Score breakdown */}
            <div className="card">
              <div className="section-title mb-20">📊 Score Breakdown</div>
              <div className="flex flex-col gap-16">
                <ScoreBar label="Language Diversity" value={data.score_breakdown?.language_diversity || 0} max={30} color="#6366f1" />
                <ScoreBar label="Activity & Consistency" value={data.score_breakdown?.activity || 0} max={25} color="#06b6d4" />
                <ScoreBar label="Impact (Stars & Forks)" value={data.score_breakdown?.impact || 0} max={30} color="#10b981" />
                <ScoreBar label="Profile Completeness" value={data.score_breakdown?.profile_completeness || 0} max={20} color="#f59e0b" />
              </div>
            </div>

            {/* Languages chart */}
            <div className="card">
              <div className="section-title mb-16">💻 Languages Used</div>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={data.languages?.slice(0,8).map((l,i) => ({ name:l, count: 10 - i }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="name" tick={{ fill:'#475569', fontSize:11 }} />
                  <YAxis hide />
                  <Tooltip contentStyle={{ background:'#1a2235', border:'1px solid rgba(255,255,255,0.08)', borderRadius:8, color:'#f1f5f9' }} />
                  <Bar dataKey="count" fill="#6366f1" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid-2 mb-24">
            {/* Top repos */}
            <div className="card">
              <div className="section-title mb-16">⭐ Top Repositories</div>
              <div className="flex flex-col gap-12">
                {data.top_repos?.map(repo => (
                  <a key={repo.name} href={repo.url} target="_blank" rel="noreferrer"
                    style={{
                      display:'flex', alignItems:'center', justifyContent:'space-between',
                      padding:'12px 14px', background:'var(--surface)', borderRadius:10,
                      transition:'all 0.2s', border:'1px solid transparent'
                    }}
                    onMouseEnter={e => { e.currentTarget.style.borderColor='var(--primary)'; e.currentTarget.style.background='var(--surface-hover)' }}
                    onMouseLeave={e => { e.currentTarget.style.borderColor='transparent'; e.currentTarget.style.background='var(--surface)' }}
                  >
                    <div>
                      <div style={{ fontWeight:700, fontSize:14 }}>{repo.name}</div>
                      <div style={{ fontSize:12, color:'var(--text-muted)', marginTop:2 }}>{repo.description?.slice(0,60) || 'No description'}</div>
                    </div>
                    <div style={{ display:'flex', gap:12, alignItems:'center', flexShrink:0 }}>
                      {repo.language && <span className="badge badge-primary" style={{ fontSize:11 }}>{repo.language}</span>}
                      <span style={{ fontSize:13, color:'var(--accent-orange)', fontWeight:700 }}>⭐ {repo.stars}</span>
                    </div>
                  </a>
                ))}
              </div>
            </div>

            {/* Suggestions */}
            <div className="card">
              <div className="section-title mb-16">🚀 AI Recommendations</div>
              <div className="flex flex-col gap-10">
                {data.project_suggestions?.map((s, i) => (
                  <div key={i} className="alert alert-info" style={{ fontSize:13 }}>
                    <span>💡</span><span>{s}</span>
                  </div>
                ))}
                {data.skill_validation?.length > 0 && (
                  <div style={{ marginTop:8 }}>
                    <div style={{ fontSize:13, fontWeight:700, color:'var(--accent-green)', marginBottom:8 }}>✅ Verified Skills</div>
                    <div className="flex flex-col gap-6">
                      {data.skill_validation.map((s,i) => (
                        <div key={i} style={{ fontSize:13, color:'var(--text-secondary)' }}>{s}</div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
