import React, { useState, useEffect } from 'react'
import { careerAPI } from '../api'
import toast from 'react-hot-toast'

const POPULAR_SKILLS = [
  'Python','JavaScript','React','Node.js','SQL','Machine Learning',
  'Docker','AWS','TypeScript','Git','Java','C++','TensorFlow',
  'PostgreSQL','MongoDB','Redis','Kubernetes','GraphQL','Linux','FastAPI'
]

const INTERESTS = [
  'AI/ML','Web Development','Data Science','Cloud Computing',
  'Cybersecurity','Mobile Development','DevOps','Blockchain'
]

const matchColor = (pct) => {
  if (pct >= 75) return 'var(--accent-green)'
  if (pct >= 50) return 'var(--primary)'
  if (pct >= 30) return 'var(--accent-orange)'
  return 'var(--accent-red)'
}

export default function CareerPage() {
  const [skills, setSkills] = useState([])
  const [interests, setInterests] = useState([])
  const [customSkill, setCustomSkill] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [expanded, setExpanded] = useState(null)

  const toggleSkill = (s) => setSkills(prev => prev.includes(s) ? prev.filter(x=>x!==s) : [...prev, s])
  const toggleInterest = (i) => setInterests(prev => prev.includes(i) ? prev.filter(x=>x!==i) : [...prev, i])

  const addCustomSkill = () => {
    const s = customSkill.trim()
    if (s && !skills.includes(s)) {
      setSkills(prev => [...prev, s])
      setCustomSkill('')
    }
  }

  const handleRecommend = async () => {
    if (skills.length === 0) return toast.error('Add at least one skill first')
    setLoading(true)
    setResult(null)
    try {
      const res = await careerAPI.recommend(skills, interests)
      setResult(res.data.data)
      toast.success(`${res.data.data.recommended_careers.length} career paths found! 🎯`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Recommendation failed')
    } finally {
      setLoading(false)
    }
  }

  const difficultyColor = { Intermediate:'var(--accent-cyan)', Advanced:'var(--primary)', Expert:'var(--accent-pink)', Beginner:'var(--accent-green)' }
  const growthColor = { 'Very High':'var(--accent-green)', 'High':'var(--primary)', Moderate:'var(--accent-orange)' }

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">🎯 Career Path Advisor</h1>
        <p className="page-subtitle">AI-powered career recommendations with skill gap analysis and personalized roadmaps</p>
      </div>

      {/* Input section */}
      <div className="grid-2 mb-24">
        {/* Skills */}
        <div className="card fade-up delay-1">
          <div className="section-title mb-16">💎 Your Skills</div>
          <div className="skill-tags mb-16">
            {POPULAR_SKILLS.map(s => (
              <button key={s} onClick={() => toggleSkill(s)}
                style={{
                  padding:'5px 12px', borderRadius:20, fontSize:12, fontWeight:600,
                  cursor:'pointer', border:'1px solid',
                  transition:'all 0.2s',
                  background: skills.includes(s) ? 'rgba(99,102,241,0.25)' : 'rgba(99,102,241,0.06)',
                  borderColor: skills.includes(s) ? 'var(--primary)' : 'rgba(99,102,241,0.2)',
                  color: skills.includes(s) ? 'var(--primary)' : 'var(--text-secondary)',
                }}>
                {skills.includes(s) ? '✓ ' : ''}{s}
              </button>
            ))}
          </div>
          <div style={{ display:'flex', gap:8 }}>
            <input className="input" placeholder="Add custom skill..." value={customSkill}
              onChange={e => setCustomSkill(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && addCustomSkill()} />
            <button className="btn btn-secondary" onClick={addCustomSkill} style={{ flexShrink:0 }}>+ Add</button>
          </div>
          {skills.length > 0 && (
            <div style={{ marginTop:16 }}>
              <div style={{ fontSize:12, color:'var(--text-muted)', marginBottom:8 }}>Selected ({skills.length}):</div>
              <div className="skill-tags">
                {skills.map(s => (
                  <span key={s} className="skill-tag" style={{ cursor:'pointer' }} onClick={() => toggleSkill(s)}>
                    {s} ✕
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Interests + CTA */}
        <div className="flex flex-col gap-20">
          <div className="card fade-up delay-2">
            <div className="section-title mb-16">🌟 Interests</div>
            <div className="skill-tags">
              {INTERESTS.map(i => (
                <button key={i} onClick={() => toggleInterest(i)}
                  style={{
                    padding:'6px 14px', borderRadius:20, fontSize:12, fontWeight:600,
                    cursor:'pointer', border:'1px solid', transition:'all 0.2s',
                    background: interests.includes(i) ? 'rgba(16,185,129,0.2)' : 'rgba(16,185,129,0.05)',
                    borderColor: interests.includes(i) ? 'var(--accent-green)' : 'rgba(16,185,129,0.2)',
                    color: interests.includes(i) ? 'var(--accent-green)' : 'var(--text-secondary)',
                  }}>
                  {interests.includes(i) ? '✓ ' : ''}{i}
                </button>
              ))}
            </div>
          </div>

          <div className="card fade-up delay-3" style={{ textAlign:'center', background:'linear-gradient(135deg, rgba(99,102,241,0.1), rgba(16,185,129,0.06))' }}>
            <div style={{ fontSize:14, color:'var(--text-secondary)', marginBottom:16 }}>
              {skills.length} skill{skills.length !== 1 ? 's' : ''} selected • {interests.length} interest{interests.length !== 1 ? 's' : ''}
            </div>
            <button
              id="career-recommend-btn"
              className="btn btn-primary btn-xl w-full"
              style={{ justifyContent:'center' }}
              onClick={handleRecommend}
              disabled={loading}
            >
              {loading
                ? <><div className="spinner" style={{ width:20, height:20, borderWidth:2.5 }} /> Analyzing...</>
                : '🎯 Get Career Recommendations'}
            </button>
          </div>
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="fade-in">
          {/* Readiness banner */}
          <div className="card mb-24" style={{ background:'linear-gradient(135deg, rgba(16,185,129,0.1), rgba(99,102,241,0.06))', textAlign:'center', padding:'28px' }}>
            <div style={{ fontSize:48, marginBottom:8 }}>
              {result.readiness_score >= 75 ? '🚀' : result.readiness_score >= 50 ? '📈' : '🌱'}
            </div>
            <h2 style={{ fontFamily:'Outfit,sans-serif', fontSize:24, fontWeight:800, marginBottom:6 }}>
              {result.readiness_status}
            </h2>
            <p style={{ color:'var(--text-secondary)', fontSize:15, marginBottom:16 }}>
              Analyzed {result.total_careers_analyzed} career paths based on your {result.skills_analyzed.length} skills
            </p>
            <div style={{ display:'flex', gap:24, justifyContent:'center', flexWrap:'wrap' }}>
              <div>
                <div style={{ fontSize:28, fontWeight:900, fontFamily:'Outfit,sans-serif', color:'var(--accent-green)' }}>{result.readiness_score}%</div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>Job Readiness</div>
              </div>
              <div>
                <div style={{ fontSize:28, fontWeight:900, fontFamily:'Outfit,sans-serif', color:'var(--primary)' }}>{result.estimated_timeline_months}mo</div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>Est. Timeline</div>
              </div>
              <div>
                <div style={{ fontSize:28, fontWeight:900, fontFamily:'Outfit,sans-serif', color:'var(--accent-orange)' }}>{result.all_skill_gaps.length}</div>
                <div style={{ fontSize:12, color:'var(--text-muted)' }}>Skills to Learn</div>
              </div>
            </div>
          </div>

          {/* Career cards */}
          <div className="flex flex-col gap-16 mb-24">
            {result.recommended_careers.map((career, i) => (
              <div key={i} className="career-card" style={{ border: i===0 ? '1px solid rgba(99,102,241,0.4)' : undefined }}>
                <div style={{ display:'flex', alignItems:'flex-start', justifyContent:'space-between', flexWrap:'wrap', gap:12, marginBottom:16 }}>
                  <div>
                    <div style={{ display:'flex', alignItems:'center', gap:10, marginBottom:6 }}>
                      {i === 0 && <span style={{ background:'var(--grad-primary)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', fontSize:12, fontWeight:700 }}>🥇 BEST MATCH</span>}
                      <h3 style={{ fontSize:20, fontWeight:800, fontFamily:'Outfit,sans-serif' }}>{career.career_path}</h3>
                    </div>
                    <p style={{ fontSize:14, color:'var(--text-secondary)' }}>{career.description}</p>
                  </div>
                  <div style={{ textAlign:'right', flexShrink:0 }}>
                    <div style={{ fontSize:28, fontWeight:900, fontFamily:'Outfit,sans-serif', color: matchColor(career.match_percentage) }}>
                      {career.match_percentage}%
                    </div>
                    <div style={{ fontSize:11, color:'var(--text-muted)' }}>match</div>
                  </div>
                </div>

                {/* Match bar */}
                <div className="match-bar mb-16">
                  <div className="match-fill" style={{ width:`${career.match_percentage}%`, background:`linear-gradient(90deg, ${matchColor(career.match_percentage)}, ${matchColor(career.match_percentage)}88)` }} />
                </div>

                <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:12, marginBottom:16 }}>
                  <div style={{ background:'var(--surface)', borderRadius:10, padding:'10px 14px' }}>
                    <div style={{ fontSize:11, color:'var(--text-muted)', marginBottom:4 }}>Salary Range</div>
                    <div style={{ fontSize:13, fontWeight:700, color:'var(--accent-green)' }}>{career.avg_salary}</div>
                  </div>
                  <div style={{ background:'var(--surface)', borderRadius:10, padding:'10px 14px' }}>
                    <div style={{ fontSize:11, color:'var(--text-muted)', marginBottom:4 }}>Growth</div>
                    <div style={{ fontSize:13, fontWeight:700, color: growthColor[career.growth_outlook] }}>{career.growth_outlook}</div>
                  </div>
                  <div style={{ background:'var(--surface)', borderRadius:10, padding:'10px 14px' }}>
                    <div style={{ fontSize:11, color:'var(--text-muted)', marginBottom:4 }}>Timeline</div>
                    <div style={{ fontSize:13, fontWeight:700, color:'var(--primary)' }}>{career.timeline_months} months</div>
                  </div>
                </div>

                {/* Expandable details */}
                <button className="btn btn-ghost btn-sm" onClick={() => setExpanded(expanded === i ? null : i)}
                  style={{ marginBottom: expanded === i ? 16 : 0 }}>
                  {expanded === i ? '▲ Hide' : '▼ Show'} Roadmap & Details
                </button>

                {expanded === i && (
                  <div className="fade-in" style={{ borderTop:'1px solid var(--border)', paddingTop:16 }}>
                    <div className="grid-2">
                      <div>
                        <div style={{ fontSize:13, fontWeight:700, color:'var(--text-secondary)', marginBottom:8 }}>📍 Roadmap</div>
                        {career.roadmap.map((r, ri) => (
                          <div key={ri} style={{ fontSize:13, color:'var(--text-muted)', padding:'6px 0', borderBottom:'1px solid var(--border)' }}>{r}</div>
                        ))}
                        <div style={{ marginTop:12, fontSize:13, fontWeight:700, color:'var(--text-secondary)', marginBottom:8 }}>🏢 Top Companies</div>
                        <div className="skill-tags">{career.top_companies.map(c => <span key={c} className="badge badge-cyan">{c}</span>)}</div>
                      </div>
                      <div>
                        {career.skill_gaps.length > 0 && (
                          <div>
                            <div style={{ fontSize:13, fontWeight:700, color:'var(--accent-red)', marginBottom:8 }}>❌ Skills to Learn</div>
                            <div className="skill-tags">
                              {career.skill_gaps.map(s => <span key={s} className="skill-tag gap">{s}</span>)}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Global skill gaps */}
          {result.all_skill_gaps.length > 0 && (
            <div className="card">
              <div className="section-title mb-16">⚠️ Priority Skills to Learn</div>
              <div className="skill-tags">
                {result.all_skill_gaps.map(s => <span key={s} className="skill-tag gap">{s}</span>)}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
