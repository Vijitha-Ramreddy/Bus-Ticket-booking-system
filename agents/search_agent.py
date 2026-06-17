import datetime
import re
import pandas as pd
from agents.base_agent import BaseAgent
from prompts.agent_prompts import SEARCH_AGENT_SYSTEM_PROMPT
from tools.bus_data import BusDatabase

class SearchAgent(BaseAgent):
    def __init__(self):
        super().__init__(SEARCH_AGENT_SYSTEM_PROMPT, "Search Agent")
        self.db = BusDatabase()

    def run(self, prompt, history, model_provider="Simulation", api_key=None):
        # We can call the LLM to process the search or run simulation.
        # To make it work beautifully even in LLM mode, we can parse the LLM's response or let the LLM format the tool call.
        # But to be robust and tool-integrated, we will extract parameters (either from Orchestrator state or via LLM output)
        # and then query the database to inject the actual database results into the response!
        return self.call_llm(prompt, history, model_provider, api_key)

    def simulate_response(self, prompt, history):
        # Local regex parser for search parameters
        prompt_lower = prompt.lower()
        
        # Try to find source and destination from text like "from NY to Boston" or "NY to Boston"
        cities = ["bangalore", "chennai", "mumbai", "pune", "delhi", "jaipur", "hyderabad", "coimbatore"]
        
        source = None
        destination = None
        
        # Match pattern "from [city] to [city]"
        match = re.search(r'from\s+([a-zA-Z\s]+?)\s+to\s+([a-zA-Z\s]+)', prompt_lower)
        if match:
            source_candidate = match.group(1).strip()
            dest_candidate = match.group(2).split("on")[0].split("tomorrow")[0].split("today")[0].strip()
            
            # Match candidates against known cities (fuzzy match)
            for city in cities:
                if city in source_candidate:
                    source = city.title()
                if city in dest_candidate:
                    destination = city.title()
        
        # Fallback keyword match if specific "from X to Y" pattern not matched
        if not source or not destination:
            found_cities = []
            for city in cities:
                if city in prompt_lower:
                    found_cities.append(city.title())
            if len(found_cities) >= 2:
                source = found_cities[0]
                destination = found_cities[1]
            elif len(found_cities) == 1:
                source = found_cities[0]

        # Extract date
        date_str = None
        days_of_week = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        other_date_match = None
        date_match = None
        
        if "tomorrow" in prompt_lower:
            date_str = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        elif "today" in prompt_lower:
            date_str = datetime.date.today().strftime("%Y-%m-%d")
        elif "day after tomorrow" in prompt_lower:
            date_str = (datetime.date.today() + datetime.timedelta(days=2)).strftime("%Y-%m-%d")
        elif any(day in prompt_lower for day in days_of_week):
            # Find the day of the week mentioned
            target_day = None
            for idx, day in enumerate(days_of_week):
                if day in prompt_lower:
                    target_day = idx
                    break
            
            today = datetime.date.today()
            current_day = today.weekday() # Monday is 0, Sunday is 6
            
            # Calculate days ahead
            days_ahead = (target_day - current_day) % 7
            if days_ahead == 0:
                days_ahead = 7  # If they say e.g., "Monday" on Monday, assume next Monday
                
            if "next" in prompt_lower and days_ahead < 7:
                days_ahead += 7
                
            date_str = (today + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%d")
        else:
            # Check for YYYY-MM-DD pattern
            date_match = re.search(r'\d{4}-\d{2}-\d{2}', prompt)
            if date_match:
                date_str = date_match.group(0)
            else:
                # Check for DD/MM/YYYY or DD-MM-YYYY pattern
                other_date_match = re.search(r'(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{4})', prompt)
                if other_date_match:
                    dd = int(other_date_match.group(1))
                    mm = int(other_date_match.group(2))
                    yyyy = int(other_date_match.group(3))
                    try:
                        date_str = datetime.date(yyyy, mm, dd).strftime("%Y-%m-%d")
                    except Exception:
                        pass
                
                if not date_str:
                    # Default to tomorrow if not specified
                    date_str = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")

        # Check session state for missing parameters
        import streamlit as st
        state = st.session_state.get("booking_state", {})
        
        # Hydrate state or use parsed ones
        source = source or state.get("source")
        destination = destination or state.get("destination")
        
        if not source:
            return "Please tell me: where would you like to travel **from**? (e.g. 'from Bangalore to Chennai')"
        if not destination:
            return f"I see you want to travel from **{source}**. Where is your **destination**? (e.g. 'to Chennai')"

        # Update session state with extracted parameters
        state["source"] = source
        state["destination"] = destination
        state["date"] = date_str
        st.session_state.booking_state = state

        # Query Database
        buses = self.db.search(source, destination, date_str)
        
        # Check if they typed an unrecognized date reference that we fell back on
        date_warning = ""
        date_keywords = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "date", "schedule", "calendar", "next", "on"]
        if (not any(x in prompt_lower for x in ["today", "tomorrow", "day after tomorrow"] + days_of_week) 
            and not date_match and not other_date_match 
            and any(dw in prompt_lower for dw in date_keywords)):
            date_warning = f"\n\n*⚠️ Note: I defaulted your search date to tomorrow ({date_str}) as I couldn't parse the exact date requested. Please specify dates in `YYYY-MM-DD` or `DD-MM-YYYY` formats, or say 'today' / 'tomorrow'.*"
        
        if not buses:
            return f"🔍 **Search Results for {source} to {destination} on {date_str}**:\n\nSorry, we don't have any direct buses operating on this route for the selected date. Currently active routes include:\n- Bangalore ↔ Chennai\n- Mumbai ↔ Pune\n- Delhi ↔ Jaipur\n- Hyderabad ↔ Bangalore\n- Chennai ↔ Coimbatore{date_warning}"

        # Construct beautiful table
        md = f"🔍 **Available Buses: {source} to {destination} ({date_str})**\n\n"
        md += "Here are the schedules I found for your trip. Please choose a **Bus ID** to start booking:\n\n"
        
        md += "| Bus ID | Departure | Duration | Price | Available Seats | Status |\n"
        md += "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
        
        for bus in buses:
            status = "🟢 Active" if bus["available_seats_count"] > 0 else "🔴 Sold Out"
            md += f"| **{bus['id']}** | {bus['departure']} | {bus['duration']} | ₹{bus['price']} | {bus['available_seats_count']}/24 | {status} |\n"
            
        md += date_warning
        md += "\n\nTo select a bus, just type the Bus ID or say e.g., *'I want to book the morning bus'* or *'Book BUS-XXXXXX'*."
        return md
