# Walkthrough: Multi-Agent Bus Ticket Booking System

We have successfully built and verified a Multi-Agent Bus Ticket Booking System featuring a premium Streamlit dashboard, a mock transaction database, and a dynamic Orchestrator-worker intelligence router.

---

## 🛠️ Changes Implemented

We created the following files under `c:\Users\M.Kiran Kumar\OneDrive\Desktop\Bus Ticket booking system`:

1. **[requirements.txt](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/requirements.txt)**: Python package requirements (Streamlit, Gemini API, Groq, Pandas).
2. **[.env.example](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/.env.example)**: Setup templates for Google Gemini and Groq API keys.
3. **[tools/bus_data.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/tools/bus_data.py)**: The in-memory/session-state database of schedules, pricing, seat lists, and active booking ledgers.
4. **[prompts/agent_prompts.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/prompts/agent_prompts.py)**: Specialized system prompts for the routing Orchestrator, Search, Booking, Payment, Support, and AI Engineer Agents.
5. **[agents/base_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/base_agent.py)**: Central client loader for Gemini / Groq LLMs with auto-fallback to simulation modes if keys are not configured.
6. **[agents/search_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/search_agent.py)**: Handles route searching and renders results as Markdown tables.
7. **[agents/booking_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/booking_agent.py)**: Gathers passenger details step-by-step and reserves seats.
8. **[agents/payment_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/payment_agent.py)**: Handles mock transaction processing and prints ASCII boarding passes.
9. **[agents/support_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/support_agent.py)**: Contains the `SupportAgent` (FAQ & cancellations) and the `AIEngineerAgent` (guides users on prompt engineering and building agents).
10. **[agents/orchestrator.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/orchestrator.py)**: Handles routing logic (supports JSON routing in LLM mode, and heuristic keyword routing in Simulation mode).
11. **[app.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/app.py)**: Streamlit application frontend with a modern chat layout, interactive seating grid, live database queries, and a diagnostic agent workflow logger.

---

## 🧪 Verification & Testing Results

### 1. Automated Flow Tests
We ran a comprehensive verification script ([test_flow.py](file:///C:/Users/M.Kiran%20Kumar/.gemini/antigravity-ide/brain/ea9d22bc-f850-4fb2-a6d9-ccfb37744dd4/scratch/test_flow.py)) representing a complete booking journey:
- **Search Query**: "Show me buses from New York to Boston tomorrow"
  - *Result*: Successfully routed to `SearchAgent` and generated schedule table.
- **Select Bus**: "I want to book BUS-XXXXXXXX-001"
  - *Result*: Successfully routed to `BookingAgent` and started name collection.
- **Provide Name, Email, Phone**:
  - *Result*: Step-by-step parameter gathering and seat reservation.
- **Select Seat**: "Seat-10"
  - *Result*: Registered seat to passenger and generated a payment request with ticket ID.
- **Pay**: "pay"
  - *Result*: Routed to `PaymentAgent`, processed mock billing, and printed a beautifully formatted ASCII boarding pass.
- **Cancellation**: "I want to cancel my ticket..."
  - *Result*: Routed to `SupportAgent`, freed up the seat, and logged the cancellation.
- **AI Consultation**: "how does prompt engineering work in this app?"
  - *Result*: Routed to `AIEngineerAgent`, returned architectural blueprints and custom Gemini python instructions.

All steps passed successfully with zero errors.

### 2. Manual UI Spin-up
The Streamlit dev server is successfully running in the background:
- **Local URL**: [http://localhost:8501](http://localhost:8501)
- **Status**: RUNNING

---

## 🚀 How to Run locally

1. Navigate to the project folder:
   ```bash
   cd "c:\Users\M.Kiran Kumar\OneDrive\Desktop\Bus Ticket booking system"
   ```
2. Activate the virtual environment:
   - **PowerShell**: `.\venv\Scripts\Activate.ps1`
   - **Command Prompt**: `.\venv\Scripts\activate.bat`
3. Run the application:
   ```bash
   streamlit run app.py
   ```
4. Paste your free Gemini or Groq key in the sidebar if you wish to use live LLMs, or keep it set to **Simulation** for instant testing.
