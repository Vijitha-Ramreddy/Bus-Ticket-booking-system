import streamlit as st
import os
import pandas as pd
import datetime
import base64
from dotenv import load_dotenv

# Load env variables if present
load_dotenv()

def get_base64_image(image_path):
    try:
        if os.path.exists(image_path):
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode()
    except Exception:
        pass
    return ""

img_base64 = get_base64_image("bus_icon.png")

# App Page Configurations
st.set_page_config(
    page_title="Multi-Agent Bus Booking System",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Theme state initialization & early sidebar toggle to eliminate rendering lag
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

theme_choice = st.sidebar.toggle("☀️ Light Theme Mode", value=(st.session_state.theme == "light"))
st.session_state.theme = "light" if theme_choice else "dark"

# Custom Premium Styling depending on active theme
if st.session_state.theme == "dark":
    st.markdown("""
    <style>
        /* Google Fonts */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Space+Grotesk:wght@400;500;700&display=swap');
        
        * {
            font-family: 'Outfit', sans-serif;
        }
        
        .stApp {
            background-color: #060713;
            color: #e2e8f0;
        }
        
        /* Header styling */
        .app-header {
            background: linear-gradient(135deg, #0f1123, #070914);
            padding: 24px;
            border-radius: 16px;
            border: 1px solid rgba(6, 182, 212, 0.25);
            margin-bottom: 24px;
            box-shadow: 0 8px 32px 0 rgba(6, 182, 212, 0.15);
        }
        
        .app-title {
            font-family: 'Space Grotesk', sans-serif;
            font-weight: 700;
            font-size: 2.2rem;
            background: linear-gradient(90deg, #06b6d4, #a855f7);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }
        
        .app-subtitle {
            color: #94a3b8;
            font-size: 1rem;
            margin-top: 8px;
            margin-bottom: 0;
        }
        
        /* Sidebar custom styles */
        section[data-testid="stSidebar"] {
            background-color: #080a16 !important;
            border-right: 1px solid #16192e;
        }
        
        .sidebar-card {
            background-color: #0f1123;
            padding: 16px;
            border-radius: 12px;
            border: 1px solid #1c1e36;
            margin-bottom: 16px;
        }
        
        .sidebar-header {
            font-family: 'Space Grotesk', sans-serif;
            color: #06b6d4;
            font-weight: 600;
            font-size: 1.1rem;
            margin-bottom: 12px;
            border-bottom: 1px solid #1c1e36;
            padding-bottom: 8px;
        }

        /* Agent status bubble */
        .agent-pill {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.85rem;
            font-weight: 600;
            color: #ffffff;
            margin-bottom: 8px;
        }
        
        /* Custom button tweaks */
        .stButton>button {
            border-radius: 8px !important;
            transition: all 0.2s ease-in-out !important;
        }
    </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <style>
        /* Google Fonts */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Space+Grotesk:wght@400;500;700&display=swap');
        
        * {
            font-family: 'Outfit', sans-serif;
        }
        
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
        }
        
        /* Force dark text color for contrast in light mode */
        h1, h2, h3, h4, h5, h6, p, label, .stMarkdown, [data-testid="stMarkdownContainer"] {
            color: #0f172a !important;
        }
        
        /* Header styling */
        .app-header {
            background: linear-gradient(135deg, #ffffff, #f1f5f9);
            padding: 24px;
            border-radius: 16px;
            border: 1px solid #e2e8f0;
            margin-bottom: 24px;
            box-shadow: 0 8px 32px 0 rgba(15, 23, 42, 0.05);
        }
        
        .app-title {
            font-family: 'Space Grotesk', sans-serif;
            font-weight: 700;
            font-size: 2.2rem;
            background: linear-gradient(90deg, #1d4ed8, #7c3aed);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }
        
        .app-subtitle {
            color: #475569 !important;
            font-size: 1rem;
            margin-top: 8px;
            margin-bottom: 0;
        }
        
        /* Sidebar custom styles */
        section[data-testid="stSidebar"] {
            background-color: #f1f5f9 !important;
            border-right: 1px solid #cbd5e1;
        }
        
        /* Fix text elements inside sidebar */
        section[data-testid="stSidebar"] * {
            color: #0f172a !important;
        }
        
        .sidebar-card {
            background-color: #ffffff;
            padding: 16px;
            border-radius: 12px;
            border: 1px solid #cbd5e1;
            margin-bottom: 16px;
        }
        
        .sidebar-header {
            font-family: 'Space Grotesk', sans-serif;
            color: #1d4ed8 !important;
            font-weight: 600;
            font-size: 1.1rem;
            margin-bottom: 12px;
            border-bottom: 1px solid #cbd5e1;
            padding-bottom: 8px;
        }

        /* Agent status bubble */
        .agent-pill {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.85rem;
            font-weight: 600;
            color: #ffffff !important; /* Keep white text inside agent pill */
            margin-bottom: 8px;
        }
        
        /* Custom button tweaks */
        .stButton>button {
            border-radius: 8px !important;
            transition: all 0.2s ease-in-out !important;
        }
    </style>
    """, unsafe_allow_html=True)

# Imports from backend
from tools.bus_data import BusDatabase
from agents.orchestrator import OrchestratorAgent

# State Initializations
db = BusDatabase()
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "👋 Welcome to **Bus Transit Agentic Portal**!\n\nI am the Master Orchestrator, coordinating a team of specialized AI agents to help you:\n- 🔍 **Search schedules** (e.g. *'What buses are available from Bangalore to Chennai tomorrow?'*)\n- 🎫 **Book tickets & seats** (e.g. *'I want to book seat 5 on BUS-XXXX'*)\n- 💳 **Confirm mock payments**\n- 🛠️ **Explain agent architecture & prompting** (*'How does this agent router work?'* or *'Show Gemini code'*)\n- 📞 **Customer support & cancellations** (*'What is your refund policy?'*)\n\nHow can I help you today?", "agent": "Master Orchestrator"}
    ]

if "booking_state" not in st.session_state:
    st.session_state.booking_state = {
        "source": None,
        "destination": None,
        "date": (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
        "bus_id": None,
        "seat_id": None,
        "passenger_name": None,
        "passenger_email": None,
        "passenger_phone": None,
        "booking_id": None,
        "price": None
    }

if "agent_log" not in st.session_state:
    st.session_state.agent_log = []

# Sidebar Configurations
st.sidebar.markdown('<div class="sidebar-header">🛠️ Configuration Settings</div>', unsafe_allow_html=True)

# Theme toggle moved to the top of the script to prevent rendering lag

# API Mode selection
model_provider = st.sidebar.selectbox(
    "AI Engine Provider",
    ["Simulation", "Gemini", "Groq"],
    index=0,
    help="Simulation Mode is free and requires no key. Gemini and Groq connect to actual LLM free tiers."
)

api_key = None
if model_provider == "Gemini":
    env_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.sidebar.text_input("Gemini API Key", value=env_key, type="password", help="Get a free key from AI Studio")
    if not api_key:
        st.sidebar.info("💡 No Gemini Key provided. Running in simulation fallback.")
elif model_provider == "Groq":
    env_key = os.getenv("GROQ_API_KEY", "")
    api_key = st.sidebar.text_input("Groq API Key", value=env_key, type="password", help="Get a free key from Groq Console")
    if not api_key:
        st.sidebar.info("💡 No Groq Key provided. Running in simulation fallback.")

# Action buttons
col_reset_chat, col_reset_db = st.sidebar.columns(2)
if col_reset_chat.button("Clear Conversation", use_container_width=True):
    st.session_state.messages = [st.session_state.messages[0]]
    st.session_state.agent_log = []
    st.rerun()

if col_reset_db.button("Reset DB State", use_container_width=True):
    if os.path.exists("db.json"):
        try:
            os.remove("db.json")
        except Exception:
            pass
    if "bus_db" in st.session_state:
        del st.session_state.bus_db
    if "bookings_db" in st.session_state:
        del st.session_state.bookings_db
    st.session_state.booking_state = {
        "source": None,
        "destination": None,
        "date": (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
        "bus_id": None,
        "seat_id": None,
        "passenger_name": None,
        "passenger_email": None,
        "passenger_phone": None,
        "booking_id": None,
        "price": None
    }
    db._initialize_db()
    st.session_state.agent_log = []
    st.sidebar.success("Database and Session reset!")
    st.rerun()

# ----------------- LIVE SEAT MAP VIEW -----------------
st.sidebar.markdown('<div class="sidebar-header">💺 Interactive Seat Layout</div>', unsafe_allow_html=True)

state = st.session_state.booking_state
selected_bus_id = state.get("bus_id")
travel_date = state.get("date")

if selected_bus_id:
    bus_details = db.get_bus_details(selected_bus_id, travel_date)
    if bus_details:
        st.sidebar.markdown(f"**Bus:** `{selected_bus_id}` ({bus_details['from']} ➔ {bus_details['to']})")
        st.sidebar.markdown(f"**Departure:** {bus_details['departure']} | **Price:** ₹{bus_details['price']}")
        
        # Draw seat map
        seats = bus_details["seats"]
        
        # Inform how to select
        st.sidebar.caption("🟢 Green = Available | 🟡 Yellow = Reserved (Your hold) | 🔴 Red = Sold out. Click to select available:")
        
        # Grid of seats: 6 rows of 4 seats (2 columns, Aisle, 2 columns)
        # Seats are numbered 1 to 24
        for r in range(6):
            cols = st.sidebar.columns([1, 1, 0.4, 1, 1])
            
            # Helper to draw seat buttons
            def draw_seat(seat_num, col_idx):
                seat_name = f"Seat-{seat_num}"
                seat_info = seats.get(seat_name, {"status": "available"})
                
                # Check status
                if seat_info["status"] == "booked":
                    cols[col_idx].button(f"🚫 {seat_num}", key=f"btn-{seat_name}", disabled=True, use_container_width=True)
                elif seat_info["status"] == "reserved" or state.get("seat_id") == seat_name:
                    if cols[col_idx].button(f"👤 {seat_num}", key=f"btn-{seat_name}", type="primary", use_container_width=True):
                        # Allow deselection or changing
                        state["seat_id"] = seat_name
                        st.session_state.booking_state = state
                        st.rerun()
                else:
                    if cols[col_idx].button(f" Seat {seat_num}", key=f"btn-{seat_name}", use_container_width=True):
                        # Select seat
                        state["seat_id"] = seat_name
                        st.session_state.booking_state = state
                        # Run database hold if details exist, or just set selected seat
                        st.rerun()
            
            # Layout seats: Row 1 has Seat 1, 2, Aisle, 3, 4
            draw_seat(4*r + 1, 0)
            draw_seat(4*r + 2, 1)
            # cols[2] is the Aisle spacer
            cols[2].markdown("<div style='text-align:center; padding-top:6px; color:#475569;'>|</div>", unsafe_allow_html=True)
            draw_seat(4*r + 3, 3)
            draw_seat(4*r + 4, 4)
            
        # Clear selected seat button
        if state.get("seat_id"):
            if st.sidebar.button(f"Clear Selected Seat ({state['seat_id']})", use_container_width=True):
                state["seat_id"] = None
                st.session_state.booking_state = state
                st.rerun()
    else:
        st.sidebar.info("Bus details not found. Search for a route first.")
else:
    st.sidebar.info("Select a bus first by searching and selecting a **Bus ID** in chat.")

# ----------------- INTERNAL WORKFLOW LOG -----------------
st.sidebar.markdown('<div class="sidebar-header">⚙️ Multi-Agent Activity Logger</div>', unsafe_allow_html=True)
if st.session_state.agent_log:
    for log in reversed(st.session_state.agent_log[-8:]):
        st.sidebar.caption(log)
else:
    st.sidebar.caption("Activity will appear as agents cooperate.")

# ----------------- RENDER SYSTEM STATE VARIABLES -----------------
st.sidebar.markdown('<div class="sidebar-header">📊 Active Agent State Memory</div>', unsafe_allow_html=True)
st.sidebar.json({k: v for k, v in state.items() if v is not None})


# ----------------- MAIN UI -----------------

# Page title header
if img_base64:
    st.markdown(f"""
    <div class="app-header" style="display: flex; align-items: center; gap: 20px;">
        <img src="data:image/png;base64,{img_base64}" width="70" style="border-radius: 12px; border: 2px solid #06b6d4; box-shadow: 0 0 15px rgba(6, 182, 212, 0.4);" />
        <div>
            <h1 class="app-title" style="margin: 0; line-height: 1.2;">Bus Transit AI Agentic Portal</h1>
            <p class="app-subtitle" style="margin: 4px 0 0 0;">A state-of-the-art Multi-Agent booking assistant powered by Google Gemini & Groq APIs.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="app-header">
        <h1 class="app-title">🚌 Bus Transit AI Agentic Portal</h1>
        <p class="app-subtitle">A state-of-the-art Multi-Agent booking assistant powered by Google Gemini & Groq APIs.</p>
    </div>
    """, unsafe_allow_html=True)

# Layout main page
col_chat, col_db = st.columns([1.8, 1.2])

# Left column: Chat interface
with col_chat:
    st.subheader("💬 Chat with booking agent team")
    
    # Display conversation messages
    for msg in st.session_state.messages:
        # Determine background color/label based on agent
        agent = msg.get("agent", "User")
        
        avatar_map = {
            "Master Orchestrator": "🧠",
            "Search Agent": "🔍",
            "Booking Agent": "🎫",
            "Payment Agent": "💳",
            "Support Agent": "📞",
            "AI Engineer Agent": "🤖",
            "User": "👤"
        }
        
        with st.chat_message(msg["role"], avatar=avatar_map.get(agent, "👤")):
            if agent != "User":
                color_map = {
                    "Master Orchestrator": "#6366f1",
                    "Search Agent": "#06b6d4",
                    "Booking Agent": "#a855f7",
                    "Payment Agent": "#10b981",
                    "Support Agent": "#ec4899",
                    "AI Engineer Agent": "#f59e0b"
                }
                pill_color = color_map.get(agent, "#64748b")
                st.markdown(f'<span class="agent-pill" style="background-color: {pill_color};">{agent}</span>', unsafe_allow_html=True)
            st.markdown(msg["content"])

    # Chat Input
    user_input = st.chat_input("Tell me what route or booking query you have...")

    if user_input:
        # 1. Print User message
        st.session_state.messages.append({"role": "user", "content": user_input, "agent": "User"})
        st.chat_message("user", avatar="👤").markdown(user_input)
        
        # 2. Process message using Orchestrator
        with st.spinner("Agent team is coordinating..."):
            orchestrator = OrchestratorAgent()
            
            # Format history for the agent call
            history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
            
            # Process response
            result = orchestrator.process_message(
                prompt=user_input,
                history=history,
                model_provider=model_provider,
                api_key=api_key
            )
            
            response_agent = result["agent"]
            response_text = result["response"]
            
            st.session_state.messages.append({
                "role": "assistant",
                "content": response_text,
                "agent": {
                    "SearchAgent": "Search Agent",
                    "BookingAgent": "Booking Agent",
                    "PaymentAgent": "Payment Agent",
                    "SupportAgent": "Support Agent",
                    "AIEngineerAgent": "AI Engineer Agent"
                }.get(response_agent, "Master Orchestrator")
            })
            
            st.rerun()

# Right column: Active databases & ticket viewer
with col_db:
    st.subheader("📋 Transit Database Viewer")
    
    # 1. Available Buses
    st.markdown("##### 🚌 Live Bus Inventory (Date: " + state.get("date", str(datetime.date.today())) + ")")
    buses_list = db.get_or_create_date_buses(state.get("date", datetime.date.today().strftime("%Y-%m-%d")))
    
    # Format inventory as DataFrame for display
    bus_rows = []
    for b in buses_list:
        bus_rows.append({
            "Bus ID": b["id"],
            "Route": f"{b['from']} ➔ {b['to']}",
            "Departure": b["departure"],
            "Fare": f"₹{b['price']}",
            "Seats Avail": f"{b['available_seats_count']}/24"
        })
    df_buses = pd.DataFrame(bus_rows)
    st.dataframe(df_buses, use_container_width=True, hide_index=True)
    
    # 2. Active Bookings Database
    st.markdown("##### 🎫 Booking Ledger (Global)")
    all_bookings = db.get_all_bookings()
    if all_bookings:
        booking_rows = []
        for bk in all_bookings:
            booking_rows.append({
                "TKT ID": bk["booking_id"],
                "Passenger": bk["passenger_name"],
                "Route": f"{bk['from']}➔{bk['to']}",
                "Seat": bk["seat_id"],
                "Fare": f"₹{bk['price']}",
                "Status": "🟢 Confirmed" if bk["status"] == "confirmed" else "🟡 Pending" if bk["status"] == "pending_payment" else "🔴 Cancelled"
            })
        df_bookings = pd.DataFrame(booking_rows)
        st.dataframe(df_bookings, use_container_width=True, hide_index=True)
    else:
        st.info("No active tickets in ledger yet. Once seats are reserved, they will appear here.")
        
    # 3. Quick Tips panel
    st.markdown("""
    <div class="sidebar-card" style="margin-top: 24px;">
        <h4 style="color:#818cf8; margin-top:0; font-family:'Space Grotesk'">🤖 AI Engineer Prompt Sandbox</h4>
        <p style="font-size: 0.9rem; color:#94a3b8;">You can ask the agent team questions about its own engineering structure! Try typing:</p>
        <ul style="font-size: 0.88rem; color:#cbd5e1; padding-left:20px;">
            <li><i>"Show me the system prompt"</i></li>
            <li><i>"Explain the multi-agent architecture"</i></li>
            <li><i>"How does JSON routing work?"</i></li>
            <li><i>"Show me python code for Gemini API"</i></li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
