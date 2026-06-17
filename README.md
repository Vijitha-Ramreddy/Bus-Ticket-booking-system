# 🚌 Multi-Agent Bus Ticket Booking System

A state-of-the-art conversational travel booking portal powered by a coordinated team of specialized AI agents. Built using **Streamlit**, **Python**, and the modern **Google GenAI** and **Groq** APIs, this project demonstrates an Orchestrator-Worker architecture that allows users to search for buses, book seats, process payments, and ask support questions in natural language.

---

## 🌟 How It Is Helpful

This project resolves standard clunky travel booking interfaces by replacing them with a friendly, conversational assistant. Key benefits include:
- **Intelligent Routing**: Users don't need to navigate multiple tabs; a Master Orchestrator routes their queries to the right agent automatically.
- **Visual + Conversational Hybrid**: Combines natural chat dialogue with an interactive, live-updating sidebar seat map and ledger viewer.
- **Keyless Simulation Fallback**: Fully functional offline "Simulation Mode" (no API keys required), making it easy to test, demonstrate, or deploy for free.
- **Robust State Memory**: Hydrates user context dynamically. Clicking a seat on the visual sidebar map immediately updates the agent's memory.

---

## 🛠️ Key Features

1. **Master Orchestrator Agent**: Inspects user intent and routing parameters using structured JSON modes to hand off control to specialist worker agents.
2. **Search Agent**: Parses origins, destinations, and dates (supporting natural words like `"tomorrow"`, `"Friday"`, or standard date formats) to display schedules in a clean tabular view.
3. **Booking Agent**: Step-by-step detail gathering (Name, Email, Phone, Seat) and real-time database locks on seat selection.
4. **Payment Agent**: Simulated billing confirmation that compiles and displays a premium ASCII Digital Boarding Pass upon completion.
5. **Support Agent**: Handles cancellations, refund deductions, and general FAQs (baggage allowance, Wi-Fi amenities, pet policies).
6. **AI Engineer Agent**: A educational sandbox assistant explaining prompt structures, JSON schemas, and python SDK code snippets for the app.
7. **Interactive Live Seat Grid**: Visual 24-seat layout indicating Available (🟢), Selected Hold (🟡), and Sold Out (🔴) statuses.

---

## 💻 How to Run This Project (Developer Guide)

Follow these steps to run the application on your local machine:

### 1. Prerequisites
Ensure you have **Python 3.9+** installed on your system.

### 2. Set Up the Environment
Open a terminal in the project's root folder and activate the pre-configured virtual environment:
```powershell
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1

# On Linux/macOS:
source venv/bin/activate
```

### 3. Install Dependencies
Ensure all packages, including the modern `google-genai` SDK, are up-to-date:
```bash
pip install -r requirements.txt
```

### 4. Run the Streamlit Application
Start the Streamlit development server:
```bash
streamlit run app.py
```
This will open the application in your default web browser automatically (usually at `http://localhost:8501`).

### 5. API Configurations (Optional)
By default, the system boots into **Simulation Mode** (Free, no keys needed). To enable AI language model behaviors:
- Select **Gemini** or **Groq** in the sidebar's **AI Engine Provider** dropdown.
- Input your API Key in the password input fields. You can also populate a `.env` file with `GEMINI_API_KEY` or `GROQ_API_KEY` for automatic loading.

---

## 👤 How to Use This Project (User Guide)

Once the application is running, users can interact with the system using these simple steps:

### Step 1: Search for a Bus
Type your origin, destination, and travel date in the chat input.
* *Example prompt:* `"I want to travel from Bangalore to Chennai tomorrow"` or `"Show me buses to Jaipur on Friday"`

### Step 2: Select a Bus
The Search Agent will render a table of available routes. Choose a **Bus ID** (e.g. `BUS-XXXXXXXX-001`) and enter it.
* *Example prompt:* `"I want to book BUS-20260618-001"`

### Step 3: Provide Passenger Details
The Booking Agent will ask for your **Full Name**, **Email Address**, and **Phone Number** one-by-one. Reply directly.

### Step 4: Pick a Seat
You can choose a seat in two ways:
- **Visual Sidebar**: Click any green seat button in the **Interactive Seat Layout** sidebar grid.
- **Chat Input**: Type your selection in chat (e.g., `"Seat-5"`).
*Note: Changing your selected seat will automatically release the previous hold in the database to prevent duplicate seat locks.*

### Step 5: Process Payment
Once all details are complete, the agent will hold the seat and ask you to pay. Confirm by typing:
* *Example prompt:* `"pay"` or `"confirm payment"`
*The system will verify the payment, finalize the booking in the ledger, and present your Digital Boarding Pass.*

### Step 6: Customer Support & Cancellations
At any point, you can ask general questions or request a refund:
- *Baggage Rules:* `"What is the baggage limit?"`
- *Cancellation:* `"Please cancel my ticket TKT-XXXXXX"` (the system automatically releases the seat back to available inventory).
