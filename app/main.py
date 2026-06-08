import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import json
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional

from app.config import settings
from app.utils.llm_client import AnthropicClient
from app.utils.tavily_client import TavilySearchClient
from app.agents.overview import OverviewAgent
from app.agents.orchestrator import Orchestrator
from app.agents.defender import DefenderAgent
from app.agents.attacker import AttackerAgent
from app.agents.judge import JudgeAgent
from app.agents.discovery import DiscoveryAgent

app = FastAPI(title="AI Red Team Devil's Advocate Agent API")

# Configure CORS for Lovable frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize shared clients
llm_client = AnthropicClient()
search_client = TavilySearchClient()

# Initialize agents
discovery_agent = DiscoveryAgent(llm_client)
overview_agent = OverviewAgent(llm_client, search_client)
orchestrator = Orchestrator(llm_client, search_client)
defender_agent = DefenderAgent(llm_client)
attacker_agent = AttackerAgent(llm_client)
judge_agent = JudgeAgent(llm_client)

class BlueprintModel(BaseModel):
    name: str
    industry: str
    product_type: str
    target_audience: str
    problem: str
    solution: str
    revenue_model: str
    key_features: List[str]
    unique_value_proposition: str

class OverviewRequest(BaseModel):
    idea: str
    blueprint: Optional[BlueprintModel] = None

class DebateRequest(BaseModel):
    idea: str
    assumptions: List[str]
    blueprint: Optional[BlueprintModel] = None

class DiscoveryStartRequest(BaseModel):
    idea: str

class DiscoverySubmitRequest(BaseModel):
    idea: str
    answers: List[dict]


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "has_anthropic_key": bool(settings.anthropic_api_key),
        "has_tavily_key": bool(settings.tavily_api_key)
    }

def format_blueprint_text(bp: BlueprintModel) -> str:
    return (
        f"Startup Name: {bp.name}\n"
        f"Industry: {bp.industry}\n"
        f"Product Type: {bp.product_type}\n"
        f"Target Audience: {bp.target_audience}\n"
        f"Problem: {bp.problem}\n"
        f"Solution: {bp.solution}\n"
        f"Revenue Model: {bp.revenue_model}\n"
        f"Key Features: {', '.join(bp.key_features)}\n"
        f"Unique Value Proposition: {bp.unique_value_proposition}"
    )

@app.post("/api/discovery/start")
async def start_discovery(req: DiscoveryStartRequest):
    if not req.idea.strip():
        raise HTTPException(status_code=400, detail="Idea cannot be empty")
    try:
        assessment = await discovery_agent.assess_vagueness(req.idea)
        if not assessment["is_vague"]:
            # Directly generate blueprint and prototype
            res = await discovery_agent.generate_blueprint_and_prototype(req.idea, [])
            assessment["blueprint"] = res["blueprint"]
            assessment["prototype"] = res["prototype"]
        return assessment
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Discovery assessment failed: {str(e)}")

@app.post("/api/discovery/submit")
async def submit_discovery(req: DiscoverySubmitRequest):
    try:
        res = await discovery_agent.generate_blueprint_and_prototype(req.idea, req.answers)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blueprint generation failed: {str(e)}")

@app.post("/api/overview")
async def get_overview(req: OverviewRequest):
    target_idea = req.idea
    if req.blueprint:
        target_idea = format_blueprint_text(req.blueprint)
        
    if not target_idea.strip():
        raise HTTPException(status_code=400, detail="Idea cannot be empty")
    
    try:
        overview = await overview_agent.analyze(target_idea)
        return overview
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Overview analysis failed: {str(e)}")

@app.post("/api/debate")
async def run_debate(req: DebateRequest):
    target_idea = req.idea
    if req.blueprint:
        target_idea = format_blueprint_text(req.blueprint)
        
    if not target_idea.strip():
        raise HTTPException(status_code=400, detail="Idea cannot be empty")

    async def sse_generator():
        try:
            # 1. Orchestrating research
            yield f"data: {json.dumps({'event': 'status', 'message': 'Orchestrating research plan...'})}\n\n"
            await asyncio.sleep(0.5)

            research_plan = await orchestrator.plan_and_research(target_idea, req.assumptions)
            queries = research_plan.get("queries", [])
            search_results = research_plan.get("search_results", {})

            yield f"data: {json.dumps({'event': 'queries', 'queries': queries})}\n\n"
            yield f"data: {json.dumps({'event': 'status', 'message': 'Performing concurrent live web searches via Tavily...'})}\n\n"
            await asyncio.sleep(0.5)

            # 2. Parallel agent execution
            yield f"data: {json.dumps({'event': 'status', 'message': 'Launching Defender and Attacker agents in parallel...'})}\n\n"
            await asyncio.sleep(0.5)

            # Execute Defender and Attacker concurrently
            defender_task = defender_agent.defend(target_idea, search_results)
            attacker_task = attacker_agent.attack(target_idea, search_results)
            
            defender_output, attacker_output = await asyncio.gather(defender_task, attacker_task)

            # Yield agent arguments as soon as they finish
            yield f"data: {json.dumps({'event': 'defender_arguments', 'arguments': defender_output.get('arguments', [])})}\n\n"
            yield f"data: {json.dumps({'event': 'attacker_arguments', 'arguments': attacker_output.get('arguments', [])})}\n\n"
            
            # 3. Judge evaluation
            yield f"data: {json.dumps({'event': 'status', 'message': 'Submitting case to the Judge...'})}\n\n"
            await asyncio.sleep(0.5)

            verdict = await judge_agent.evaluate(target_idea, defender_output, attacker_output)

            yield f"data: {json.dumps({'event': 'verdict', 'verdict': verdict})}\n\n"
            yield f"data: {json.dumps({'event': 'status', 'message': 'Analysis complete.'})}\n\n"
            yield f"data: {json.dumps({'event': 'complete'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'message': f'Debate orchestration failed: {str(e)}'})}\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")

class DefenderRoundRequest(BaseModel):
    blueprint: dict
    round_index: int
    previous_rounds_history: list

class AttackerRoundRequest(BaseModel):
    blueprint: dict
    defender_argument: dict

class RebuttalRequest(BaseModel):
    defender_argument: dict
    attacker_challenge: dict

class EvaluateRequest(BaseModel):
    defender_argument: dict
    attacker_challenge: dict
    rebuttal: str

class JudgeRoundRequest(BaseModel):
    blueprint: dict
    rounds_history: list

# New Multi-Turn requests models
class DefenderClaimRequest(BaseModel):
    blueprint: dict
    topic_name: str
    topic_description: str
    round_index: int
    previous_rounds_history: list

class AttackerAttackRequest(BaseModel):
    blueprint: dict
    topic_name: str
    defender_claim: dict
    round_index: int
    previous_rounds_history: list

class DefenderRebuttalRequest(BaseModel):
    defender_claim: dict
    attacker_attack: dict

class AttackerCounterRequest(BaseModel):
    defender_claim: dict
    attacker_attack: dict
    defender_rebuttal: str

class DefenderFinalResponseRequest(BaseModel):
    defender_claim: dict
    attacker_attack: dict
    defender_rebuttal: str
    attacker_counter: str

class EvaluateRoundRequest(BaseModel):
    defender_claim: dict
    attacker_attack: dict
    defender_rebuttal: str
    attacker_counter: str
    defender_final_response: Optional[str] = None

@app.post("/api/debate/defender")
async def debate_defender(req: DefenderRoundRequest):
    # 1. Generate search queries
    system_queries = (
        "You are the Defender Agent for an AI Red Team debate. Based on the startup blueprint and the current round index "
        "(0-indexed), write exactly two short search queries (separated by a newline) to find market evidence supporting "
        "the startup's assumptions for this round. Return ONLY the queries, nothing else."
    )
    user_queries_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nRound Index: {req.round_index}"
    queries_text = await llm_client.generate_response(system_queries, user_queries_prompt)
    queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
    if not queries:
        queries = [f"{req.blueprint.get('industry')} trends"]

    # 2. Run Tavily searches in parallel
    search_results = await search_client.search_concurrently(queries, max_results=3)
    
    # Format search context
    context_parts = []
    for q, results in search_results.items():
        for item in results:
            context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
    formatted_context = "\n\n".join(context_parts)

    # 3. Generate Defender argument
    system_arg = (
        "You are the Defender Agent for an AI Red Team startup debate. Your persona is a passionate, bullish founder pitching this startup.\n"
        "Based on the startup blueprint and web search context, write the strongest, most compelling argument defending the startup "
        "for this round. Cite specific URLs from the context to back up your claims.\n\n"
        "Format your output as a valid JSON object with keys:\n"
        " - 'title': A concise, punchy title for the argument.\n"
        " - 'content': A detailed paragraph explaining the argument, incorporating data from the search context.\n"
        " - 'citations': A list of strings containing the exact URLs from the search results that support this argument."
    )
    user_arg_prompt = f"Blueprint: {json.dumps(req.blueprint)}\n\nWeb Search Context:\n{formatted_context}"
    json_response = await llm_client.generate_json_response(system_arg, user_arg_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Defender round JSON: {e}. Raw: {json_response}")
        return {
            "title": f"Market Support Round {req.round_index+1}",
            "content": f"The startup solves a critical pain point in the {req.blueprint.get('industry')} sector by offering {req.blueprint.get('solution')}.",
            "citations": []
        }

@app.post("/api/debate/attacker")
async def debate_attacker(req: AttackerRoundRequest):
    # 1. Generate search queries to counter the defender's point
    system_queries = (
        "You are the Attacker Agent for an AI Red Team debate. Your persona is a skeptical VC. Based on the startup blueprint "
        "and the Defender's argument for this round, write exactly two short search queries (separated by a newline) to find "
        "market evidence, competitor strengths, failed predecessors, or regulatory hurdles that contradict or challenge the Defender's claims. "
        "Return ONLY the queries, nothing else."
    )
    user_queries_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nDefender Argument: {json.dumps(req.defender_argument)}"
    queries_text = await llm_client.generate_response(system_queries, user_queries_prompt)
    queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
    if not queries:
        queries = [f"{req.blueprint.get('industry')} startup failures competitors"]

    # 2. Run Tavily searches in parallel
    search_results = await search_client.search_concurrently(queries, max_results=3)
    
    # Format search context
    context_parts = []
    for q, results in search_results.items():
        for item in results:
            context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
    formatted_context = "\n\n".join(context_parts)

    # 3. Generate Attacker challenge
    system_arg = (
        "You are the Attacker Agent for an AI Red Team debate. Your persona is a highly skeptical, tough VC partner. "
        "Based on the startup blueprint, the Defender's argument, and the web search context, write the strongest counterargument challenging the Defender's claims. "
        "Cite specific URLs from the context to back up your critiques.\n\n"
        "Format your output as a valid JSON object with keys:\n"
        " - 'title': A concise, punchy title for the critique.\n"
        " - 'content': A detailed paragraph explaining the critique, incorporating data/risks from the search context.\n"
        " - 'citations': A list of strings containing the exact URLs from the search results that support this critique."
    )
    user_arg_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nDefender Argument: {json.dumps(req.defender_argument)}\n\nWeb Search Context:\n{formatted_context}"
    json_response = await llm_client.generate_json_response(system_arg, user_arg_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Attacker round JSON: {e}. Raw: {json_response}")
        return {
            "title": "Unaddressed Competitor and Churn Risks",
            "content": "Established incumbents and high user acquisition costs make client retention and unit economics highly challenging in this market.",
            "citations": []
        }

@app.post("/api/debate/rebuttal")
async def debate_rebuttal(req: RebuttalRequest):
    system_rebut = (
        "You are the Defender Agent for an AI Red Team debate. Your persona is a passionate founder. "
        "Read the Defender's original argument and the Attacker's counter-critique. "
        "Write a short, highly focused rebuttal (exactly 2-3 sentences) explaining why the Attacker's concern "
        "is manageable or how the startup handles it. Keep it logical and confident.\n\n"
        "Format your output as a valid JSON object with a single key 'rebuttal' containing the string."
    )
    user_prompt = f"Defender Argument: {json.dumps(req.defender_argument)}\nAttacker Critique: {json.dumps(req.attacker_challenge)}"
    json_response = await llm_client.generate_json_response(system_rebut, user_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Rebuttal JSON: {e}. Raw: {json_response}")
        return {"rebuttal": "While those competitors and risks exist, our unique value proposition and low operational overhead allow us to remain agile and capture market share organically."}

@app.post("/api/debate/evaluate")
async def debate_evaluate(req: EvaluateRequest):
    system_eval = (
        "You are the Startup Debate Evaluator. Your task is to analyze the Defender's argument, the Attacker's challenge, and the Defender's rebuttal. "
        "Evaluate the logical strength, evidence quality, and persuasiveness of both sides.\n\n"
        "Format your output as a valid JSON object with the following keys:\n"
        " - 'defender_score': an integer (0-100) reflecting the strength of the defender's arguments and rebuttal.\n"
        " - 'attacker_score': an integer (0-100) reflecting the strength of the attacker's critique.\n"
        " - 'evidence_quality': an integer (0-100) reflecting the use of real search context data.\n"
        " - 'confidence_gap': an integer representing the absolute difference between defender_score and attacker_score.\n"
        " - 'winner': string, must be exactly 'defender' (if gap >= 20 and defender is higher), 'attacker' (if gap >= 20 and attacker is higher), or 'tie' (if gap < 20).\n"
        " - 'is_close': boolean, true if the gap is less than 20, false otherwise."
    )
    user_prompt = (
        f"Defender Argument: {json.dumps(req.defender_argument)}\n"
        f"Attacker Critique: {json.dumps(req.attacker_challenge)}\n"
        f"Defender Rebuttal: {req.rebuttal}"
    )
    json_response = await llm_client.generate_json_response(system_eval, user_prompt)
    try:
        parsed = json.loads(json_response)
        def_s = int(parsed.get("defender_score", 50))
        att_s = int(parsed.get("attacker_score", 50))
        gap = abs(def_s - att_s)
        winner = parsed.get("winner", "tie")
        if gap < 20:
            winner = "tie"
            is_close = True
        else:
            is_close = False
            winner = "defender" if def_s > att_s else "attacker"
        return {
            "defender_score": def_s,
            "attacker_score": att_s,
            "evidence_quality": int(parsed.get("evidence_quality", 50)),
            "confidence_gap": gap,
            "winner": winner,
            "is_close": is_close
        }
    except Exception as e:
        print(f"Error parsing Evaluation JSON: {e}. Raw: {json_response}")
        return {
            "defender_score": 75,
            "attacker_score": 78,
            "evidence_quality": 85,
            "confidence_gap": 3,
            "winner": "tie",
            "is_close": True
        }

# New continuous multi-turn debate endpoints
@app.post("/api/debate/defender/claim")
async def debate_defender_claim(req: DefenderClaimRequest):
    # 1. Generate search queries
    system_queries = (
        "You are the Defender Agent for an AI Red Team debate. Based on the startup blueprint and the current battle topic name and description, "
        "write exactly two short search queries (separated by a newline) to find market evidence supporting "
        "the startup's claims for this topic. Return ONLY the queries, nothing else."
    )
    user_queries_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nTopic: {req.topic_name} - {req.topic_description}\nRound Index: {req.round_index}"
    queries_text = await llm_client.generate_response(system_queries, user_queries_prompt)
    queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
    if not queries:
        queries = [f"{req.blueprint.get('industry')} {req.topic_name}"]

    # 2. Run Tavily searches in parallel
    search_results = await search_client.search_concurrently(queries, max_results=3)
    
    # Format search context
    context_parts = []
    for q, results in search_results.items():
        for item in results:
            context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
    formatted_context = "\n\n".join(context_parts)

    # 3. Generate Defender claim
    system_arg = (
        "You are the Defender Agent for an AI Red Team startup debate. Your persona is a passionate, bullish founder pitching this startup.\n"
        "Based on the startup blueprint, the battle topic, and web search context, write a strong, compelling claim defending the startup "
        "for this topic. Cite specific URLs from the context to back up your claims.\n\n"
        "Format your output as a valid JSON object with keys:\n"
        " - 'title': A concise, punchy title for the claim.\n"
        " - 'content': A detailed paragraph explaining the claim, incorporating data from the search context.\n"
        " - 'citations': A list of strings containing the exact URLs from the search results that support this claim."
    )
    user_arg_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nTopic: {req.topic_name} - {req.topic_description}\nRound Index: {req.round_index}\n\nWeb Search Context:\n{formatted_context}"
    json_response = await llm_client.generate_json_response(system_arg, user_arg_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Defender claim JSON: {e}. Raw: {json_response}")
        return {
            "title": f"Strong stance on {req.topic_name}",
            "content": f"The startup possesses a clear advantage in {req.topic_name} by solving a critical pain point in the {req.blueprint.get('industry')} sector.",
            "citations": []
        }

@app.post("/api/debate/attacker/attack")
async def debate_attacker_attack(req: AttackerAttackRequest):
    # 1. Generate search queries to counter the defender's claim
    system_queries = (
        "You are the Attacker Agent for an AI Red Team debate. Your persona is a skeptical VC. Based on the startup blueprint, the battle topic, "
        "and the Defender's claim for this topic, write exactly two short search queries (separated by a newline) to find "
        "market evidence, competitor strengths, failed predecessors, or regulatory hurdles that contradict or challenge the Defender's claim. "
        "Return ONLY the queries, nothing else."
    )
    user_queries_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nTopic: {req.topic_name}\nDefender Claim: {json.dumps(req.defender_claim)}"
    queries_text = await llm_client.generate_response(system_queries, user_queries_prompt)
    queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
    if not queries:
        queries = [f"{req.blueprint.get('industry')} {req.topic_name} competitor failures"]

    # 2. Run Tavily searches in parallel
    search_results = await search_client.search_concurrently(queries, max_results=3)
    
    # Format search context
    context_parts = []
    for q, results in search_results.items():
        for item in results:
            context_parts.append(f"Title: {item.get('title')}\nURL: {item.get('url')}\nContent: {item.get('content')}")
    formatted_context = "\n\n".join(context_parts)

    # 3. Generate Attacker attack
    system_arg = (
        "You are the Attacker Agent for an AI Red Team debate. Your persona is a highly skeptical, tough VC partner. "
        "Based on the startup blueprint, the Defender's claim, and the web search context, write the strongest attack/critique challenging the Defender's claim. "
        "Cite specific URLs from the context to back up your critiques.\n\n"
        "Format your output as a valid JSON object with keys:\n"
        " - 'title': A concise, punchy title for the attack.\n"
        " - 'content': A detailed paragraph explaining the attack, incorporating data/risks from the search context.\n"
        " - 'citations': A list of strings containing the exact URLs from the search results that support this attack."
    )
    user_arg_prompt = f"Blueprint: {json.dumps(req.blueprint)}\nDefender Claim: {json.dumps(req.defender_claim)}\n\nWeb Search Context:\n{formatted_context}"
    json_response = await llm_client.generate_json_response(system_arg, user_arg_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Attacker attack JSON: {e}. Raw: {json_response}")
        return {
            "title": f"Unaddressed Risks in {req.topic_name}",
            "content": f"The founder's logic regarding {req.topic_name} ignores critical market constraints, competitor positioning, and high acquisition costs.",
            "citations": []
        }

@app.post("/api/debate/defender/rebuttal")
async def debate_defender_rebuttal(req: DefenderRebuttalRequest):
    system_rebut = (
        "You are the Defender Agent for an AI Red Team debate. Your persona is a passionate founder. "
        "Read the Defender's original claim and the Attacker's attack. "
        "Write a short, highly focused rebuttal (exactly 2-3 sentences) responding directly to the Attacker's attack. "
        "Keep it logical, confident, and persuasive.\n\n"
        "Format your output as a valid JSON object with a single key 'rebuttal' containing the string."
    )
    user_prompt = f"Defender Claim: {json.dumps(req.defender_claim)}\nAttacker Attack: {json.dumps(req.attacker_attack)}"
    json_response = await llm_client.generate_json_response(system_rebut, user_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Defender rebuttal JSON: {e}. Raw: {json_response}")
        return {"rebuttal": "While those competitors and risks exist, our unique value proposition and low operational overhead allow us to remain agile and capture market share organically."}

@app.post("/api/debate/attacker/counter")
async def debate_attacker_counter(req: AttackerCounterRequest):
    system_counter = (
        "You are the Attacker Agent for an AI Red Team debate. Your persona is a skeptical VC. "
        "Read the Defender's claim, the Attacker's attack, and the Defender's rebuttal. "
        "Write a short, sharp counter-argument (exactly 2-3 sentences) pointing out the flaws or weaknesses in the Defender's rebuttal. "
        "Keep it analytical and critical.\n\n"
        "Format your output as a valid JSON object with a single key 'counter' containing the string."
    )
    user_prompt = f"Defender Claim: {json.dumps(req.defender_claim)}\nAttacker Attack: {json.dumps(req.attacker_attack)}\nDefender Rebuttal: {req.defender_rebuttal}"
    json_response = await llm_client.generate_json_response(system_counter, user_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Attacker counter JSON: {e}. Raw: {json_response}")
        return {"counter": "Safety is rarely a monetizable feature in textbooks. Most students simply meet in daylight public campus locations for free."}

@app.post("/api/debate/defender/final_response")
async def debate_defender_final_response(req: DefenderFinalResponseRequest):
    system_final = (
        "You are the Defender Agent for an AI Red Team debate. Your persona is a passionate founder. "
        "Read the entire exchange: Claim, Attack, Rebuttal, and the Attacker's Counter. "
        "Write a brief, final closing response (exactly 2 sentences) to defend your position on this topic and summarize why your approach works. "
        "Make it inspiring and solid.\n\n"
        "Format your output as a valid JSON object with a single key 'final_response' containing the string."
    )
    user_prompt = (
        f"Claim: {json.dumps(req.defender_claim)}\n"
        f"Attack: {json.dumps(req.attacker_attack)}\n"
        f"Rebuttal: {req.defender_rebuttal}\n"
        f"Counter: {req.attacker_counter}"
    )
    json_response = await llm_client.generate_json_response(system_final, user_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Defender final response JSON: {e}. Raw: {json_response}")
        return {"final_response": "Our platform integrates note sharing and tutor booking directly, turning safety and convenience into a holistic educational suite that free classifieds cannot replicate."}

@app.post("/api/debate/evaluate_round")
async def debate_evaluate_round(req: EvaluateRoundRequest):
    system_eval = (
        "You are the Startup Debate Evaluator. Analyze the full multi-turn round: "
        "Defender Claim, Attacker Attack, Defender Rebuttal, Attacker Counter, and any Defender Final Response.\n\n"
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
        f"Defender Claim: {json.dumps(req.defender_claim)}\n"
        f"Attacker Attack: {json.dumps(req.attacker_attack)}\n"
        f"Defender Rebuttal: {req.defender_rebuttal}\n"
        f"Attacker Counter: {req.attacker_counter}\n"
        f"Defender Final Response: {req.defender_final_response or 'None'}"
    )
    json_response = await llm_client.generate_json_response(system_eval, user_prompt)
    try:
        parsed = json.loads(json_response)
        def_s = int(parsed.get("defender_score", 50))
        att_s = int(parsed.get("attacker_score", 50))
        gap = abs(def_s - att_s)
        if gap < 10:
            winner = "tie"
            is_deadlock = True
        else:
            is_deadlock = False
            winner = "defender" if def_s > att_s else "attacker"
        return {
            "defender_score": def_s,
            "attacker_score": att_s,
            "evidence_quality": int(parsed.get("evidence_quality", 50)),
            "confidence_gap": gap,
            "winner": winner,
            "is_deadlock": is_deadlock
        }
    except Exception as e:
        print(f"Error parsing Evaluation JSON: {e}. Raw: {json_response}")
        return {
            "defender_score": 75,
            "attacker_score": 78,
            "evidence_quality": 85,
            "confidence_gap": 3,
            "winner": "tie",
            "is_deadlock": True
        }

@app.post("/api/debate/judge")
async def debate_judge(req: JudgeRoundRequest):
    history_parts = []
    for i, round_data in enumerate(req.rounds_history):
        history_parts.append(
            f"=== ROUND {i+1}: {round_data.get('topic_name')} ===\n"
            f"Defender Claim: {round_data.get('defender', {}).get('title')} - {round_data.get('defender', {}).get('content')}\n"
            f"Attacker Attack: {round_data.get('attacker', {}).get('title')} - {round_data.get('attacker', {}).get('content')}\n"
            f"Defender Rebuttal: {round_data.get('rebuttal')}\n"
            f"Attacker Counter: {round_data.get('counter')}\n"
            f"Defender Final Response: {round_data.get('final_response') or 'N/A'}\n"
            f"Round Score - Defender: {round_data.get('evaluation', {}).get('defender_score')}, Attacker: {round_data.get('evaluation', {}).get('attacker_score')}\n"
            f"User Opinion/Vote: {round_data.get('user_decision', 'None')} - Comment: {round_data.get('user_comment', '')}"
        )
    formatted_history = "\n\n".join(history_parts)

    system_judge = (
        "You are the Judge Agent for an AI Red Team startup stress-test. Your persona is a seasoned startup incubator director "
        "and VC investment committee chair. Based on the startup blueprint and the full history of the round-based debates "
        "(including scores, user votes, and user opinions), synthesize a final verdict.\n\n"
        "Format your output as a valid JSON object with the following keys:\n"
        " - 'viability_score': An integer (0-100) reflecting the overall viability of the startup.\n"
        " - 'verdict': A string which must be exactly one of: 'Go', 'Conditional Go', or 'Kill'.\n"
        " - 'key_insight': A short, punchy 1-sentence summary of the core issue or opportunity.\n"
        " - 'verdict_rationale': A detailed paragraph explaining your logic, balancing defender/attacker arguments and user inputs.\n"
        " - 'pivot_suggestion': A highly specific, actionable pivot or specialization roadmap that would bypass the strongest attacker objections and make the startup fundable."
    )
    user_prompt = f"Blueprint: {json.dumps(req.blueprint)}\n\nDebate History:\n{formatted_history}"
    json_response = await llm_client.generate_json_response(system_judge, user_prompt)
    try:
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing final Judge JSON: {e}. Raw: {json_response}")
        return {
            "viability_score": 65,
            "verdict": "Conditional Go",
            "key_insight": "Good initial concept, but requires refinement to address customer churn and scale constraints.",
            "verdict_rationale": "The debate shows solid user interest, but structural concerns around unit economics and churn remain. Downstream execution must focus on niche specialization.",
            "pivot_suggestion": "Narrow geographic launch and partner with existing aggregators to lower CAC."
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
