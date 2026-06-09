import streamlit as st
import json
import asyncio
import time
import math
import textwrap
from typing import List, Optional

# Import backend classes
from app.config import settings
from app.utils.llm_client import AnthropicClient
from app.utils.tavily_client import TavilySearchClient
from app.agents.discovery import DiscoveryAgent
from app.agents.overview import OverviewAgent
from app.agents.judge import JudgeAgent

# Page configuration
st.set_page_config(
    page_title="Multi-Agent Venture Stress-Tester",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for Premium Glassmorphism Theme (matches App.jsx & index.css)
st.markdown(r"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
        background-color: #030712;
        color: #f9fafb;
    }
    
    /* Main container background */
    .stApp {
        background: radial-gradient(circle at 50% 0%, #1e1b4b 0%, #030712 60%) !important;
        background-attachment: fixed !important;
    }
    
    /* Stepper Styling */
    .stepper-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        max-width: 850px;
        margin: 0 auto 3.5rem auto;
        padding: 0 1rem;
    }
    .step-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 0.5rem;
        z-index: 2;
    }
    .step-circle {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 0.95rem;
        background: rgba(255, 255, 255, 0.03);
        border: 1.5px solid rgba(255, 255, 255, 0.1);
        color: #6b7280;
        transition: all 0.4s ease;
    }
    .step-item span {
        font-size: 0.82rem;
        font-weight: 600;
        color: #6b7280;
    }
    
    .step-active .step-circle {
        background: #6366f1;
        border-color: #6366f1;
        color: white;
        box-shadow: 0 0 15px rgba(99, 102, 241, 0.6);
    }
    .step-active span {
        color: #6366f1;
        font-weight: 700;
    }
    
    .step-completed .step-circle {
        background: #10b981;
        border-color: #10b981;
        color: white;
        box-shadow: 0 0 10px rgba(16, 185, 129, 0.2);
    }
    .step-completed span {
        color: #10b981;
    }
    
    .step-line {
        flex-grow: 1;
        height: 2px;
        background: rgba(255, 255, 255, 0.06);
        margin-top: -1.2rem;
        z-index: 1;
    }
    
    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(17, 24, 39, 0.7);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 1.25rem;
        padding: 2rem;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.7);
        margin-bottom: 2rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    /* Chat bubbles styling */
    .chat-bubble {
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.15);
        border: 1px solid rgba(255, 255, 255, 0.08);
        animation: slideInUp 0.4s ease-out;
    }
    
    .chat-bubble.defender {
        background: rgba(16, 185, 129, 0.03);
        border-left: 4px solid #10b981;
        border-color: rgba(16, 185, 129, 0.12);
    }
    .chat-bubble.defender:hover {
        box-shadow: 0 8px 25px rgba(16, 185, 129, 0.15) !important;
        border-color: rgba(16, 185, 129, 0.3) !important;
    }
    
    .chat-bubble.attacker {
        background: rgba(244, 63, 94, 0.03);
        border-left: 4px solid #f43f5e;
        border-color: rgba(244, 63, 94, 0.12);
    }
    .chat-bubble.attacker:hover {
        box-shadow: 0 8px 25px rgba(244, 63, 94, 0.15) !important;
        border-color: rgba(244, 63, 94, 0.3) !important;
    }
    
    .chat-bubble.system {
        background: rgba(245, 158, 11, 0.03);
        border-left: 4px solid #f59e0b;
        border-color: rgba(245, 158, 11, 0.12);
    }
    
    .bubble-header {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        border-bottom: 1px solid rgba(255,255,255,0.04);
        padding-bottom: 0.5rem;
        margin-bottom: 0.5rem;
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.85rem;
    }
    
    .bubble-header.defender { color: #10b981; }
    .bubble-header.attacker { color: #f43f5e; }
    .bubble-header.system { color: #f59e0b; }
    
    .score-badge {
        padding: 0.25rem 0.65rem;
        border-radius: 4px;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
    }
    .score-badge.defender {
        background: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .score-badge.attacker {
        background: rgba(244, 63, 94, 0.15);
        color: #f43f5e;
        border: 1px solid rgba(244, 63, 94, 0.3);
    }
    
    .citation-link {
        font-size: 0.8rem;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 4px;
        padding: 0.25rem 0.5rem;
        color: #6366f1;
        text-decoration: none;
        margin-right: 0.5rem;
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }
    .citation-link:hover {
        background: rgba(99, 102, 241, 0.15);
        border-color: #6366f1;
        color: white;
    }
    
    /* Gauge styles */
    .gauge-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .verdict-badge {
        padding: 0.5rem 1.5rem;
        border-radius: 20px;
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.95rem;
        letter-spacing: 0.05em;
        margin-top: 1rem;
        text-align: center;
    }
    .verdict-badge.go {
        background: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid #10b981;
    }
    .verdict-badge.conditional-go {
        background: rgba(245, 158, 11, 0.15);
        color: #f59e0b;
        border: 1px solid #f59e0b;
    }
    .verdict-badge.kill {
        background: rgba(244, 63, 94, 0.15);
        color: #f43f5e;
        border: 1px solid #f43f5e;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SESSION STATE ENGINE -----------------
def init_session():
    defaults = {
        "step": 1,                     # 1: Input, 1.5: Discovery, 2: Blueprint, 2.5: Overview, 3: Debate
        "idea": "",
        "questions": [],
        "answers": {},
        "blueprint": None,
        "prototype": None,
        "overview": None,
        "rounds": [],                  # Saved debate rounds data
        "messages": [],                # Debate chat message feed
        "current_round_idx": 0,
        "is_paused": False,
        "auto_continue": False,
        "waiting_for_user_input": False,
        "user_decision": "tie",
        "user_comment": "",
        "verdict": None,
        "progress_msg": ""
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

init_session()

# Initialize API clients
@st.cache_resource
def get_clients():
    llm = AnthropicClient()
    search = TavilySearchClient()
    return llm, search

llm_client, search_client = get_clients()

# Initialize Agents
discovery_agent = DiscoveryAgent(llm_client)
overview_agent = OverviewAgent(llm_client, search_client)
judge_agent = JudgeAgent(llm_client)

# Helper for formatted blueprint text
def format_blueprint_text(bp) -> str:
    return (
        f"Startup Name: {bp.get('name')}\n"
        f"Industry: {bp.get('industry')}\n"
        f"Product Type: {bp.get('product_type')}\n"
        f"Target Audience: {bp.get('target_audience')}\n"
        f"Problem: {bp.get('problem')}\n"
        f"Solution: {bp.get('solution')}\n"
        f"Revenue Model: {bp.get('revenue_model')}\n"
        f"Key Features: {', '.join(bp.get('key_features', []))}\n"
        f"Unique Value Proposition: {bp.get('unique_value_proposition')}"
    )

# ----------------- STEPPER NAVIGATOR -----------------
def render_stepper():
    step = st.session_state.step
    def get_status(s):
        if step > s: return "step-completed"
        if abs(step - s) < 0.1: return "step-active"
        return "step-upcoming"

    cols = st.columns([1, 0.5, 1, 0.5, 1, 0.5, 1, 0.5, 1])
    with cols[0]:
        st.markdown(f'<div class="step-item {get_status(1)}"><div class="step-circle">1</div><span>Pitch Idea</span></div>', unsafe_allow_html=True)
    with cols[1]:
        st.markdown('<div class="step-line"></div>', unsafe_allow_html=True)
    with cols[2]:
        st.markdown(f'<div class="step-item {get_status(1.5)}"><div class="step-circle">2</div><span>Guided Discovery</span></div>', unsafe_allow_html=True)
    with cols[3]:
        st.markdown('<div class="step-line"></div>', unsafe_allow_html=True)
    with cols[4]:
        st.markdown(f'<div class="step-item {get_status(2)}"><div class="step-circle">3</div><span>Refined Blueprint</span></div>', unsafe_allow_html=True)
    with cols[5]:
        st.markdown('<div class="step-line"></div>', unsafe_allow_html=True)
    with cols[6]:
        st.markdown(f'<div class="step-item {get_status(2.5)}"><div class="step-circle">4</div><span>Red Team Overview</span></div>', unsafe_allow_html=True)
    with cols[7]:
        st.markdown('<div class="step-line"></div>', unsafe_allow_html=True)
    with cols[8]:
        st.markdown(f'<div class="step-item {get_status(3)}"><div class="step-circle">5</div><span>Adversarial Debate</span></div>', unsafe_allow_html=True)

st.title("⚖️ Multi-Agent Venture Stress-Tester")
st.markdown("Stress-test your startup concept through a continuous multi-agent adversarial debate simulation.")
st.markdown("---")
render_stepper()

# ----------------- STEP 1: PITCH STARTUP IDEA -----------------
if st.session_state.step == 1:
    st.markdown("### Pitch Your Startup Idea")
    idea_input = st.text_area(
        "Enter your startup pitch:",
        placeholder="e.g. A mobile app where college students can rent out their textbooks, sell class notes, and book verified tutoring sessions with instant payouts.",
        value=st.session_state.idea,
        height=150
    )
    
    if st.button("Start Startup Analysis", type="primary", use_container_width=True):
        if idea_input.strip():
            st.session_state.idea = idea_input
            with st.spinner("Analyzing pitch details..."):
                assessment = asyncio.run(discovery_agent.assess_vagueness(idea_input))
                if assessment.get("is_vague"):
                    st.session_state.questions = assessment.get("questions", [])
                    st.session_state.answers = {q["id"]: "" for q in assessment.get("questions", [])}
                    st.session_state.step = 1.5
                else:
                    res = asyncio.run(discovery_agent.generate_blueprint_and_prototype(idea_input, []))
                    st.session_state.blueprint = res["blueprint"]
                    st.session_state.prototype = res["prototype"]
                    st.session_state.step = 2
            st.rerun()
        else:
            st.warning("Please enter your startup pitch first.")

# ----------------- STEP 1.5: GUIDED IDEA DISCOVERY -----------------
elif st.session_state.step == 1.5:
    st.markdown("### Guided Idea Discovery")
    st.markdown("Your idea is a great start, but we need a few more details to construct a refined blueprint. Please answer these questions:")
    
    with st.form("discovery_form"):
        temp_answers = {}
        for q in st.session_state.questions:
            label = q["text"]
            q_id = q["id"]
            if q.get("choices"):
                # Render choices
                temp_answers[q_id] = st.selectbox(label, options=q["choices"], key=f"sel_{q_id}")
            else:
                temp_answers[q_id] = st.text_input(label, key=f"txt_{q_id}")
                
        col_back, col_submit = st.columns(2)
        with col_back:
            back_btn = st.form_submit_button("Back")
        with col_submit:
            submit_btn = st.form_submit_button("Build Blueprint & Prototype")
            
        if back_btn:
            st.session_state.step = 1
            st.rerun()
            
        if submit_btn:
            st.session_state.answers = temp_answers
            formatted_answers = [
                {"question": next(q["text"] for q in st.session_state.questions if q["id"] == q_id), "answer": val}
                for q_id, val in temp_answers.items()
            ]
            with st.spinner("Assembling blueprint..."):
                res = asyncio.run(discovery_agent.generate_blueprint_and_prototype(st.session_state.idea, formatted_answers))
                st.session_state.blueprint = res["blueprint"]
                st.session_state.prototype = res["prototype"]
                st.session_state.step = 2
            st.rerun()

# ----------------- STEP 2: BUSINESS BLUEPRINT & PROTOTYPE REVIEW -----------------
elif st.session_state.step == 2:
    st.markdown("### Refined Startup Blueprint & Concept Prototype")
    st.markdown("We have structured your idea into a standardized business blueprint and conceptual layout. You can edit the blueprint directly.")
    
    col_left, col_right = st.columns([1.1, 0.9])
    
    with col_left:
        st.markdown("<div class='glass-card' style='border-top: 4px solid #6366f1;'>", unsafe_allow_html=True)
        st.markdown("#### 📁 Business Blueprint (Editable)")
        
        bp = st.session_state.blueprint
        bp_name = st.text_input("Suggested Startup Name", value=bp.get("name", ""))
        
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            bp_industry = st.text_input("Industry", value=bp.get("industry", ""))
        with col_f2:
            bp_platform = st.text_input("Product Platform", value=bp.get("product_type", ""))
            
        bp_audience = st.text_input("Target Audience", value=bp.get("target_audience", ""))
        bp_problem = st.text_area("Core Problem Statement", value=bp.get("problem", ""), height=80)
        bp_solution = st.text_area("Proposed Solution", value=bp.get("solution", ""), height=80)
        bp_revenue = st.text_input("Revenue Model", value=bp.get("revenue_model", ""))
        
        features_str = st.text_input("Key Features (comma separated)", value=", ".join(bp.get("key_features", [])))
        bp_features = [f.strip() for f in features_str.split(",") if f.strip()]
        
        bp_uvp = st.text_area("Unique Value Proposition (UVP)", value=bp.get("unique_value_proposition", ""), height=80)
        
        # Save updates to session state
        st.session_state.blueprint = {
            "name": bp_name,
            "industry": bp_industry,
            "product_type": bp_platform,
            "target_audience": bp_audience,
            "problem": bp_problem,
            "solution": bp_solution,
            "revenue_model": bp_revenue,
            "key_features": bp_features,
            "unique_value_proposition": bp_uvp
        }
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col_right:
        st.markdown("<div class='glass-card' style='border-top: 4px solid #10b981;'>", unsafe_allow_html=True)
        st.markdown("#### 👁️ Conceptual Product Prototype")
        
        proto = st.session_state.prototype
        st.markdown("**Product Concept Summary**")
        st.markdown(f"<p style='color:#9ca3af; font-size:0.95rem;'>{proto.get('product_summary')}</p>", unsafe_allow_html=True)
        
        st.markdown("<br>**Primary Screens / Views**", unsafe_allow_html=True)
        for idx, screen in enumerate(proto.get("primary_screens", [])):
            st.markdown(f"🔹 `{idx+1}`: **{screen}**")
            
        st.markdown("<br>**Core User Journey**", unsafe_allow_html=True)
        st.markdown(f"<p style='font-style:italic; background:rgba(0,0,0,0.2); padding:0.75rem; border-radius:8px;'>\"{proto.get('user_journey')}\"</p>", unsafe_allow_html=True)
        
        st.markdown("<br>**Key Backend Workflows**", unsafe_allow_html=True)
        for w in proto.get("key_workflows", []):
            st.markdown(f"- {w}")
            
        st.markdown("<br>**MVP Feature List**", unsafe_allow_html=True)
        feature_badges = "".join([f"<span class='score-badge defender' style='margin-right:0.4rem; margin-bottom:0.4rem; display:inline-block;'>✔ {f}</span>" for f in proto.get("mvp_features", [])])
        st.markdown(feature_badges, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
    col_act1, col_act2 = st.columns(2)
    with col_act1:
        if st.button("Reset Idea", use_container_width=True):
            st.session_state.step = 1
            st.rerun()
    with col_act2:
        if st.button("Approve Blueprint & Continue", type="primary", use_container_width=True):
            with st.spinner("Compiling Red Team Overview..."):
                target_text = format_blueprint_text(st.session_state.blueprint)
                overview_data = asyncio.run(overview_agent.analyze(target_text))
                st.session_state.overview = overview_data
                st.session_state.step = 2.5
            st.rerun()

# ----------------- STEP 2.5: RED TEAM OVERVIEW GATE -----------------
elif st.session_state.step == 2.5:
    st.markdown("### Red Team Initial Overview")
    st.markdown("Here is the initial market overview and major battle topics generated from your refined blueprint. Approve to launch the adversarial debate.")
    
    col_o1, col_o2 = st.columns([1, 1.1])
    
    with col_o1:
        st.markdown("<div class='glass-card' style='border-left:4px solid #f59e0b;'>", unsafe_allow_html=True)
        st.markdown("#### 📖 Initial Market Context")
        st.markdown(f"<p style='color:#9ca3af; font-size:1rem; line-height:1.6;'>{st.session_state.overview.get('market_context')}</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col_o2:
        st.markdown("<div class='glass-card' style='border-left:4px solid #f43f5e;'>", unsafe_allow_html=True)
        st.markdown("#### 🎯 Battle Topics to Stress-Test")
        for idx, t in enumerate(st.session_state.overview.get("battle_topics", [])):
            st.markdown(f"**{idx+1}. {t.get('topic')}**")
            st.markdown(f"<span style='color:#9ca3af; font-size:0.92rem; display:block; margin-bottom:0.75rem;'>{t.get('description')}</span>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Back to Blueprint", use_container_width=True):
            st.session_state.step = 2
            st.rerun()
    with col_btn2:
        if st.button("Launch Adversarial Debate", type="primary", use_container_width=True):
            st.session_state.step = 3
            st.session_state.messages = []
            st.session_state.rounds = []
            st.session_state.current_round_idx = 0
            st.session_state.verdict = None
            st.session_state.is_paused = False
            st.session_state.waiting_for_user_input = False
            st.session_state.progress_msg = "Launching Arena..."
            st.rerun()

# ----------------- STEP 3: DEBATE ARENA -----------------
elif st.session_state.step == 3:
    # Sticky Control Bar
    st.markdown("<div class='glass-card' style='padding: 1rem 1.5rem; margin-bottom: 1.5rem;'>", unsafe_allow_html=True)
    c_status, c_act = st.columns([0.4, 0.6])
    
    with c_status:
        st.markdown(f"**Status**: `{st.session_state.progress_msg}`")
        st.session_state.auto_continue = st.checkbox("Force Auto-Continue", value=st.session_state.auto_continue)
        
    with c_act:
        act_cols = st.columns(4)
        with act_cols[0]:
            # Pause / Resume
            if not st.session_state.verdict and not st.session_state.waiting_for_user_input:
                if st.session_state.is_paused:
                    if st.button("▶ Resume", use_container_width=True):
                        st.session_state.is_paused = False
                        st.session_state.progress_msg = "Resuming..."
                        st.rerun()
                else:
                    if st.button("⏸ Pause", use_container_width=True):
                        st.session_state.is_paused = True
                        st.session_state.progress_msg = "Paused."
                        st.rerun()
                        
        with act_cols[1]:
            # Skip to Judge
            if not st.session_state.verdict:
                if st.button("⚖️ Skip to Verdict", use_container_width=True):
                    st.session_state.progress_msg = "Halting debate and synthesizing..."
                    # Compile verdict
                    with st.spinner("Synthesizing final judgment..."):
                        verdict_data = asyncio.run(judge_agent.evaluate(
                            format_blueprint_text(st.session_state.blueprint),
                            st.session_state.rounds
                        ))
                        st.session_state.verdict = verdict_data
                    st.rerun()
                    
        with act_cols[2]:
            # Edit blueprint
            if st.button("📁 Edit Blueprint", use_container_width=True):
                st.session_state.step = 2
                st.rerun()
                
        with act_cols[3]:
            # Stop debate
            if st.button("🚨 Reset App", use_container_width=True):
                st.session_state.step = 1
                st.session_state.idea = ""
                st.session_state.blueprint = None
                st.session_state.prototype = None
                st.session_state.overview = None
                st.session_state.rounds = []
                st.session_state.messages = []
                st.session_state.verdict = None
                st.session_state.current_round_idx = 0
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Render debate thread
    st.markdown("### 💬 Adversarial Debate Thread")
    for msg in st.session_state.messages:
        sender = msg["sender"]
        name = msg["name"]
        title = msg.get("title", "")
        text = msg["text"]
        citations = msg.get("citations", [])
        score_badge = msg.get("score_badge", None)
        
        if sender == "system":
            # System verdict card
            badge_html = ""
            if score_badge:
                badge_html = (
                    f"<div style='display:flex; gap:0.5rem; align-items:center;'>"
                    f"<span class='score-badge defender'>DEF: {score_badge['defender']}</span>"
                    f"<span style='color:#6b7280; font-size:0.8rem;'>vs</span>"
                    f"<span class='score-badge attacker'>ATT: {score_badge['attacker']}</span>"
                    f"</div>"
                )
            st.markdown(
                f"<div class='chat-bubble system'>"
                f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;'>"
                f"<span class='bubble-header system'>⚖️ {name}</span>"
                f"{badge_html}"
                f"</div>"
                f"<p style='margin:0; font-weight:600;'>{text}</p>"
                f"</div>",
                unsafe_allow_html=True
            )
        else:
            is_def = (sender == "defender")
            cit_html = ""
            if citations:
                links = "".join([f"<a href='{c}' target='_blank' class='citation-link'>Source {i+1} ↗</a>" for i, c in enumerate(citations)])
                cit_html = f"<div style='margin-top:0.75rem;'>{links}</div>"
                
            header_class = "defender" if is_def else "attacker"
            bubble_class = "defender" if is_def else "attacker"
            icon = "🛡️" if is_def else "🔥"
            
            st.markdown(
                f"<div class='chat-bubble {bubble_class}'>"
                f"<div class='bubble-header {header_class}'>{icon} {name}</div>"
                f"{f'<h4 style=\"margin:0 0 0.25rem 0;\">{title}</h4>' if title else ''}"
                f"<p style='margin:0; line-height:1.5;'>{text}</p>"
                f"{cit_html}"
                f"</div>",
                unsafe_allow_html=True
            )

    # ----------------- DEADLOCK INTERVENTION GATE -----------------
    if st.session_state.waiting_for_user_input:
        st.markdown("<div class='glass-card' style='border: 2px solid #6366f1; background:rgba(99, 102, 241, 0.08);'>", unsafe_allow_html=True)
        st.markdown("#### ⚖️ Debate is Deadlocked! Who do you agree with?")
        st.markdown("Both agents are equally strong on this topic. As the incubator director, who won this point?")
        
        user_winner = st.radio("Incubator Director Vote:", ["Defender is stronger", "Attacker is stronger", "Too close / Tie"], horizontal=True)
        user_opinion = st.text_area("Add Your Opinion / Comments (Optional):", placeholder="e.g. The defender is right about low CAC because student clubs provide a direct route, but the attacker's concern about transaction scale is valid.")
        
        col_u1, col_u2 = st.columns(2)
        with col_u1:
            if st.button("End Debate & Judge Now", use_container_width=True):
                st.session_state.waiting_for_user_input = False
                with st.spinner("Synthesizing final judgment..."):
                    verdict_data = asyncio.run(judge_agent.evaluate(
                        format_blueprint_text(st.session_state.blueprint),
                        st.session_state.rounds
                    ))
                    st.session_state.verdict = verdict_data
                st.rerun()
        with col_u2:
            if st.button("Submit & Continue", type="primary", use_container_width=True):
                round_idx = st.session_state.current_round_idx
                # Save vote
                vote_map = {
                    "Defender is stronger": "defender",
                    "Attacker is stronger": "attacker",
                    "Too close / Tie": "tie"
                }
                st.session_state.rounds[round_idx]["user_decision"] = vote_map[user_winner]
                st.session_state.rounds[round_idx]["user_comment"] = user_opinion
                
                st.session_state.messages.append({
                    "id": f"user-decision-{round_idx}",
                    "sender": "system",
                    "name": "Incubator Director Vote",
                    "text": f"Incubator Director voted: {vote_map[user_winner].upper()}. {f'Comment: \"{user_opinion}\"' if user_opinion else ''}"
                })
                st.session_state.waiting_for_user_input = False
                st.session_state.current_round_idx += 1
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # ----------------- CONTINUOUS RUNNER PROCESS -----------------
    elif not st.session_state.is_paused and not st.session_state.verdict:
        total_topics = len(st.session_state.overview.get("battle_topics", []))
        round_idx = st.session_state.current_round_idx
        
        if round_idx >= total_topics:
            # Done! Compile final Judge verdict
            st.session_state.progress_msg = "Synthesizing final judgment..."
            with st.spinner("Compiling verdict..."):
                verdict_data = asyncio.run(judge_agent.evaluate(
                    format_blueprint_text(st.session_state.blueprint),
                    st.session_state.rounds
                ))
                st.session_state.verdict = verdict_data
            st.rerun()
            
        else:
            topic = st.session_state.overview["battle_topics"][round_idx]
            
            # Setup round record
            if len(st.session_state.rounds) <= round_idx:
                st.session_state.rounds.append({
                    "topic_name": topic["topic"],
                    "topic_description": topic["description"],
                    "defender": None,
                    "attacker": None,
                    "rebuttal": "",
                    "counter": "",
                    "final_response": "",
                    "evaluation": None,
                    "user_decision": "none",
                    "user_comment": ""
                })
                
            current_round = st.session_state.rounds[round_idx]
            
            # 1. Defender Claim
            if not current_round["defender"]:
                st.session_state.progress_msg = f"Round {round_idx+1}: Defender preparing claim..."
                # Run query generation & search
                bp_text = st.session_state.blueprint
                system_queries = (
                    "You are the Defender Agent for an AI Red Team debate. Based on the startup blueprint and the current battle topic name and description, "
                    "write exactly two short search queries (separated by a newline) to find market evidence supporting "
                    "the startup's claims for this topic. Return ONLY the queries, nothing else."
                )
                user_queries_prompt = f"Blueprint: {json.dumps(bp_text)}\nTopic: {topic['topic']} - {topic['description']}\nRound Index: {round_idx}"
                queries_text = asyncio.run(llm_client.generate_response(system_queries, user_queries_prompt))
                queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
                if not queries:
                    queries = [f"{bp_text.get('industry')} {topic['topic']}"]
                
                search_results = asyncio.run(search_client.search_concurrently(queries, max_results=3))
                context_parts = []
                for q, results in search_results.items():
                    for item in results:
                        context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
                formatted_context = "\n\n".join(context_parts)
                
                system_arg = (
                    "You are the Defender Agent for an AI Red Team startup debate. Your persona is a passionate, bullish founder pitching this startup.\n"
                    "Based on the startup blueprint, the battle topic, and web search context, write a strong, compelling claim defending the startup "
                    "for this topic. Cite specific URLs from the context to back up your claims.\n\n"
                    "Format your output as a valid JSON object with keys:\n"
                    " - 'title': A concise, punchy title for the claim.\n"
                    " - 'content': A detailed paragraph explaining the claim, incorporating data from the search context.\n"
                    " - 'citations': A list of strings containing the exact URLs from the search results that support this claim."
                )
                user_arg_prompt = f"Blueprint: {json.dumps(bp_text)}\nTopic: {topic['topic']} - {topic['description']}\nRound Index: {round_idx}\n\nWeb Search Context:\n{formatted_context}"
                json_response = asyncio.run(llm_client.generate_json_response(system_arg, user_arg_prompt))
                try:
                    claim = json.loads(json_response)
                except Exception as e:
                    claim = {
                        "title": f"Strong stance on {topic['topic']}",
                        "content": f"The startup possesses a clear advantage in {topic['topic']} by solving a critical pain point in the {bp_text.get('industry')} sector.",
                        "citations": []
                    }
                
                current_round["defender"] = claim
                st.session_state.messages.append({
                    "id": f"claim-{round_idx}",
                    "sender": "defender",
                    "name": f"{bp_text.get('name') or 'Founder'} (Defender Claim)",
                    "title": claim.get("title"),
                    "text": claim.get("content"),
                    "citations": claim.get("citations")
                })
                time.sleep(0.5)
                st.rerun()

            # 2. Attacker Attack
            elif not current_round["attacker"]:
                st.session_state.progress_msg = f"Round {round_idx+1}: Attacker analyzing and challenging..."
                bp_text = st.session_state.blueprint
                system_queries = (
                    "You are the Attacker Agent for an AI Red Team debate. Your persona is a skeptical VC. Based on the startup blueprint, the battle topic, "
                    "and the Defender's claim for this topic, write exactly two short search queries (separated by a newline) to find "
                    "market evidence, competitor strengths, failed predecessors, or regulatory hurdles that contradict or challenge the Defender's claim. "
                    "Return ONLY the queries, nothing else."
                )
                user_queries_prompt = f"Blueprint: {json.dumps(bp_text)}\nTopic: {topic['topic']}\nDefender Claim: {json.dumps(current_round['defender'])}"
                queries_text = asyncio.run(llm_client.generate_response(system_queries, user_queries_prompt))
                queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
                if not queries:
                    queries = [f"{bp_text.get('industry')} {topic['topic']} competitor failures"]
                
                search_results = asyncio.run(search_client.search_concurrently(queries, max_results=3))
                context_parts = []
                for q, results in search_results.items():
                    for item in results:
                        context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
                formatted_context = "\n\n".join(context_parts)
                
                system_arg = (
                    "You are the Attacker Agent for an AI Red Team debate. Your persona is a highly skeptical, tough VC partner. "
                    "Based on the startup blueprint, the Defender's claim, and the web search context, write the strongest attack/critique challenging the Defender's claim. "
                    "Cite specific URLs from the context to back up your critiques.\n\n"
                    "Format your output as a valid JSON object with keys:\n"
                    " - 'title': A concise, punchy title for the attack.\n"
                    " - 'content': A detailed paragraph explaining the attack, incorporating data/risks from the search context.\n"
                    " - 'citations': A list of strings containing the exact URLs from the search results that support this attack."
                )
                user_arg_prompt = f"Blueprint: {json.dumps(bp_text)}\nDefender Claim: {json.dumps(current_round['defender'])}\n\nWeb Search Context:\n{formatted_context}"
                json_response = asyncio.run(llm_client.generate_json_response(system_arg, user_arg_prompt))
                try:
                    attack = json.loads(json_response)
                except Exception as e:
                    attack = {
                        "title": f"Unaddressed Risks in {topic['topic']}",
                        "content": f"The founder's logic regarding {topic['topic']} ignores critical market constraints, competitor positioning, and high acquisition costs.",
                        "citations": []
                    }
                
                current_round["attacker"] = attack
                st.session_state.messages.append({
                    "id": f"attack-{round_idx}",
                    "sender": "attacker",
                    "name": "Skeptical VC (Attacker Attack)",
                    "title": attack.get("title"),
                    "text": attack.get("content"),
                    "citations": attack.get("citations")
                })
                time.sleep(0.5)
                st.rerun()

            # 3. Defender Rebuttal
            elif not current_round["rebuttal"]:
                st.session_state.progress_msg = f"Round {round_idx+1}: Defender preparing rebuttal..."
                bp_text = st.session_state.blueprint
                system_rebut = (
                    "You are the Defender Agent for an AI Red Team debate. Your persona is a passionate founder. "
                    "Read the Defender's original claim and the Attacker's attack. "
                    "Write a short, highly focused rebuttal (exactly 2-3 sentences) responding directly to the Attacker's attack. "
                    "Keep it logical, confident, and persuasive.\n\n"
                    "Format your output as a valid JSON object with a single key 'rebuttal' containing the string."
                )
                user_prompt = f"Defender Claim: {json.dumps(current_round['defender'])}\nAttacker Attack: {json.dumps(current_round['attacker'])}"
                json_response = asyncio.run(llm_client.generate_json_response(system_rebut, user_prompt))
                try:
                    rebuttal_text = json.loads(json_response).get("rebuttal", "")
                except Exception as e:
                    rebuttal_text = "While those competitors and risks exist, our unique value proposition and low operational overhead allow us to remain agile and capture market share organically."
                
                current_round["rebuttal"] = rebuttal_text
                st.session_state.messages.append({
                    "id": f"rebuttal-{round_idx}",
                    "sender": "defender",
                    "name": f"{bp_text.get('name') or 'Founder'} (Defender Rebuttal)",
                    "text": rebuttal_text
                })
                time.sleep(0.5)
                st.rerun()

            # 4. Attacker Counter
            elif not current_round["counter"]:
                st.session_state.progress_msg = f"Round {round_idx+1}: Attacker countering rebuttal..."
                system_counter = (
                    "You are the Attacker Agent for an AI Red Team debate. Your persona is a skeptical VC. "
                    "Read the Defender's claim, the Attacker's attack, and the Defender's rebuttal. "
                    "Write a short, sharp counter-argument (exactly 2-3 sentences) pointing out the flaws or weaknesses in the Defender's rebuttal. "
                    "Keep it analytical and critical.\n\n"
                    "Format your output as a valid JSON object with a single key 'counter' containing the string."
                )
                user_prompt = f"Defender Claim: {json.dumps(current_round['defender'])}\nAttacker Attack: {json.dumps(current_round['attacker'])}\nDefender Rebuttal: {current_round['rebuttal']}"
                json_response = asyncio.run(llm_client.generate_json_response(system_counter, user_prompt))
                try:
                    counter_text = json.loads(json_response).get("counter", "")
                except Exception as e:
                    counter_text = "Safety is rarely a monetizable feature. Most users simply choose the cheapest and most convenient solution without worrying about minor issues."
                
                current_round["counter"] = counter_text
                st.session_state.messages.append({
                    "id": f"counter-{round_idx}",
                    "sender": "attacker",
                    "name": "Skeptical VC (Attacker Counter)",
                    "text": counter_text
                })
                time.sleep(0.5)
                st.rerun()

            # 5. Round Evaluation & Optional Defender Final Response
            elif not current_round["evaluation"]:
                st.session_state.progress_msg = f"Round {round_idx+1}: Evaluating arguments..."
                
                # Check score gap so far
                system_eval = (
                    "You are the Startup Debate Evaluator. Analyze the full multi-turn round: "
                    "Defender Claim, Attacker Attack, Defender Rebuttal, Attacker Counter.\n\n"
                    "Evaluate the logical strength, evidence quality, and persuasiveness of both sides.\n"
                    "Format your output as a valid JSON object with the following keys:\n"
                    " - 'defender_score': an integer (0-100) reflecting the defender's arguments.\n"
                    " - 'attacker_score': an integer (0-100) reflecting the attacker's arguments.\n"
                    " - 'evidence_quality': an integer (0-100) reflecting the use of context data.\n"
                    " - 'confidence_gap': an integer representing the absolute difference between defender_score and attacker_score.\n"
                    " - 'winner': string, must be exactly 'defender' (if gap >= 10 and defender is higher), 'attacker' (if gap >= 10 and attacker is higher), or 'tie' (if gap < 10).\n"
                    " - 'is_deadlock': boolean, true if the gap is less than 10, false otherwise."
                )
                user_prompt = (
                    f"Defender Claim: {json.dumps(current_round['defender'])}\n"
                    f"Attacker Attack: {json.dumps(current_round['attacker'])}\n"
                    f"Defender Rebuttal: {current_round['rebuttal']}\n"
                    f"Attacker Counter: {current_round['counter']}\n"
                    f"Defender Final Response: None"
                )
                json_response = asyncio.run(llm_client.generate_json_response(system_eval, user_prompt))
                
                try:
                    evaluation = json.loads(json_response)
                except Exception as e:
                    evaluation = {
                        "defender_score": 50,
                        "attacker_score": 50,
                        "confidence_gap": 0,
                        "winner": "tie"
                    }
                    
                gap = abs(int(evaluation.get("defender_score", 50)) - int(evaluation.get("attacker_score", 50)))
                
                # If gap < 15%, Defender makes final response to defend the point
                final_response_text = ""
                if gap < 15:
                    st.session_state.progress_msg = f"Round {round_idx+1}: Close debate. Defender preparing final response..."
                    system_final = (
                        "You are the Defender Agent for an AI Red Team debate. Your persona is a passionate founder. "
                        "Read the entire exchange: Claim, Attack, Rebuttal, and the Attacker's Counter. "
                        "Write a brief, final closing response (exactly 2 sentences) to defend your position on this topic and summarize why your approach works. "
                        "Make it inspiring and solid.\n\n"
                        "Format your output as a valid JSON object with a single key 'final_response' containing the string."
                    )
                    user_prompt = (
                        f"Claim: {json.dumps(current_round['defender'])}\n"
                        f"Attack: {json.dumps(current_round['attacker'])}\n"
                        f"Rebuttal: {current_round['rebuttal']}\n"
                        f"Counter: {current_round['counter']}"
                    )
                    json_response = asyncio.run(llm_client.generate_json_response(system_final, user_prompt))
                    try:
                        final_response_text = json.loads(json_response).get("final_response", "")
                    except Exception as e:
                        final_response_text = "Our platform integrates note sharing and tutor booking directly, turning safety and convenience into a holistic educational suite that free classifieds cannot replicate."
                    
                    current_round["final_response"] = final_response_text
                    st.session_state.messages.append({
                        "id": f"final-{round_idx}",
                        "sender": "defender",
                        "name": f"{st.session_state.blueprint.get('name') or 'Founder'} (Final Response)",
                        "text": final_response_text
                    })
                    time.sleep(0.5)
                    
                    # Re-evaluate
                    st.session_state.progress_msg = f"Round {round_idx+1}: Finalizing evaluation..."
                    user_prompt = (
                        f"Defender Claim: {json.dumps(current_round['defender'])}\n"
                        f"Attacker Attack: {json.dumps(current_round['attacker'])}\n"
                        f"Defender Rebuttal: {current_round['rebuttal']}\n"
                        f"Attacker Counter: {current_round['counter']}\n"
                        f"Defender Final Response: {final_response_text}"
                    )
                    json_response = asyncio.run(llm_client.generate_json_response(system_eval, user_prompt))
                    try:
                        evaluation = json.loads(json_response)
                    except Exception as e:
                        pass
                
                def_s = int(evaluation.get("defender_score", 50))
                att_s = int(evaluation.get("attacker_score", 50))
                final_gap = abs(def_s - att_s)
                is_deadlock = (final_gap < 10)
                winner = "tie" if is_deadlock else ("defender" if def_s > att_s else "attacker")
                
                final_eval = {
                    "defender_score": def_s,
                    "attacker_score": att_s,
                    "evidence_quality": int(evaluation.get("evidence_quality", 50)),
                    "confidence_gap": final_gap,
                    "winner": winner,
                    "is_deadlock": is_deadlock
                }
                
                current_round["evaluation"] = final_eval
                st.session_state.messages.append({
                    "id": f"verdict-{round_idx}",
                    "sender": "system",
                    "name": f"Round {round_idx+1} Verdict: {topic['topic']}",
                    "text": f"Winner: {winner.upper()} | Confidence Gap: {final_gap}%",
                    "score_badge": {
                        "defender": def_s,
                        "attacker": att_s,
                        "winner": winner
                    }
                })
                
                if is_deadlock and not st.session_state.auto_continue:
                    st.session_state.waiting_for_user_input = True
                    st.session_state.progress_msg = f"Round {round_idx+1} Deadlocked: Awaiting Director vote."
                else:
                    st.session_state.current_round_idx += 1
                    st.session_state.progress_msg = "Proceeding to next topic..."
                st.rerun()

    # ----------------- STEP 3: FINAL VIABILITY JUDGMENT REPORT -----------------
    if st.session_state.verdict:
        verdict = st.session_state.verdict
        st.markdown("---")
        st.markdown("### ⚖️ Final Investment Synthesis & Viability Assessment")
        
        col_v1, col_v2 = st.columns([0.8, 1.2])
        
        with col_v1:
            st.markdown("<div class='gauge-container glass-card'>", unsafe_allow_html=True)
            st.markdown(f"<h2>{verdict.get('viability_score', 0)} / 100</h2>", unsafe_allow_html=True)
            st.markdown("<span style='font-size:0.85rem; color:#6b7280; font-weight:600;'>Overall Viability Score</span>", unsafe_allow_html=True)
            
            v_val = verdict.get("verdict", "Go")
            v_class = "go" if "go" in v_val.lower() and "conditional" not in v_val.lower() else ("conditional-go" if "conditional" in v_val.lower() else "kill")
            st.markdown(f"<div class='verdict-badge {v_class}'>{v_val}</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_v2:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown(f"**Key Insight**")
            st.markdown(f"<p style='font-size:1.1rem; color:#f9fafb; font-style:italic;'>\"{verdict.get('key_insight')}\"</p>", unsafe_allow_html=True)
            st.markdown(f"<p style='color:#9ca3af; font-size:0.95rem; line-height:1.6;'>{verdict.get('verdict_rationale')}</p>", unsafe_allow_html=True)
            
            if verdict.get("pivot_suggestion"):
                st.markdown("<br>**Incubator Pivot Roadmap**", unsafe_allow_html=True)
                st.markdown(f"<p style='background:rgba(99,102,241,0.06); border:1px solid rgba(99,102,241,0.2); padding:1rem; border-radius:8px; font-size:0.95rem; color:#a5b4fc;'>{verdict.get('pivot_suggestion')}</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        if st.button("Test Another Startup Idea", use_container_width=True):
            st.session_state.step = 1
            st.session_state.idea = ""
            st.session_state.blueprint = None
            st.session_state.prototype = None
            st.session_state.overview = None
            st.session_state.rounds = []
            st.session_state.messages = []
            st.session_state.verdict = None
            st.session_state.current_round_idx = 0
            st.rerun()
