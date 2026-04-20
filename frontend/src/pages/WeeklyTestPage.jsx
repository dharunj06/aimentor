import React, { useEffect, useMemo, useState } from 'react'
import toast from 'react-hot-toast'
import { useAuth } from '../context/AuthContext'
import { weeklyTestAPI } from '../api'

function formatDate(value) {
  if (!value) return '--'
  const dt = new Date(value)
  return dt.toLocaleString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export default function WeeklyTestPage() {
  const { user } = useAuth()
  const userId = user?.id || 'demo'

  const [loading, setLoading] = useState(true)
  const [testData, setTestData] = useState(null)
  const [schedule, setSchedule] = useState(null)
  const [history, setHistory] = useState([])
  const [answers, setAnswers] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [careerGoal, setCareerGoal] = useState('web_development')

  const GOAL_OPTIONS = [
    { id: 'web_development', label: 'Web Development' },
    { id: 'machine_learning', label: 'Machine Learning' },
    { id: 'data_science', label: 'Data Science' },
    { id: 'devops', label: 'DevOps' },
    { id: 'general', label: 'General Career' },
  ]

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId, careerGoal])

  const loadAll = async () => {
    setLoading(true)
    try {
      const [testRes, scheduleRes, historyRes] = await Promise.all([
        weeklyTestAPI.current(userId, careerGoal),
        weeklyTestAPI.schedule(userId, careerGoal),
        weeklyTestAPI.history(userId),
      ])

      setTestData(testRes.data?.data || null)
      setSchedule(scheduleRes.data?.data || null)
      setHistory(historyRes.data?.data || [])
      setResult(null)
      setAnswers({})
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to load weekly test')
    } finally {
      setLoading(false)
    }
  }

  const answeredCount = useMemo(() => Object.keys(answers).length, [answers])

  const onPickOption = (qid, optionIndex) => {
    setAnswers((prev) => ({ ...prev, [String(qid)]: optionIndex }))
  }

  const onSubmit = async () => {
    if (!testData?.test_id) return
    if (answeredCount < (testData.total_questions || 0)) {
      toast.error('Please answer all questions before submitting.')
      return
    }

    setSubmitting(true)
    try {
      const res = await weeklyTestAPI.submit({
        user_id: userId,
        test_id: testData.test_id,
        career_goal: careerGoal,
        answers,
      })
      setResult(res.data?.data || null)
      toast.success('Weekly test submitted successfully')

      const historyRes = await weeklyTestAPI.history(userId)
      setHistory(historyRes.data?.data || [])
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Submit failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">Weekly Test</h1>
        <p className="page-subtitle">Take a goal-based weekly test with questions tailored to your selected career path.</p>
      </div>

      <div className="card mb-24 fade-up delay-1">
        <div className="section-title mb-12">🎯 Career Goal For This Week</div>
        <div style={{ display:'flex', gap:8, flexWrap:'wrap' }}>
          {GOAL_OPTIONS.map((g) => (
            <button
              key={g.id}
              className="btn btn-secondary"
              style={{
                background: careerGoal === g.id ? 'rgba(99,102,241,0.2)' : undefined,
                borderColor: careerGoal === g.id ? 'rgba(99,102,241,0.5)' : undefined,
              }}
              onClick={() => setCareerGoal(g.id)}
            >
              {g.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid-3 mb-24">
        <div className="card fade-up delay-1">
          <div className="section-title mb-12">📅 Current Schedule</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Week start: <strong>{schedule?.current_week_start || '--'}</strong></div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Week end: <strong>{schedule?.current_week_end || '--'}</strong></div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Next release: <strong>{schedule?.next_test_release_date || '--'}</strong></div>
        </div>

        <div className="card fade-up delay-2">
          <div className="section-title mb-12">🧪 Test Status</div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Test ID: <strong>{testData?.test_id || '--'}</strong></div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Goal: <strong>{(testData?.career_goal || careerGoal).replace(/_/g, ' ')}</strong></div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Questions: <strong>{testData?.total_questions || 0}</strong></div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Due: <strong>{formatDate(testData?.due_at)}</strong></div>
        </div>

        <div className="card fade-up delay-3">
          <div className="section-title mb-12">✅ Progress</div>
          <div style={{ fontSize: 28, fontWeight: 800, color: 'var(--primary)' }}>{answeredCount}/{testData?.total_questions || 0}</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Questions answered</div>
          <button className="btn btn-secondary btn-sm" style={{ marginTop: 12 }} onClick={loadAll}>
            Refresh
          </button>
        </div>
      </div>

      <div className="card mb-24 fade-up delay-1">
        <div className="section-title mb-16">📘 Weekly Growth Test</div>

        {loading && <div style={{ color: 'var(--text-secondary)' }}>Loading test...</div>}

        {!loading && !testData?.questions?.length && (
          <div style={{ color: 'var(--text-secondary)' }}>No test available right now.</div>
        )}

        {!loading && (testData?.questions || []).map((q, index) => (
          <div key={q.id} style={{ padding: '14px 0', borderTop: index === 0 ? 'none' : '1px solid var(--border)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, marginBottom: 10 }}>
              <div style={{ fontWeight: 700, fontSize: 14 }}>
                Q{index + 1}. {q.question}
              </div>
              <span className="badge badge-cyan">{q.category}</span>
            </div>

            <div style={{ display: 'grid', gap: 8 }}>
              {(q.options || []).map((option, optionIndex) => {
                const active = Number(answers[String(q.id)]) === optionIndex
                return (
                  <button
                    key={`${q.id}-${optionIndex}`}
                    className="btn btn-secondary"
                    style={{
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      background: active ? 'rgba(99,102,241,0.18)' : undefined,
                      borderColor: active ? 'rgba(99,102,241,0.55)' : undefined,
                    }}
                    onClick={() => onPickOption(q.id, optionIndex)}
                  >
                    {String.fromCharCode(65 + optionIndex)}. {option}
                  </button>
                )
              })}
            </div>
          </div>
        ))}

        <div style={{ display: 'flex', gap: 10, marginTop: 18 }}>
          <button className="btn btn-primary" onClick={onSubmit} disabled={submitting || loading || !testData?.questions?.length}>
            {submitting ? 'Submitting...' : 'Submit Weekly Test'}
          </button>
          <button className="btn btn-secondary" onClick={() => setAnswers({})} disabled={submitting || loading}>
            Reset Answers
          </button>
        </div>
      </div>

      {result && (
        <div className="card mb-24 fade-up delay-2">
          <div className="section-title mb-16">📊 Your Weekly Result</div>
          <div className="grid-3 mb-16">
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 10, padding: 12 }}>
              <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Score</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: 'var(--primary)' }}>{result.score_pct}%</div>
            </div>
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 10, padding: 12 }}>
              <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Grade</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: 'var(--accent-cyan)' }}>{result.grade}</div>
            </div>
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 10, padding: 12 }}>
              <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>Correct Answers</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: 'var(--accent-green)' }}>{result.correct_answers}/{result.total_questions}</div>
            </div>
          </div>

          <div className="grid-2">
            <div>
              <div className="section-title mb-12" style={{ fontSize: 16 }}>Weak Areas</div>
              {(result.weak_areas || []).length === 0 && <div style={{ color: 'var(--text-secondary)' }}>No weak areas detected.</div>}
              {(result.weak_areas || []).map((area) => (
                <span key={area} className="badge badge-orange" style={{ marginRight: 8, marginBottom: 8 }}>{area}</span>
              ))}

              <div className="section-title mb-12" style={{ fontSize: 16, marginTop: 14 }}>Improvements</div>
              {(result.improvements || []).slice(0, 4).map((item, i) => (
                <div key={i} style={{ color: 'var(--text-secondary)', fontSize: 13, marginBottom: 6 }}>• {item}</div>
              ))}
            </div>

            <div>
              <div className="section-title mb-12" style={{ fontSize: 16 }}>Next Week Plan</div>
              {(result.suggested_plan || []).slice(0, 7).map((slot) => (
                <div key={slot.day} style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 10, padding: 10, marginBottom: 8 }}>
                  <div style={{ fontSize: 13, fontWeight: 700 }}>{slot.day} • {slot.focus}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{slot.study_hours_target}h • {slot.task_target} tasks</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="card fade-up delay-3">
        <div className="section-title mb-16">📚 Test History</div>
        {(history || []).length === 0 && <div style={{ color: 'var(--text-secondary)' }}>No submissions yet.</div>}
        {(history || []).slice().reverse().map((row, i) => (
          <div key={`${row.test_id}-${i}`} style={{ display: 'grid', gridTemplateColumns: '1.8fr 1fr 1fr 1fr', gap: 10, padding: '10px 0', borderTop: i === 0 ? 'none' : '1px solid var(--border)' }}>
            <div style={{ fontSize: 13 }}>{row.test_id}</div>
            <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{formatDate(row.submitted_at)}</div>
            <div><span className="badge badge-primary">{row.score_pct}%</span></div>
            <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{row.grade}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
