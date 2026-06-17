import sys
import io
import os
import datetime

# Force UTF-8 stdout encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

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

def reset_state():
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
from tools.bus_data import BusDatabase

def run_tests():
    db = BusDatabase()
    
    # ------------------ TEST 1: Heuristic Routing for "Help" keyword ------------------
    print("\n--- TEST 1: Heuristic Routing Overrides ---")
    reset_state()
    orch = OrchestratorAgent()
    
    # "help me book seat 5" should route to BookingAgent, not SupportAgent
    r1 = orch.process_message("help me book seat 5", [], "Simulation")
    print(f"Prompt: 'help me book seat 5' -> Routed to: {r1['agent']} (Expected: BookingAgent)")
    assert r1['agent'] == "BookingAgent", "Failed Test 1: Should route to BookingAgent"
    
    # "help me find a bus" should route to SearchAgent
    r2 = orch.process_message("help me find a bus from Bangalore to Chennai", [], "Simulation")
    print(f"Prompt: 'help me find a bus...' -> Routed to: {r2['agent']} (Expected: SearchAgent)")
    assert r2['agent'] == "SearchAgent", "Failed Test 1: Should route to SearchAgent"
    
    # Standalone "help" should still route to SupportAgent
    r3 = orch.process_message("help", [], "Simulation")
    print(f"Prompt: 'help' -> Routed to: {r3['agent']} (Expected: SupportAgent)")
    assert r3['agent'] == "SupportAgent", "Failed Test 1: Should route to SupportAgent"

    # ------------------ TEST 2: Seat Release on Seat Change ------------------
    print("\n--- TEST 2: Seat Release on Seat Change ---")
    reset_state()
    # Perform a full booking mock up to seat reservation
    tomorrow_str = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    buses = db.search("Bangalore", "Chennai", tomorrow_str)
    bus_id = buses[0]["id"]
    
    st.session_state.booking_state["bus_id"] = bus_id
    st.session_state.booking_state["passenger_name"] = "Test User"
    st.session_state.booking_state["passenger_email"] = "test@example.com"
    st.session_state.booking_state["passenger_phone"] = "9876543210"
    st.session_state.booking_state["seat_id"] = "Seat-5"
    
    # Trigger first reservation
    print("Reserving Seat-5...")
    r_book1 = orch.process_message("please book my seat", [], "Simulation")
    booking_id = st.session_state.booking_state["booking_id"]
    print(f"First Booking: {booking_id} | Seat: {st.session_state.booking_state['seat_id']}")
    
    # Verify Seat-5 is reserved in DB
    bus_details = db.get_bus_details(bus_id, tomorrow_str)
    print(f"DB seat map status for Seat-5: {bus_details['seats']['Seat-5']['status']}")
    assert bus_details['seats']['Seat-5']['status'] == "reserved", "Failed Test 2: Seat-5 should be reserved"
    
    # Now user changes seat to Seat-6
    print("User changes selected seat to Seat-6...")
    st.session_state.booking_state["seat_id"] = "Seat-6"
    r_book2 = orch.process_message("change my seat to Seat-6", [], "Simulation")
    new_booking_id = st.session_state.booking_state["booking_id"]
    print(f"New Booking: {new_booking_id} | Seat: {st.session_state.booking_state['seat_id']}")
    
    # Verify Seat-5 is released (available) and Seat-6 is reserved
    bus_details = db.get_bus_details(bus_id, tomorrow_str)
    print(f"DB seat map status for Seat-5: {bus_details['seats']['Seat-5']['status']} (Expected: available)")
    print(f"DB seat map status for Seat-6: {bus_details['seats']['Seat-6']['status']} (Expected: reserved)")
    assert bus_details['seats']['Seat-5']['status'] == "available", "Failed Test 2: Seat-5 should have been freed"
    assert bus_details['seats']['Seat-6']['status'] == "reserved", "Failed Test 2: Seat-6 should be reserved"

    # ------------------ TEST 3: Security Checkout Barricade ------------------
    print("\n--- TEST 3: Security Checkout Barricade ---")
    reset_state()
    # Try to pay without a booking in session. There might be bookings in DB, but state has none.
    r_pay = orch.process_message("pay", [], "Simulation")
    print(f"Response: {r_pay['response']}")
    assert "don't have an active booking session" in r_pay['response'], "Failed Test 3: Security check did not block anonymous payment"

    # ------------------ TEST 4: Date Parsing Improvements ------------------
    print("\n--- TEST 4: Date Parsing ---")
    reset_state()
    
    # Test DD-MM-YYYY format
    r_date1 = orch.process_message("from Bangalore to Chennai on 25-12-2026", [], "Simulation")
    print(f"DD-MM-YYYY Search Date: {st.session_state.booking_state['date']} (Expected: 2026-12-25)")
    assert st.session_state.booking_state['date'] == "2026-12-25", "Failed Test 4: Could not parse DD-MM-YYYY format"
    
    # Test Day of the week
    reset_state()
    r_date2 = orch.process_message("from Bangalore to Chennai on Friday", [], "Simulation")
    parsed_date = datetime.datetime.strptime(st.session_state.booking_state['date'], "%Y-%m-%d").date()
    print(f"Day of the Week (Friday) Parsed Date: {st.session_state.booking_state['date']} | Weekday idx: {parsed_date.weekday()} (Expected: 4)")
    assert parsed_date.weekday() == 4, "Failed Test 4: Day of the week was not resolved to Friday (weekday 4)"

    print("\n✅ All tests passed successfully!")

if __name__ == "__main__":
    run_tests()
