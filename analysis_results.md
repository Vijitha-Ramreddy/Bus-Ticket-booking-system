# Codebase Bug & Issue Analysis Report

I have conducted a thorough review of the codebase for the **Multi-Agent Bus Ticket Booking System**. Below is a detailed breakdown of the bugs, logical issues, security risks, and usability limitations found in the current implementation.

---

## Summary of Findings

| ID | Issue Title | Severity | Component | Impact |
| :--- | :--- | :--- | :--- | :--- |
| **BUG-01** | Theme Rendering Lag (1-Step Delay) | Medium | `app.py` | Jarring UI styling mismatch when toggling theme mode |
| **BUG-02** | Security: Cross-User Booking Hijack | High | `payment_agent.py` | Data leak and unauthorized booking confirmation |
| **BUG-03** | Orphaned Reserved Seats (Resource Leak) | High | `booking_agent.py` & `bus_data.py` | Double-booking risk and inventory depletion |
| **BUG-04** | "Help" Keyword Routing Hijack | Medium | `orchestrator.py` | Broken routing for booking/search help requests |
| **BUG-05** | System Prompt Format Interpolation | Low | `booking_agent.py` | Degraded LLM reasoning due to `None` values |
| **BUG-06** | Missing JSON Mode for LLM API | Low | `base_agent.py` | Vulnerability to JSON parsing failures in router |
| **BUG-07** | Rigid Date Parsing Limitation | Low | `search_agent.py` | Inability to parse natural language travel dates |
| **DEP-01** | Deprecated Generative AI SDK Package | Low | `base_agent.py` | FutureWarning/deprecation warnings during runtime |

---

## Detailed Issue Analysis & Recommendations

### BUG-01: Theme Rendering Lag (1-Step Delay)
* **Location**: [app.py](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/app.py#L31-L48) and [app.py:L245-247](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/app.py#L245-L247)
* **Description**: The Custom CSS styling is loaded at the top of the file using the value of `st.session_state.theme`. However, the toggle widget that updates the theme state is rendered at the bottom of the sidebar. In Streamlit, state changes from widgets are processed during execution, but since the CSS is rendered *before* the state update block runs, the CSS theme will always be exactly **one step behind** the toggle control.
* **Impact**: Jarring user experience where checking the "Light Theme" toggle does not change the styling until the user performs another action.
* **Proposed Fix**: Move the theme toggling state logic to the very top of `app.py` (before the CSS markdown rendering blocks).

---

### BUG-02: Security: Cross-User Booking Hijack
* **Location**: [payment_agent.py:L45-54](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/payment_agent.py#L45-L54)
* **Description**: In simulated/keyless mode, if the payment agent is invoked and the user's active session state has no `booking_id`, the agent queries the database and grabs the *first pending booking* globally:
  ```python
  pending_bookings = [b for b in all_bookings if b["status"] == "pending_payment"]
  if pending_bookings:
      booking_id = pending_bookings[0]["booking_id"]
  ```
* **Impact**: A critical security vulnerability. If User A places a ticket on hold, User B can enter the chat, type "pay", and the system will automatically checkout User A's ticket, confirm it, and expose all of User A's personal details (Name, Route, Seat, Email, Phone) on User B's screen.
* **Proposed Fix**: Do not automatically retrieve bookings from other users. Require a valid session `booking_id` or prompt the user to input their exact booking ID before proceeding.

---

### BUG-03: Orphaned Reserved Seats (Resource Leak)
* **Location**: [booking_agent.py:L117-125](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/booking_agent.py#L117-L125)
* **Description**: When a passenger changes their selected seat (either via the sidebar interactive map or chat) after they have already placed a hold on a seat, the system creates a brand-new reservation in `db.reserve_seat()`. However, the previously reserved seat is never released/freed, leaving it in `"reserved"` status in the database indefinitely.
* **Impact**: Rapid inventory depletion and seat locks. Available seats on the bus will appear as occupied permanently, even though no booking was finalized.
* **Proposed Fix**: Release/cancel the previous booking associated with the session's active `booking_id` before creating a new reservation if the seat number is changed.
  ```python
  old_booking_id = state.get("booking_id")
  if old_booking_id:
      old_booking = self.db.get_booking(old_booking_id)
      if old_booking and old_booking.get("seat_id") != state["seat_id"]:
          self.db.cancel_booking(old_booking_id)
  ```

---

### BUG-04: "Help" Keyword Routing Hijack
* **Location**: [orchestrator.py:L130-135](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/orchestrator.py#L130-L135)
* **Description**: The heuristic router checks for the keyword `"help"` to route queries directly to the `SupportAgent` before verifying booking or route search contexts.
* **Impact**: If a user says *"please help me book seat 5"* or *"help me search for a bus tomorrow"*, the query is intercepted by the `SupportAgent` instead of being handled by the `BookingAgent` or `SearchAgent`.
* **Proposed Fix**: Refine the routing sequence or remove the generic word `"help"` from standard support routing keywords, relying instead on intent-specific words like `"policy"`, `"amenities"`, `"luggage"`, etc.

---

### BUG-05: System Prompt Format Interpolation
* **Location**: [booking_agent.py:L15-24](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/booking_agent.py#L15-L24)
* **Description**: The `booking_state` fields are initialized with `None` in `app.py`. When building the system prompt using Python's `.format()`, the dictionary `.get(key, "default")` returns `None` instead of the default string, because the keys *do exist* in the dictionary.
* **Impact**: The prompt hydrates with literal `None` strings (e.g. `Selected Bus ID: None`) rather than clean fallbacks like `Not Selected`, which can degrade the downstream LLM's parsing and reasoning ability.
* **Proposed Fix**: Use `state.get("bus_id") or "Not Selected"` instead of `state.get("bus_id", "Not Selected")` for state values.

---

## Technical & System Improvements

### BUG-06: Missing JSON Mode for LLM API
* **Location**: [base_agent.py:L49](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/base_agent.py#L49)
* **Description**: When calling Gemini to perform structured routing decisions, the system asks the LLM to output a raw JSON block, but it does not specify `response_mime_type="application/json"` in the API parameters.
* **Impact**: The LLM may sometimes surround JSON output with conversational text or alternative markdown formatting, leading to JSON parsing errors in the Orchestrator.
* **Proposed Fix**: In `BaseAgent.call_llm`, configure the Gemini generative model with `response_mime_type="application/json"` when structured outputs are expected.

---

### BUG-07: Rigid Date Parsing Limitation
* **Location**: [search_agent.py:L57-70](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/search_agent.py#L57-L70)
* **Description**: The date parsing heuristics inside the simulated `SearchAgent` only handle `"today"`, `"tomorrow"`, `"day after tomorrow"`, and exact `YYYY-MM-DD` strings. Any other input formats are silently discarded and replaced with tomorrow's date.
* **Impact**: A user typing natural strings like *"next Monday"*, *"25th June"*, or *"weekend"* will get search results generated for tomorrow instead of their desired travel date.
* **Proposed Fix**: Enhance date parsing helper or fall back to informing the user of the date range parser limitation instead of silently defaulting.

---

### DEP-01: Deprecated Generative AI SDK Package
* **Location**: [base_agent.py:L5](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/agents/base_agent.py#L5) and [requirements.txt:L2](file:///c:/Users/M.Kiran%20Kumar/OneDrive/Desktop/Bus%20Ticket%20booking%20system/requirements.txt#L2)
* **Description**: The project imports `google.generativeai` which has been deprecated. All support for this package has ended, and it will no longer receive updates or bug fixes.
* **Impact**: Potential future breaking changes when the API endpoints change, and developer warning noise during runtime execution (FutureWarning warnings in stderr).
* **Proposed Fix**: Upgrade dependencies in `requirements.txt` to use the new Google GenAI SDK (`google-genai`), and migrate imports and GenerativeModel initialization in `base_agent.py` to the newer `google.genai` SDK package.

