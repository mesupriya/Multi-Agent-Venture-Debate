import os
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from app.config import settings

class LLMClient:
    def __init__(self):
        # Dynamically support both OpenAI and Anthropic APIs
        self.openai_key = settings.openai_api_key
        self.anthropic_key = settings.anthropic_api_key
        
        self.openai_client = AsyncOpenAI(api_key=self.openai_key) if self.openai_key else None
        self.anthropic_client = AsyncAnthropic(api_key=self.anthropic_key) if self.anthropic_key else None
        
        # Models can be configured via environment variables
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620")
        
        self.temperature = settings.temperature

    async def generate_response(self, system_prompt: str, user_prompt: str, max_tokens: int = 4000, json_mode: bool = False) -> str:
        """Call either OpenAI (priority) or Anthropic Claude depending on configuration."""
        
        # 1. Use OpenAI if key is present
        if self.openai_client:
            try:
                extra_args = {}
                if json_mode:
                    extra_args["response_format"] = {"type": "json_object"}
                
                # GPT-4o-mini has a limit on max_tokens for output (usually 4096)
                tokens_limit = max_tokens if max_tokens <= 4096 else 4096
                
                response = await self.openai_client.chat.completions.create(
                    model=self.openai_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=tokens_limit,
                    **extra_args
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"OpenAI API call error: {e}")
                return f"Error communicating with OpenAI: {e}"

        # 2. Fallback to Anthropic if key is present
        elif self.anthropic_client:
            try:
                message = await self.anthropic_client.messages.create(
                    model=self.anthropic_model,
                    max_tokens=max_tokens,
                    temperature=self.temperature,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_prompt}
                    ]
                )
                return message.content[0].text
            except Exception as e:
                print(f"Anthropic API call error: {e}")
                return f"Error communicating with Claude: {e}"

        # 3. Graceful mock generator for offline/unconfigured key mode
        else:
            if "JSON" in system_prompt or "json" in system_prompt or "object" in system_prompt:
                if "is_vague" in system_prompt:
                    if "hospital" in user_prompt.lower() or "predict" in user_prompt.lower() or "saas" in user_prompt.lower():
                        return (
                            '{"is_vague": false, "reason": "The idea is detailed, specifying hospitals as the target audience and predictive no-show analytics as the core problem.", "questions": []}'
                        )
                    else:
                        return (
                            '{"is_vague": true, "reason": "The idea is extremely vague and lacks a target audience and industry specifications.", '
                            '"questions": ['
                            '{"id": "q1", "text": "What type of product or platform is this?", "choices": ["Mobile App", "B2B SaaS", "Web Platform", "E-commerce", "Other"]},'
                            '{"id": "q2", "text": "Who is the primary target customer for this service?", "choices": ["Consumers", "Businesses", "Students", "Doctors", "Enterprises"]},'
                            '{"id": "q3", "text": "What main problem are you solving for these users?", "choices": []},'
                            '{"id": "q4", "text": "How do you plan to make money?", "choices": ["Subscription", "One-time purchase", "Ads", "Marketplace fees", "Freemium"]}'
                            ']}'
                        )
                elif "Startup Architect" in system_prompt or "generate_blueprint" in system_prompt:
                    return (
                        '{"blueprint": {'
                        '"name": "Textbookly",'
                        '"industry": "Education",'
                        '"product_type": "Mobile Application",'
                        '"target_audience": "College students buying/selling textbooks",'
                        '"problem": "Textbooks are too expensive and trading on campus is unorganized.",'
                        '"solution": "A mobile peer-to-peer textbook marketplace with instant payouts.",'
                        '"revenue_model": "10% transaction fee on sales.",'
                        '"key_features": ["Peer-to-peer listings", "Instant mobile payouts", "In-app secure messaging", "Campus geo-location filters"],'
                        '"unique_value_proposition": "Enables instant cash payouts for notes and books within verified campus zones."'
                        '},'
                        '"prototype": {'
                        '"product_summary": "A campus-focused mobile commerce app bringing safety and instant liquidity to student trades.",'
                        '"user_journey": "A student lists a book, another buys it in-app, they meet on campus, and the seller receives instant payout immediately.",'
                        '"primary_screens": ["Onboarding & Verified email sign-up", "Marketplace feed with filters", "Create Listing form", "In-app Wallet & Cash-out"],'
                        '"key_workflows": ["Instant payout processing via Stripe Connect", "Scan barcode to autofill textbook metadata"],'
                        '"mvp_features": ["Verified .edu email registration", "Basic listing creation", "Secure campus meeting points selector"]'
                        '}}'
                    )
                elif "final response" in system_prompt and "Defender" in system_prompt:
                    return (
                        '{"final_response": "Our platform integrates note sharing and tutor booking directly, turning safety and convenience into a holistic educational suite that free classifieds cannot replicate."}'
                    )
                elif "counter" in system_prompt and "Attacker" in system_prompt:
                    return (
                        '{"counter": "Safety is rarely a monetizable feature in textbooks. Most students simply meet in daylight public campus locations for free."}'
                    )
                elif "rebuttal" in system_prompt and "Defender" in system_prompt:
                    return (
                        '{"rebuttal": "While zero-fee options exist, they lack physical safety guarantees and buyer protection, which parents and students are willing to pay a premium for."}'
                    )
                elif "makes a claim" in system_prompt or ("Defender Agent" in system_prompt and "claim" in system_prompt):
                    return (
                        '{"title": "Localized Trust Advantage",'
                        '"content": "By restricting signups to verified campus domains, we build a high-trust peer environment that generic platforms cannot match.",'
                        '"citations": ["https://example.com/market-focus"]}'
                    )
                elif "directly attacks" in system_prompt or ("Attacker Agent" in system_prompt and "attack" in system_prompt):
                    return (
                        '{"title": "Zero-Fee Alternative Dominance",'
                        '"content": "Students are extremely price-sensitive. Local Facebook groups and Craigslist offer transaction fee-free trading, making a 10% fee app uncompetitive.",'
                        '"citations": ["https://example.com/churn-data"]}'
                    )
                elif "evaluator" in system_prompt or "strength score" in system_prompt or "Evaluate" in system_prompt:
                    if "Revenue" in user_prompt or "Feasibility" in user_prompt:
                        # Clear Winner
                        return '{"defender_score": 85, "attacker_score": 55, "evidence_quality": 80, "confidence_gap": 30, "winner": "defender", "is_deadlock": false}'
                    else:
                        # Deadlock/Close
                        return '{"defender_score": 75, "attacker_score": 78, "evidence_quality": 85, "confidence_gap": 3, "winner": "tie", "is_deadlock": true}'
                elif "rounds_history" in system_prompt or "viability_score" in system_prompt:
                    return (
                        '{"viability_score": 72, "verdict": "Conditional Go", '
                        '"key_insight": "High demand for student convenience, but structural churn limits long-term platform defensibility.", '
                        '"verdict_rationale": "The instant-pay feature solves a real cash-flow paint point for students. However, the Attacker highlights a major systemic risk: 100% cohort churn every four years. General incumbents also represent high defensive walls.", '
                        '"pivot_suggestion": "Pivot to narrow focus on verified STEM-only tutoring at a single large university (like UT Austin) first. Verify the cohort retention and NPS before scaling to textbooks or notes."}'
                    )
                elif "Overview Agent" in system_prompt or "battle_topics" in system_prompt:
                    return (
                        '{"summary": "A specialized mobile marketplace tailored for college students, '
                        'facilitating the transaction of academic notes, textbooks, and tutoring sessions with instant payouts.", '
                        '"market_context": "The college peer-to-peer commerce market is growing but fragmented, '
                        'heavily dependent on localized platforms like campus-specific groups and general classifieds.", '
                        '"battle_topics": ['
                        '{"topic": "Uniqueness", "description": "Whether this solution is unique compared to general options like Facebook Marketplace."},'
                        '{"topic": "Competition", "description": "Incumbents have huge network effects and low fee structures."},'
                        '{"topic": "Market Demand", "description": "Students are seasonal purchasers, leading to low annual transaction volume per user."},'
                        '{"topic": "Revenue Model", "description": "10% transaction fee might deter price-sensitive student traders."},'
                        '{"topic": "Customer Acquisition", "description": "High graduation churn requires constant user re-acquisition."},'
                        '{"topic": "Technical Feasibility", "description": "Handling instant payment rails and verification without fraud losses."},'
                        '{"topic": "Regulation", "description": "Compliance with financial transaction regulations on campus networks."},'
                        '{"topic": "Scalability", "description": "Expanding model to other campuses requires high localization effort."}'
                        ']}'
                    )
                elif "queries" in system_prompt:
                    return (
                        '{"queries": ["student marketplace competitors", "textbook marketplace growth trends", '
                        '"failed college tutoring startups", "peer to peer payment transaction fees", '
                        '"student tutoring insurance regulations", "student marketplace user retention trends"]}'
                    )
                elif "arguments" in system_prompt:
                    if "Defender" in system_prompt or "Founder" in system_prompt or "passionate" in system_prompt:
                        return (
                            '{"arguments": ['
                            '{"title": "Unserved Segment Focus", "content": "General marketplaces neglect campus nuances like verified emails and instant micro-payments.", "citations": ["https://example.com/market-focus"]}, '
                            '{"title": "High Velocity Transacting", "content": "Instant payouts address the immediate cash-flow needs of typical college students.", "citations": ["https://example.com/student-cash-flow"]}, '
                            '{"title": "Low CAC via Campus Networks", "content": "Acquisition is driven natively by student groups, fraternity networks, and campus clubs.", "citations": []}, '
                            '{"title": "High Trust Environment", "content": "Limiting sign-ups to verified college email domains creates a trusted peer-to-peer environment.", "citations": []}'
                            ']}'
                        )
                    else:
                        return (
                            '{"arguments": ['
                            '{"title": "Existential Churn Threat", "content": "The student customer base undergoes a complete 100% replacement every 4 years, resulting in a constant CAC struggle.", "citations": ["https://example.com/churn-data"]}, '
                            '{"title": "Formidable incumbents", "content": "Established general options (Facebook Marketplace, Handshake, TaskRabbit) have massive network effects.", "citations": ["https://example.com/incumbents"]}, '
                            '{"title": "High Liability and Fraud Risks", "content": "Peer tutoring and instant payment rails are highly prone to chargebacks and quality control issues.", "citations": []}, '
                            '{"title": "Low Purchase Frequency", "content": "Notes and textbooks are seasonal purchases, leading to low annual transaction volume per user.", "citations": []}'
                            ']}'
                        )
            return "Mock LLM Response: Neither OpenAI nor Anthropic API keys are configured."

    async def generate_json_response(self, system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> str:
        """Call LLM specifying JSON output format."""
        if self.openai_client:
            # OpenAI natively forces JSON output
            return await self.generate_response(system_prompt, user_prompt, max_tokens=max_tokens, json_mode=True)
        else:
            # Claude or mock fallback require suffix prompt constraints
            json_system = system_prompt + "\n\nCRITICAL: You must return ONLY a valid JSON object. Do not include markdown formatting like ```json ... ```, do not include any conversational text outside the JSON. Start with '{' and end with '}'."
            return await self.generate_response(json_system, user_prompt, max_tokens=max_tokens)

# Alias to AnthropicClient for full backward compatibility across agent files
AnthropicClient = LLMClient
