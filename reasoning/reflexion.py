#!/usr/bin/env python3
"""
Reflexion Framework for Crisis Response
Implements LOCAL LLM-based learning from past mistakes and self-reflection.
No if-else rules - pure LLM decision making with memory.
"""

import json
import os
from typing import Dict, Any, List
from .llm_client import llm_complete

# Memory file for storing learned rules
MEMORY_FILE = "reasoning/reflexion_memory.json"

def load_rules() -> Dict[str, Any]:
    """Load previously learned rules from memory."""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"rules": [], "experiences": []}

def save_rules(memory: Dict[str, Any]):
    """Save learned rules to memory."""
    try:
        os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
        with open(MEMORY_FILE, 'w') as f:
            json.dump(memory, f, indent=2)
    except Exception as e:
        print(f"Error saving reflexion memory: {e}")

def critique_and_update(transcript: str, outcome: Dict[str, Any]) -> str:
    """Critique past performance and update learned rules."""
    memory = load_rules()
    
    critique_prompt = f"""Analyze crisis response to learn from mistakes:

TRANSCRIPT:
{transcript}

OUTCOME: Rescued:{outcome.get('rescued', 0)} Deaths:{outcome.get('deaths', 0)} Fires:{outcome.get('fires_extinguished', 0)} Invalid:{outcome.get('invalid_json', 0)}

LEARNED RULES:
{chr(10).join(memory.get('rules', []))}

Identify mistakes and create ONE new rule:
"RULE: [actionable guideline]"

New Rule:"""

    try:
        print(f"🔍 Reflexion: Analyzing past performance with LOCAL LLM...")
        response = llm_complete(critique_prompt, temperature=0.3)
        print(f"🧠 Reflexion: LLM generated critique (length: {len(response)})")
        
        # Extract the new rule
        if "RULE:" in response:
            rule_start = response.find("RULE:") + 5
            rule_end = response.find("\n", rule_start)
            if rule_end == -1:
                rule_end = len(response)
            new_rule = response[rule_start:rule_end].strip()
            
            print(f"📚 Reflexion: New rule learned: {new_rule}")
            
            # Add to memory
            memory["rules"].append(new_rule)
            memory["experiences"].append({
                "outcome": outcome,
                "rule": new_rule
            })
            
            # Keep only recent rules (last 10)
            memory["rules"] = memory["rules"][-10:]
            memory["experiences"] = memory["experiences"][-10:]
            
            save_rules(memory)
            return new_rule
    except Exception as e:
        print(f"❌ Reflexion critique error: {e}")
        # Use LLM for fallback rule generation too
        fallback_prompt = f"Generate a crisis response rule based on: {outcome}"
        fallback_response = llm_complete(fallback_prompt, temperature=0.5)
        return f"RULE: {fallback_response[:100]}..."  # Truncate for safety

def reflexion_plan(context: dict, scratchpad: str = "") -> tuple:
    """
    Generate a plan using Reflexion methodology with self-improvement.
    
    Args:
        context: Current state of the crisis simulation
        scratchpad: Previous reasoning history
    
    Returns:
        tuple: ("final", json_string) containing the action plan
    """
    
    # Load learned rules from past experiences
    memory = load_rules()
    rules_text = "\n".join(f"- {rule}" for rule in memory.get("rules", []))
    
    prompt = f"""Crisis coordinator using Reflexion - learning from past mistakes.

SITUATION:
{json.dumps(context, indent=1)}

PREVIOUS:
{scratchpad}

LEARNED RULES:
{rules_text}

Command agents 2(Medic), 3(Fire Truck), 4(Rubble Truck).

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

REFLECT: Apply learned rules to avoid past mistakes.
ACT: Generate optimized commands.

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
        print(f"🧠 Reflexion: Generating plan with learned rules using Qwen API...")
        
        # Get LLM response with reflexion (Qwen API only)
        response = llm_complete(prompt, temperature=0.2, use_qwen=True)
        
        print(f"📝 Reflexion: Qwen API response received (length: {len(response)})")
        
        # Extract and validate JSON
        if "{" in response and "}" in response:
            start = response.find("{")
            end = response.rfind("}") + 1
            json_str = response[start:end]
            
            print(f"🔍 Reflexion: Parsing Qwen API JSON response...")
            
            # Validate JSON structure
            plan = json.loads(json_str)
            if "commands" in plan and isinstance(plan["commands"], list):
                print(f"✅ Reflexion: Generated {len(plan['commands'])} commands using learned rules")
                return ("final", json_str)
        
        print(f"⚠️ Reflexion: Using raw Qwen API response")
        return ("final", response)  # Return raw Qwen API response
        
    except Exception as e:
        print(f"❌ Reflexion planning error: {e}")
        print("❌ Reflexion requires Qwen API - no fallbacks allowed")
        raise RuntimeError(f"Reflexion planning failed: {e}")

def _analyze_agents(context: dict) -> str:
    """Analyze agent status for reflexion."""
    agents = context.get("agents", [])
    analysis = []
    
    for agent in agents:
        kind = agent.get("kind", "unknown")
        agent_id = agent.get("id", "?")
        pos = agent.get("pos", [0, 0])
        status = f"{kind.upper()} {agent_id} at {pos}: "
        
        if kind == "medic":
            if agent.get("carrying", False):
                carrying_id = agent.get("carrying_id", "?")
                status += f"carrying survivor {carrying_id} - needs hospital"
            else:
                status += "available for rescue operations"
        elif kind == "fire_truck":
            fires = context.get("fires", [])
            if fires:
                nearest_fire = min(fires, 
                    key=lambda f: abs(f[0] - pos[0]) + abs(f[1] - pos[1]))
                dist = abs(nearest_fire[0] - pos[0]) + abs(nearest_fire[1] - pos[1])
                status += f"should extinguish fire at {nearest_fire} (dist: {dist})"
            else:
                status += "no fires remaining - mission complete"
        elif kind == "rubble_truck":
            rubble = context.get("rubble", [])
            if rubble:
                nearest_rubble = min(rubble, 
                    key=lambda r: abs(r[0] - pos[0]) + abs(r[1] - pos[1]))
                dist = abs(nearest_rubble[0] - pos[0]) + abs(nearest_rubble[1] - pos[1])
                if dist <= 1:
                    status += f"should clear rubble at {nearest_rubble} (adjacent)"
                else:
                    status += f"should move to rubble at {nearest_rubble} (dist: {dist})"
            else:
                status += "no rubble remaining - mission complete"
        else:
            status += "available"
        
        analysis.append(status)
    
    return "\n".join(analysis)

def _analyze_priorities(context: dict) -> str:
    """Analyze crisis priorities for reflexion."""
    survivors = context.get("survivors", [])
    fires = context.get("fires", [])
    rubble = context.get("rubble", [])
    
    priorities = []
    
    # Urgent survivors
    urgent_survivors = [s for s in survivors if s.get("deadline", 999) < 50]
    if urgent_survivors:
        priorities.append(f"CRITICAL: {len(urgent_survivors)} survivors with deadline < 50")
    
    # Fire spread risk
    if len(fires) > 2:
        priorities.append(f"HIGH: {len(fires)} active fires - spread risk")
    
    # Rubble blocking paths
    if len(rubble) > 3:
        priorities.append(f"MEDIUM: {len(rubble)} rubble blocks - path obstruction risk")
    
    return "\n".join(priorities) if priorities else "Normal operations"

# No if-else fallback functions - Reflexion uses pure LLM reasoning with learned rules only