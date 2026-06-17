import json
import re
import streamlit as st
from agents.base_agent import BaseAgent
from prompts.agent_prompts import ORCHESTRATOR_SYSTEM_PROMPT
from agents.search_agent import SearchAgent
from agents.booking_agent import BookingAgent
from agents.payment_agent import PaymentAgent
from agents.support_agent import SupportAgent, AIEngineerAgent

class OrchestratorAgent(BaseAgent):
    def __init__(self):
        super().__init__(ORCHESTRATOR_SYSTEM_PROMPT, "Master Orchestrator")
        
        # Instantiate worker agents
        self.workers = {
            "SearchAgent": SearchAgent(),
            "BookingAgent": BookingAgent(),
            "PaymentAgent": PaymentAgent(),
            "SupportAgent": SupportAgent(),
            "AIEngineerAgent": AIEngineerAgent()
        }

    def process_message(self, prompt, history, model_provider="Simulation", api_key=None):
        """Routes message to the correct worker agent, parses outputs, and returns result."""
        # Initialize booking state in session state if not existing
        if "booking_state" not in st.session_state:
            st.session_state.booking_state = {
                "source": None,
                "destination": None,
                "date": None,
                "bus_id": None,
                "seat_id": None,
                "passenger_name": None,
                "passenger_email": None,
                "passenger_phone": None,
                "booking_id": None,
                "price": None
            }
            
        # 1. Routing decision
        route = None
        reason = ""
        extracted = {}

        if model_provider != "Simulation" and api_key:
            # Call Orchestrator LLM to decide on routing (JSON mode)
            try:
                # Ask orchestrator LLM to output raw JSON in JSON mode
                llm_response = self.call_llm(prompt, history, model_provider, api_key, temperature=0.1, response_mime_type="application/json")
                
                # Strip markdown code blocks if any
                clean_response = re.sub(r'```(?:json)?\s*(.*?)\s*```', r'\1', llm_response, flags=re.DOTALL).strip()
                
                # Parse
                decision = json.loads(clean_response)
                route = decision.get("route", "SearchAgent")
                reason = decision.get("reason", "Decided by LLM Router.")
                extracted = decision.get("extracted_parameters", {})
                
                # Log routing info to streamlit state
                if "agent_log" in st.session_state:
                    st.session_state.agent_log.append(f"🧠 Orchestrator LLM routed to **{route}** ({reason})")
                    
            except Exception as e:
                # Fallback to simulation routing if LLM output fails to parse
                if "agent_log" in st.session_state:
                    st.session_state.agent_log.append(f"⚠️ Orchestrator LLM routing failed: {str(e)}. Falling back to Heuristics.")
                route, reason, extracted = self.run_simulation_router(prompt, history)
        else:
            # Use heuristic routing for Simulation Mode
            route, reason, extracted = self.run_simulation_router(prompt, history)
            if "agent_log" in st.session_state:
                st.session_state.agent_log.append(f"🧩 Heuristic router selected **{route}** ({reason})")

        # Ensure route exists in worker agents
        if route not in self.workers:
            route = "SearchAgent"

        # 2. Hydrate session state with extracted parameters
        state = st.session_state.booking_state
        for key, value in extracted.items():
            if value: # Only update if not empty/null
                # Special cases for formatting
                if key == "bus_id":
                    state[key] = value.upper()
                elif key == "booking_id":
                    state[key] = value.upper()
                elif key == "seat_id":
                    # Normalize Seat format
                    val_str = str(value)
                    if not val_str.lower().startswith("seat"):
                        state[key] = f"Seat-{val_str}"
                    else:
                        state[key] = val_str.title()
                else:
                    state[key] = value
                    
        st.session_state.booking_state = state

        # 3. Call the worker agent
        worker = self.workers[route]
        response_content = worker.run(prompt, history, model_provider, api_key)

        return {
            "agent": route,
            "reason": reason,
            "response": response_content,
            "updated_state": st.session_state.booking_state
        }

    def run_simulation_router(self, prompt, history):
        """Simple rules to decide routing and extract fields in Simulated/Keyless mode."""
        prompt_lower = prompt.lower()
        state = st.session_state.booking_state
        
        # Extracted parameters dict
        extracted = {}

        # Heuristic keywords mapping
        ai_engineer_words = ["architecture", "code", "gemini", "groq", "prompt", "llm", "engineer", "build", "system", "structure", "design", "agents"]
        support_words = ["cancel", "refund", "bag", "luggage", "policy", "wifi", "pet", "faq", "amenities", "late", "arrive"]
        payment_words = ["pay", "confirm", "card", "upi", "paypal", "billing", "checkout", "transaction"]
        
        # Extract matches first for more specific routing decisions
        bus_match = re.search(r'bus-\d+-\d+', prompt_lower)
        seat_match = re.search(r'seat[- ]?(\d+)', prompt_lower)
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', prompt)
        tkt_match = re.search(r'tkt-[a-fA-F0-9]+', prompt_lower)

        # 1. AI Engineer Agent Check
        if any(w in prompt_lower for w in ai_engineer_words):
            return "AIEngineerAgent", "User requested technical details, prompts, or AI architecture explanations.", {}

        # 2. Booking Agent Check: if user explicitly selects a bus/seat/email, or they are already booking
        # But verify it's not a payment intent
        is_paying = any(w in prompt_lower for w in payment_words)
        if (bus_match or seat_match or email_match) and not is_paying:
            if bus_match:
                extracted["bus_id"] = bus_match.group(0).upper()
            if seat_match:
                extracted["seat_id"] = f"Seat-{seat_match.group(1)}"
            if email_match:
                extracted["passenger_email"] = email_match.group(0)
            return "BookingAgent", "User is providing bus, seat, or passenger contact details.", extracted

        # 3. Payment Agent Check: checkout, transaction or pay confirm
        if is_paying or (state.get("booking_id") and not state.get("last_booking_id") and any(w in prompt_lower for w in ["yes", "ok", "pay"])):
            if tkt_match:
                extracted["booking_id"] = tkt_match.group(0).upper()
            return "PaymentAgent", "User is initiating checkout or providing payment confirmation.", extracted

        # 4. Support Agent Check: check-in bags, cancellation, FAQs (excludes "help" unless standalone or strictly support related)
        if any(w in prompt_lower for w in support_words) or (prompt_lower.strip() == "help"):
            if tkt_match:
                extracted["booking_id"] = tkt_match.group(0).upper()
            return "SupportAgent", "User query matches customer support FAQs or cancellation requests.", extracted

        # 5. Continued Booking Flow (if already has bus selected, route to Booking unless booking was already confirmed)
        if state.get("bus_id") and not state.get("last_booking_id"):
            return "BookingAgent", "Continuing booking details collection flow.", {}

        # 5. Default: Search Agent
        # Parse potential city names from prompt
        cities = ["bangalore", "chennai", "mumbai", "pune", "delhi", "jaipur", "hyderabad", "coimbatore"]
        found_cities = []
        for city in cities:
            if city in prompt_lower:
                found_cities.append(city.title())
        
        if len(found_cities) >= 2:
            extracted["source"] = found_cities[0]
            extracted["destination"] = found_cities[1]
        elif len(found_cities) == 1:
            extracted["source"] = found_cities[0]
            
        return "SearchAgent", "Defaulting to search agent to process route queries.", extracted
