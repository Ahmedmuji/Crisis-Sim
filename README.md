# CrisisSim: Agentic AI for Disaster Response

A comprehensive LLM-based multi-agent system for earthquake disaster response simulation and coordination.

## 🚀 Features

### 3 LLM-Based Reasoning Frameworks
- **ReAct**: Iterative reasoning and acting with tool use
- **Reflexion**: Learning from past mistakes and improving over time  
- **Plan-and-Execute**: High-level strategic planning followed by tactical execution

### Advanced Environment Features
- **Battery System**: All agents consume battery and must recharge at depots
- **Medic Slowdown**: Medics move 30% slower when carrying survivors
- **Rubble Clearing**: Trucks must clear rubble before moving through affected areas
- **Hospital Triage**: Limited queue capacity with overflow tracking
- **Aftershocks**: Periodic events that spawn new fires and rubble

### Comprehensive GUI
- **Unique Agent Shapes**: Distinct visual representations for each agent type
- **Status Indicators**: Color-coded indicators for battery levels, urgency, and carrying status
- **Real-time Statistics**: Comprehensive metrics and performance monitoring
- **Dynamic Charts**: Live performance visualization and trend analysis

### Agent Types
- **MedicAgent**: Rescues survivors, carries them to hospitals
- **TruckAgent**: Extinguishes fires, clears rubble, manages resources
- **DroneAgent**: Provides surveillance and coordination support
- **Survivor**: Represents victims with life deadlines requiring rescue

## 📋 Requirements

- Python 3.8+
- Mesa 2.1.5+
- NumPy, Pandas, Matplotlib
- PyYAML
- Groq API (optional)
- Google Generative AI (optional)

## 🛠️ Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd crisis-sim
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables (optional):
```bash
export GROQ_API_KEY="your-groq-api-key"
export GEMINI_API_KEY="your-gemini-api-key"
export LLM_PROVIDER="local"  # Use local LLM instead of remote APIs
```

## 🚀 Quick Start

### Run a Single Simulation
```bash
# Using local LLM (recommended)
python main.py --map configs/map_small.yaml --strategy react --seed 42 --ticks 100 --provider local

# Using remote APIs (requires API keys)
python main.py --map configs/map_small.yaml --strategy react --seed 42 --ticks 100 --provider groq
```

### Launch the GUI
```bash
python server.py
```
Then open http://localhost:8522 in your browser.

### Run Full Experiments
```bash
python run_experiments.py
```

## 📊 Usage Examples

### Basic Simulation
```python
from main import run_episode

# Run a single episode
result = run_episode(
    map_path="configs/map_small.yaml",
    strategy="react",
    seed=42,
    ticks=100,
    provider="mock"
)

print(f"Crisis Score: {result['crisis_score']}")
print(f"Rescued: {result['rescued']}")
print(f"Deaths: {result['deaths']}")
```

### Compare Strategies
```python
strategies = ["react", "reflexion", "plan_execute"]
results = []

for strategy in strategies:
    result = run_episode(
        map_path="configs/map_medium.yaml",
        strategy=strategy,
        seed=42,
        ticks=100
    )
    results.append(result)
    print(f"{strategy}: {result['crisis_score']}")
```

## 🗺️ Map Configurations

### map_small.yaml
- 20×20 grid
- 15 survivors
- 2 hospitals
- Moderate complexity

### map_medium.yaml  
- 25×25 grid
- 20 survivors
- 3 hospitals
- Increased complexity

### map_hard.yaml
- 20×20 grid
- 25 survivors
- 2 hospitals
- High density and complexity

## 📈 Performance Metrics

The system tracks comprehensive performance metrics:

- **Rescued**: Number of survivors successfully rescued
- **Deaths**: Number of survivors who died before rescue
- **Crisis Score**: Composite performance score
- **Fires Extinguished**: Number of fires successfully extinguished
- **Roads Cleared**: Number of rubble obstacles cleared
- **Hospital Overflow Events**: Queue capacity violations
- **Average Rescue Time**: Mean time from start to rescue
- **Energy Usage**: Total battery consumption

## 🔧 Configuration

### LLM Provider Settings
```python
# In main.py or environment
os.environ["LLM_PROVIDER"] = "local"  # or "groq" or "gemini" or "mock"
```

### Local LLM Setup
The system includes a lightweight local LLM implementation that runs completely offline:

```bash
# Test local LLM
python demo_local_llm.py

# Run with local LLM
python main.py --provider local --strategy react
```

**Local LLM Features:**
- ✅ No external API calls required
- ✅ Runs completely offline
- ✅ Fast and lightweight
- ✅ Context-aware crisis response planning
- ✅ Supports all reasoning frameworks

### Map Configuration
```yaml
width: 20
height: 20
depot: [1, 1]
hospitals:
  - [17, 2]
  - [15, 15]
survivors: 15
# ... more configuration
```

## 📁 Project Structure

```
crisis-sim/
├── main.py                 # Main simulation runner
├── server.py              # GUI server
├── configs/               # Map configurations
│   ├── map_small.yaml
│   ├── map_medium.yaml
│   └── map_hard.yaml
├── env/                   # Environment and agents
│   ├── world.py
│   ├── agents.py
│   ├── dynamics.py
│   └── sensors.py
├── reasoning/             # LLM reasoning frameworks
│   ├── llm_client.py
│   ├── planner.py
│   ├── react.py
│   ├── reflexion.py
│   └── plan_execute.py
├── tools/                 # Utility tools
│   ├── routing.py
│   ├── hospital.py
│   └── resources.py
├── eval/                  # Evaluation and analysis
│   ├── harness.py
│   ├── plots.py
│   └── aggregate_results.py
├── logs/                  # Experiment logs
├── results/               # Results and analysis
│   ├── raw/
│   ├── agg/
│   └── plots/
└── CrisisSim_Report.md    # Comprehensive report
```

## 🧪 Experiments

The system includes comprehensive experimental capabilities:

### Run All Experiments
```bash
python run_experiments.py
```

### Generate Analysis
```bash
python eval/aggregate_results.py
```

### Custom Experiment
```python
from main import run_episode
import json

# Run multiple experiments
results = []
for seed in range(5):
    for strategy in ["react", "reflexion", "plan_execute"]:
        result = run_episode(
            map_path="configs/map_small.yaml",
            strategy=strategy,
            seed=seed,
            ticks=200
        )
        results.append(result)

# Save results
with open("results.json", "w") as f:
    json.dump(results, f, indent=2)
```

## 📊 Results and Analysis

The system generates comprehensive results including:

- **Individual Run Results**: JSON files for each experiment
- **Aggregated Statistics**: CSV files with summary statistics
- **Performance Plots**: Visualizations of key metrics
- **Detailed Logs**: Per-tick logs for analysis

## 🔍 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
2. **LLM API Errors**: Check API keys and network connectivity
3. **Memory Issues**: Reduce tick count or map size for large experiments
4. **GUI Issues**: Check port availability and browser compatibility

### Debug Mode
```bash
python main.py --map configs/map_small.yaml --strategy react --ticks 10 --render
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📚 Documentation

- **Comprehensive Report**: See `CrisisSim_Report.md` for detailed analysis
- **API Documentation**: See docstrings in source code
- **Configuration Guide**: See `configs/` directory for examples

## 🙏 Acknowledgments

- Mesa framework for agent-based modeling
- Groq and Google for LLM API access
- The open-source community for various dependencies

## 📞 Support

For questions, issues, or contributions, please:
1. Check the troubleshooting section
2. Review existing issues
3. Create a new issue with detailed information

---

**CrisisSim: Advancing Disaster Response Through Agentic AI**