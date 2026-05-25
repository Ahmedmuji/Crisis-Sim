#!/usr/bin/env python3
"""
ReAct (Reasoning + Acting) Framework for Crisis Response
Implements LOCAL LLM-based reasoning with observation-thought-action cycles.
No if-else rules - pure LLM decision making.
"""

import json
from .llm_client import llm_complete

def react_plan(context: dict, scratchpad: str = "") -> tuple:
    """
    Generate a plan using ReAct (Reasoning + Acting) methodology.
    
    Args:
        context: Current state of the crisis simulation
        scratchpad: Previous reasoning history
    
    Returns:
        tuple: ("final", json_string) containing the action plan
    """
    
    # Build concise ReAct prompt with essential information only
    prompt = f"""Crisis coordinator using ReAct. Command agents 2(Medic), 3(Fire Truck), 4(Rubble Truck).

OBSERVATION:
{json.dumps(context, indent=1)}

PREVIOUS:
{scratchpad}

AGENT RULES:
- Medic(2): carrying=True→move to hospital→drop_at_hospital; carrying=False→move to survivor→pickup_survivor
- Fire Truck(3): adjacent to fire→extinguish_fire; else→move to nearest fire using next_step_toward_fire
- Rubble Truck(4): if adjacent to rubble→clear_rubble; else→move to nearest rubble; no rubble→wait

BATTERY SYSTEM:
- All agents consume 1 battery per step when moving/acting
- battery_level <= 0 prevents all actions
- recharge action restores full battery at depot cells
- Monitor battery_level and battery_capacity in agent context

ACTIONS: move[x,y], pickup_survivor, drop_at_hospital, extinguish_fire, clear_rubble, recharge

THOUGHT: Analyze situation and prioritize actions.
ACTION: Generate commands for all agents.

IMPORTANT: Rubble Truck(4) should ONLY use clear_rubble action when adjacent to rubble. Otherwise, use move action to get closer to rubble.

RUBBLE TRUCK LOGIC:
- If adjacent to rubble (distance ≤ 1): use clear_rubble action
- If not adjacent to rubble: use move action to nearest rubble position
- NEVER use clear_rubble on distant rubble (distance > 1)

Output JSON:
{{
  "commands": [
    {{"agent_id": "2", "type": "move", "to": [x, y]}},
    {{"agent_id": "3", "type": "act", "action_name": "extinguish_fire"}},
    {{"agent_id": "4", "type": "act", "action_name": "clear_rubble"}}
  ]
}}"""

    try:
        print(f"🧠 ReAct: Sending prompt to Qwen API...")
        
        # Get LLM response (Qwen API only)
        response = llm_complete(prompt, temperature=0.1, use_qwen=True)
        
        print(f"📝 ReAct: Received Qwen API response (length: {len(response)})")
        
        # Extract and validate JSON
        if "{" in response and "}" in response:
            start = response.find("{")
            end = response.rfind("}") + 1
            json_str = response[start:end]
            
            print(f"🔍 ReAct: Parsing JSON response...")
            
            # Validate JSON structure
            plan = json.loads(json_str)
            if "commands" in plan and isinstance(plan["commands"], list):
                print(f"✅ ReAct: Generated {len(plan['commands'])} commands via Qwen API")
                return ("final", json_str)
        
        print(f"⚠️ ReAct: Qwen API response format invalid, using raw response")
        return ("final", response)  # Return raw Qwen API response
        
    except Exception as e:
        print(f"❌ ReAct planning error: {e}")
        print("❌ ReAct requires Qwen API - no fallbacks allowed")
        raise RuntimeError(f"ReAct planning failed: {e}")

# No if-else fallback functions - ReAct uses pure LLM reasoning only