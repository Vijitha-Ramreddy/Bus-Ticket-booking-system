import re
import streamlit as st
from agents.base_agent import BaseAgent
from prompts.agent_prompts import SUPPORT_AGENT_SYSTEM_PROMPT, AI_ENGINEER_AGENT_SYSTEM_PROMPT
from tools.bus_data import BusDatabase

class SupportAgent(BaseAgent):
    def __init__(self):
        super().__init__(SUPPORT_AGENT_SYSTEM_PROMPT, "Support Agent")
        self.db = BusDatabase()

    def run(self, prompt, history, model_provider="Simulation", api_key=None):
        return self.call_llm(prompt, history, model_provider, api_key)

    def simulate_response(self, prompt, history):
        prompt_lower = prompt.lower()
        
        # Check cancellation intent
        if any(word in prompt_lower for word in ["cancel", "refund", "annul"]):
            # Extract booking ID
            tkt_match = re.search(r'tkt-[a-fA-F0-9]+', prompt_lower)
            booking_id = None
            if tkt_match:
                booking_id = tkt_match.group(0).upper()
            else:
                # Check state
                state = st.session_state.get("booking_state", {})
                booking_id = state.get("booking_id") or state.get("last_booking_id")

            if not booking_id:
                return "I can certainly help you cancel a ticket. Could you please provide your **Booking ID** (e.g. TKT-XXXXXX)?"

            # Run cancellation
            res = self.db.cancel_booking(booking_id)
            if res["success"]:
                return f"✅ **Cancellation Confirmed: Booking ID {booking_id}**\n\n{res['message']}\n\nOur refund policies state:\n- 100% refund for cancellations done >24 hours prior to departure.\n- ₹100 fee applied for cancellations within 24 hours of departure."
            else:
                return f"❌ Cancellation failed: {res.get('message')}"

        # General policy questions
        if "bag" in prompt_lower or "luggage" in prompt_lower or "limit" in prompt_lower:
            return ("💼 **Baggage Policy**:\n\n"
                    "Each passenger is allowed:\n"
                    "- **1 Check-in Bag** (up to 20kg / 44lbs)\n"
                    "- **1 Cabin Handbag** (up to 7kg / 15lbs)\n\n"
                    "Additional bags can be added for ₹200 per bag at the terminal.")
            
        elif "refund" in prompt_lower or "policy" in prompt_lower:
            return ("📝 **Refund and Cancellation Policy**:\n\n"
                    "- **More than 24 hours before departure**: 100% refund.\n"
                    "- **Within 24 hours of departure**: Refund issued minus a ₹100 processing fee.\n"
                    "- **After departure**: Tickets are non-refundable and cannot be rescheduled.")
            
        elif "wifi" in prompt_lower or "wi-fi" in prompt_lower or "internet" in prompt_lower or "amenities" in prompt_lower or "charger" in prompt_lower or "outlet" in prompt_lower:
            return ("⚡ **On-board Amenities**:\n\n"
                    "All our buses are equipped with:\n"
                    "- Free high-speed Wi-Fi\n"
                    "- Dedicated power outlets (USB and AC) at every seat\n"
                    "- Climate control / Air Conditioning\n"
                    "- Reclining seats\n"
                    "- Complimentary bottled water")
            
        elif "pet" in prompt_lower or "dog" in prompt_lower or "cat" in prompt_lower:
            return ("🐶 **Pet Policy**:\n\n"
                    "For passenger safety and comfort, only small certified service animals with proper documentation are permitted on board. Standard pets are unfortunately not allowed.")
            
        elif "time" in prompt_lower or "arrive" in prompt_lower or "early" in prompt_lower:
            return ("⏰ **Arrival Time**:\n\n"
                    "We recommend arriving at the boarding terminal at least **15 minutes** before your scheduled departure time to allow for boarding and baggage checks. Buses depart promptly.")
        
        else:
            return ("👋 **How can I help you?**\n\n"
                    "I am the Customer Support Agent. You can ask me about:\n"
                    "- Refund and cancellation rules\n"
                    "- Baggage allowances\n"
                    "- On-board amenities (Wi-Fi, outlets)\n"
                    "- Pet policies\n"
                    "- Cancelling a specific ticket (specify your Booking ID)")


class AIEngineerAgent(BaseAgent):
    def __init__(self):
        super().__init__(AI_ENGINEER_AGENT_SYSTEM_PROMPT, "AI Engineer Agent")

    def run(self, prompt, history, model_provider="Simulation", api_key=None):
        return self.call_llm(prompt, history, model_provider, api_key)

    def simulate_response(self, prompt, history):
        prompt_lower = prompt.lower()
        
        if "prompt" in prompt_lower or "system prompt" in prompt_lower:
            return ("⚙️ **Prompt Engineering & System Prompt Layout**\n\n"
                    "To build a system like this, writing clear and highly bounded system prompts is essential. Here is the exact structure we use for the **Orchestrator Agent**:\n\n"
                    "```markdown\n"
                    "You are the Master Orchestrator Agent for a Multi-Agent Bus Ticket Booking System.\n"
                    "Your job is to read the conversation history, analyze the user's intent, and decide which specialized Agent should handle the request.\n\n"
                    "The available specialist agents are:\n"
                    "1. SearchAgent: handles route searches\n"
                    "2. BookingAgent: collects details & reserves\n"
                    "3. PaymentAgent: processes transactions\n"
                    "4. SupportAgent: handles policies & cancellations\n"
                    "5. AIEngineerAgent: teaches the user how to build the app\n\n"
                    "You must respond ONLY with a JSON object in the following format:\n"
                    "{\n"
                    "    \"route\": \"SearchAgent\" | \"BookingAgent\" | ...,\n"
                    "    \"reason\": \"Brief explanation\",\n"
                    "    \"extracted_parameters\": { ... }\n"
                    "}\n"
                    "```\n\n"
                    "💡 **Prompting Tips for building your own Apps**:\n"
                    "1. **Few-Shot Prompting**: Provide 2-3 examples of exact inputs and outputs in your prompt (e.g. showing JSON inputs and expected JSON outputs). This forces the LLM to follow the formatting strictly.\n"
                    "2. **Guardrails**: Explicitly write `'Do not include markdown wrappers'` or `'Output absolute raw JSON only'` to make parser libraries less error-prone.\n"
                    "3. **State Injections**: Dynamically format variables (e.g. `{passenger_name}`) inside the system prompt during execution so the LLM always has the correct application state.")
            
        elif "architecture" in prompt_lower or "how" in prompt_lower or "agents" in prompt_lower or "structure" in prompt_lower:
            return ("🏗️ **Multi-Agent Architecture Blueprint**\n\n"
                    "This system uses an **Orchestrator-Worker Router pattern**. Here is how the flow works:\n\n"
                    "1. **Streamlit UI (`app.py`)** receives the message and sends it to the Orchestrator.\n"
                    "2. **Orchestrator Agent (`agents/orchestrator.py`)** runs first. It inspects the chat context + state and returns a routing decision in JSON.\n"
                    "3. **Specialist Worker** (e.g. `BookingAgent`) is loaded based on the routing decision.\n"
                    "4. The Worker Agent generates the response. If needed, it interacts with the **Mock Database (`tools/bus_data.py`)** to read/write state.\n"
                    "5. The final output is returned to the UI, and the updated database states are re-rendered on the sidebar immediately.\n\n"
                    "```\n"
                    "               ┌─────────────────┐\n"
                    "               │  Streamlit UI   │\n"
                    "               └────────┬────────┘\n"
                    "                        │\n"
                    "            ┌───────────▼───────────┐\n"
                    "            │  Orchestrator Agent   ├─► Read/Write State\n"
                    "            └───────────┬───────────┘\n"
                    "                        │ (Router JSON)\n"
                    "         ┌──────────────┼──────────────┐\n"
                    "         ▼              ▼              ▼\n"
                    "   SearchAgent    BookingAgent    PaymentAgent ...\n"
                    "         │              │              │\n"
                    "         └──────────────┼──────────────┘\n"
                    "                        ▼\n"
                    "              [Mock Database Utility]\n"
                    "```\n\n"
                    "Feel free to ask me for specific code snippets, how to set up Streamlit, or how to call the free Gemini/Groq libraries!")

        elif "code" in prompt_lower or "python" in prompt_lower or "gemini" in prompt_lower or "groq" in prompt_lower:
            return ("🐍 **Python Code Snippet: Calling Gemini Free Tier**\n\n"
                    "Here is a simple template to write a prompt runner using Google's free Gemini API:\n\n"
                    "```python\n"
                    "import google.generativeai as genai\n\n"
                    "def ask_gemini(system_prompt, user_prompt, api_key):\n"
                    "    # Configure API\n"
                    "    genai.configure(api_key=api_key)\n"
                    "    \n"
                    "    # Create model with system instruction\n"
                    "    model = genai.GenerativeModel(\n"
                    "        model_name='gemini-1.5-flash',\n"
                    "        system_instruction=system_prompt\n"
                    "    )\n"
                    "    \n"
                    "    # Generate response\n"
                    "    response = model.generate_content(user_prompt)\n"
                    "    return response.text\n"
                    "```\n\n"
                    "💡 *Tip:* Gemini's free tier has a generous limit of **15 RPM (Requests Per Minute)** and **1 million tokens per day**, making it perfect for development and prototyping!")

        else:
            return ("🤖 **AI Engineering & Prompting Consultant**\n\n"
                    "I am the AI Engineer Agent. I'm here to explain how this multi-agent ticket system is built and help you prompt LLMs. You can ask me:\n"
                    "- **'Show me the architecture'**: to see how the Orchestrator, Worker agents, and Database connect.\n"
                    "- **'How does prompting work?'**: to get system prompts, few-shot structures, and tips.\n"
                    "- **'Show Gemini python code'**: to see code scripts for connecting to free API endpoints.\n"
                    "- **'Explain state hydration'**: to learn how UI elements link with agent memories.")
