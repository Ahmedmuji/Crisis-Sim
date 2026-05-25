# server.py — Mesa 1.2.1 compatible, FIXED single grid visualization

import os
import yaml
from typing import Dict, Tuple, Iterable
from mesa.visualization.modules import CanvasGrid, ChartModule, TextElement
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.UserParam import UserSettableParameter
from env.world import CrisisModel
from env.agents import MedicAgent, FireTruckAgent, RubbleTruckAgent, Survivor

# Default map configuration - will be overridden by user selection
DEFAULT_MAP = "medium"
SEED = None  # Will be randomized each time for different map states

# Available map configurations
AVAILABLE_MAPS = {
    "small": "configs/map_small.yaml",
    "medium": "configs/map_medium.yaml", 
    "hard": "configs/map_hard.yaml"
} 

# FIXED: Remove duplicate GridVisualization class that was creating the second grid

def agent_portrayal(agent):
    """FIXED: Enhanced agent portrayal with better visibility and environment integration."""
    if agent is None:
        return
    
    p = {"Layer": 2, "Filled": "true"}  # Agents on top layer
    
    # Check for cell type at agent position for background
    if hasattr(agent, 'model') and hasattr(agent, 'pos'):
        cell_type = agent.model.cell_type(agent.pos[0], agent.pos[1])
        if cell_type in ["fire", "rubble", "hospital", "depot", "building"]:
            # Add background cell type indicator
            cell_portrayal = get_cell_portrayal(cell_type)
            p.update({
                "stroke_color": cell_portrayal["stroke_color"],
                "stroke_width": cell_portrayal["stroke_width"] + 1
            })

    if isinstance(agent, MedicAgent):
        # Medic: Green circle with status-based coloring
        battery_pct = getattr(agent, "battery_level", 100) / max(getattr(agent, "battery_capacity", 100), 1)
        carrying = getattr(agent, "carrying", False)
        
        if battery_pct <= 0.2:
            color = "#f44336"  # Red for low battery
            text = "🔋"
        elif carrying:
            color = "#1565c0"  # Dark blue when carrying
            text = "🚑+"
        else:
            color = "#4caf50"  # Green when available
            text = "🚑"
            
        p.update({
            "Shape": "circle", 
            "Color": color, 
            "r": 0.6,
            "text": text,
            "text_color": "white",
            "stroke_color": "#2e7d32" if not carrying else "#0d47a1",
            "stroke_width": 2
        })

    elif isinstance(agent, FireTruckAgent):
        # Truck: Red square with resource-based coloring
        water_pct = getattr(agent, "water", 30) / max(getattr(agent, "water_max", 30), 1)
        tools_pct = getattr(agent, "tools", 10) / max(getattr(agent, "tools_max", 10), 1)
        battery_pct = getattr(agent, "battery_level", 100) / max(getattr(agent, "battery_capacity", 100), 1)
        
        if battery_pct <= 0.2:
            color = "#f44336"  # Red for low battery
            text = "🔋"
        elif water_pct <= 0.2 and tools_pct <= 0.2:
            color = "#ff5722"  # Deep orange for no resources
            text = "⚠️"
        elif water_pct <= 0.2 or tools_pct <= 0.2:
            color = "#ff9800"  # Orange for low resources
            text = "🚚!"
        else:
            color = "#f44336"  # Red for fire truck
            text = "🚒"
            
        p.update({
            "Shape": "rect", 
            "Color": color, 
            "w": 0.8, 
            "h": 0.8,
            "text": text,
            "text_color": "white",
            "stroke_color": "#d32f2f",
            "stroke_width": 2
        })

    elif isinstance(agent, RubbleTruckAgent):
        # Rubble Truck: Brown square with tools level
        tools_pct = getattr(agent, "tools", 10) / max(getattr(agent, "tools_max", 10), 1)
        battery_pct = getattr(agent, "battery_level", 100) / max(getattr(agent, "battery_capacity", 100), 1)
        
        if battery_pct <= 0.2:
            color = "#f44336"  # Red for low battery
            text = "🔋"
        elif tools_pct <= 0.2:
            color = "#ff9800"  # Orange for low tools
            text = "🚛!"
        else:
            color = "#8d6e63"  # Brown for rubble truck
            text = "🚛"
            
        p.update({
            "Shape": "rect", 
            "Color": color, 
            "w": 0.8, 
            "h": 0.8,
            "text": text,
            "text_color": "white",
            "stroke_color": "#5d4037",
            "stroke_width": 2
        })

    elif isinstance(agent, Survivor):
        # Survivor: Circle with urgency-based coloring and size
        deadline = getattr(agent, "life_deadline", 200)
        picked = getattr(agent, "_picked", False)
        dead = getattr(agent, "_dead", False)
        
        if dead:
            color = "#424242"  # Gray for dead
            text = "💀"
            size = 0.3
        elif picked:
            color = "#9c27b0"  # Purple for picked up
            text = "📦"
            size = 0.4
        elif deadline < 30:
            color = "#d32f2f"  # Dark red for critical
            text = "🆘"
            size = 0.6
        elif deadline < 60:
            color = "#f57c00"  # Orange for urgent
            text = "⚡"
            size = 0.5
        elif deadline < 120:
            color = "#fbc02d"  # Yellow for moderate
            text = "👤"
            size = 0.4
        else:
            color = "#689f38"  # Green for safe
            text = "👤"
            size = 0.4
            
        p.update({
            "Shape": "circle", 
            "Color": color, 
            "r": size,
            "text": text,
            "text_color": "black" if deadline > 30 else "white",
            "stroke_color": "#333333",
            "stroke_width": 1
        })

    elif hasattr(agent, 'element_type'):  # StaticEnvironmentAgent
        # Handle static environment elements
        element_type = agent.element_type
        
        if element_type == "fire":
            p.update({
                "Shape": "rect",
                "Color": "#ff4444",
                "w": 1.0,
                "h": 1.0,
                "text": "🔥",
                "text_color": "white",
                "stroke_color": "#cc0000",
                "stroke_width": 2,
                "Layer": 0
            })
        elif element_type == "rubble":
            p.update({
                "Shape": "rect",
                "Color": "#8b4513",
                "w": 1.0,
                "h": 1.0,
                "text": "🧱",
                "text_color": "white",
                "stroke_color": "#654321",
                "stroke_width": 1,
                "Layer": 0
            })
        elif element_type == "hospital":
            p.update({
                "Shape": "rect",
                "Color": "#4caf50",
                "w": 1.0,
                "h": 1.0,
                "text": "🏥",
                "text_color": "white",
                "stroke_color": "#2e7d32",
                "stroke_width": 2,
                "Layer": 0
            })
        elif element_type == "depot":
            p.update({
                "Shape": "rect",
                "Color": "#ffeb3b",
                "w": 1.0,
                "h": 1.0,
                "text": "⛽",
                "text_color": "black",
                "stroke_color": "#f57f17",
                "stroke_width": 2,
                "Layer": 0
            })
        elif element_type == "building":
            p.update({
                "Shape": "rect",
                "Color": "#34495e",
                "w": 1.0,
                "h": 1.0,
                "text": "🏢",
                "text_color": "white",
                "stroke_color": "#2c3e50",
                "stroke_width": 1,
                "Layer": 0
            })

    else:
        # Unknown agent
        p.update({
            "Shape": "circle", 
            "Color": "#9e9e9e", 
            "r": 0.3,
            "text": "?",
            "text_color": "white"
        })

    return p


def get_cell_portrayal(cell_type):
    """Get portrayal data for a cell type."""
    if cell_type == "fire":
        return {
            "Color": "#ff4444",
            "text": "🔥",
            "text_color": "white",
            "stroke_color": "#cc0000",
            "stroke_width": 2
        }
    elif cell_type == "rubble":
        return {
            "Color": "#8b4513",
            "text": "🧱",
            "text_color": "white",
            "stroke_color": "#654321",
            "stroke_width": 1
        }
    elif cell_type == "hospital":
        return {
            "Color": "#4caf50",
            "text": "🏥",
            "text_color": "white",
            "stroke_color": "#2e7d32",
            "stroke_width": 2
        }
    elif cell_type == "depot":
        return {
            "Color": "#607d8b",
            "text": "⚡",
            "text_color": "white",
            "stroke_color": "#455a64",
            "stroke_width": 2
        }
    elif cell_type == "building":
        return {
            "Color": "#34495e",
            "text": "🏢",
            "text_color": "white",
            "stroke_color": "#2c3e50",
            "stroke_width": 1
        }
    else:
        return {
            "Color": "#ecf0f1",
            "text": "",
            "stroke_color": "#bdc3c7",
            "stroke_width": 1
        }

def cell_portrayal(model, x, y):
    """Handle portrayal of cell types (fire, rubble, hospital, depot)."""
    cell_type = model.cell_type(x, y)
    portrayal = get_cell_portrayal(cell_type)
    portrayal.update({
        "Shape": "rect",
        "w": 1.0,
        "h": 1.0,
        "Layer": 0
    })
    return portrayal


def environment_portrayal(model):
    """FIXED: Draw environment elements (fires, rubble, buildings) as background layer."""
    portrayals = []
    
    for y in range(model.height):
        for x in range(model.width):
            cell_type = model.cell_type(x, y)
            
            if cell_type == "fire":
                portrayals.append({
                    "Shape": "rect",
                    "Color": "#ff4444",
                    "Layer": 0,
                    "x": x, "y": y,
                    "w": 1, "h": 1,
                    "Filled": "true",
                    "text": "🔥",
                    "text_color": "white",
                    "stroke_color": "#cc0000",
                    "stroke_width": 2
                })
            
            elif cell_type == "rubble":
                portrayals.append({
                    "Shape": "rect",
                    "Color": "#8b4513",
                    "Layer": 0,
                    "x": x, "y": y,
                    "w": 1, "h": 1,
                    "Filled": "true",
                    "text": "🧱",
                    "text_color": "white",
                    "stroke_color": "#654321",
                    "stroke_width": 1
                })
                
            elif cell_type == "hospital":
                portrayals.append({
                    "Shape": "rect",
                    "Color": "#4caf50",
                    "Layer": 0,
                    "x": x, "y": y,
                    "w": 1, "h": 1,
                    "Filled": "true",
                    "text": "🏥",
                    "text_color": "white",
                    "stroke_color": "#2e7d32",
                    "stroke_width": 2
                })
                
            elif cell_type == "depot":
                portrayals.append({
                    "Shape": "rect",
                    "Color": "#ffeb3b",
                    "Layer": 0,
                    "x": x, "y": y,
                    "w": 1, "h": 1,
                    "Filled": "true",
                    "text": "⛽",
                    "text_color": "black",
                    "stroke_color": "#f57f17",
                    "stroke_width": 2
                })
                
            elif cell_type == "building":
                portrayals.append({
                    "Shape": "rect",
                    "Color": "#34495e",
                    "Layer": 0,
                    "x": x, "y": y,
                    "w": 1, "h": 1,
                    "Filled": "true",
                    "text": "🏢",
                    "text_color": "white"
                })
    
    return portrayals


def combined_portrayal(agent):
    """FIXED: Combined portrayal function that handles both agents and environment."""
    # If it's an agent, use agent portrayal
    if agent is not None:
        return agent_portrayal(agent)
    
    # This shouldn't be called for environment, but return empty if it is
    return {}

def get_all_portrayals(model):
    """Get all portrayals including agents and environment elements."""
    portrayals = []
    
    # Get all agents
    for agent in model.schedule.agents:
        if agent is not None:
            portrayal = agent_portrayal(agent)
            if portrayal:
                portrayal["x"] = agent.pos[0] if hasattr(agent, 'pos') and agent.pos else 0
                portrayal["y"] = agent.pos[1] if hasattr(agent, 'pos') and agent.pos else 0
                portrayals.append(portrayal)
    
    # Get environment elements
    for y in range(model.height):
        for x in range(model.width):
            cell_type = model.cell_type(x, y)
            if cell_type in ["fire", "rubble", "hospital", "depot", "building"]:
                portrayal = get_cell_portrayal(cell_type)
                portrayal.update({
                    "x": x,
                    "y": y,
                    "Shape": "rect",
                    "w": 1.0,
                    "h": 1.0,
                    "Layer": 0
                })
                portrayals.append(portrayal)
    
    return portrayals


# ---------------- Config helpers ----------------

def load_cfg(path: str) -> Dict:
    if not os.path.exists(path):
        print(f"Warning: Config file {path} not found, using default configuration")
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f) or {}
            print(f"Loaded config from {path}: {list(config.keys())}")
            return config
    except Exception as e:
        print(f"Error loading config from {path}: {e}")
        return {}


def _iter_points_from_cfg(cfg: Dict) -> Iterable[Tuple[int, int]]:
    """Yield all (x,y) points referenced in the cfg to infer bounds."""
    depot = cfg.get("depot")
    if isinstance(depot, (list, tuple)) and len(depot) == 2:
        yield (int(depot[0]), int(depot[1]))

    for key in ("hospitals", "rubble", "initial_fires", "buildings"):
        for item in cfg.get(key, []) or []:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                yield (int(item[0]), int(item[1]))

    for s in (cfg.get("survivors_list") or []):
        if isinstance(s, dict) and "pos" in s and isinstance(s["pos"], (list, tuple)) and len(s["pos"]) == 2:
            yield (int(s["pos"][0]), int(s["pos"][1]))
        elif isinstance(s, (list, tuple)) and len(s) == 2:
            yield (int(s[0]), int(s[1]))


def infer_grid_size(cfg: Dict, default: Tuple[int, int] = (20, 20)) -> Tuple[int, int]:
    """Determine (width, height) from cfg, supporting multiple schema variants."""
    grid = cfg.get("grid") or {}
    if isinstance(grid, dict) and "w" in grid and "h" in grid:
        return int(grid["w"]), int(grid["h"])

    if "width" in cfg and "height" in cfg:
        return int(cfg["width"]), int(cfg["height"])

    max_x = max_y = -1
    for (x, y) in _iter_points_from_cfg(cfg):
        if x > max_x: max_x = x
        if y > max_y: max_y = y
    if max_x >= 0 and max_y >= 0:
        return max_x + 3, max_y + 3  # Add padding

    return default


# ---------------- UI panels ----------------

class StatsPanel(TextElement):
    """FIXED: Enhanced stats panel with better formatting and single-source data."""
    
    def render(self, model) -> str:
        # Get survivor counts
        survivors_on_map = sum(
            1 for a in model.schedule.agents
            if isinstance(a, Survivor)
            and not getattr(a, "_picked", False)
            and not getattr(a, "_dead", False)
        )

        survivors_carrying = sum(
            1 for a in model.schedule.agents
            if isinstance(a, MedicAgent) and getattr(a, "carrying", False)
        )

        survivors_queued = sum(len(q) for q in getattr(model, "hospital_queues", {}).values())

        # Count hazards
        fires_count = sum(
            1 for y in range(model.height) for x in range(model.width)
            if model.cell_type(x, y) == "fire"
        )
        rubble_count = sum(
            1 for y in range(model.height) for x in range(model.width)
            if model.cell_type(x, y) == "rubble"
        )

        # Agent status summary
        agent_status = {}
        low_battery_count = 0
        
        for a in model.schedule.agents:
            if hasattr(a, "kind") or isinstance(a, (MedicAgent, FireTruckAgent, RubbleTruckAgent)):
                kind = getattr(a, "kind", a.__class__.__name__.lower().replace("agent", ""))
                if kind not in agent_status:
                    agent_status[kind] = {"total": 0, "low_battery": 0, "active": 0}
                
                agent_status[kind]["total"] += 1
                
                if hasattr(a, "battery_level") and hasattr(a, "battery_capacity"):
                    battery_pct = a.battery_level / max(a.battery_capacity, 1)
                    if battery_pct < 0.3:
                        agent_status[kind]["low_battery"] += 1
                        low_battery_count += 1
                    elif battery_pct > 0.5:
                        agent_status[kind]["active"] += 1

        # Calculate total survivors
        total = getattr(model, "total_survivors", None)
        if total is None:
            total = survivors_on_map + survivors_carrying + survivors_queued + model.rescued + model.deaths

        return (
            f"<div style='font-family: monospace; font-size: 12px; line-height: 1.4; "
            f"background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); "
            f"padding: 12px; border-radius: 8px; border: 2px solid #dee2e6; margin: 5px 0;'>"
            f"<div style='text-align: center; font-weight: bold; color: #dc3545; font-size: 14px; margin-bottom: 8px;'>"
            f"🚨 CRISIS RESPONSE SIMULATION</div>"
            
            f"<div style='display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 8px;'>"
            f"<div style='background: #fff3cd; padding: 6px; border-radius: 4px; border-left: 3px solid #ffc107;'>"
            f"<strong>⏱️ Time:</strong> {getattr(model, 'time', 0)} ticks<br/>"
            f"<strong>✅ Rescued:</strong> {model.rescued}<br/>"
            f"<strong>💀 Deaths:</strong> {model.deaths}</div>"
            
            f"<div style='background: #d1ecf1; padding: 6px; border-radius: 4px; border-left: 3px solid #17a2b8;'>"
            f"<strong>👥 On Map:</strong> {survivors_on_map}<br/>"
            f"<strong>🚑 Carried:</strong> {survivors_carrying}<br/>"
            f"<strong>🏥 Queued:</strong> {survivors_queued}</div></div>"
            
            f"<div style='background: #f8d7da; padding: 6px; border-radius: 4px; border-left: 3px solid #dc3545; margin-bottom: 8px;'>"
            f"<strong>🔥 Active Fires:</strong> {fires_count} | "
            f"<strong>🗿 Rubble:</strong> {rubble_count} | "
            f"<strong>🔋 Low Battery:</strong> {low_battery_count} agents<br/>"
            f"<strong>📈 Extinguished:</strong> {model.fires_extinguished} fires | "
            f"<strong>🧱 Cleared:</strong> {getattr(model, 'rubble_cleared', 0)} rubble blocks</div>"
            
            f"<div style='background: #d4edda; padding: 6px; border-radius: 4px; border-left: 3px solid #28a745;'>"
            f"<strong>🤖 Agent Status:</strong> "
        )
        + " | ".join([
            f"{kind.upper()}: {data['total']} ({data['active']} active, {data['low_battery']} low bat)"
            for kind, data in agent_status.items()
        ]) + (
            f"<br/><strong>⚡ Performance:</strong> {model.tool_calls} LLM calls, "
            f"{model.battery_recharges} recharges, {model.invalid_actions} invalid actions, {model.replans} replans"
            f"</div></div>"
        )


class LegendPanel(TextElement):
    """FIXED: Comprehensive legend with visual indicators."""
    
    def render(self, model) -> str:
        return (
            '<div style="font-family: sans-serif; line-height: 1.5; margin: 5px 0; '
            'background: linear-gradient(135deg, #e8f5e8 0%, #d4edda 100%); '
            'padding: 12px; border-radius: 8px; border: 2px solid #28a745;">'
            
            '<div style="text-align: center; font-weight: bold; color: #155724; font-size: 14px; margin-bottom: 10px;">'
            '🎮 SIMULATION LEGEND & GUIDE</div>'
            
            '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">'
            
            '<div><strong>🤖 RESCUE AGENTS:</strong><br/>'
            '🚒 <span style="color: #f44336; font-weight: bold;">FIRE TRUCK</span> - Extinguishes fires, clears rubble<br/>'
            '🚑 <span style="color: #4caf50; font-weight: bold;">MEDIC</span> - Rescues survivors (turns blue when carrying)<br/>'
            '✈️ <span style="color: #2196f3; font-weight: bold;">DRONE</span> - Aerial surveillance and reconnaissance<br/>'
            '👤 <span style="color: #fbc02d; font-weight: bold;">SURVIVOR</span> - Needs rescue (color = urgency level)</div>'
            
            '<div><strong>🏗️ ENVIRONMENT:</strong><br/>'
            '🔥 <span style="color: #ff4444; font-weight: bold;">FIRE</span> - Blocks movement, needs extinguishing<br/>'
            '🧱 <span style="color: #8b4513; font-weight: bold;">RUBBLE</span> - Blocks vehicles, can be cleared<br/>'
            '🏥 <span style="color: #4caf50; font-weight: bold;">HOSPITAL</span> - Drop point for survivors<br/>'
            '⛽ <span style="color: #ffeb3b; font-weight: bold;">DEPOT</span> - Recharge/resupply station<br/>'
            '🏢 <span style="color: #34495e; font-weight: bold;">BUILDING</span> - Static obstacle, blocks movement</div>'
            
            '</div>'
            
            '<div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #28a745;">'
            '<strong>🎯 MISSION OBJECTIVE:</strong> Rescue all survivors before they perish. '
            'Medics carry survivors to hospitals, trucks clear obstacles, drones provide intel. '
            'Watch battery levels and resupply at depot when needed!'
            '</div>'
            '</div>'
        )


# ---------------- Launch ----------------

def save_initial_map_config(map_name: str, cfg: dict, random_seed: int, width: int, height: int):
    """Save initial map configuration to results/raw directory."""
    import json
    import os
    from datetime import datetime
    
    # Ensure results/raw directory exists
    os.makedirs("results/raw", exist_ok=True)
    
    # Create configuration data
    config_data = {
        "timestamp": datetime.now().isoformat(),
        "map_name": map_name,
        "random_seed": random_seed,
        "grid_size": {"width": width, "height": height},
        "configuration": cfg,
        "element_counts": {
            "hospitals": len(cfg.get("hospitals", [])),
            "depots": len(cfg.get("depots", [])),
            "initial_fires": len(cfg.get("initial_fires", [])),
            "rubble": len(cfg.get("rubble", [])),
            "buildings": len(cfg.get("buildings", [])),
            "survivors": cfg.get("survivors", 0)
        }
    }
    
    # Generate filename with timestamp and map name
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results/raw/initial_config_{map_name}_{timestamp}_seed{random_seed}.json"
    
    # Save to file
    try:
        with open(filename, 'w') as f:
            json.dump(config_data, f, indent=2)
        print(f"💾 Saved initial map configuration to: {filename}")
    except Exception as e:
        print(f"❌ Failed to save initial map configuration: {e}")

def launch(port: int = 8521, map_name: str = "small"):
    """Launch the CrisisSim server with specified map configuration."""
    # Select map configuration
    map_path = AVAILABLE_MAPS.get(map_name, AVAILABLE_MAPS[DEFAULT_MAP])
    if map_name not in AVAILABLE_MAPS:
        print(f"⚠️ Unknown map '{map_name}', using default: {DEFAULT_MAP}")
        map_name = DEFAULT_MAP
        map_path = AVAILABLE_MAPS[DEFAULT_MAP]
    
    cfg = load_cfg(map_path)
    width, height = infer_grid_size(cfg, default=(15, 15))
    
    # Generate random seed for each simulation run to ensure different map states
    import random
    random_seed = random.randint(1, 1000000)
    
    # Save initial map configuration to results/raw
    save_initial_map_config(map_name, cfg, random_seed, width, height)
    
    print(f"🗺️ Using map: {map_name} ({map_path})")
    print(f"🎲 Random seed: {random_seed} (ensures different map state each time)")
    print(f"Initializing simulation: {width}x{height} grid")
    print(f"Config elements: depot={cfg.get('depot')}, depots={len(cfg.get('depots', []))}, hospitals={len(cfg.get('hospitals', []))}, fires={len(cfg.get('initial_fires', []))}, rubble={len(cfg.get('rubble', []))}")

    # FIXED: Proper canvas sizing for single grid
    canvas_w = min(800, max(500, width * 25))
    canvas_h = min(800, max(500, height * 25))
    
    # FIXED: Single grid visualization with both agents and environment
    grid = CanvasGrid(combined_portrayal, width, height, canvas_w, canvas_h)
    
    charts = ChartModule(
        [
            {"Label": "rescued", "Color": "#4caf50"},
            {"Label": "deaths", "Color": "#f44336"},
            {"Label": "fires_extinguished", "Color": "#ff9800"},
            {"Label": "roads_cleared", "Color": "#795548"},
            {"Label": "rubble_cleared", "Color": "#8b4513"},
            {"Label": "hospital_overflow_events", "Color": "#9c27b0"},
            {"Label": "battery_recharges", "Color": "#607d8b"},
            {"Label": "invalid_actions", "Color": "#ff5722"},
        ],
        data_collector_name="datacollector",
    )

    legend = LegendPanel()
    stats = StatsPanel()
    
    # FIXED: Single grid setup - removed GridVisualization that was creating the duplicate
    server = ModularServer(
        CrisisModel,
        [legend, stats, grid, charts],  # Only one grid visualization
        f"🚨 CrisisSim - Emergency Response Simulation ({map_name.title()} Map)",
        {"width": width, "height": height, "rng_seed": random_seed, "config": cfg, "render": True},
    )
    
    server.port = port
    print(f"🌐 Starting web UI at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    print(f"📊 Grid size: {width}x{height}, Canvas: {canvas_w}x{canvas_h}")
    print(f"🎯 SINGLE GRID MODE: Only Mesa CanvasGrid will be displayed")
    
    try:
        server.launch()
    except KeyboardInterrupt:
        print("\n👋 Simulation stopped by user")
    except Exception as e:
        print(f"❌ Error starting server on port {port}: {e}")
        print(f"🔄 Trying alternative port {port + 1}...")
        try:
            server.port = port + 1
            server.launch()
        except Exception as e2:
            print(f"❌ Failed to start on port {port + 1}: {e2}")


if __name__ == "__main__":
    import sys
    import socket
    
    # Parse command line arguments
    map_name = DEFAULT_MAP  # default
    if len(sys.argv) > 1:
        map_name = sys.argv[1]
        if map_name not in AVAILABLE_MAPS:
            print(f"❌ Unknown map '{map_name}'. Available maps: {list(AVAILABLE_MAPS.keys())}")
            print(f"Using default map: {DEFAULT_MAP}")
            map_name = DEFAULT_MAP
    
    # FIXED: Better port management
    try:
        def find_free_port(start_port=8521, max_attempts=20):
            for port in range(start_port, start_port + max_attempts):
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.bind(('localhost', port))
                        return port
                except OSError:
                    continue
            return 8521  # fallback
        
        free_port = find_free_port()
        print(f"🚀 Using port {free_port}")
        print(f"🗺️ Available maps: {', '.join(AVAILABLE_MAPS.keys())}")
        launch(port=free_port, map_name=map_name)
    except Exception as e:
        print(f"Error finding free port: {e}")
        launch(port=8521, map_name=map_name)  # fallback