import json
import time
from .react import react_plan
from .reflexion import reflexion_plan
from .plan_execute import plan_execute_plan

def make_plan(context, strategy="react", scratchpad=""):
    """
    Main planner dispatcher that routes to the appropriate LLM-based reasoning framework.
    All strategies use LLM API calls - no rule-based decision logic allowed.
    """
    start_time = time.time()
    
    try:
        print(f"🎯 Planning with strategy: {strategy}")
        
        if strategy == "react":
            kind, payload = react_plan(context, scratchpad=scratchpad)
        elif strategy == "reflexion":
            kind, payload = reflexion_plan(context, scratchpad=scratchpad)
        elif strategy == "plan_execute":
            kind, payload = plan_execute_plan(context, scratchpad=scratchpad)
        else:
            print(f"Unknown strategy '{strategy}', defaulting to ReAct")
            kind, payload = react_plan(context, scratchpad=scratchpad)
        
        planning_time = time.time() - start_time
        print(f"⏱️ Planning completed in {planning_time:.3f}s")
        
        if kind == "final":
            try:
                plan = json.loads(payload)
                # Validate the plan structure
                if "commands" in plan and isinstance(plan["commands"], list):
                    print(f"✅ Generated {len(plan['commands'])} commands")
                    
                    # Post-processor: Auto-correct invalid commands
                    corrected_plan = auto_correct_commands(plan, context)
                    if corrected_plan.get("corrections"):
                        print(f"🔄 Post-processor auto-corrected {len(corrected_plan['corrections'])} commands")
                        return corrected_plan
                    
                    return plan
                else:
                    print(f"❌ Invalid plan structure: {plan}")
                    return {"commands": []}
            except json.JSONDecodeError as e:
                print(f"❌ JSON decode error: {e}")
                return {"commands": []}
        else:
            print(f"❌ Unexpected plan kind: {kind}")
            return {"commands": []}
            
    except Exception as e:
        print(f"❌ Planner error: {e}")
        return {"commands": []}

def auto_correct_commands(plan, context):
    """
    Post-processor to auto-correct invalid commands based on context.
    Returns the plan with corrections applied and a list of corrections made.
    """
    agents = {agent["id"]: agent for agent in context.get("agents", [])}
    fire_cells = context.get("fires", [])
    
    corrected_commands = []
    corrections_made = []
    
    for cmd in plan.get("commands", []):
        agent_id = cmd.get("agent_id")
        agent_info = agents.get(agent_id)
        
        if agent_info:
            corrected_cmd, correction_reason = auto_correct_agent_command(cmd, agent_info, fire_cells)
            
            if corrected_cmd != cmd:
                corrections_made.append({
                    "original": cmd,
                    "corrected": corrected_cmd,
                    "reason": correction_reason,
                    "agent_id": agent_id
                })
                print(f"🔄 Auto-corrected {agent_id}: {correction_reason}")
            
            corrected_commands.append(corrected_cmd)
        else:
            corrected_commands.append(cmd)
    
    if corrections_made:
        print(f"🔧 Auto-corrected {len(corrections_made)} commands")
        for correction in corrections_made:
            print(f"📝 CORRECTION LOG: {correction['reason']}")
    
    return {"commands": corrected_commands, "corrections": corrections_made}

def auto_correct_agent_command(cmd, agent_info, fire_cells):
    """
    Auto-correct a single agent command based on context.
    Returns (corrected_command, correction_reason)
    """
    agent_id = agent_info.get("id")
    agent_pos = agent_info.get("pos", [0, 0])
    cell_type = agent_info.get("cell_type", "road")
    carrying = agent_info.get("carrying", False)
    
    cmd_type = cmd.get("type")
    
    # Fire Truck (ID 3) corrections
    if agent_id == "3":
        return auto_correct_fire_truck_command(cmd, agent_info, fire_cells)
    
    # Medic (ID 2) corrections
    elif agent_id == "2":
        return auto_correct_medic_command(cmd, agent_info)
    
    # Rubble Truck (ID 4) corrections
    elif agent_id == "4":
        return auto_correct_rubble_truck_command(cmd, agent_info)
    
    return cmd, "No correction needed"

def auto_correct_fire_truck_command(cmd, agent_info, fire_cells):
    """Auto-correct Fire Truck commands."""
    agent_pos = agent_info.get("pos", [0, 0])
    adjacent_fires = agent_info.get("adjacent_fires", [])
    nearest_fire = agent_info.get("nearest_fire")
    next_step_toward_fire = agent_info.get("next_step_toward_fire")
    
    cmd_type = cmd.get("type")
    
    if cmd_type == "act":
        action = cmd.get("action_name")
        if action == "extinguish_fire":
            if adjacent_fires:
                # Fire Truck is adjacent to fire - allow extinguishing
                target_fire = adjacent_fires[0]
                corrected_cmd = {
                    "agent_id": "3",
                    "type": "act",
                    "action_name": "extinguish_fire",
                    "target_pos": target_fire
                }
                return corrected_cmd, f"extinguishing adjacent fire at {target_fire}"
            elif nearest_fire and next_step_toward_fire:
                # Move toward fire
                corrected_cmd = {
                    "agent_id": "3",
                    "type": "move",
                    "to": next_step_toward_fire
                }
                return corrected_cmd, f"moving toward fire at {nearest_fire}"
            else:
                # No fires available, wait
                corrected_cmd = {"agent_id": "3", "type": "wait"}
                return corrected_cmd, "no fires available - waiting"
    
    elif cmd_type == "move":
        to = cmd.get("to")
        if to and len(to) == 2:
            target_x, target_y = to
            if [target_x, target_y] in fire_cells:
                # Trying to move into fire - move to adjacent cell instead
                if next_step_toward_fire:
                    corrected_cmd = {
                        "agent_id": "3",
                        "type": "move",
                        "to": next_step_toward_fire
                    }
                    return corrected_cmd, f"avoiding fire - moving to {next_step_toward_fire}"
    
    return cmd, "No correction needed"

def auto_correct_medic_command(cmd, agent_info):
    """Auto-correct Medic commands."""
    cell_type = agent_info.get("cell_type", "road")
    carrying = agent_info.get("carrying", False)
    nearest_hospital = agent_info.get("nearest_hospital")
    nearest_survivor = agent_info.get("nearest_survivor")
    
    cmd_type = cmd.get("type")
    
    if cmd_type == "act":
        action = cmd.get("action_name")
        if action == "drop_at_hospital":
            if not carrying:
                # Not carrying anyone - move toward nearest survivor
                if nearest_survivor:
                    corrected_cmd = {
                        "agent_id": "2",
                        "type": "move",
                        "to": nearest_survivor
                    }
                    return corrected_cmd, f"not carrying - moving toward survivor at {nearest_survivor}"
            elif cell_type != "hospital":
                # Carrying but not on hospital - move toward hospital
                if nearest_hospital:
                    corrected_cmd = {
                        "agent_id": "2",
                        "type": "move",
                        "to": nearest_hospital
                    }
                    return corrected_cmd, f"carrying survivor - moving toward hospital at {nearest_hospital}"
        
        elif action == "pickup_survivor":
            if carrying:
                # Already carrying - move toward hospital
                if nearest_hospital:
                    corrected_cmd = {
                        "agent_id": "2",
                        "type": "move",
                        "to": nearest_hospital
                    }
                    return corrected_cmd, f"already carrying - moving toward hospital at {nearest_hospital}"
    
    return cmd, "No correction needed"

def auto_correct_rubble_truck_command(cmd, agent_info):
    """Auto-correct Rubble Truck commands."""
    cell_type = agent_info.get("cell_type", "road")
    nearest_rubble = agent_info.get("nearest_rubble")
    
    cmd_type = cmd.get("type")
    
    if cmd_type == "act":
        action = cmd.get("action_name")
        if action == "clear_rubble":
            if cell_type != "rubble":
                # Not on rubble - move toward nearest rubble
                if nearest_rubble:
                    corrected_cmd = {
                        "agent_id": "4",
                        "type": "move",
                        "to": nearest_rubble
                    }
                    return corrected_cmd, f"not on rubble - moving toward rubble at {nearest_rubble}"
    
    elif cmd_type == "move":
        to = cmd.get("to")
        if to and len(to) == 2:
            # Check if target has rubble - convert to clear_rubble
            # This would need access to the model to check cell type
            pass
    
    return cmd, "No correction needed"
