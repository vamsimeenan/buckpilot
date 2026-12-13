# ⚡ BuckPilot

**An LLM agent that designs buck converters, checks them in ngspice and revises them from simulation feedback.**

A language model can suggest component values, but it cannot know whether the circuit works. BuckPilot simulates every suggestion, measures the waveforms and feeds the failures back until the specs pass or the attempts run out.

```mermaid
flowchart LR
    A[Spec] --> B[Propose L, C, duty, frequency]
    B --> C[Simulate in ngspice]
    C --> D[Measure]
    D --> E{All specs met?}
    E -- No --> B
    E -- Yes --> F[Design + netlist]
```

## Features

- Two designers: an LLM agent and a rule-based baseline
- Plain-English specs, for example *"12 V to 3.3 V at 2 A, inductor under 22 uH"*
- Standard E12 inductor and capacitor values
- Optional limits on inductance, capacitance and switching frequency
- Streamlit app with attempt history, waveforms and netlist download
- Benchmark over 18 specs with CSV output

## Pass criteria

| Measurement | Requirement |
|---|---|
| Average output voltage | within ±1% of target |
| Output ripple | at or below the spec (50 mV in the benchmark) |
| Inductor current ripple | at most 40% of load current |
| Efficiency (simplified model) | at least 80% |
| Steady state | output has settled |

## Results

18 specs: 9, 12 and 24 V in; 3.3 and 5 V out; 0.5, 1 and 2 A load.

| Rule baseline | One-shot | Feedback loop (max 8) | Avg. attempts when passing |
|---|---|---|---|
| Standard | 0/18 | 18/18 | 3.8 |
| Constrained (L ≤ 22 µH, C ≤ 47 µF, f ≤ 500 kHz) | 0/18 | 12/18 | 3.3 |

The one-shot baseline is a fixed, rough starting design. **The LLM agent has not been benchmarked yet.**

## Setup (macOS)

```bash
brew install ngspice ollama
git clone https://github.com/vamsimeenan/buckpilot.git
cd buckpilot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

For LLM mode, keep `ollama serve` running in one terminal and download the model in another:

```bash
ollama pull qwen2.5:7b
```

## Usage

```bash
streamlit run app.py                   # web app
python bench.py --tuner rule           # standard benchmark, no LLM
python bench.py --tuner rule --hard    # constrained benchmark
python bench.py --hard                 # LLM agent
```

To use another OpenAI-compatible model, set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`.

## Project structure

| File | Purpose |
|---|---|
| `sim.py` | Netlist, ngspice run, measurements, pass criteria |
| `agent.py` | Design loop, LLM and rule tuners, spec parsing |
| `app.py` | Streamlit interface |
| `bench.py` | Benchmark |

## Limitations

- Simplified switch, diode and passive models
- Switching and core losses are not modelled
- Fixed duty cycle with no feedback controller
- Designs are simulated only, not verified on hardware

## Roadmap

- Benchmark the LLM agent against the rule baseline
- Select real parts from a catalogue
- Add boost and buck-boost topologies
- Build and measure a hardware prototype

## Acknowledgement

Inspired by *SPICEAssistant* by Nau et al. ([arXiv:2507.10639](https://arxiv.org/abs/2507.10639)). This is an independent, much smaller implementation.

## Author

Vamsi · [github.com/vamsimeenan](https://github.com/vamsimeenan)
