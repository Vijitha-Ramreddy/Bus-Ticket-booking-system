# Multi-Agent Bus Ticket Booking System Implementation Plan

This plan outlines the design and implementation of a Multi-Agent Bus Ticket Booking System. The system uses a conversational Streamlit interface, allowing the user to search for buses, book seats, make payments, and ask support questions, guided by a multi-agent backend. 

To ensure it is accessible, the system will support free APIs (Google Gemini Free Tier and Groq Free Tier) and feature a local **Simulated Agent Mode** that runs without any API key.

---

## User Review Required

> [!IMPORTANT]
> - **API Keys**: Users can run the application immediately using the "Simulated Agent Mode" (local heuristic fallback). To use actual LLMs, they will need to input a free Gemini API Key or Groq API Key in the UI sidebar or set it in a `.env` file.
> - **Mock Database**: Since we are using free API keys, we will use a local in-memory/JSON-file database to simulate bus inventories, bookings, and payment status, so that no external paid ticket services are needed.

---

## Open Questions

- *Do you have a preferred default route (e.g. New York to Boston, Bangalore to Chennai) for the mock data?* (We will pre-populate the mock database with a few standard routes and schedules).
- *Would you like the UI to include a visual seating layout chart for buses, or is a text-based grid selection preferred?* (We plan to build a beautiful visual grid for seat selection directly in the Streamlit sidebar/app).

---

## Proposed Changes

We will create the project inside the workspace directory `c:/Users/M.Kiran Kumar/OneDrive/Desktop/Bus Ticket booking system`.

### 1. Root Configurations & Streamlit Frontend

#### [NEW] [requirements.txt](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/requirements.txt)
Defines all Python dependencies including `streamlit`, `google-generativeai`, `groq`, `python-dotenv`, and `pandas`.

#### [NEW] [.env.example](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/.env.example)
A template `.env` file showing how to configure the Google Gemini API key or Groq API key.

#### [NEW] [app.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/app.py)
The primary Streamlit entrypoint. It will render:
- A modern chat interface.
- A sidebar dashboard displaying live bus database states, booked seats, and an interactive seat map.
- Configuration settings (select API: Gemini, Groq, or Simulation; API key fields).
- Multi-agent state visualization (showing which agent is currently active).

---

### 2. Mock Backend Database & Tools

#### [NEW] [tools/bus_data.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/tools/bus_data.py)
Implements mock operations on bus schedules:
- `search_buses(source, destination, date)`
- `get_bus_seats(bus_id)`
- `reserve_seat(bus_id, seat_number, passenger_name, passenger_email)`
- `confirm_payment(booking_id, card_details)`
- `get_booking_status(booking_id)`

---

### 3. Agent Prompts Configuration

#### [NEW] [prompts/agent_prompts.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/prompts/agent_prompts.py)
System prompts for our agents:
- **Orchestrator**: Evaluates user input and session context to route to the appropriate agent (Search, Booking, Payment, Support).
- **Search Agent**: Translates passenger queries into source, destination, and date.
- **Booking Agent**: Structured prompts to extract customer details step-by-step.
- **Payment Agent**: Prompt to process mock transactions and format receipt outputs.
- **Support Agent**: FAQ parser with policy knowledge (refunds, bags, etc.).

---

### 4. Agent Implementations

#### [NEW] [agents/orchestrator.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/orchestrator.py)
Main intelligence router. Maintains conversational memory, processes agent handoffs, and invokes corresponding agents.

#### [NEW] [agents/search_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/search_agent.py)
Interacts with the search database to show options.

#### [NEW] [agents/booking_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/booking_agent.py)
Guides seat booking and stores registration data in session state.

#### [NEW] [agents/payment_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/payment_agent.py)
Collects billing details, marks ticket paid, and generates receipt.

#### [NEW] [agents/support_agent.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/support_agent.py)
Answers bus policy FAQs.

---

## Verification Plan

### Automated/Unit Verification
- Test file execution scripts inside a python environment to ensure mock database operations (`tools/bus_data.py`) function correctly (updating seats, registering tickets, retrieving history).
- Verify LLM integrations using short test scripts.

### Manual Verification
1. Run `streamlit run app.py`.
2. Select "Simulated Mode" or input a Gemini API Key.
3. Test User Flow:
   - Ask: "What buses do you have from New York to Boston tomorrow?"
   - Verify: Search agent displays available buses.
   - Ask: "I want to book the 9 AM bus."
   - Verify: Booking agent starts asking for passenger name, seat choice, etc.
   - Follow prompts: complete booking, make payment, and view final ticket generation.
   - Ask support question: "What is your refund policy?"
   - Verify: Support agent responds with the mock company policy.
