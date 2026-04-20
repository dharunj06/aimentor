import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'

export default function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '', role: 'student' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.name || !form.email || !form.password) return toast.error('Fill in all fields')
    if (form.password.length < 6) return toast.error('Password must be at least 6 characters')
    setLoading(true)
    try {
      await register(form.name, form.email, form.password)
      toast.success('Account created! Welcome to UPROS-X 🎉')
      navigate('/dashboard')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Registration failed. Try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-bg-orb" style={{ width:500, height:500, background:'#06b6d4', top:-150, right:-200 }} />
      <div className="auth-bg-orb" style={{ width:400, height:400, background:'#6366f1', bottom:-150, left:-100 }} />

      <div className="auth-card fade-up" style={{ maxWidth:500 }}>
        <div style={{ textAlign:'center', marginBottom:36 }}>
          <div style={{ fontSize:48, marginBottom:12 }}>🧠</div>
          <h1 className="page-title" style={{ fontSize:28, marginBottom:6 }}>Create Account</h1>
          <p className="text-secondary">Start your AI-powered career journey</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="flex flex-col gap-16">
            <div className="input-group">
              <label className="input-label">Full Name</label>
              <input id="reg-name" type="text" className="input" placeholder="John Doe"
                value={form.name} onChange={e => setForm({...form, name: e.target.value})} />
            </div>
            <div className="input-group">
              <label className="input-label">Email Address</label>
              <input id="reg-email" type="email" className="input" placeholder="your@email.com"
                value={form.email} onChange={e => setForm({...form, email: e.target.value})} />
            </div>
            <div className="input-group">
              <label className="input-label">Password</label>
              <input id="reg-password" type="password" className="input" placeholder="Min 6 characters"
                value={form.password} onChange={e => setForm({...form, password: e.target.value})} />
            </div>
            <div className="input-group">
              <label className="input-label">I am a...</label>
              <select id="reg-role" className="select" value={form.role} onChange={e => setForm({...form, role: e.target.value})}>
                <option value="student">🎓 Student</option>
                <option value="professional">💼 Professional</option>
                <option value="researcher">🔬 Researcher</option>
              </select>
            </div>
            <button id="reg-submit" type="submit" className="btn btn-primary btn-lg w-full"
              disabled={loading} style={{ justifyContent:'center', marginTop:8 }}>
              {loading
                ? <><div className="spinner" style={{ width:18, height:18, borderWidth:2 }} /> Creating account...</>
                : '✨ Create My Account'}
            </button>
          </div>
        </form>

        <div className="divider" style={{ margin:'24px 0' }} />
        <p className="text-center text-secondary text-sm">
          Already have an account?&nbsp;
          <Link to="/login" style={{ color:'var(--primary)', fontWeight:600 }}>Sign in →</Link>
        </p>
      </div>
    </div>
  )
}
