#!/usr/bin/env python3
"""
LLM Client for Crisis Simulation - qwen API Only
Implements LLM-based decision making with terminal debugging output.
All decision-making is done through qwen API calls only.
"""

import json
import warnings
from dotenv import load_dotenv
import os
import time
from openai import OpenAI
import re
import yaml
from typing import Optional, Dict, Any
import requests

load_dotenv()


# Suppress warnings for cleaner output
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

class QwenAPIClient:
    """qwen API client for LLM-based crisis response decision making with rate limit handling."""
    
    def __init__(self, api_key: str = None, config: dict = None):
        # API key from env if not provided
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        self.base_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
        self.model = "qwen-max"

        # Rate limit config
        self.max_retries = config.get("max_retries", 3) if config else 3
        self.base_retry_delay = config.get("retry_backoff", 1.0) if config else 1.0
        self.max_tokens_per_minute = 6000
        self.token_safety_margin = 0.8
        self.max_prompt_length = 4000

        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY environment variable not set")

        # Initialize OpenAI-compatible client
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

        print(f"🚀 Initializing Qwen API Client with model: {self.model}")
        print(f"🔑 API Key: {'*' * 8 + self.api_key[-4:]}")
        print(f"⚙️ Rate limit config: max_retries={self.max_retries}, backoff={self.base_retry_delay}s")
    
    def complete(self, prompt: str, model: str = None, temperature: float = 0.2) -> str:
        """
        Complete a prompt using qwen API with smart retry logic, rate limit handling, and token control.
        """
        model = model or self.model
        
        # Check and truncate prompt if too long
        processed_prompt = self._process_prompt_for_tokens(prompt)
        
        retry_delay = self.base_retry_delay
        
        for attempt in range(self.max_retries):
            try:
                print(f"\n🌐 QWEN API REQUEST (attempt {attempt + 1}/{self.max_retries}):")
                print(f"📝 Prompt length: {len(processed_prompt)} characters")
                print(f"🌡️ Temperature: {temperature}")
                print(f"🤖 Model: {model}")
                print(f"📄 Full Prompt:\n{processed_prompt}")
                print("=" * 80)
                
                response = self._make_api_request(processed_prompt, model, temperature)
                
                if response:
                    print(f"✅ qwen API response received (length: {len(response)})")
                    return response
                    
            except requests.exceptions.HTTPError as e:
                if e.response and e.response.status_code == 429:
                    # Handle rate limit specifically
                    wait_time = self._parse_rate_limit_wait_time(e.response.text)
                    print(f"❌ Rate limit exceeded. Need to wait {wait_time:.2f}s. Retrying...")
                    
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        print(f"💥 Rate limit retries exhausted after {self.max_retries} attempts")
                        raise RuntimeError(f"qwen API rate limit exceeded after {self.max_retries} attempts")
                else:
                    print(f"❌ qwen API HTTP error {attempt + 1}: {e}")
                    if attempt < self.max_retries - 1:
                        print(f"⏳ Retrying in {retry_delay} seconds...")
                        time.sleep(retry_delay)
                        retry_delay *= 2
                    else:
                        raise RuntimeError(f"qwen API HTTP error after {self.max_retries} attempts: {e}")
                    
            except Exception as e:
                print(f"❌ qwen API attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    print(f"⏳ Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    print(f"💥 All qwen API attempts failed")
                    raise RuntimeError(f"qwen API failed after {self.max_retries} attempts: {e}")
    
    def _make_api_request(self, prompt: str, model: str, temperature: float) -> str:
        """Make the actual API request to qwen."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a crisis response coordinator. Generate valid JSON commands for emergency response agents. CRITICAL: You may ONLY generate commands for agent IDs: 1 (Drone), 2 (Medic), 3 (Fire Truck), 4 (Rubble Truck). Do NOT generate commands for survivors, rubble, fires, hospitals, depots, or buildings. Always respond with valid JSON in this exact format: {\"commands\": [{\"agent_id\": \"1\", \"type\": \"move\", \"to\": [5, 7]}, {\"agent_id\": \"2\", \"type\": \"act\", \"action_name\": \"pickup_survivor\"}, {\"agent_id\": \"3\", \"type\": \"act\", \"action_name\": \"extinguish_fire\"}, {\"agent_id\": \"4\", \"type\": \"act\", \"action_name\": \"clear_rubble\"}]}. Use 'commands' as the root field, not 'agents'."
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            "temperature": temperature,
            "max_tokens": 2048,
            "stream": False
        }
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        # Print detailed response information
        print(f"📡 HTTP Status Code: {response.status_code}")
        print(f"📊 Response Headers: {dict(response.headers)}")
        print(f"📝 Raw Response Text: {response.text}")
        
        # Raise HTTPError for 429 and other HTTP errors to handle them specifically
        if response.status_code == 429:
            raise requests.exceptions.HTTPError(f"Rate limit exceeded", response=response)
        elif response.status_code != 200:
            raise requests.exceptions.HTTPError(f"qwen API error {response.status_code}: {response.text}", response=response)
        
        data = response.json()
        print(f"🔍 Parsed JSON Response: {json.dumps(data, indent=2)}")
        
        if "choices" not in data or not data["choices"]:
            raise RuntimeError("No choices in qwen API response")
        
        content = data["choices"][0]["message"]["content"]
        print(f"💬 qwen API Content: {content}")
        
        # Validate and clean JSON response
        return self._validate_and_clean_json(content)
    
    def _validate_and_clean_json(self, content: str) -> str:
        """Validate and clean JSON response from qwen API."""
        print(f"🔍 Validating JSON response...")
        print(f"📄 Raw content to validate: {content}")
        
        # Try to extract JSON from the response
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        
        print(f"🔍 JSON boundaries: start={json_start}, end={json_end}")
        
        if json_start != -1 and json_end > json_start:
            json_str = content[json_start:json_end]
            print(f"📝 Extracted JSON string: {json_str}")
            
            try:
                # Validate JSON
                parsed = json.loads(json_str)
                print(f"✅ Successfully parsed JSON: {parsed}")
                
                # Check for different possible formats and normalize to 'commands'
                if "commands" in parsed and isinstance(parsed["commands"], list):
                    print(f"✅ Valid JSON with 'commands' field found")
                    print(f"📋 Commands found: {len(parsed['commands'])} commands")
                    # Filter commands to only include controllable agents
                    filtered_commands = self._filter_controllable_commands(parsed["commands"])
                    if len(filtered_commands) != len(parsed["commands"]):
                        print(f"⚠️ Filtered out {len(parsed['commands']) - len(filtered_commands)} invalid commands")
                    return json.dumps({"commands": filtered_commands})
                elif "agents" in parsed and isinstance(parsed["agents"], list):
                    print(f"✅ Valid JSON with 'agents' field found, converting to 'commands'")
                    # Convert agents format to commands format
                    commands = []
                    for agent in parsed["agents"]:
                        if isinstance(agent, dict) and "id" in agent:
                            command = {
                                "agent_id": str(agent["id"]),
                                "type": agent.get("action", "move"),
                                "to": agent.get("target", agent.get("destination", [0, 0]))
                            }
                            # Add additional fields if present
                            if "action_name" in agent:
                                command["action_name"] = agent["action_name"]
                            if "survivor_id" in agent:
                                command["survivor_id"] = agent["survivor_id"]
                            if "fire_id" in agent:
                                command["fire_id"] = agent["fire_id"]
                            commands.append(command)
                    
                    # Filter commands to only include controllable agents
                    filtered_commands = self._filter_controllable_commands(commands)
                    if len(filtered_commands) != len(commands):
                        print(f"⚠️ Filtered out {len(commands) - len(filtered_commands)} invalid commands during conversion")
                    
                    normalized_response = {"commands": filtered_commands}
                    print(f"🔄 Converted agents to commands: {len(filtered_commands)} valid commands")
                    print(f"📋 Normalized response: {json.dumps(normalized_response, indent=2)}")
                    return json.dumps(normalized_response)
                else:
                    print(f"⚠️ JSON parsed but no 'commands' or 'agents' field found")
                    print(f"🔍 Available fields: {list(parsed.keys()) if isinstance(parsed, dict) else 'Not a dict'}")
            except json.JSONDecodeError as e:
                print(f"⚠️ Invalid JSON in qwen response: {e}")
                print(f"📄 Problematic JSON: {json_str}")
        
        # If no valid JSON found, return the raw content
        print(f"⚠️ No valid JSON found, returning raw qwen response")
        return content
    
    def _filter_controllable_commands(self, commands: list) -> list:
        """Filter commands to only include controllable agents (IDs 1, 2, 3, 4)."""
        controllable_ids = {"1", "2", "3", "4"}  # Drone, Medic, Medic, Truck
        filtered_commands = []
        
        for cmd in commands:
            if isinstance(cmd, dict) and "agent_id" in cmd:
                agent_id = str(cmd["agent_id"])
                if agent_id in controllable_ids:
                    filtered_commands.append(cmd)
                else:
                    print(f"⚠️ Discarded invalid command for agent {agent_id} (not controllable)")
            else:
                print(f"⚠️ Discarded malformed command: {cmd}")
        
        return filtered_commands
    
    def _process_prompt_for_tokens(self, prompt: str) -> str:
        """Process prompt to fit within token limits."""
        # Rough estimation: ~4 characters per token
        estimated_tokens = len(prompt) // 4
        
        if len(prompt) > self.max_prompt_length:
            print(f"⚠️ Prompt truncated to fit qwen token limits")
            print(f"📊 Original length: {len(prompt)} chars (~{estimated_tokens} tokens)")
            
            # Truncate to safety limit
            truncated = prompt[:self.max_prompt_length]
            
            # Try to end at a sentence boundary
            last_period = truncated.rfind('.')
            last_newline = truncated.rfind('\n')
            last_space = truncated.rfind(' ')
            
            # Find the best truncation point
            truncate_at = max(last_period, last_newline, last_space)
            if truncate_at > self.max_prompt_length * 0.8:  # Don't truncate too much
                truncated = truncated[:truncate_at + 1]
            
            print(f"📊 Truncated length: {len(truncated)} chars (~{len(truncated) // 4} tokens)")
            return truncated
        
        return prompt
    
    def _parse_rate_limit_wait_time(self, error_text: str) -> float:
        """Parse the suggested wait time from qwen rate limit error."""
        # Look for patterns like "Please try again in Xs" or "retry after X seconds"
        patterns = [
            r"Please try again in ([\d.]+)s",
            r"retry after ([\d.]+) seconds",
            r"wait ([\d.]+) seconds",
            r"try again in ([\d.]+)s"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error_text, re.IGNORECASE)
            if match:
                wait_time = float(match.group(1))
                print(f"🔍 Parsed wait time from error: {wait_time}s")
                return wait_time
        
        # Fallback to exponential backoff
        print(f"⚠️ Could not parse wait time from error, using exponential backoff")
        return self.base_retry_delay




def load_qwen_config() -> Dict[str, Any]:
    """Load qwen API configuration from YAML file."""
    config_path = "configs/qwen_config.yaml"
    
    if os.path.exists(config_path): 
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                print(f"✅ Loaded qwen config from {config_path}")
                return config
        except Exception as e:
            print(f"⚠️ Failed to load qwen config: {e}, using defaults")
    
    # Default configuration
    return {
        'max_retries': 3,
        'retry_backoff': 1.0,
        'max_tokens_per_minute': 6000,
        'token_safety_margin': 0.8,
        'max_prompt_length': 4000,
        'respect_suggested_wait': True,
        'exponential_backoff': True,
        'verbose_logging': True,
        'log_token_usage': True
    }

# Global client instance
qwen_client = None

def get_llm_client(use_qwen: bool = True, config: Optional[Dict[str, Any]] = None):
    """Get or create the global LLM client (qwen API only, no fallbacks)."""
    global qwen_client
    
    # Only use qwen API - no fallbacks allowed
    if qwen_client is None:
        try:
            # Load configuration if not provided
            if config is None:
                config = load_qwen_config()
            
            qwen_client = QwenAPIClient(config=config)
            print("✅ qwen API client initialized successfully")
        except Exception as e:
            print(f"❌ qwen API initialization failed: {e}")
            print("❌ No fallbacks allowed - qwen API is required")
            raise RuntimeError(f"qwen API initialization failed: {e}")
    
    return qwen_client

def llm_complete(prompt: str, model: str = None, temperature: float = 0.2, use_qwen: bool = True, config: Optional[Dict[str, Any]] = None) -> str:
    """Complete a prompt using qwen API only (no fallbacks allowed)."""
    print(f"\n🚀 QWEN API DECISION REQUEST:")
    print(f"📊 Model: {model or 'auto-select'}")
    print(f"🌐 qwen API Only: {use_qwen}")
    
    try:
        client = get_llm_client(use_qwen=use_qwen, config=config)
        print(f"🤖 Using: qwen API")
        
        result = client.complete(prompt, model, temperature)
        
        print(f"✅ QWEN API DECISION COMPLETED SUCCESSFULLY\n")
        return result
        
    except RuntimeError as e:
        error_msg = str(e)
        if "rate limit exceeded" in error_msg.lower():
            print(f"❌ QWEN API RATE LIMIT EXCEEDED: {error_msg}")
            print("⏭️ Skipping this tick due to rate limits")
            # Return empty commands to skip this tick
            return json.dumps({"commands": []})
        else:
            print(f"❌ QWEN API ERROR: {error_msg}")
            print("❌ No fallbacks allowed - qwen API is required for all decisions")
            raise RuntimeError(error_msg)
    except Exception as e:
        error_msg = f"❌ QWEN API ERROR: {str(e)}"
        print(error_msg)
        print("❌ No fallbacks allowed - qwen API is required for all decisions")
        raise RuntimeError(error_msg)