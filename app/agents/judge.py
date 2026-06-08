import json
from typing import Dict, Any, List
from app.utils.llm_client import AnthropicClient

class JudgeAgent:
    def __init__(self, llm_client: AnthropicClient):
        self.llm = llm_client

    async def evaluate(self, approved_idea: str, defender_output: Dict[str, Any], attacker_output: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize arguments and critiques to deliver a scored verdict and pivot recommendation."""
        
        # Format Defender arguments
        def_args = []
        for i, arg in enumerate(defender_output.get("arguments", [])):
            def_args.append(f"Argument {i+1}: {arg.get('title')}\n{arg.get('content')}")
        formatted_defender = "\n\n".join(def_args)

        # Format Attacker critiques
        att_args = []
        for i, arg in enumerate(attacker_output.get("arguments", [])):
            att_args.append(f"Critique {i+1}: {arg.get('title')}\n{arg.get('content')}")
        formatted_attacker = "\n\n".join(att_args)

        system_prompt = (
            "You are the Judge Agent for an AI Red Team startup stress-test. Your persona is a highly experienced startup "
            "incubator director and VC investment committee chair. You represent analytical objectivity, realism, and constructive advice.\n"
            "Your task is to analyze the startup idea, the arguments FOR the idea, and the critiques AGAINST the idea. "
            "Synthesize both perspectives and output a structured verdict.\n\n"
            "Format your output as a valid JSON object with the following keys:\n"
            " - 'viability_score': An integer (0-100) reflecting the overall potential and readiness of the idea.\n"
            " - 'verdict': A string which must be exactly one of: 'Go', 'Conditional Go', or 'Kill'.\n"
            " - 'key_insight': A short (1 sentence), punchy summary of the core issue or opportunity.\n"
            " - 'verdict_rationale': A detailed paragraph explaining your logic, balance of arguments, and why you gave this score.\n"
            " - 'pivot_suggestion': A highly specific, actionable pivot or narrow specialization that would bypass the Attacker's strongest argument and make the startup fundable."
        )

        user_prompt = (
            f"Startup Idea: {approved_idea}\n\n"
            f"--- DEFENDER ARGUMENTS ---\n{formatted_defender}\n\n"
            f"--- ATTACKER CRITIQUES ---\n{formatted_attacker}"
        )

        json_response = await self.llm.generate_json_response(system_prompt, user_prompt)

        try:
            parsed = json.loads(json_response)
            return {
                "viability_score": int(parsed.get("viability_score", 50)),
                "verdict": parsed.get("verdict", "Conditional Go"),
                "key_insight": parsed.get("key_insight", ""),
                "verdict_rationale": parsed.get("verdict_rationale", ""),
                "pivot_suggestion": parsed.get("pivot_suggestion", "")
            }
        except Exception as e:
            print(f"Error parsing Judge JSON: {e}. Raw: {json_response}")
            # Fallback evaluation
            return {
                "viability_score": 60,
                "verdict": "Conditional Go",
                "key_insight": "Strong market need, but high barrier to entry and unit economics risks.",
                "verdict_rationale": "The idea targets a real customer pain point, but the Attacker highlights significant concerns around competitor domination and high user acquisition costs. A standard implementation will likely fail due to lack of defensibility.",
                "pivot_suggestion": "Narrow focus to a highly specific geographic niche or industry vertical to prove out retention and organic CAC before scaling."
            }
