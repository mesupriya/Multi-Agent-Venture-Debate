import json
from typing import Dict, Any, List
from app.utils.llm_client import AnthropicClient

class DiscoveryAgent:
    def __init__(self, llm_client: AnthropicClient):
        self.llm = llm_client

    async def assess_vagueness(self, raw_idea: str) -> Dict[str, Any]:
        """Determine if a startup idea is too vague and generate questions if it is."""
        system_prompt = (
            "You are the Idea Discovery Agent for a startup incubator. Your task is to analyze a founder's raw startup idea.\n"
            "Determine if the idea is detailed enough to proceed to market research. An idea is detailed enough only if it clearly specifies:\n"
            "1. The target audience (who is it for?)\n"
            "2. The core problem being solved\n"
            "3. The product type or solution (e.g., Mobile App, B2B SaaS, Web platform)\n\n"
            "If these details are missing, ambiguous, or extremely vague (e.g., 'I want to build a mobile app', 'An AI platform'), "
            "classify the idea as vague (is_vague = true) and generate exactly 3-5 specific questions to gather the missing information. "
            "Make the questions concrete and, where appropriate, provide a list of multiple-choice suggestions.\n\n"
            "Format your output as a valid JSON object with the following keys:\n"
            " - 'is_vague': boolean (true if details are missing, false if the idea is already specific).\n"
            " - 'reason': a brief explanation of why the idea was classified as vague or detailed.\n"
            " - 'questions': a list of objects, each representing a question, containing:\n"
            "     - 'id': a short string (e.g., 'q1', 'q2')\n"
            "     - 'text': the question text (e.g., 'Who is the primary target customer?')\n"
            "     - 'choices': a list of strings representing multiple-choice suggestions (optional, empty if open text question)."
        )

        user_prompt = f"Startup Idea: {raw_idea}"
        json_response = await self.llm.generate_json_response(system_prompt, user_prompt)

        try:
            parsed = json.loads(json_response)
            return {
                "is_vague": bool(parsed.get("is_vague", False)),
                "reason": parsed.get("reason", ""),
                "questions": parsed.get("questions", [])
            }
        except Exception as e:
            print(f"Error parsing Discovery vagueness assessment: {e}. Raw: {json_response}")
            # Safe default fallback
            return {
                "is_vague": True,
                "reason": "Failed to parse classification; defaulting to guided discovery.",
                "questions": [
                    {
                        "id": "q1",
                        "text": "What type of product or platform is this?",
                        "choices": ["Mobile App", "B2B SaaS", "Web Platform", "E-commerce", "Other"]
                    },
                    {
                        "id": "q2",
                        "text": "Who is the primary target customer for this service?",
                        "choices": ["Consumers", "Businesses", "Students", "Doctors", "Enterprises"]
                    },
                    {
                        "id": "q3",
                        "text": "What is the primary problem you are solving?",
                        "choices": []
                    }
                ]
            }

    async def generate_blueprint_and_prototype(self, raw_idea: str, answers: List[Dict[str, str]]) -> Dict[str, Any]:
        """Compile raw idea and answers into a structured Startup Blueprint and conceptual Prototype Preview."""
        system_prompt = (
            "You are the Startup Architect Agent. Your goal is to take a startup idea and any clarification answers "
            "provided by the founder, and generate a structured, professional Startup Blueprint and a conceptual Prototype Preview.\n\n"
            "Format your output as a valid JSON object with the following exact keys:\n"
            " - 'blueprint': an object containing:\n"
            "     - 'name': a suggested creative startup name\n"
            "     - 'industry': the industry category (e.g., Healthcare, FinTech, Education)\n"
            "     - 'product_type': the platform format (e.g., Mobile App, B2B SaaS, Web Marketplace)\n"
            "     - 'target_audience': a detailed description of the target customer segment\n"
            "     - 'problem': a concise description of the core pain point\n"
            "     - 'solution': how the product solves the pain point\n"
            "     - 'revenue_model': how the startup makes money (e.g., subscription, marketplace fees, ads)\n"
            "     - 'key_features': a list of exactly 4 core features\n"
            "     - 'unique_value_proposition': the main reason this stands out from competitors\n"
            " - 'prototype': an object containing:\n"
            "     - 'product_summary': a 1-2 sentence description of the prototype concept\n"
            "     - 'user_journey': a short walkthrough of the main user flow\n"
            "     - 'primary_screens': a list of 3-4 key screens in the app\n"
            "     - 'key_workflows': a list of 2 key workflows or automations\n"
            "     - 'mvp_features': a list of 3-4 features included in the Minimum Viable Product"
        )

        formatted_answers = []
        for ans in answers:
            formatted_answers.append(f"Question: {ans.get('question')}\nAnswer: {ans.get('answer')}")
        answers_str = "\n\n".join(formatted_answers)

        user_prompt = (
            f"Original Idea: {raw_idea}\n\n"
            f"Founder Clarification Answers:\n{answers_str}"
        )

        json_response = await self.llm.generate_json_response(system_prompt, user_prompt)

        try:
            parsed = json.loads(json_response)
            return {
                "blueprint": parsed.get("blueprint", {}),
                "prototype": parsed.get("prototype", {})
            }
        except Exception as e:
            print(f"Error parsing Startup Blueprint JSON: {e}. Raw: {json_response}")
            # Safe fallback structure
            return {
                "blueprint": {
                    "name": "Project Blueprint",
                    "industry": "General",
                    "product_type": "Digital Product",
                    "target_audience": "General users",
                    "problem": "Unspecified problem",
                    "solution": raw_idea,
                    "revenue_model": "Subscription",
                    "key_features": ["User accounts", "Core dashboard", "Settings", "Data export"],
                    "unique_value_proposition": "Custom tailored experience."
                },
                "prototype": {
                    "product_summary": "A digital solution built around the founder's initial concept.",
                    "user_journey": "User logs in, accesses dashboard, and performs core features.",
                    "primary_screens": ["Dashboard Screen", "Details Screen", "Profile Settings"],
                    "key_workflows": ["User onboarding", "Data updates"],
                    "mvp_features": ["Core system", "Database connection"]
                }
            }
