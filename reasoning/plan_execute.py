#!/usr/bin/env python3
"""
Plan-and-Execute Framework for Crisis Response
Implements LOCAL LLM-based high-level planning followed by detailed execution.
No if-else rules - pure LLM decision making in two phases.
"""

import json
from typing import Dict, Any, List, Tuple
from .llm_client import llm_complete

def plan_execute_plan(context: dict, scratchpad: str = "") -> tuple:
    """
    Generate a plan using Plan-and-Execute methodology.
    
    Args:
        context: Current state of the crisis simulation
        scratchpad: Previous reasoning history
    
    Returns:
        tuple: ("final", json_string) containing the action plan
    """
    
    # Phase 1: High-level strategic planning
    strategic_plan = _create_strategic_plan(context, scratchpad)
    
    # Phase 2: Detailed execution planning
    execution_plan = _create_execution_plan(context, strategic_plan)
    
    return ("final", execution_plan)

def _create_strategic_plan(context: dict, scratchpad: str) -> str:
    """Create a high-level strategic plan for the crisis response."""
    
    planning_prompt = f"""Crisis coordinator creating strategic plan.

SITUATION:
{json.dumps(context, indent=1)}

PREVIOUS:
{scratchpad}

ASSESS:
- Survivors: {len(context.get('survivors', []))} need rescue
- Fires: {len(context.get('fires', []))} active
- Agents: {len(context.get('agents', []))} available

PRIORITIES:
- Critical survivors (low deadlines)
- Fires threatening infrastructure
- Optimal agent positioning

STRATEGY: Create 3-4 key objectives for rescue, fire suppression, and coordination.

PLAN:"""

    try:
        print(f"🎯 Plan-Execute: Phase 1 - Strategic planning with Qwen API...")
        strategic_response = llm_complete(planning_prompt, temperature=0.3, use_qwen=True)
        print(f"📋 Plan-Execute: Strategic plan generated (length: {len(strategic_response)})")
        return strategic_response
    except Exception as e:
        print(f"❌ Strategic planning error: {e}")
        print("❌ Plan-Execute requires Qwen API - no fallbacks allowed")
        raise RuntimeError(f"Strategic planning failed: {e}")

def _create_execution_plan(context: dict, strategic_plan: str) -> str:
    """Create detailed execution commands based on strategic plan."""
    
    execution_prompt = f"""Implement strategic plan with agent commands.

STRATEGIC PLAN:
{strategic_plan}

CURRENT SITUATION:
{json.dumps(context, indent=1)}

EXECUTE: Generate commands for agents 2(Medic), 3(Fire Truck), 4(Rubble Truck).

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

For each agent, determine the IMMEDIATE action that best serves the strategic plan:

Agent Analysis:
{_analyze_agents_for_execution(context)}

Based on the strategic plan and current agent status, generate specific commands:

CRITICAL REQUIREMENTS:
1. Each command must advance the strategic objectives
2. Commands must be immediately executable (agents at correct positions)
3. Prioritize actions that save lives (rescue urgent survivors)
4. Use pathfinding to navigate around obstacles (buildings)
5. Coordinate agents to avoid conflicts
6. Rubble Truck(4): ONLY use clear_rubble when adjacent to rubble, otherwise use move
7. Rubble Truck(4): If no adjacent rubble, ALWAYS move to nearest rubble position

Output ONLY valid JSON:
{{
  "commands": [
    {{"agent_id": "2", "type": "move", "to": [x, y]}},
    {{"agent_id": "3", "type": "act", "action_name": "extinguish_fire"}},
    {{"agent_id": "4", "type": "act", "action_name": "clear_rubble"}}
  ]
}}

JSON Response:"""

    try:
        print(f"⚡ Plan-Execute: Phase 2 - Execution planning with Qwen API...")
        execution_response = llm_complete(execution_prompt, temperature=0.1, use_qwen=True)
        
        print(f"📝 Plan-Execute: Execution plan generated (length: {len(execution_response)})")
        
        # Extract and validate JSON
        if "{" in execution_response and "}" in execution_response:
            start = execution_response.find("{")
            end = execution_response.rfind("}") + 1
            json_str = execution_response[start:end]
            
            print(f"🔍 Plan-Execute: Parsing execution JSON...")
            
            # Validate JSON structure
            plan = json.loads(json_str)
            if "commands" in plan and isinstance(plan["commands"], list):
                print(f"✅ Plan-Execute: Generated {len(plan['commands'])} execution commands")
                return json_str
        
        print(f"⚠️ Plan-Execute: Using raw Qwen API execution response")
        return execution_response  # Return raw Qwen API response
        
    except Exception as e:
        print(f"❌ Execution planning error: {e}")
        print("❌ Plan-Execute requires Qwen API - no fallbacks allowed")
        raise RuntimeError(f"Execution planning failed: {e}")

def _analyze_agents_for_execution(context: dict) -> str:
    """Analyze agents for execution planning."""
    agents = context.get("agents", [])
    survivors = context.get("survivors", [])
    fires = context.get("fires", [])
    analysis = []
    
    for agent in agents:
        agent_id = agent.get("id", "?")
        kind = agent.get("kind", "unknown")
        pos = agent.get("pos", [0, 0])
        
        status = f"Agent {agent_id} ({kind.upper()}) at {pos}: "
        
        if kind == "medic":
            if agent.get("carrying", False):
                carrying_id = agent.get("carrying_id", "?")
                status += f"carrying survivor {carrying_id} - should move to hospital"
            else:
                # Find nearest urgent survivor
                urgent_survivors = [s for s in survivors if s.get("deadline", 999) < 50]
                if urgent_survivors:
                    nearest = min(urgent_survivors, 
                        key=lambda s: abs(s["pos"][0] - pos[0]) + abs(s["pos"][1] - pos[1]))
                    dist = abs(nearest["pos"][0] - pos[0]) + abs(nearest["pos"][1] - pos[1])
                    status += f"should rescue urgent survivor at {nearest['pos']} (dist: {dist})"
                else:
                    status += "available for rescue operations"
        elif kind == "fire_truck":
            # Find nearest fire
            if fires:
                nearest_fire = min(fires, 
                    key=lambda f: abs(f[0] - pos[0]) + abs(f[1] - pos[1]))
                dist = abs(nearest_fire[0] - pos[0]) + abs(nearest_fire[1] - pos[1])
                status += f"should extinguish fire at {nearest_fire} (dist: {dist})"
            else:
                status += "no fires remaining - mission complete"
        elif kind == "rubble_truck":
            # Find nearest rubble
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
        
        analysis.append(status)
    
    return "\n".join(analysis)

# No if-else fallback functions - Plan-Execute uses pure LLM reasoning in both phases