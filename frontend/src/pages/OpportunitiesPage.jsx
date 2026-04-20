import React, { useEffect, useMemo, useState } from 'react'
import toast from 'react-hot-toast'
import { useAuth } from '../context/AuthContext'
import { resumeAPI } from '../api'

const roleOptions = [
  { key: 'all', label: 'All' },
  { key: 'internship', label: 'Internships' },
  { key: 'job', label: 'Jobs' },
]

export default function OpportunitiesPage() {
  const { user } = useAuth()
  const userId = user?.id || 'demo'

  const [activeType, setActiveType] = useState('all')
  const [resumeText, setResumeText] = useState('')
  const [topK, setTopK] = useState(12)
  const [uploadFile, setUploadFile] = useState(null)

  const [searching, setSearching] = useState(false)
  const [training, setTraining] = useState(false)
  const [marketLoading, setMarketLoading] = useState(false)

  const [personalized, setPersonalized] = useState(null)
  const [marketFeed, setMarketFeed] = useState([])

  useEffect(() => {
    loadMarket(activeType)
    loadLatest()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeType, userId])

  const loadLatest = async () => {
    try {
      const res = await resumeAPI.latestOpportunities(userId)
      const data = res.data?.data
      if (data?.status === 'ok') {
        setPersonalized(data)
      }
    } catch {
      // Keep page usable with market feed even if personalized load fails.
    }
  }

  const loadMarket = async (kind) => {
    setMarketLoading(true)
    try {
      const res = await resumeAPI.marketOpportunities(kind, 24)
      setMarketFeed(res.data?.data?.matches || [])
    } catch {
      setMarketFeed([])
    } finally {
      setMarketLoading(false)
    }
  }

  const onSearchByText = async () => {
    if (!resumeText.trim() || resumeText.trim().length < 30) {
      toast.error('Paste at least 30 characters of resume text.')
      return
    }

    setSearching(true)
    try {
      const res = await resumeAPI.searchOpportunitiesText(resumeText, userId, Number(topK))
      setPersonalized(res.data?.data || null)
      toast.success('Personalized opportunities generated')
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Search failed')
    } finally {
      setSearching(false)
    }
  }

  const onSearchByFile = async () => {
    if (!uploadFile) {
      toast.error('Choose a resume file first.')
      return
    }

    setSearching(true)
    try {
      const res = await resumeAPI.searchOpportunitiesFile(uploadFile, userId, Number(topK))
      setPersonalized(res.data?.data || null)
      toast.success('Resume file analyzed successfully')
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'File search failed')
    } finally {
      setSearching(false)
    }
  }

  const onRefreshLiveIndex = async () => {
    setTraining(true)
    try {
      const res = await resumeAPI.trainLargeModel(400, true)
      const trainedSize = res.data?.data?.sample_size
      toast.success(`Live index refreshed (${trainedSize} opportunities)`)
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Live refresh failed')
    } finally {
      setTraining(false)
    }
  }

  const personalizedMatches = useMemo(() => {
    const source = personalized?.matches || []
    if (activeType === 'all') return source
    return source.filter((m) => m.type === activeType)
  }, [personalized, activeType])

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">Jobs & Internships Finder</h1>
        <p className="page-subtitle">Real market opportunities with resume matching, plus Mistral reranking when enabled.</p>
      </div>

      <div className="card mb-24 fade-up delay-1">
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'center', marginBottom: 14 }}>
          <div className="section-title">⚙️ Search Controls</div>
          <div className="tabs" style={{ maxWidth: 320 }}>
            {roleOptions.map((item) => (
              <div
                key={item.key}
                className={`tab ${activeType === item.key ? 'active' : ''}`}
                onClick={() => setActiveType(item.key)}
              >
                {item.label}
              </div>
            ))}
          </div>
        </div>

        <div className="grid-2" style={{ marginBottom: 14 }}>
          <div className="input-group">
            <label className="input-label">Resume Text (for personalized ranking)</label>
            <textarea
              className="input textarea"
              rows={6}
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
              placeholder="Paste your full resume text here..."
            />
          </div>
          <div className="input-group">
            <label className="input-label">Resume File (PDF/TXT/DOCX)</label>
            <input
              type="file"
              className="input"
              accept=".pdf,.txt,.docx,.md"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
            />

            <label className="input-label" style={{ marginTop: 14 }}>Top K Matches</label>
            <input
              type="number"
              className="input"
              min={6}
              max={25}
              value={topK}
              onChange={(e) => setTopK(e.target.value)}
            />
          </div>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button className="btn btn-primary" onClick={onSearchByText} disabled={searching}>
            {searching ? 'Searching...' : 'Search From Text'}
          </button>
          <button className="btn btn-secondary" onClick={onSearchByFile} disabled={searching}>
            {searching ? 'Searching...' : 'Search From File'}
          </button>
          <button className="btn btn-secondary" onClick={onRefreshLiveIndex} disabled={training}>
            {training ? 'Refreshing...' : 'Refresh Live Index'}
          </button>
        </div>
      </div>

      <div className="grid-2">
        <div className="card fade-up delay-2">
          <div className="section-title mb-16">🎯 Personalized Matches</div>
          {!personalized && (
            <div style={{ color: 'var(--text-secondary)' }}>
              Analyze your resume text/file to unlock personalized job and internship ranking.
            </div>
          )}

          {personalized && (
            <>
              <div style={{ marginBottom: 12, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                <span className="badge badge-primary">Total: {personalized?.matches?.length || 0}</span>
                <span className="badge badge-green">Profile: {personalized?.summary?.profile_strength || 'n/a'}</span>
                <span className="badge badge-cyan">Exp: {personalized?.summary?.experience_years ?? 0} yrs</span>
              </div>

              {(personalizedMatches || []).slice(0, 12).map((m) => (
                <div key={m.id} style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 12, padding: 12, marginBottom: 10 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                    <div>
                      <div style={{ fontSize: 14, fontWeight: 700 }}>{m.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{m.company} • {m.location}</div>
                    </div>
                    <span className="badge badge-primary">{m.match_score}%</span>
                  </div>
                  <div style={{ marginTop: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
                    {m.type === 'internship' ? (m.stipend || 'Stipend n/a') : (m.salary || 'Salary n/a')}
                  </div>
                  <div style={{ marginTop: 6, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {(m.matched_skills || []).slice(0, 5).map((s) => (
                      <span key={s} className="badge badge-green">{s}</span>
                    ))}
                  </div>
                </div>
              ))}
            </>
          )}
        </div>

        <div className="card fade-up delay-3">
          <div className="section-title mb-16">🌐 Market Opportunities</div>
          {marketLoading && <div style={{ color: 'var(--text-secondary)' }}>Loading market opportunities...</div>}
          {!marketLoading && marketFeed.length === 0 && (
            <div style={{ color: 'var(--text-secondary)' }}>No market opportunities available.</div>
          )}

          {!marketLoading && marketFeed.slice(0, 16).map((m) => (
            <div key={`market-${m.id}`} style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 12, padding: 12, marginBottom: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700 }}>{m.title}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{m.company} • {m.location}</div>
                </div>
                <span className={`badge ${m.type === 'internship' ? 'badge-cyan' : 'badge-orange'}`}>{m.type}</span>
              </div>
              <div style={{ marginTop: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
                {m.type === 'internship' ? (m.stipend || 'Stipend n/a') : (m.salary || 'Salary n/a')}
              </div>
              <div style={{ marginTop: 8, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {(m.required_skills || []).slice(0, 5).map((s) => (
                  <span key={`${m.id}-${s}`} className="badge badge-cyan">{s}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
