import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// Inject JWT token automatically
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('uprosx_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Handle auth errors globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('uprosx_token')
      localStorage.removeItem('uprosx_user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default api

// ── API helpers ────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login-json', data),
  me: () => api.get('/auth/me'),
}

export const resumeAPI = {
  analyzeFile: (file, jobRole) => {
    const form = new FormData()
    form.append('file', file)
    form.append('job_role', jobRole)
    return api.post('/resume/analyze', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  analyzeText: (text, jobRole) => api.post('/resume/analyze-text', { text, job_role: jobRole }),
  searchOpportunitiesText: (text, userId, topK = 12, country = 'india') =>
    api.post('/resume/opportunities/search-text', { text, user_id: userId, top_k: topK, country }),
  searchOpportunitiesFile: (file, userId, topK = 12, country = 'india') => {
    const form = new FormData()
    form.append('file', file)
    if (userId) form.append('user_id', userId)
    form.append('top_k', String(topK))
    form.append('country', country)
    return api.post('/resume/opportunities/search-file', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  latestOpportunities: (userId, country = 'india') => api.get(`/resume/opportunities/${userId}`, { params: { country } }),
  marketOpportunities: (kind = 'all', limit = 24, country = 'india') => api.get('/resume/opportunities-market', { params: { kind, limit, country } }),
  trainLargeModel: (sampleSize = 100000, forceRetrain = true, country = 'india') =>
    api.post('/resume/opportunities/train-large-model', { sample_size: sampleSize, force_retrain: forceRetrain, country }),
  getJobRoles: () => api.get('/resume/job-roles'),
}

export const githubAPI = {
  analyze: (identifier, accessToken = '') =>
    api.post('/github/analyze', {
      username: identifier,
      url: identifier,
      github: identifier,
      access_token: accessToken,
    }),
}

export const productivityAPI = {
  predict: (data) => api.post('/productivity/predict', data),
  history: (userId) => api.get(`/productivity/history/${userId}`),
  leaderboard: () => api.get('/productivity/leaderboard'),
}

export const careerAPI = {
  recommend: (skills, interests) => api.post('/career/recommend', { skills, interests }),
  paths: () => api.get('/career/paths'),
  skillsTaxonomy: () => api.get('/career/skills-taxonomy'),
}

export const gamesAPI = {
  submitScore: (data) => api.post('/games/score', data),
  leaderboard: (gameType) => api.get(`/games/leaderboard/${gameType}`),
  cognitive: (userId) => api.get(`/games/user/${userId}/cognitive`),
  catalog: () => api.get('/games/catalog'),
}

export const dashboardAPI = {
  summary: (userId) => api.get('/dashboard/summary', { params: { user_id: userId } }),
  weeklyTestPlan: (userId) => api.get('/dashboard/weekly-test-plan', { params: { user_id: userId } }),
  jobFinder: (userId) => api.get('/dashboard/job-finder', { params: { user_id: userId } }),
  stats: () => api.get('/dashboard/stats'),
}

export const plannerAPI = {
  weeklyEvaluation: (userId) => api.get(`/planner/weekly-evaluation/${userId}`),
}

export const weeklyTestAPI = {
  current: (userId, careerGoal = 'general') => api.get(`/weekly-test/current/${userId}`, { params: { career_goal: careerGoal } }),
  schedule: (userId, careerGoal = 'general') => api.get(`/weekly-test/schedule/${userId}`, { params: { career_goal: careerGoal } }),
  submit: (payload) => api.post('/weekly-test/submit', payload),
  history: (userId) => api.get(`/weekly-test/history/${userId}`),
}
