import React, { useState, useEffect, useRef, useCallback } from 'react'
import { gamesAPI } from '../api'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'

/* ══════════════════════════════════════════════════════════
   MEMORY MATRIX GAME
══════════════════════════════════════════════════════════ */
function MemoryGame({ onScore }) {
  const [grid, setGrid] = useState([])
  const [highlighted, setHighlighted] = useState([])
  const [playerSeq, setPlayerSeq] = useState([])
  const [phase, setPhase] = useState('idle') // idle | show | input | result
  const [level, setLevel] = useState(1)
  const [score, setScore] = useState(0)
  const SIZE = 4

  const startRound = useCallback(() => {
    const seq = Array.from({ length: level + 2 }, () => Math.floor(Math.random() * SIZE * SIZE))
    setHighlighted(seq)
    setPlayerSeq([])
    setPhase('show')
    let i = 0
    const interval = setInterval(() => {
      if (i >= seq.length) {
        clearInterval(interval)
        setPhase('input')
        setHighlighted([])
      } else {
        setHighlighted([seq[i]])
        i++
      }
    }, 700)
  }, [level])

  const handleCellClick = (idx) => {
    if (phase !== 'input') return
    const newSeq = [...playerSeq, idx]
    setPlayerSeq(newSeq)
    setHighlighted([idx])
    setTimeout(() => setHighlighted([]), 300)

    const correctSoFar = highlighted.length === 0
    if (newSeq[newSeq.length - 1] !== highlighted[newSeq.length - 1]) {
      // Wrong
      setPhase('result')
      const finalScore = score
      toast.error(`Game over! Score: ${finalScore}`)
      onScore(finalScore)
    } else if (newSeq.length === level + 2) {
      // Correct!
      const pts = (level + 2) * 50
      setScore(s => s + pts)
      setLevel(l => l + 1)
      toast.success(`✅ Level ${level} complete! +${pts} pts`)
      setTimeout(() => startRound(), 1000)
    }
  }

  // fake reference for proper input phase
  const seqRef = useRef([])
  useEffect(() => {
    if (phase === 'show') {
      const seq = Array.from({ length: level + 2 }, () => Math.floor(Math.random() * SIZE * SIZE))
      seqRef.current = seq
      setHighlighted([])
      let i = 0
      const interval = setInterval(() => {
        if (i >= seq.length) {
          clearInterval(interval)
          setHighlighted([...seq])
          // transition to input after slight delay
          setTimeout(() => {
            setPhase('show_done')
            seqRef.current = seq
          }, 400)
        } else {
          setHighlighted([seq[i]])
          i++
        }
      }, 650)
      return () => clearInterval(interval)
    }
  }, [phase, level])

  useEffect(() => {
    if (phase === 'show_done') {
      setHighlighted([])
      setPhase('input')
    }
  }, [phase])

  return (
    <div style={{ textAlign:'center' }}>
      <div style={{ marginBottom:16, display:'flex', justifyContent:'space-between', fontSize:15, fontWeight:700 }}>
        <span>Level {level}</span>
        <span style={{ color:'var(--primary)' }}>Score: {score}</span>
        <span style={{ color:'var(--text-muted)', fontSize:13 }}>
          {phase === 'show' && '👀 Watch carefully...'}
          {phase === 'input' && '👆 Your turn! Tap the cells'}
          {phase === 'idle' && 'Press Start'}
        </span>
      </div>
      <div style={{ display:'grid', gridTemplateColumns:`repeat(${SIZE},1fr)`, gap:8, maxWidth:280, margin:'0 auto 20px' }}>
        {Array.from({ length: SIZE * SIZE }).map((_, idx) => (
          <div key={idx} onClick={() => handleCellClick(idx)}
            style={{
              height:60, borderRadius:10, cursor: phase === 'input' ? 'pointer' : 'default',
              background: highlighted.includes(idx) ? 'var(--primary)' : 'var(--surface)',
              border: `2px solid ${highlighted.includes(idx) ? 'var(--primary)' : 'var(--border)'}`,
              boxShadow: highlighted.includes(idx) ? 'var(--glow-primary)' : 'none',
              transition:'all 0.2s'
            }}
          />
        ))}
      </div>
      {(phase === 'idle' || phase === 'result') && (
        <button className="btn btn-primary" onClick={() => { setScore(0); setLevel(1); setPhase('show'); setPlayerSeq([]) }}>
          {phase === 'result' ? '🔄 Play Again' : '▶ Start Game'}
        </button>
      )}
    </div>
  )
}

/* ══════════════════════════════════════════════════════════
   REACTION SPEED TEST
══════════════════════════════════════════════════════════ */
function ReactionGame({ onScore }) {
  const [phase, setPhase] = useState('idle') // idle | waiting | ready | done
  const [startTime, setStartTime] = useState(null)
  const [reactionTime, setReactionTime] = useState(null)
  const [scores, setScores] = useState([])
  const timerRef = useRef(null)

  const startTest = () => {
    setPhase('waiting')
    setReactionTime(null)
    const delay = 1500 + Math.random() * 3000
    timerRef.current = setTimeout(() => {
      setPhase('ready')
      setStartTime(Date.now())
    }, delay)
  }

  const handleClick = () => {
    if (phase === 'waiting') {
      clearTimeout(timerRef.current)
      toast.error('Too early! Wait for green 🟢')
      setPhase('idle')
    } else if (phase === 'ready') {
      const rt = Date.now() - startTime
      setReactionTime(rt)
      const newScores = [...scores, rt]
      setScores(newScores)
      setPhase('done')
      if (newScores.length >= 5) {
        const avg = Math.round(newScores.reduce((a,b) => a+b, 0) / newScores.length)
        const score = Math.max(0, Math.round(100 - (avg - 150) / 3))
        onScore(Math.min(score, 100))
      }
    }
  }

  const bgColor = phase === 'ready' ? '#10b981' : phase === 'waiting' ? '#ef4444' : 'var(--bg-600)'
  const avg = scores.length ? Math.round(scores.reduce((a,b) => a+b, 0) / scores.length) : null

  return (
    <div style={{ textAlign:'center' }}>
      <div style={{ marginBottom:20, fontSize:14, color:'var(--text-secondary)' }}>
        Click {5 - Math.min(scores.length, 5)} more time{scores.length < 4 ? 's' : ''} to complete • {scores.length}/5 done
        {avg && <span style={{ color:'var(--primary)', marginLeft:8 }}>Avg: {avg}ms</span>}
      </div>
      <div onClick={handleClick}
        style={{
          height:200, borderRadius:20, background:bgColor,
          display:'flex', alignItems:'center', justifyContent:'center',
          cursor:'pointer', transition:'background 0.3s', marginBottom:20,
          fontSize:20, fontWeight:700, color:'white',
          boxShadow: phase === 'ready' ? 'var(--glow-green)' : 'none'
        }}>
        {phase === 'idle' && '👆 Click to Start'}
        {phase === 'waiting' && '⏳ Wait for GREEN...'}
        {phase === 'ready' && '🟢 CLICK NOW!'}
        {phase === 'done' && `⚡ ${reactionTime}ms — Click to retry`}
      </div>
      {phase === 'idle' && <button className="btn btn-primary" onClick={startTest}>▶ Start Test</button>}
      {phase === 'done' && scores.length < 5 && <button className="btn btn-primary" onClick={startTest}>🔄 Next Round</button>}
      {scores.length >= 5 && (
        <div className="alert alert-success">✅ Test complete! Avg reaction: {avg}ms</div>
      )}
    </div>
  )
}

/* ══════════════════════════════════════════════════════════
   MENTAL MATH SPRINT
══════════════════════════════════════════════════════════ */
function MathGame({ onScore }) {
  const [q, setQ] = useState(null)
  const [answer, setAnswer] = useState('')
  const [score, setScore] = useState(0)
  const [timeLeft, setTimeLeft] = useState(60)
  const [active, setActive] = useState(false)
  const timerRef = useRef(null)

  const genQ = () => {
    const ops = ['+', '-', '×']
    const op = ops[Math.floor(Math.random() * ops.length)]
    let a, b, ans
    if (op === '+') { a = Math.floor(Math.random()*50)+1; b = Math.floor(Math.random()*50)+1; ans = a+b }
    else if (op === '-') { a = Math.floor(Math.random()*50)+25; b = Math.floor(Math.random()*25)+1; ans = a-b }
    else { a = Math.floor(Math.random()*12)+1; b = Math.floor(Math.random()*12)+1; ans = a*b }
    setQ({ text:`${a} ${op} ${b} = ?`, answer: ans })
    setAnswer('')
  }

  const start = () => {
    setScore(0); setTimeLeft(60); setActive(true)
    genQ()
    timerRef.current = setInterval(() => {
      setTimeLeft(t => {
        if (t <= 1) { clearInterval(timerRef.current); setActive(false); return 0 }
        return t - 1
      })
    }, 1000)
  }

  useEffect(() => {
    if (!active && timeLeft === 0 && score > 0) {
      onScore(score * 3)
      toast.success(`Math Sprint done! Score: ${score} ✅`)
    }
  }, [active, timeLeft])

  const check = () => {
    if (!q || !active) return
    if (parseInt(answer) === q.answer) {
      setScore(s => s+10)
      toast.success('+10 pts ✅', { duration:800 })
      genQ()
    } else {
      toast.error(`Wrong! Ans: ${q.answer}`, { duration:1000 })
      genQ()
    }
    setAnswer('')
  }

  return (
    <div style={{ textAlign:'center' }}>
      <div style={{ display:'flex', justifyContent:'space-between', marginBottom:20, fontSize:15, fontWeight:700 }}>
        <span>Score: <span style={{ color:'var(--primary)' }}>{score}</span></span>
        <span style={{ color: timeLeft < 10 ? 'var(--accent-red)' : 'var(--accent-green)' }}>⏱ {timeLeft}s</span>
      </div>
      {active && q ? (
        <div>
          <div style={{ fontSize:36, fontWeight:900, marginBottom:24, fontFamily:'Outfit,sans-serif', color:'var(--primary)' }}>{q.text}</div>
          <input id="math-answer" className="input" type="number" value={answer}
            onChange={e => setAnswer(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && check()}
            style={{ maxWidth:160, textAlign:'center', fontSize:20, marginBottom:16 }}
            autoFocus placeholder="?" />
          <br />
          <button className="btn btn-primary" onClick={check}>✓ Submit</button>
        </div>
      ) : (
        <div>
          {timeLeft === 0 && <div className="alert alert-success mb-16">⏱ Time's up! Final score: {score} pts</div>}
          <button className="btn btn-primary" onClick={start}>
            {timeLeft === 0 || score > 0 ? '🔄 Play Again' : '▶ Start Sprint'}
          </button>
        </div>
      )}
    </div>
  )
}

/* ══════════════════════════════════════════════════════════
   PATTERN RECOGNITION
══════════════════════════════════════════════════════════ */
function PatternGame({ onScore }) {
  const [sequence, setSequence] = useState([])
  const [options, setOptions] = useState([])
  const [correct, setCorrect] = useState(null)
  const [score, setScore] = useState(0)
  const [round, setRound] = useState(0)
  const [answered, setAnswered] = useState(false)

  const SHAPES = ['🔴','🟡','🔵','🟢','🟣','🟠','⬛','⬜']

  const genRound = useCallback(() => {
    const base = SHAPES.slice(0, 4 + Math.min(round, 4))
    const len = 3 + Math.min(round, 3)
    const seq = Array.from({ length: len }, () => base[Math.floor(Math.random() * base.length)])
    const ans = seq[Math.floor(Math.random() * 2)] // repeat something from seq
    const wrong = SHAPES.filter(s => s !== ans).slice(0, 3)
    const opts = [...wrong, ans].sort(() => Math.random() - 0.5)
    setSequence(seq)
    setOptions(opts)
    setCorrect(ans)
    setAnswered(false)
  }, [round])

  useEffect(() => { genRound() }, [])

  const handleAnswer = (opt) => {
    if (answered) return
    setAnswered(true)
    if (opt === correct) {
      const pts = 50 + round * 10
      setScore(s => s + pts)
      toast.success(`Correct! +${pts}pts 🎉`, { duration:800 })
    } else {
      toast.error(`Wrong! It was ${correct}`, { duration:1000 })
    }
    setTimeout(() => {
      const newRound = round + 1
      setRound(newRound)
      if (newRound >= 10) {
        onScore(score)
        toast.success(`Pattern game done! Score: ${score}`)
        setRound(0); setScore(0)
      }
      genRound()
    }, 1000)
  }

  return (
    <div style={{ textAlign:'center' }}>
      <div style={{ display:'flex', justifyContent:'space-between', marginBottom:20 }}>
        <span style={{ fontWeight:700 }}>Round {round + 1}/10</span>
        <span style={{ color:'var(--primary)', fontWeight:700 }}>Score: {score}</span>
      </div>
      <p style={{ color:'var(--text-secondary)', marginBottom:16, fontSize:14 }}>
        Which shape appears in the sequence?
      </p>
      <div style={{ fontSize:32, letterSpacing:8, marginBottom:24, background:'var(--surface)', padding:'16px', borderRadius:12 }}>
        {sequence.join(' ')}
      </div>
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:12, maxWidth:300, margin:'0 auto' }}>
        {options.map((opt, i) => (
          <button key={i} onClick={() => handleAnswer(opt)}
            style={{
              fontSize:32, padding:'16px', borderRadius:12, cursor:'pointer',
              background: answered && opt === correct ? 'rgba(16,185,129,0.2)' : 'var(--surface)',
              border: `2px solid ${answered && opt === correct ? 'var(--accent-green)' : 'var(--border)'}`,
              transition:'all 0.2s'
            }}>
            {opt}
          </button>
        ))}
      </div>
    </div>
  )
}

/* ══════════════════════════════════════════════════════════
   MAIN GAMES PAGE
══════════════════════════════════════════════════════════ */
const GAMES = [
  { id:'memory', name:'Memory Matrix', emoji:'🧠', desc:'Remember and repeat the light sequence', color:'#6366f1', cognitive:'Memory & Attention', component: MemoryGame },
  { id:'reaction', name:'Reaction Speed', emoji:'⚡', desc:'Test how fast you react to visual cues', color:'#10b981', cognitive:'Focus & Speed', component: ReactionGame },
  { id:'math', name:'Math Sprint', emoji:'🔢', desc:'Solve arithmetic problems against the clock', color:'#f59e0b', cognitive:'Numeracy & Logic', component: MathGame },
  { id:'pattern', name:'Pattern Recognition', emoji:'🔮', desc:'Find the hidden pattern in sequences', color:'#ec4899', cognitive:'Logic & IQ', component: PatternGame },
]

export default function GamesPage() {
  const { user } = useAuth()
  const [activeGame, setActiveGame] = useState(null)
  const [scores, setScores] = useState({})

  const handleScore = async (gameId, score) => {
    setScores(prev => ({ ...prev, [gameId]: Math.max(prev[gameId] || 0, score) }))
    try {
      await gamesAPI.submitScore({ game_type: gameId, score, duration_seconds: 60, user_id: user?.id || 'demo' })
    } catch {}
  }

  const ActiveComponent = activeGame ? GAMES.find(g => g.id === activeGame)?.component : null
  const activeGameData = GAMES.find(g => g.id === activeGame)

  return (
    <div>
      <div className="page-header fade-up">
        <h1 className="page-title">🎮 Cognitive Game Center</h1>
        <p className="page-subtitle">Train your brain with AI-tracked cognitive games — Memory, Logic, Focus, Speed</p>
      </div>

      {!activeGame ? (
        <div>
          {/* Game grid */}
          <div className="grid-2 mb-24">
            {GAMES.map((game, i) => (
              <div key={game.id} className="game-card fade-up" style={{ animationDelay:`${i*0.1}s` }}
                onClick={() => setActiveGame(game.id)}>
                <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:16 }}>
                  <span className="game-emoji">{game.emoji}</span>
                  {scores[game.id] && (
                    <span className="badge badge-green">Best: {scores[game.id]}</span>
                  )}
                </div>
                <div className="game-name">{game.name}</div>
                <div className="game-desc">{game.desc}</div>
                <div className="badge badge-primary" style={{ marginBottom:16, fontSize:11 }}>🧠 {game.cognitive}</div>
                <button className="btn btn-primary w-full" style={{ justifyContent:'center', background:`linear-gradient(135deg, ${game.color}, ${game.color}cc)` }}>
                  ▶ Play Now
                </button>
              </div>
            ))}
          </div>

          {/* Cognitive score summary */}
          {Object.keys(scores).length > 0 && (
            <div className="card fade-up">
              <div className="section-title mb-20">🧠 Your Cognitive Profile</div>
              <div className="grid-4">
                {[
                  { label:'Memory', score: scores['memory'] || 0, color:'#6366f1', emoji:'🧠' },
                  { label:'Reaction', score: scores['reaction'] || 0, color:'#10b981', emoji:'⚡' },
                  { label:'Math', score: Math.min(scores['math'] || 0, 100), color:'#f59e0b', emoji:'🔢' },
                  { label:'Pattern', score: Math.min(scores['pattern'] || 0, 100), color:'#ec4899', emoji:'🔮' },
                ].map(item => (
                  <div key={item.label} style={{ textAlign:'center', padding:'20px', background:'var(--surface)', borderRadius:14 }}>
                    <div style={{ fontSize:32, marginBottom:8 }}>{item.emoji}</div>
                    <div style={{ fontSize:24, fontWeight:900, fontFamily:'Outfit,sans-serif', color:item.color }}>{Math.round(item.score)}</div>
                    <div style={{ fontSize:11, color:'var(--text-muted)' }}>{item.label}</div>
                    <div className="progress-bar mt-8">
                      <div className="progress-fill" style={{ width:`${Math.min(item.score,100)}%`, background:item.color }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="fade-in">
          <div style={{ marginBottom:24 }}>
            <button className="btn btn-secondary" onClick={() => setActiveGame(null)}>← Back to Games</button>
          </div>
          <div className="card" style={{ maxWidth:600, margin:'0 auto', border:`1px solid ${activeGameData?.color}44` }}>
            <div style={{ textAlign:'center', marginBottom:28 }}>
              <div style={{ fontSize:52, marginBottom:10 }}>{activeGameData?.emoji}</div>
              <h2 style={{ fontFamily:'Outfit,sans-serif', fontSize:24, fontWeight:800, marginBottom:6 }}>{activeGameData?.name}</h2>
              <p style={{ color:'var(--text-secondary)', fontSize:14 }}>{activeGameData?.desc}</p>
              <span className="badge badge-primary" style={{ marginTop:8, display:'inline-block' }}>🧠 {activeGameData?.cognitive}</span>
            </div>
            {ActiveComponent && (
              <ActiveComponent onScore={(score) => handleScore(activeGame, score)} />
            )}
          </div>
        </div>
      )}
    </div>
  )
}
