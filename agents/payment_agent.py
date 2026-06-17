import re
import streamlit as st
from agents.base_agent import BaseAgent
from prompts.agent_prompts import PAYMENT_AGENT_SYSTEM_PROMPT
from tools.bus_data import BusDatabase

class PaymentAgent(BaseAgent):
    def __init__(self):
        super().__init__(PAYMENT_AGENT_SYSTEM_PROMPT, "Payment Agent")
        self.db = BusDatabase()

    def run(self, prompt, history, model_provider="Simulation", api_key=None):
        state = st.session_state.get("booking_state", {})
        booking_id = state.get("booking_id")
        
        # If booking ID is mentioned in the prompt, let's extract it
        tkt_match = re.search(r'tkt-[a-fA-F0-9]+', prompt.lower())
        if tkt_match:
            booking_id = tkt_match.group(0).upper()
            state["booking_id"] = booking_id
            st.session_state.booking_state = state
            
        # Process payment state changes in database if confirming payment (only for LLM modes)
        prompt_lower = prompt.lower()
        is_confirming = any(word in prompt_lower for word in ["pay", "confirm", "yes", "card", "upi", "paypal", "credit"])
        
        if model_provider != "Simulation" and booking_id and is_confirming:
            booking = self.db.get_booking(booking_id)
            if booking and booking["status"] == "pending_payment":
                res = self.db.process_payment(booking_id, "Simulated Payment")
                if res["success"]:
                    # Clear booking state parameters for next booking, but keep history
                    state["last_booking_id"] = booking_id
                    state["bus_id"] = None
                    state["seat_id"] = None
                    state["booking_id"] = None
                    st.session_state.booking_state = state
        
        # Hydrate system prompt with booking details if available
        if booking_id:
            booking = self.db.get_booking(booking_id)
            if booking:
                formatted_prompt = PAYMENT_AGENT_SYSTEM_PROMPT.format(
                    booking_id=booking_id,
                    passenger_name=booking.get("passenger_name", "N/A"),
                    source=booking.get("from", "N/A"),
                    destination=booking.get("to", "N/A"),
                    departure=booking.get("departure", "N/A"),
                    date=booking.get("date", "N/A"),
                    seat_id=booking.get("seat_id", "N/A"),
                    price=booking.get("price", "0.0")
                )
                self.system_prompt = formatted_prompt
                
        return self.call_llm(prompt, history, model_provider, api_key)

    def simulate_response(self, prompt, history):
        state = st.session_state.get("booking_state", {})
        booking_id = state.get("booking_id")
        
        # If booking ID is mentioned in the prompt, let's extract it
        tkt_match = re.search(r'tkt-[a-fA-F0-9]+', prompt.lower())
        if tkt_match:
            booking_id = tkt_match.group(0).upper()
            state["booking_id"] = booking_id
            st.session_state.booking_state = state

        if not booking_id:
            return "It seems you don't have an active booking session. If you have a Booking ID, please provide it (e.g. TKT-XXXXXX) to proceed with payment. Otherwise, please search for a bus and book a seat first!"

        booking = self.db.get_booking(booking_id)
        if not booking:
            return f"I couldn't find a booking with ID **{booking_id}**. Please verify your booking ID."

        prompt_lower = prompt.lower()
        is_confirming = any(word in prompt_lower for word in ["pay", "confirm", "yes", "card", "upi", "paypal", "credit"])

        if booking["status"] == "confirmed":
            return f"Your booking **{booking_id}** is already confirmed and paid!\n\n" + self.generate_boarding_pass(booking)

        if not is_confirming:
            return (f"💳 **Payment Processing for Booking ID: {booking_id}**\n\n"
                    f"Passenger: **{booking['passenger_name']}**\n"
                    f"Route: **{booking['from']} → {booking['to']}**\n"
                    f"Fare: **₹{booking['price']}**\n"
                    f"Seat: **{booking['seat_id']}**\n\n"
                    f"We accept simulated credit card, UPI, or PayPal payments. "
                    f"To finalize your booking, please type **'pay'** or **'confirm payment'**.")

        # Process the simulated payment (if not already processed by run)
        booking = self.db.get_booking(booking_id)
        if booking["status"] == "pending_payment":
            res = self.db.process_payment(booking_id, "Simulated Credit Card")
            if res["success"]:
                confirmed_booking = res["booking"]
                state["last_booking_id"] = booking_id
                state["bus_id"] = None
                state["seat_id"] = None
                state["booking_id"] = None
                st.session_state.booking_state = state
            else:
                return f"❌ Payment processing failed: {res.get('message', 'Unknown Error')}"
        else:
            confirmed_booking = booking

        return (f"🎉 **Payment Successful! Your Ticket is Confirmed.**\n\n"
                f"Thank you, your transaction has been processed successfully. A confirmation email has been sent to **{confirmed_booking['passenger_email']}**.\n\n"
                f"Here is your official digital boarding pass:\n\n" + 
                self.generate_boarding_pass(confirmed_booking))

    def generate_boarding_pass(self, booking):
        """Generates a premium ticket visual card using Markdown block formatting."""
        qr_ascii = """
        [▰▰▰▰▰▰▰▰▰▰]
        [▰  ▰▰  ▰  ▰]
        [▰ ▰▰  ▰▰ ▰]
        [▰▰▰▰▰▰▰▰▰▰]
        """
        
        boarding_pass = f"""```text
+--------------------------------------------------------------+
| 🚌                  BUS TRANSIT BOARDING PASS              |
+--------------------------------------------------------------+
|  TICKET ID: {booking['booking_id']:<15}      STATUS: {booking['status'].upper():<16} |
+--------------------------------------------------------------+
|  PASSENGER : {booking['passenger_name']:<47} |
|  ROUTE     : {booking['from']} → {booking['to']:<32} |
|  DATE      : {booking['date']:<15}      DEPARTURE : {booking['departure']:<13} |
|  SEAT NO   : {booking['seat_id']:<15}      FARE      : ₹{booking['price']:<13} |
+--------------------------------------------------------------+
|  GATE NO   : Gate 4 (Terminal A)                             |
|  BOARDING  : Please arrive 15 minutes before departure       |
|                                                              |
|                     SCAN FOR DIGITAL BOARDING                |
|                           {qr_ascii.strip().replace(chr(10), chr(10) + '                           ')} |
|                                                              |
|         * Non-transferable. Present valid ID at boarding.    |
+--------------------------------------------------------------+
```"""
        return boarding_pass
