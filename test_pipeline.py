import sys
import os
from fastapi.testclient import TestClient

# Add parent directory to sys.path so we can import from app
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.main import app

def run_test():
    client = TestClient(app)
    
    print("==================================================")
    print("STEP 1: Starting Guided Discovery via API...")
    vague_idea = "I want to build a mobile app"
    print(f"Vague Idea submitted: {vague_idea}")
    print("==================================================")
    
    response = client.post("/api/discovery/start", json={"idea": vague_idea})
    assert response.status_code == 200, f"Discovery start failed: {response.text}"
    assessment = response.json()
    
    print(f"\nIs Vague: {assessment.get('is_vague')}")
    print(f"Reason: {assessment.get('reason')}")
    print("\nCustom Discovery Questions Generated:")
    for q in assessment.get("questions", []):
        print(f"- [{q.get('id')}] {q.get('text')}")
        if q.get("choices"):
            print(f"  Choices: {', '.join(q.get('choices'))}")

    print("\n==================================================")
    print("STEP 2: Submitting Clarifications & Assembling Blueprint...")
    print("==================================================")
    
    mock_answers = [
        {"question": "What type of product or platform is this?", "answer": "Mobile App"},
        {"question": "Who is the primary target customer for this service?", "answer": "College students trading notes/books"},
        {"question": "What main problem are you solving for these users?", "answer": "Textbooks are too expensive and disorganized to trade"},
        {"question": "How do you plan to make money?", "answer": "10% transaction fees"}
    ]
    
    response = client.post("/api/discovery/submit", json={
        "idea": vague_idea,
        "answers": mock_answers
    })
    assert response.status_code == 200, f"Discovery submit failed: {response.text}"
    blueprint_result = response.json()
    blueprint = blueprint_result.get("blueprint")
    prototype = blueprint_result.get("prototype")
    
    print(f"\n[BLUEPRINT] Suggested Name: {blueprint.get('name')}")
    print(f"[BLUEPRINT] Industry: {blueprint.get('industry')}")
    print(f"[BLUEPRINT] UVP: {blueprint.get('unique_value_proposition')}")
    print(f"[BLUEPRINT] Key Features: {', '.join(blueprint.get('key_features', []))}")
    
    print(f"\n[PROTOTYPE] Product Summary: {prototype.get('product_summary')}")
    print(f"[PROTOTYPE] User Journey: {prototype.get('user_journey')}")
    print(f"[PROTOTYPE] Primary Screens: {', '.join(prototype.get('primary_screens', []))}")

    print("\n==================================================")
    print("STEP 3: Compiling Red Team Overview...")
    print("==================================================")

    response = client.post("/api/overview", json={
        "idea": vague_idea,
        "blueprint": blueprint
    })
    assert response.status_code == 200, f"Overview failed: {response.text}"
    overview = response.json()
    
    print("\n--- Summary ---")
    print(overview.get("summary"))
    print("\n--- Market Context ---")
    print(overview.get("market_context"))
    print("\n--- Battle Topics ---")
    battle_topics = overview.get("battle_topics", [])
    for bt in battle_topics:
        print(f"- {bt.get('topic')}: {bt.get('description')}")
        
    print("\n==================================================")
    print("STEP 4: Running Multi-Turn Conversational Debate Loop...")
    print("==================================================")
    
    rounds_history = []
    
    # Run through the battle topics as rounds (up to 3 for testing speed)
    for i, topic in enumerate(battle_topics[:3]):
        topic_name = topic.get("topic")
        topic_desc = topic.get("description")
        print(f"\n--- STARTING DEBATE ROUND {i + 1}: {topic_name} ---")
        print(f"Topic Description: {topic_desc}")
        
        # 1. Defender Claim
        print("\n[Defender generating claim...]")
        def_response = client.post("/api/debate/defender/claim", json={
            "blueprint": blueprint,
            "topic_name": topic_name,
            "topic_description": topic_desc,
            "round_index": i,
            "previous_rounds_history": rounds_history
        })
        assert def_response.status_code == 200, f"Defender claim failed: {def_response.text}"
        defender_claim = def_response.json()
        print(f"Defender Claim Title: {defender_claim.get('title')}")
        print(f"Defender Claim Content: {defender_claim.get('content')}")
        print(f"Defender Claim Citations: {defender_claim.get('citations')}")
        
        # 2. Attacker Attack
        print("\n[Attacker generating attack...]")
        att_response = client.post("/api/debate/attacker/attack", json={
            "blueprint": blueprint,
            "topic_name": topic_name,
            "defender_claim": defender_claim,
            "round_index": i,
            "previous_rounds_history": rounds_history
        })
        assert att_response.status_code == 200, f"Attacker attack failed: {att_response.text}"
        attacker_crit = att_response.json()
        print(f"Attacker Attack Title: {attacker_crit.get('title')}")
        print(f"Attacker Attack Content: {attacker_crit.get('content')}")
        print(f"Attacker Attack Citations: {attacker_crit.get('citations')}")
        
        # 3. Rebuttal
        print("\n[Defender generating rebuttal...]")
        reb_response = client.post("/api/debate/defender/rebuttal", json={
            "defender_claim": defender_claim,
            "attacker_attack": attacker_crit
        })
        assert reb_response.status_code == 200, f"Defender rebuttal failed: {reb_response.text}"
        rebuttal_data = reb_response.json()
        rebuttal_text = rebuttal_data.get("rebuttal")
        print(f"Rebuttal: {rebuttal_text}")
        
        # 4. Attacker Counter
        print("\n[Attacker generating counter...]")
        cnt_response = client.post("/api/debate/attacker/counter", json={
            "defender_claim": defender_claim,
            "attacker_attack": attacker_crit,
            "defender_rebuttal": rebuttal_text
        })
        assert cnt_response.status_code == 200, f"Attacker counter failed: {cnt_response.text}"
        counter_data = cnt_response.json()
        counter_text = counter_data.get("counter")
        print(f"Counter: {counter_text}")
        
        # 5. System Initial Evaluation
        print("\n[System checking confidence gap...]")
        eval_response = client.post("/api/debate/evaluate_round", json={
            "defender_claim": defender_claim,
            "attacker_attack": attacker_crit,
            "defender_rebuttal": rebuttal_text,
            "attacker_counter": counter_text,
            "defender_final_response": None
        })
        assert eval_response.status_code == 200, f"Initial evaluation failed: {eval_response.text}"
        evaluation = eval_response.json()
        
        # 6. Optional Defender Final Response if confidence gap is narrow (< 15)
        final_response_text = None
        if evaluation.get("confidence_gap", 0) < 15:
            print("\n[Confidence gap is tight (< 15). Fetching optional Defender Final Response...]")
            final_res = client.post("/api/debate/defender/final_response", json={
                "defender_claim": defender_claim,
                "attacker_attack": attacker_crit,
                "defender_rebuttal": rebuttal_text,
                "attacker_counter": counter_text
            })
            assert final_res.status_code == 200, f"Final response failed: {final_res.text}"
            final_response_text = final_res.json().get("final_response")
            print(f"Final Response: {final_response_text}")
            
            # Re-evaluate
            eval_response = client.post("/api/debate/evaluate_round", json={
                "defender_claim": defender_claim,
                "attacker_attack": attacker_crit,
                "defender_rebuttal": rebuttal_text,
                "attacker_counter": counter_text,
                "defender_final_response": final_response_text
            })
            assert eval_response.status_code == 200, f"Re-evaluation failed: {eval_response.text}"
            evaluation = eval_response.json()

        print(f"\nFinal Scores -> Defender: {evaluation.get('defender_score')} | Attacker: {evaluation.get('attacker_score')}")
        print(f"Confidence Gap: {evaluation.get('confidence_gap')} | Winner: {evaluation.get('winner')}")
        print(f"Is Deadlocked (needs user vote): {evaluation.get('is_deadlock')}")
        
        # Compile round state
        round_record = {
            "topic_name": topic_name,
            "defender": defender_claim,
            "attacker": attacker_crit,
            "rebuttal": rebuttal_text,
            "counter": counter_text,
            "final_response": final_response_text,
            "evaluation": evaluation,
            "user_decision": "none",
            "user_comment": ""
        }
        
        # Simulating User Input if the round is deadlocked (confidence gap < 10)
        if evaluation.get("is_deadlock"):
            print("\n>>> Simulated Human Gate: Round is deadlocked!")
            round_record["user_decision"] = "defender"  # Simulated vote
            round_record["user_comment"] = "Founder defense on safety certification resolves the scalability blocker."
            print(f"Simulated Vote: {round_record['user_decision']}")
            print(f"Simulated Comment: {round_record['user_comment']}")
            
        rounds_history.append(round_record)
        
    print("\n==================================================")
    print("STEP 5: Summoning Judge for Final Synthesis Verdict...")
    print("==================================================")
    
    judge_response = client.post("/api/debate/judge", json={
        "blueprint": blueprint,
        "rounds_history": rounds_history
    })
    assert judge_response.status_code == 200, f"Judge synthesis failed: {judge_response.text}"
    verdict = judge_response.json()
    
    print(f"\n[VERDICT]: {verdict.get('verdict')}")
    print(f"[VIABILITY SCORE]: {verdict.get('viability_score')}/100")
    print(f"[KEY INSIGHT]: {verdict.get('key_insight')}")
    print(f"[RATIONALE]: {verdict.get('verdict_rationale')}")
    print(f"[PIVOT SUGGESTION]: {verdict.get('pivot_suggestion')}")
    
    print("\n==================================================")
    print("TEST COMPLETED SUCCESSFULLY")
    print("==================================================")

if __name__ == "__main__":
    run_test()
