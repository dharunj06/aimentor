# UPROS-X AI Platform Project Report

## 1. Executive Summary
UPROS-X AI Platform is a full-stack intelligent mentoring and growth system designed for students and early professionals. The platform combines career guidance, resume intelligence, GitHub profile analytics, productivity scoring, planning automation, weekly assessments, and opportunity discovery in one unified product.

The system is built with a React frontend and a FastAPI backend. It uses machine learning style scoring pipelines, live third-party APIs, and automated daily scheduling to provide personalized recommendations and actionable progress workflows.

The product objective is not only to analyze user inputs, but also to move users toward measurable outcomes such as improved readiness, better portfolio quality, stronger interview preparation, and consistent daily execution.

## 2. Problem Statement
Students and job seekers usually face fragmented workflows:
1. Resume analysis is isolated from job matching.
2. GitHub profile quality is not measured consistently.
3. Career recommendations are generic and not tied to skill gaps.
4. Daily planning is not connected to actual behavior.
5. Weekly assessment is often static and not goal-specific.

UPROS-X solves this by creating one connected AI workflow where profile data, productivity behavior, career goals, and opportunities are integrated.

## 3. Key Product Goals
1. Provide personalized career direction from current skills.
2. Evaluate and improve resume quality with ATS-style scoring.
3. Analyze real GitHub profiles from live GitHub APIs.
4. Predict productivity and detect inconsistent reporting.
5. Generate daily plans using behavior-aware logic.
6. Send daily plans automatically through communication channels.
7. Deliver weekly tests adapted to selected career goals.
8. Recommend real internship and job opportunities from live market sources.

## 4. High-Level Architecture
### 4.1 Frontend Layer
Frontend is built with React and Vite and provides page-level experiences for:
1. Dashboard
2. Resume Analyzer
3. GitHub Insights
4. Productivity
5. Career Advisor
6. Daily Planner
7. Weekly Test
8. Job and Internship Finder

### 4.2 Backend Layer
Backend is built with FastAPI and exposes modular API routers:
1. Authentication
2. Resume APIs
3. GitHub APIs
4. Productivity APIs
5. Career APIs
6. Planner and Notification APIs
7. Weekly Test APIs
8. Dashboard APIs

### 4.3 Data and Persistence
1. MongoDB via Motor is used when available.
2. In-memory stores are used for fallback/demo operation.
3. Notification subscriptions are persisted for scheduler continuity.

### 4.4 Scheduling Layer
APScheduler runs automatic daily tasks in IST:
1. 06:55 IST: behavior-aware plan generation
2. 07:00 IST: plan delivery via enabled channels

## 5. Technology Stack
### 5.1 Frontend
1. React
2. Vite
3. Axios
4. Recharts
5. React Router
6. React Hot Toast

### 5.2 Backend
1. FastAPI
2. Uvicorn
3. Scikit-learn
4. NumPy
5. Pandas
6. httpx
7. APScheduler
8. Motor and PyMongo
9. Python-dotenv

### 5.3 Integrations
1. GitHub REST API for real profile and repository data
2. Remotive API for live opportunities
3. Optional Adzuna API for additional live opportunities
4. SMTP integration for email notifications
5. Optional Mistral API reranking for opportunity matching

## 6. Core Functional Modules
## 6.1 Resume Analyzer
The resume analyzer extracts skill signals, identifies section completeness, estimates experience, and computes ATS-like quality scores.

Outputs include:
1. ATS score
2. Strength category
3. Missing keywords by target role
4. Suggestions to improve shortlist potential

## 6.2 GitHub Insights Analyzer
GitHub insights now supports real input forms:
1. Username
2. Handle style input
3. Full GitHub profile URL

It fetches real-time data from GitHub APIs and computes:
1. Language diversity score
2. Activity consistency score
3. Impact score from stars and forks
4. Profile completeness score
5. Final GitHub score and recommendations

The system also includes token-aware fallback logic to reduce failures from invalid auth configuration and API rate constraints.

## 6.3 Career Recommendation Engine
Career recommendations evaluate user skills and interests against structured career templates.

Outputs include:
1. Match percentage for each path
2. Skill gaps
3. Estimated timeline
4. Growth outlook and salary range
5. Suggested roadmap

## 6.4 Productivity Prediction Model
The productivity module computes a weighted performance score using study behavior indicators:
1. Study hours normalization
2. Task completion rate
3. Focus quality
4. Break efficiency
5. Consistency signal

It also includes heuristic integrity checks for suspicious reporting patterns.

## 6.5 Opportunity Matching Engine
The opportunity system has been modernized from synthetic listings to live market feeds.

Current behavior:
1. Pulls real openings from live APIs
2. Filters by country preference
3. Ranks using semantic matching and skill overlap
4. Optionally reranks top candidates with Mistral
5. Returns actionable mismatch and skill-gap insights

## 6.6 Daily Planner and Behavior Engine
Daily tasks are generated from:
1. Goal context
2. Sleep signal
3. Completion history
4. Screen-time signal
5. Productivity trend

This allows adaptive task load and quality improvements over time.

## 6.7 Weekly Test Engine
Weekly tests were enhanced from generic static sets to goal-based assessments.

Now users can select goals such as:
1. Web Development
2. Machine Learning
3. Data Science
4. DevOps
5. General Career

Question pools are generated based on selected goal while preserving common evaluation dimensions such as planning and consistency.

## 7. Notifications and Delivery
## 7.1 Email Channel
Email delivery is available as the notification channel.

Capabilities include:
1. SMTP-based daily plan delivery
2. Send-now test endpoint
3. Persistent email subscription settings
4. Scheduler integration at 07:00 IST

## 8. API Design and Routing
The backend follows a modular route prefix strategy:
1. /api/auth
2. /api/resume
3. /api/github
4. /api/productivity
5. /api/career
6. /api/planner
7. /api/weekly-test
8. /api/dashboard

This separation improves maintainability and supports independent module evolution.

## 9. Security and Reliability Considerations
1. JWT authentication is present for user sessions.
2. External API tokens are environment-based.
3. Notification subscriptions persist in database.
4. Scheduler avoids duplicate sends using last sent metadata.
5. GitHub analysis supports fallback when auth token is invalid.

## 10. Current Enhancements Implemented
Recent functional enhancements include:
1. Live opportunity integration replacing synthetic job generation
2. Optional Mistral reranking in opportunity matching
3. India-focused opportunity filtering defaults
4. GitHub URL and username robust parsing
5. Real-source transparency in GitHub insights UI
6. Goal-based weekly testing
7. Email-based daily plan channel with scheduler support

## 11. Data Flow Summary
1. User submits profile data or behavioral updates.
2. Backend analysis modules compute scores and recommendations.
3. Planner generates daily execution plan.
4. Scheduler triggers automatic morning delivery.
5. Weekly test captures competency trend and weak areas.
6. Dashboard consolidates metrics and progress snapshots.

## 12. Strengths of the Project
1. Strong feature breadth with integrated user journey
2. Practical hybrid AI approach combining heuristics and ML scoring
3. Real external data integration for opportunities and GitHub
4. Automated daily and weekly engagement loops
5. Modular backend architecture suitable for incremental scaling

## 13. Current Limitations
1. Some stores still rely on in-memory fallback in demo mode.
2. Notification channel depends on external SMTP provider constraints.
3. Dashboard includes placeholder aggregates for some metrics.
4. Full production observability and retry orchestration can be improved.

## 14. Recommended Next Steps
1. Move all user and analytics stores to persistent DB models.
2. Add role-based authorization for admin and analytics views.
3. Introduce structured logging and alerting for scheduler failures.
4. Add queue-based delivery for email retries.
5. Add model evaluation dashboards for recommendation quality.
6. Add exportable weekly performance reports in PDF format.

## 15. Conclusion
UPROS-X AI Platform is a comprehensive and evolving intelligent mentorship system with practical impact across career readiness, productivity, and opportunity conversion.

The project now supports real GitHub analysis, real opportunity feeds, goal-adaptive weekly testing, and automated daily planning through email delivery. This combination positions the platform as a strong foundation for further productization and deployment at scale.
