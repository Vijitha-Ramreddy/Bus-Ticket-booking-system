import datetime
import random
import uuid
import json
import os

DB_FILE = "db.json"

# Initial default buses
DEFAULT_ROUTES = [
    {"from": "Bangalore", "to": "Chennai", "times": ["06:30 AM", "10:00 AM", "02:30 PM", "10:00 PM"], "prices": [550, 600, 650, 750], "duration": "6h 30m"},
    {"from": "Mumbai", "to": "Pune", "times": ["07:00 AM", "11:30 AM", "03:00 PM", "08:30 PM"], "prices": [300, 350, 350, 400], "duration": "3h 30m"},
    {"from": "Delhi", "to": "Jaipur", "times": ["06:00 AM", "09:30 AM", "02:00 PM", "11:00 PM"], "prices": [450, 500, 550, 600], "duration": "5h 45m"},
    {"from": "Hyderabad", "to": "Bangalore", "times": ["08:00 PM", "09:30 PM", "10:30 PM", "11:30 PM"], "prices": [800, 950, 1100, 1200], "duration": "9h 0m"},
    {"from": "Chennai", "to": "Coimbatore", "times": ["08:30 AM", "12:00 PM", "09:00 PM", "10:30 PM"], "prices": [650, 700, 850, 950], "duration": "8h 15m"},
]

# Helper to normalize place names for search
def normalize_name(name):
    if not name:
        return ""
    return name.strip().lower()

class BusDatabase:
    def __init__(self):
        # We'll use Streamlit's session state if available, otherwise fallback to local variables.
        # This keeps the database state persistent across Streamlit runs.
        self._initialize_db()

    def _save_to_json(self):
        """Saves current state of buses and bookings to a JSON database file."""
        try:
            data = {
                "buses": self.buses,
                "bookings": self.bookings
            }
            with open(DB_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception:
            pass

    def _initialize_db(self):
        # Load existing data from db.json if available
        loaded_buses = {}
        loaded_bookings = {}
        if os.path.exists(DB_FILE):
            try:
                with open(DB_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    loaded_buses = data.get("buses", {})
                    loaded_bookings = data.get("bookings", {})
            except Exception:
                pass

        # Streamlit state checking
        try:
            import streamlit as st
            if "bus_db" not in st.session_state or not st.session_state.bus_db:
                st.session_state.bus_db = loaded_buses
            if "bookings_db" not in st.session_state or not st.session_state.bookings_db:
                st.session_state.bookings_db = loaded_bookings
                
            self.buses = st.session_state.bus_db
            self.bookings = st.session_state.bookings_db
        except Exception:
            # Fallback for non-streamlit environments
            if not hasattr(self, "buses"):
                self.buses = loaded_buses
            if not hasattr(self, "bookings"):
                self.bookings = loaded_bookings

    def get_or_create_date_buses(self, date_str):
        """Generates buses dynamically for a given date if they don't exist yet."""
        self._initialize_db()
        if date_str not in self.buses:
            self.buses[date_str] = []
            bus_counter = 1
            for route in DEFAULT_ROUTES:
                for idx, time in enumerate(route["times"]):
                    bus_id = f"BUS-{date_str.replace('-', '')}-{bus_counter:03d}"
                    # Generate random seat map: 24 seats (12 rows of 2x2 or 6 rows of 2x2 depending on layout)
                    # Let's do 24 seats, some randomly booked
                    seats = {}
                    for s in range(1, 25):
                        is_booked = random.random() < 0.25  # 25% seats pre-booked
                        seats[f"Seat-{s}"] = {
                            "status": "booked" if is_booked else "available",
                            "passenger": "Pre-booked Passenger" if is_booked else None
                        }
                    
                    self.buses[date_str].append({
                        "id": bus_id,
                        "from": route["from"],
                        "to": route["to"],
                        "departure": time,
                        "price": route["prices"][idx],
                        "duration": route["duration"],
                        "seats": seats,
                        "available_seats_count": sum(1 for s in seats.values() if s["status"] == "available")
                    })
                    bus_counter += 1
            self._save_to_json()
        return self.buses[date_str]

    def search(self, source, destination, date_str):
        """Search for buses matching source, destination, and date."""
        buses_on_date = self.get_or_create_date_buses(date_str)
        results = []
        for bus in buses_on_date:
            if (normalize_name(bus["from"]) == normalize_name(source) and 
                normalize_name(bus["to"]) == normalize_name(destination)):
                results.append(bus)
        return results

    def get_bus_details(self, bus_id, date_str):
        """Get details for a specific bus ID on a specific date."""
        buses_on_date = self.get_or_create_date_buses(date_str)
        for bus in buses_on_date:
            if bus["id"] == bus_id:
                return bus
        return None

    def reserve_seat(self, bus_id, date_str, seat_id, passenger_name, passenger_email, passenger_phone):
        """Hold/Reserve a seat."""
        self._initialize_db()
        buses_on_date = self.get_or_create_date_buses(date_str)
        for bus in buses_on_date:
            if bus["id"] == bus_id:
                seats = bus["seats"]
                if seat_id in seats:
                    if seats[seat_id]["status"] == "available":
                        # Mark as reserved (pending payment)
                        seats[seat_id]["status"] = "reserved"
                        seats[seat_id]["passenger"] = passenger_name
                        bus["available_seats_count"] = sum(1 for s in seats.values() if s["status"] == "available")
                        
                        booking_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
                        self.bookings[booking_id] = {
                            "booking_id": booking_id,
                            "bus_id": bus_id,
                            "date": date_str,
                            "from": bus["from"],
                            "to": bus["to"],
                            "departure": bus["departure"],
                            "price": bus["price"],
                            "seat_id": seat_id,
                            "passenger_name": passenger_name,
                            "passenger_email": passenger_email,
                            "passenger_phone": passenger_phone,
                            "status": "pending_payment",
                            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }
                        self._save_to_json()
                        return {"success": True, "booking": self.bookings[booking_id]}
                    else:
                        return {"success": False, "message": f"{seat_id} is already {seats[seat_id]['status']}"}
                else:
                    return {"success": False, "message": f"Invalid seat number: {seat_id}"}
        return {"success": False, "message": f"Bus {bus_id} not found."}

    def process_payment(self, booking_id, payment_method):
        """Processes payment and confirms booking."""
        self._initialize_db()
        if booking_id in self.bookings:
            booking = self.bookings[booking_id]
            if booking["status"] == "pending_payment":
                booking["status"] = "confirmed"
                booking["payment_method"] = payment_method
                booking["payment_time"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Update seat status in buses DB from reserved to booked
                bus_id = booking["bus_id"]
                date_str = booking["date"]
                seat_id = booking["seat_id"]
                
                buses_on_date = self.get_or_create_date_buses(date_str)
                for bus in buses_on_date:
                    if bus["id"] == bus_id:
                        bus["seats"][seat_id]["status"] = "booked"
                
                self._save_to_json()
                return {"success": True, "booking": booking}
            elif booking["status"] == "confirmed":
                return {"success": True, "booking": booking, "message": "Booking is already paid and confirmed."}
            else:
                return {"success": False, "message": f"Booking status is {booking['status']}"}
        return {"success": False, "message": f"Booking ID {booking_id} not found."}

    def cancel_booking(self, booking_id):
        """Cancels a booking, freeing up the seat."""
        self._initialize_db()
        if booking_id in self.bookings:
            booking = self.bookings[booking_id]
            if booking["status"] != "cancelled":
                booking["status"] = "cancelled"
                
                # Free seat
                bus_id = booking["bus_id"]
                date_str = booking["date"]
                seat_id = booking["seat_id"]
                
                buses_on_date = self.get_or_create_date_buses(date_str)
                for bus in buses_on_date:
                    if bus["id"] == bus_id:
                        bus["seats"][seat_id]["status"] = "available"
                        bus["seats"][seat_id]["passenger"] = None
                        bus["available_seats_count"] = sum(1 for s in bus["seats"].values() if s["status"] == "available")
                
                self._save_to_json()
                return {"success": True, "message": "Booking successfully cancelled. Refund initiated."}
            else:
                return {"success": False, "message": "Booking is already cancelled."}
        return {"success": False, "message": "Booking ID not found."}

    def get_booking(self, booking_id):
        """Retrieve booking details."""
        self._initialize_db()
        return self.bookings.get(booking_id, None)

    def get_all_bookings(self):
        """Retrieve all active bookings."""
        self._initialize_db()
        return list(self.bookings.values())
