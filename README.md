# ⚖️ Multi-Agent Venture Debate Platform

An advanced agentic AI stress-testing platform designed to validate startup ideas through a continuous, multi-turn chronological debate simulation. The system models a realistic adversarial arena between a **Founder (Defender Agent)** and a **Skeptical VC (Attacker Agent)**, culminating in an investment decision by an **Incubator Director (Judge Agent)**.

---

## 🧬 System Architecture & Flow Diagram

The platform uses a coordinated multi-agent orchestrator powered by **FastAPI** on the backend and an interactive stepper UI built in **React (Vite)** on the frontend. Below is the complete user journey and agentic decision pipeline:

```mermaid
graph TD
    A[User Vague Startup Idea] --> B[Discovery Agent]
    B -->|Assess Vagueness| C{Is Vague?}
    C -->|Yes| D[Generate Clarifying Questions]
    D -->|User Submits Answers| E[Assemble Blueprint & Prototype]
    C -->|No| E
    E --> F[Overview Agent]
    F -->|Compile Context| G[Generate 6-10 Battle Topics]
    G --> H[Adversarial Debate Arena]
    
    subgraph Multi-Turn Round Loop [For Each Battle Topic]
        H --> I[1. Defender Claim]
        I -->|Tavily Search| J[2. Attacker Attack]
        J -->|Tavily Search| K[3. Defender Rebuttal]
        K --> L[4. Attacker Counter]
        L --> M{Confidence Gap < 15%?}
        M -->|Yes| N[5. Defender Final Response]
        M -->|No| O[System Round Evaluation]
        N --> O
        O --> P{Deadlock: Gap < 10%?}
        P -->|Yes| Q[Pause: Request Director Vote & Comments]
        P -->|No| R[Auto-Continue to Next Topic]
        Q -->|User Submits| R
    end
    
    R -->|All Topics Finished| S[Judge Agent Synthesis]
    S --> T[Final Verdict: Go / Conditional Go / Kill]
    T --> U[Viability Score & Actionable Pivot Roadmap]
```

---

## 🤖 Meet the Agents

The platform coordinates **5 specialized AI agents** to manage the lifecycle of the venture stress-test:

1. **Discovery Agent**: Evaluates the initial user pitch for vagueness. If it lacks detail, the agent prompts the user with clarifying questions to systematically construct a standard **Startup Blueprint** and conceptual **Prototype Preview**.
2. **Overview Agent**: Assesses the generated blueprint to compile initial market context and establishes the **6–10 Battle Topics** (core vulnerabilities) that need to be stress-tested.
3. **Defender Agent (representing the Founder)**: Acts as the startup advocate. During the debate loop, it prepares initial claims (pitching solutions on a specific topic) and rebuttals to challenges. It has access to live search via **Tavily** to back up assertions with statistics.
4. **Attacker Agent (representing the Skeptical VC)**: Acts as the red-team auditor. It challenges the founder's claims and rebuttals, conducting targeted web queries via **Tavily** to find competitor features, market risks, and negative statistics.
5. **Judge Agent (representing the Incubator Director)**: Acts as the final synthesis engine. It reviews the entire conversational history, round evaluations, and user intervention decisions to calculate the final viability score, render the Go/No-Go investment verdict, and outline an actionable pivot roadmap.

---

## ✨ Key Features

*   **Guided Discovery Stage**: Automatically assesses the vagueness of raw startup pitches. If too abstract (e.g., *"I want to build a mobile app"*), it asks 3-5 targeted questions to assemble a structured **Business Blueprint** and a conceptual **Product Prototype**.
*   **Comprehensive Stress-Testing**: Generates **6–10 specific battle topics** representing critical venture vectors (Uniqueness, Competition, Market Demand, Revenue Model, Customer Acquisition, Scalability, Defensibility, etc.).
*   **5-Turn Conversational Arena**: 
    1.  *Defender Claim* (Founder pitches)
    2.  *Attacker Attack* (Skeptical VC challenges using live web searches)
    3.  *Defender Rebuttal* (Founder responds)
    4.  *Attacker Counter* (VC counters)
    5.  *Optional Final Response* (Triggered if the confidence gap is tight, $< 15\%$)
*   **Smart Autoplay & Deadlock Gate**: The debate automatically loops through all topics. It only pauses for human intervention (Director Vote/Comment) if a round is deadlocked (confidence gap $< 10\%$).
*   **Final Synthesis Verdict**: The Judge Agent compiles the entire debate transcript, scoring history, and user comments to render a viability score (0-100), a final investment status (`Go`, `Conditional Go`, or `Kill`), and a detailed **Pivot Roadmap**.

---

## 🛠️ Local Installation & Setup

### Prerequisites
*   Python 3.10 or higher
*   Node.js (v18 or higher) and npm

### 1. Clone & Navigate
If you haven't already, navigate to the `redteam-agent` directory:
```bash
cd redteam-agent
```

### 2. Configure Environment Variables
Create a file named `.env` in the root of the `redteam-agent` directory:
```env
ANTHROPIC_API_KEY=your_claude_api_key_here
TAVILY_API_KEY=your_tavily_search_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```
> [!IMPORTANT]
> The `.gitignore` file is configured to keep `.env` excluded from commits to protect your credentials.

### 3. Backend Setup
Install the python requirements:
```bash
pip install -r requirements.txt
```

Run the backend server:
```bash
python app/main.py
```
*The backend API will be available at http://localhost:8000.*

### 4. Frontend Setup
Open a new terminal, navigate to the `frontend` folder, and install node modules:
```bash
cd frontend
npm install
```

Start the Vite development server:
```bash
npm run dev
```
*The React UI will be available at http://localhost:5173.*

### 5. Streamlit Dashboard Setup (Single-Process Alternative)
As an alternative to running the separate FastAPI backend and React frontend, you can run the entire multi-agent loop inside a unified Python **Streamlit** dashboard:
```bash
streamlit run streamlit_app.py
```
*The Streamlit interface will be available at http://localhost:8501.*

---

## 🧪 Running Integration Tests
To simulate the entire multi-turn API request pipeline (Discovery $\rightarrow$ Blueprint $\rightarrow$ Overview $\rightarrow$ 3 Rounds of Debate with Simulated Deadlocks $\rightarrow$ Judge Synthesis) run:
```bash
python test_pipeline.py
```

---

## 📦 Project Structure

```
redteam-agent/
├── app/
│   ├── agents/          # Core LLM Agent configurations (Discovery, Overview, Defender, Attacker, Judge)
│   ├── utils/           # Shared API clients (Anthropic, Tavily)
│   ├── config.py        # Settings and env loading
│   └── main.py          # FastAPI application routes
├── frontend/
│   ├── src/
│   │   ├── App.jsx      # Main React application & Stepper logic
│   │   ├── index.css    # Premium glassmorphic stylesheets & chat bubble animations
│   │   └── main.jsx
│   ├── index.html
│   └── package.json
├── test_pipeline.py     # End-to-end API integration script
├── requirements.txt     # Python backend dependencies
└── run_app.bat          # Startup script for Windows users
```

---

## 🤝 Credits
Built by **Supriya Veerla** using **FastAPI**, **Vite React**, and agentic search integrations.
