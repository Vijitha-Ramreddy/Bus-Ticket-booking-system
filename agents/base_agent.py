import os
import re
import json
import streamlit as st
from google import genai
from google.genai import types
from groq import Groq

class BaseAgent:
    def __init__(self, system_prompt, agent_name):
        self.system_prompt = system_prompt
        self.agent_name = agent_name

    def call_llm(self, prompt, history=None, model_provider="Simulation", api_key=None, temperature=0.2, response_mime_type=None):
        """Calls Gemini, Groq, or falls back to Simulation if keys are missing or requests fail."""
        if history is None:
            history = []

        # Construct unified message thread for API calls
        messages = [{"role": "system", "content": self.system_prompt}]
        for chat in history[-6:]:  # Keep recent context
            messages.append({"role": "user" if chat["role"] == "user" else "assistant", "content": chat["content"]})
        
        # Add current user prompt
        messages.append({"role": "user", "content": prompt})

        # Ensure we log which agent is executing in the UI state
        if "agent_log" in st.session_state:
            st.session_state.agent_log.append(f"🤖 **{self.agent_name}** activated")

        # Select provider
        if model_provider == "Gemini" and api_key:
            try:
                # Initialize modern Google GenAI Client
                client = genai.Client(api_key=api_key)
                
                # Format history for Gemini API using types.Content
                contents = []
                for msg in messages[1:-1]: # Exclude system and last user prompt
                    contents.append(
                        types.Content(
                            role="user" if msg["role"] == "user" else "model",
                            parts=[types.Part.from_text(text=msg["content"])]
                        )
                    )
                
                # Define Generation Config
                config = types.GenerateContentConfig(
                    system_instruction=self.system_prompt,
                    temperature=temperature,
                    response_mime_type=response_mime_type
                )
                
                chat = client.chats.create(
                    model="gemini-1.5-flash",
                    history=contents,
                    config=config
                )
                response = chat.send_message(prompt)
                return response.text
            except Exception as e:
                st.sidebar.warning(f"Gemini API failed (falling back to Simulation): {str(e)}")
                # Fall through to simulation

        elif model_provider == "Groq" and api_key:
            try:
                client = Groq(api_key=api_key)
                completion = client.chat.completions.create(
                    model="llama-3.3-70b-specdec",
                    messages=messages,
                    temperature=temperature,
                    max_tokens=2048
                )
                return completion.choices[0].message.content
            except Exception as e:
                st.sidebar.warning(f"Groq API failed (falling back to Simulation): {str(e)}")
                # Fall through to simulation

        # Default fallback / Explicit Simulation
        return self.simulate_response(prompt, history)

    def simulate_response(self, prompt, history):
        """Simulation logic to represent the agent behavior when no API key is present."""
        # This will be overridden in child classes to implement specialized behavior
        return "Simulation response from BaseAgent."
