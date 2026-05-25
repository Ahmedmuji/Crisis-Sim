import argparse, os, json, yaml
from pathlib import Path
from env.world import CrisisModel
from reasoning.planner import make_plan

def load_config(path):
    with open(path, "r") as f:
        return yaml.safe_load(f) or {}

def run_episode(map_path, seed=42, ticks=200, provider="mock", strategy="react", log_path=None, render=False):
    os.environ["LLM_PROVIDER"] = provider
    cfg = load_config(map_path)
    W = cfg.get("width", 20)
    H = cfg.get("height", 20)

    model = CrisisModel(W, H, rng_seed=seed, config=cfg, render=render)

    # Create structured logging directory
    if log_path is None:
        log_dir = f"logs/strategy={strategy}/run={seed}/map={Path(map_path).stem}"
        os.makedirs(log_dir, exist_ok=True)
        log_path = f"{log_dir}/episode.jsonl"
    else:
        os.makedirs(Path(log_path).parent, exist_ok=True)

    # Create results directory
    os.makedirs("results/raw", exist_ok=True)
    os.makedirs("results/agg", exist_ok=True)

    transcript = []
    invalid_json_count = 0
    
    with open(log_path, "w", buffering=1, encoding="utf-8") as logf:
        for t in range(ticks):
            state = model.summarize_state()
            plan = make_plan(state, strategy=strategy, scratchpad="\\n".join(transcript[-10:]))
            
            # Validate JSON structure
            if not plan or "commands" not in plan:
                invalid_json_count += 1
                model.invalid_json += 1
                plan = {"commands": []}
            
            cmds = plan.get("commands", [])
            model.set_plan(cmds)

            # Log detailed information
            log_entry = {
                "tick": t,
                "timestamp": t,
                "context": state,
                "plan": plan,
                "commands": cmds,
                "metrics": {
                    "rescued": model.rescued,
                    "deaths": model.deaths,
                    "fires_extinguished": model.fires_extinguished,
                    "roads_cleared": model.roads_cleared,
                    "hospital_overflow_events": model.hospital_overflow_events,
                    "invalid_json": model.invalid_json,
                    "replans": model.replans,
                    "energy_used": model.energy_used,
                    "tool_calls": model.tool_calls,
                    "avg_rescue_time": model.avg_rescue_time
                }
            }
            
            logf.write(json.dumps(log_entry) + "\\n")
            transcript.append(f"t={t}: plan={plan}")

            model.step()
            
            # Check termination conditions
            if model.rescued + model.deaths >= model.total_survivors:
                break

    # Save per-run metrics in the exact format specified
    run_id = f"{Path(map_path).stem}_{strategy}_{seed}"
    
    # Per-run JSON (stdout; save to results/raw/) - exact format as specified
    metrics = {
        "rescued": model.rescued,
        "deaths": model.deaths,
        "avg_rescue_time": model.avg_rescue_time,
        "fires_extinguished": model.fires_extinguished,
        "roads_cleared": model.roads_cleared,
        "energy_used": model.energy_used,
        "tool_calls": model.tool_calls,
        "invalid_json": model.invalid_json,
        "replans": model.replans,
        "hospital_overflow_events": model.hospital_overflow_events
    }
    
    # Extended metrics for CSV aggregation (includes metadata)
    extended_metrics = {
        "run_id": run_id,
        "map": Path(map_path).stem,
        "strategy": strategy,
        "seed": seed,
        "ticks": t + 1,
        **metrics  # Include all the basic metrics
    }
    
    # Save individual run results (exact format as specified)
    with open(f"results/raw/{run_id}.json", "w") as f:
        json.dump(metrics, f, indent=2)
    
    # Also save extended metrics for CSV aggregation
    with open(f"results/raw/{run_id}_extended.json", "w") as f:
        json.dump(extended_metrics, f, indent=2)
    
    return metrics
# --- context discovery helper -----------------------------------------------
def build_state(model):
    """
    Try to reuse an existing context/export function from the project.
    Falls back to a minimal dict if none is found.
    """
    candidates = [
        ("crisis.context",        ["export_context", "build_context", "get_context", "to_dict"]),
        ("crisis.utils.context",  ["export_context", "build_context", "get_context", "to_dict"]),
        ("crisis.state",          ["export_context", "build_context", "get_context", "to_dict"]),
        ("crisis.server",         ["export_context", "build_context", "get_context", "serialize", "to_dict"]),
    ]

    # 1) Try known modules/functions
    for mod_name, fn_names in candidates:
        try:
            mod = __import__(mod_name, fromlist=["*"])
        except Exception:
            continue
        for fn in fn_names:
            if hasattr(mod, fn):
                try:
                    return getattr(mod, fn)(model)
                except TypeError:
                    # Some projects expose to_dict() with no args
                    try:
                        return getattr(mod, fn)()
                    except Exception:
                        pass
                except Exception:
                    pass

    # 2) Try a method on the model (if it exists)
    for meth in ("export_context", "to_dict", "as_dict"):
        if hasattr(model, meth) and callable(getattr(model, meth)):
            try:
                return getattr(model, meth)()
            except Exception:
                pass

    # 3) Minimal, safe fallback
    tick = getattr(model, "tick", None)
    if tick is None and hasattr(model, "schedule") and hasattr(model.schedule, "time"):
        tick = model.schedule.time

    agents_list = []
    if hasattr(model, "schedule") and hasattr(model.schedule, "agents"):
        for i, a in enumerate(model.schedule.agents):
            agents_list.append({
                "id": getattr(a, "unique_id", i),
                "type": a.__class__.__name__,
                "pos": getattr(a, "pos", None),
            })

    return {
        "tick": tick,
        "map_name": getattr(model, "map_name", getattr(getattr(model, "map", None), "name", None)),
        "agents": agents_list,
        "resources": getattr(model, "resources", {}),
        "events": getattr(model, "events", []),
        "facts": getattr(model, "facts", {}),
    }
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", type=str, default="configs/map_small.yaml")
    ap.add_argument("--provider", type=str, default="mock", choices=["mock","groq","gemini","local"])
    ap.add_argument("--strategy", type=str, default="react", choices=["react", "reflexion", "plan_execute"])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--ticks", type=int, default=200)
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    m = run_episode(args.map, seed=args.seed, ticks=args.ticks, provider=args.provider, strategy=args.strategy, render=args.render)
    print(json.dumps(m, indent=2))

if __name__ == "__main__":
    main()
