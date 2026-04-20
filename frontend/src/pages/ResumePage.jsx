import React, { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { resumeAPI } from '../api'
import toast from 'react-hot-toast'
import { RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis } from 'recharts'

const ScoreGauge = ({ score, label, color }) => {
  const data = [{ value: score, fill: color }]
  return (
    <div style={{ textAlign:'center' }}>
      <ResponsiveContainer width="100%" height={160}>
        <RadialBarChart cx="50%" cy="55%" innerRadius="65%" outerRadius="90%"
          data={data} startAngle={180} endAngle={0} barSize={14}>
          <PolarAngleAxis type="number" domain={[0,100]} angleAxisId={0} tick={false} />
          <RadialBar background={{ fill:'rgba(255,255,255,0.04)' }} dataKey="value" angleAxisId={0} />
          <text x="50%" y="56%" textAnchor="middle" fill={color} fontSize="30" fontWeight="800" fontFamily="Outfit,sans-serif">
            {Math.round(score)}
          </text>
          <text x="50%" y="72%" textAnchor="middle" fill="#94a3b8" fontSize="12">/ 100</text>
        </RadialBarChart>
      </ResponsiveContainer>
      <div style={{ fontWeight:700, fontSize:15, color }}>{label}</div>
    </div>
  )
}

const StrengthBadge = ({ strength }) => {
  const map = {
    'Excellent': { color:'var(--accent-green)', emoji:'🌟' },
    'Good': { color:'var(--primary)', emoji:'✅' },
    'Fair': { color:'var(--accent-orange)', emoji:'⚠️' },
    'Needs Improvement': { color:'var(--accent-red)', emoji:'🔧' }
  }
  const s = map[strength] || map['Fair']
  return <span className="badge" style={{ background:`${s.color}22`, color:s.color, border:`1px solid ${s.color}44`, fontSize:14 }}>{s.emoji} {strength}</span>
}

export default function ResumePage() {
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [jobRole, setJobRole] = useState('software_engineer')
  const [mode, setMode] = useState('file') // 'file' | 'text'
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)

  const onDrop = useCallback(accepted => {
    if (accepted.length > 0) {
      setFile(accepted[0])
      toast.success(`📄 ${accepted[0].name} ready for analysis`)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'text/plain': ['.txt'], 'application/msword': ['.doc', '.docx'] },
    maxFiles: 1
  })

  const handleAnalyze = async () => {
    setLoading(true)
    setResult(null)
    try {
      let res
      if (mode === 'file') {
        if (!file) return toast.error('Please upload a resume file first')
        res = await resumeAPI.analyzeFile(file, jobRole)
      } else {
        if (!text.trim()) return toast.error('Please paste your resume text')
        res = await resumeAPI.analyzeText(text, jobRole)
      }
      setResult(res.data.data)
      toast.success('Resume analyzed successfully! 🎉')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const JOB_ROLES = [
    { id:'software_engineer', label:'Software Engineer' },
    { id:'data_scientist', label:'Data Scientist' },
    { id:'web_developer', label:'Web Developer' },
    { id:'devops', label:'DevOps Engineer' },
    { id:'ml_engineer', label:'ML Engineer' },
  ]

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">📄 Resume Analyzer</h1>
        <p className="page-subtitle">AI-powered ATS scoring, skill extraction & improvement suggestions</p>
      </div>

      {/* Input section */}
      <div className="grid-2 mb-24">
        <div className="card fade-up delay-1">
          <div className="section-title mb-16">Upload & Configure</div>

          {/* Mode toggle */}
          <div className="tabs mb-20">
            <div className={`tab ${mode==='file'?'active':''}`} onClick={() => setMode('file')}>📁 Upload File</div>
            <div className={`tab ${mode==='text'?'active':''}`} onClick={() => setMode('text')}>📝 Paste Text</div>
          </div>

          {mode === 'file' ? (
            <div {...getRootProps()} className={`dropzone ${isDragActive ? 'active' : ''}`}>
              <input {...getInputProps()} />
              <div className="dropzone-icon">{file ? '✅' : '📄'}</div>
              {file
                ? <p className="dropzone-text" style={{ color:'var(--accent-green)', fontWeight:700 }}>{file.name}</p>
                : <p className="dropzone-text">Drag & drop your resume here or click to browse</p>}
              <p className="dropzone-hint">Supports PDF, TXT, DOCX — Max 5MB</p>
            </div>
          ) : (
            <textarea
              className="input textarea"
              placeholder="Paste your resume content here...&#10;&#10;John Doe&#10;Software Engineer&#10;Python | React | Node.js..."
              value={text}
              onChange={e => setText(e.target.value)}
              style={{ minHeight:180 }}
            />
          )}

          <div className="input-group mt-16">
            <label className="input-label">Target Job Role</label>
            <select className="select" value={jobRole} onChange={e => setJobRole(e.target.value)}>
              {JOB_ROLES.map(r => <option key={r.id} value={r.id}>{r.label}</option>)}
            </select>
          </div>

          <button
            id="analyze-resume-btn"
            className="btn btn-primary btn-lg w-full mt-16"
            style={{ justifyContent:'center' }}
            onClick={handleAnalyze}
            disabled={loading}
          >
            {loading
              ? <><div className="spinner" style={{ width:18, height:18, borderWidth:2.5 }} /> Analyzing...</>
              : '🔍 Analyze Resume'}
          </button>
        </div>

        {/* Tips card */}
        <div className="card fade-up delay-2">
          <div className="section-title mb-16">💡 ATS Tips</div>
          <div className="flex flex-col gap-12">
            {[
              { tip: 'Use standard section headers (Experience, Education, Skills)', icon:'📌' },
              { tip: 'Include quantified achievements (e.g. "Improved speed by 40%")', icon:'📊' },
              { tip: 'Match job description keywords exactly', icon:'🎯' },
              { tip: 'Avoid tables, images, or fancy formatting', icon:'🚫' },
              { tip: 'Add GitHub, LinkedIn and Portfolio links', icon:'🔗' },
              { tip: 'Keep resume to 1–2 pages maximum', icon:'📏' },
              { tip: 'Use action verbs: Built, Designed, Led, Deployed', icon:'⚡' },
            ].map((item, i) => (
              <div key={i} style={{ display:'flex', gap:10, alignItems:'flex-start', padding:'10px 12px', background:'var(--surface)', borderRadius:10 }}>
                <span style={{ fontSize:18, flexShrink:0 }}>{item.icon}</span>
                <span style={{ fontSize:13, color:'var(--text-secondary)', lineHeight:1.5 }}>{item.tip}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="fade-in">
          {/* Score overview */}
          <div className="card mb-24" style={{ background:'linear-gradient(135deg, rgba(99,102,241,0.08), rgba(139,92,246,0.04))' }}>
            <div className="flex items-center justify-between mb-20">
              <div className="section-title">🎯 Analysis Results</div>
              <StrengthBadge strength={result.strength} />
            </div>
            <div className="grid-3">
              <ScoreGauge score={result.ats_score} label="ATS Score" color="#6366f1" />
              <div className="flex flex-col gap-16">
                <div>
                  <div className="text-sm text-muted mb-4">Job Role Analyzed</div>
                  <div style={{ fontWeight:700, fontSize:15 }}>{result.job_role_analyzed?.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase())}</div>
                </div>
                <div>
                  <div className="text-sm text-muted mb-4">Experience</div>
                  <div style={{ fontWeight:700, fontSize:15 }}>{result.experience_years} years</div>
                </div>
                <div>
                  <div className="text-sm text-muted mb-4">Education</div>
                  <div style={{ fontWeight:700, fontSize:15 }}>{result.education_level?.toUpperCase() || 'Not specified'}</div>
                </div>
                <div>
                  <div className="text-sm text-muted mb-4">Word Count</div>
                  <div style={{ fontWeight:700, fontSize:15 }}>{result.word_count} words</div>
                </div>
              </div>
              <div>
                <div className="text-sm text-muted mb-12">Sections Detected</div>
                <div className="flex flex-col gap-8">
                  {Object.entries(result.sections_detected || {}).map(([k, v]) => (
                    <div key={k} style={{ display:'flex', alignItems:'center', justifyContent:'space-between', fontSize:13 }}>
                      <span style={{ color:'var(--text-secondary)', textTransform:'capitalize' }}>{k}</span>
                      <span style={{ color: v ? 'var(--accent-green)' : 'var(--accent-red)' }}>{v ? '✓' : '✗'}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="grid-2 mb-24">
            {/* Skills found */}
            <div className="card">
              <div className="section-title mb-16">✅ Skills Detected <span style={{ color:'var(--accent-green)', fontSize:14 }}>({result.skills_found?.length})</span></div>
              <div className="skill-tags">
                {result.skills_found?.map(s => <span key={s} className="skill-tag">{s}</span>)}
              </div>
            </div>

            {/* Missing keywords */}
            <div className="card">
              <div className="section-title mb-16">❌ Missing Keywords <span style={{ color:'var(--accent-red)', fontSize:14 }}>({result.missing_keywords?.length})</span></div>
              <div className="skill-tags">
                {result.missing_keywords?.map(s => <span key={s} className="skill-tag gap">{s}</span>)}
              </div>
            </div>
          </div>

          {/* Suggestions */}
          <div className="card">
            <div className="section-title mb-16">🔧 AI Improvement Suggestions</div>
            <div className="flex flex-col gap-12">
              {result.suggestions?.map((s, i) => (
                <div key={i} className="alert alert-info" style={{ fontSize:14 }}>
                  <span>💡</span> <span>{s}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
