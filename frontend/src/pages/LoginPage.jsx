import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.email || !form.password) return toast.error('Fill in all fields')
    setLoading(true)
    try {
      await login(form.email, form.password)
      toast.success('Welcome back! 🚀')
      navigate('/dashboard')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Login failed. Check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      {/* Background orbs */}
      <div className="auth-bg-orb" style={{ width:500, height:500, background:'#6366f1', top:-200, left:-200 }} />
      <div className="auth-bg-orb" style={{ width:400, height:400, background:'#8b5cf6', bottom:-100, right:-100 }} />

      <div className="auth-card fade-up">
        <div style={{ textAlign:'center', marginBottom:40 }}>
          <div style={{ fontSize:48, marginBottom:12 }}>🚀</div>
          <h1 className="page-title" style={{ fontSize:28, marginBottom:6 }}>Welcome Back</h1>
          <p className="text-secondary">Sign in to your UPROS-X AI account</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="flex flex-col gap-16">
            <div className="input-group">
              <label className="input-label">Email Address</label>
              <input
                id="login-email"
                type="email"
                className="input"
                placeholder="your@email.com"
                value={form.email}
                onChange={e => setForm({...form, email: e.target.value})}
                autoComplete="email"
              />
            </div>
            <div className="input-group">
              <label className="input-label">Password</label>
              <input
                id="login-password"
                type="password"
                className="input"
                placeholder="••••••••"
                value={form.password}
                onChange={e => setForm({...form, password: e.target.value})}
                autoComplete="current-password"
              />
            </div>
            <button
              id="login-submit"
              type="submit"
              className="btn btn-primary btn-lg w-full"
              disabled={loading}
              style={{ justifyContent:'center', marginTop:8 }}
            >
              {loading ? <><div className="spinner" style={{ width:18, height:18, borderWidth:2 }} /> Signing in...</> : '🔐 Sign In'}
            </button>
          </div>
        </form>

        <div className="divider" style={{ margin:'28px 0' }} />
        <p className="text-center text-secondary text-sm">
          Don't have an account?&nbsp;
          <Link to="/register" style={{ color:'var(--primary)', fontWeight:600 }}>Create account →</Link>
        </p>

        {/* Demo hint */}
        <div className="alert alert-info" style={{ marginTop:20 }}>
          <span>💡</span>
          <span>Register a new account to get started — no email verification needed!</span>
        </div>
      </div>
    </div>
  )
}
