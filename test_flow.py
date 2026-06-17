import sys
import io

# Force UTF-8 stdout encoding for Windows terminal emoji print support
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import datetime
from unittest.mock import MagicMock

# Add project root to path
sys.path.insert(0, r"c:\Users\M.Kiran Kumar\OneDrive\Desktop\Bus Ticket booking system")

# Mock Streamlit session state
class MockSessionState(dict):
    def __getattr__(self, name):
        return self.get(name)
    def __setitem__(self, name, value):
        super().__setitem__(name, value)
    def __setattr__(self, name, value):
        self[name] = value

import streamlit as st
mock_state = MockSessionState()
mock_state["booking_state"] = {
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
mock_state["agent_log"] = []
st.session_state = mock_state

from agents.orchestrator import OrchestratorAgent

def run_test():
    orch = OrchestratorAgent()
    
    # 1. Search for buses
    print("\n--- STEP 1: Search ---")
    r = orch.process_message("Show me buses from New York to Boston tomorrow", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])
    
    # 2. Select bus
    print("\n--- STEP 2: Select Bus ---")
    from tools.bus_data import BusDatabase
    db = BusDatabase()
    tomorrow_str = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    buses = db.search("New York", "Boston", tomorrow_str)
    bus_id = buses[0]["id"] if buses else "BUS-UNKNOWN"
    
    r = orch.process_message(f"I want to book {bus_id}", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])
    
    # 3. Enter Name
    print("\n--- STEP 3: Enter Name ---")
    r = orch.process_message("My name is Kiran Kumar", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])
    
    # 4. Enter Email
    print("\n--- STEP 4: Enter Email ---")
    r = orch.process_message("kiran@example.com", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])
    
    # 5. Enter Phone
    print("\n--- STEP 5: Enter Phone ---")
    r = orch.process_message("1234567890", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])

    # 6. Enter Seat
    print("\n--- STEP 6: Enter Seat ---")
    r = orch.process_message("Seat-10", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])
    
    # 7. Pay
    print("\n--- STEP 7: Pay ---")
    r = orch.process_message("pay", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])

    # 8. Test support cancellation
    print("\n--- STEP 8: Support cancellation ---")
    booking_id = r["updated_state"].get("last_booking_id")
    r = orch.process_message(f"I want to cancel my ticket {booking_id}", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])

    # 9. Test AI Engineer advice
    print("\n--- STEP 9: AI Engineer advise ---")
    r = orch.process_message("how does prompt engineering work in this app?", [], "Simulation")
    print(f"Routed to: {r['agent']}")
    print(r["response"])

if __name__ == "__main__":
    run_test()
