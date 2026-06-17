import re
import streamlit as st
from agents.base_agent import BaseAgent
from prompts.agent_prompts import BOOKING_AGENT_SYSTEM_PROMPT
from tools.bus_data import BusDatabase

class BookingAgent(BaseAgent):
    def __init__(self):
        super().__init__(BOOKING_AGENT_SYSTEM_PROMPT, "Booking Agent")
        self.db = BusDatabase()

    def run(self, prompt, history, model_provider="Simulation", api_key=None):
        # Format the system prompt with the current state to keep the LLM context hydrated
        state = st.session_state.get("booking_state", {})
        
        # Release old seat if they changed it
        old_booking_id = state.get("booking_id")
        if old_booking_id and state.get("seat_id"):
            old_booking = self.db.get_booking(old_booking_id)
            if old_booking and old_booking.get("seat_id") != state["seat_id"]:
                self.db.cancel_booking(old_booking_id)
                state["booking_id"] = None
                st.session_state.booking_state = state

        # If all details are present, reserve it now
        if (state.get("bus_id") and state.get("seat_id") and 
            state.get("passenger_name") and state.get("passenger_email") and 
            state.get("passenger_phone") and not state.get("booking_id")):
            res = self.db.reserve_seat(
                bus_id=state["bus_id"],
                date_str=state["date"],
                seat_id=state["seat_id"],
                passenger_name=state["passenger_name"],
                passenger_email=state["passenger_email"],
                passenger_phone=state["passenger_phone"]
            )
            if res["success"]:
                state["booking_id"] = res["booking"]["booking_id"]
                state["price"] = res["booking"]["price"]
                st.session_state.booking_state = state

        formatted_prompt = BOOKING_AGENT_SYSTEM_PROMPT.format(
            bus_id=state.get("bus_id") or "Not Selected",
            date=state.get("date") or "Not Selected",
            source=state.get("source") or "Not Selected",
            destination=state.get("destination") or "Not Selected",
            passenger_name=state.get("passenger_name") or "Not Provided",
            passenger_email=state.get("passenger_email") or "Not Provided",
            passenger_phone=state.get("passenger_phone") or "Not Provided",
            seat_id=state.get("seat_id") or "Not Selected"
        )
        self.system_prompt = formatted_prompt
        return self.call_llm(prompt, history, model_provider, api_key)

    def simulate_response(self, prompt, history):
        state = st.session_state.get("booking_state", {})
        
        # 1. Parse details from the user's current prompt
        prompt_lower = prompt.lower()
        
        # Extract Bus ID
        bus_match = re.search(r'bus-\d+-\d+', prompt_lower)
        if bus_match:
            state["bus_id"] = bus_match.group(0).upper()
            st.session_state.booking_state = state
            
        # Extract Seat ID (e.g. "Seat-12" or "seat 12" or "12")
        seat_match = re.search(r'seat[- ]?(\d+)', prompt_lower)
        if seat_match:
            state["seat_id"] = f"Seat-{seat_match.group(1)}"
            st.session_state.booking_state = state
        elif prompt.strip().isdigit():
            # If the user typed just a number, treat it as a seat selection
            num = int(prompt.strip())
            if 1 <= num <= 24:
                state["seat_id"] = f"Seat-{num}"
                st.session_state.booking_state = state

        # Extract Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', prompt)
        if email_match:
            state["passenger_email"] = email_match.group(0)
            st.session_state.booking_state = state

        # Extract Phone (7-15 digits, optional +, spaces, hyphens)
        phone_match = re.search(r'(\+?\d[\d -]{6,12}\d)', prompt)
        if phone_match and not any(x in phone_match.group(0) for x in ["bus", "seat", "tkt"]):
            state["passenger_phone"] = phone_match.group(0).strip()
            st.session_state.booking_state = state

        # Extract Name: if they provide their email/phone or say "my name is X"
        name_match = re.search(r"(?:my name is|i am|this is)\s+([a-zA-Z\s]+)", prompt_lower)
        if name_match:
            state["passenger_name"] = name_match.group(1).title().strip()
            st.session_state.booking_state = state
        elif len(prompt.split()) <= 3 and not any(x in prompt_lower for x in ["yes", "no", "pay", "bus", "seat", "tkt", "help", "cancel"]) and not email_match and not phone_match and not prompt.strip().isdigit():
            # If they just entered a short string and we are prompting for name, treat it as their name
            # Let's check if the previous message asked for name
            last_agent_msg = ""
            for chat in reversed(history):
                if chat["role"] == "assistant":
                    last_agent_msg = chat["content"].lower()
                    break
            if "name" in last_agent_msg or "who is traveling" in last_agent_msg:
                state["passenger_name"] = prompt.title().strip()
                st.session_state.booking_state = state

        # 2. Check for missing details step by step
        if not state.get("bus_id"):
            return "Please select a **Bus ID** from the search results to start booking (e.g. 'I want to book BUS-XXXX')."

        # If a bus is selected, get its details
        bus_details = self.db.get_bus_details(state["bus_id"], state.get("date"))
        if not bus_details:
            return f"Hmm, I couldn't find details for bus **{state['bus_id']}**. Could you double check the Bus ID?"

        if not state.get("passenger_name"):
            return "To book this bus, please tell me your **Full Name**."

        if not state.get("passenger_email"):
            return f"Thank you, {state['passenger_name']}. What is your **Email Address** for receiving the ticket?"

        if not state.get("passenger_phone"):
            return "And your **Phone Number**?"

        if not state.get("seat_id"):
            # Suggest some available seats
            available_seats = [seat_id for seat_id, info in bus_details["seats"].items() if info["status"] == "available"]
            suggested = available_seats[:6]
            return (f"Perfect. Now, please select a seat. You can select one from the **interactive seat map in the sidebar** "
                    f"or type your selection.\n\n"
                    f"**Available seats include**: {', '.join(suggested)}...\n\n"
                    f"Which seat would you like?")

        # Check if selected seat is available
        seat_status = bus_details["seats"].get(state["seat_id"], {}).get("status")
        if seat_status != "available" and state.get("booking_id") is None:
            available_seats = [seat_id for seat_id, info in bus_details["seats"].items() if info["status"] == "available"]
            suggested = available_seats[:6]
            return (f"Sorry, **{state['seat_id']}** is already taken. Please choose another seat.\n\n"
                    f"**Available seats**: {', '.join(suggested)}")

        # 3. Complete the reservation
        # If the reservation has not been created yet in run() due to missing parameters on entry,
        # try to run it here.
        booking_id = state.get("booking_id")
        if not booking_id:
            res = self.db.reserve_seat(
                bus_id=state["bus_id"],
                date_str=state["date"],
                seat_id=state["seat_id"],
                passenger_name=state["passenger_name"],
                passenger_email=state["passenger_email"],
                passenger_phone=state["passenger_phone"]
            )
            if res["success"]:
                state["booking_id"] = res["booking"]["booking_id"]
                state["price"] = res["booking"]["price"]
                st.session_state.booking_state = state
                booking_id = state["booking_id"]
            else:
                return f"Booking failed: {res.get('message', 'Unknown error')}"

        booking = self.db.get_booking(booking_id)
        if booking:
            return (f"🎉 **Seat Reserved Successfully!**\n\n"
                    f"Passenger: **{booking['passenger_name']}**\n"
                    f"Seat: **{booking['seat_id']}** on **{state['bus_id']}**\n"
                    f"Fare: **₹{booking['price']}**\n"
                    f"Booking ID: **{booking['booking_id']}**\n\n"
                    f"Your seat is held. Please type **'pay'** or confirm your payment method to complete your booking.")
        else:
            return "Booking failed: Could not retrieve booking details. Please try again."
