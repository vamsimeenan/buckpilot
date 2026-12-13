import pandas as pd
import streamlit as st
from agent import design, parse_spec
from sim import netlist

st.set_page_config(page_title="BuckPilot", page_icon="⚡", layout="wide")
st.title("BuckPilot")
st.write("Enter a spec. The agent designs a buck converter and checks it in ngspice.")

request = st.text_input("Describe what you need (uses the LLM)",
                        placeholder="12 V to 3.3 V at 2 A, inductor under 22 uH")

with st.sidebar:
    vin = st.number_input("Input voltage (V)", 5.0, 48.0, 12.0)
    vout = st.number_input("Output voltage (V)", 1.0, 24.0, 5.0)
    iout = st.number_input("Load current (A)", 0.1, 5.0, 1.0)
    ripple = st.number_input("Max output ripple (mV)", 5.0, 500.0, 50.0)
    max_l = st.number_input("Max inductor (µH, 0 = none)", 0.0, 1000.0, 0.0)
    max_c = st.number_input("Max capacitor (µF, 0 = none)", 0.0, 2000.0, 0.0)
    max_f = st.number_input("Max frequency (kHz, 0 = none)", 0.0, 1000.0, 0.0)
    tuner = st.radio("Designer", ["llm", "rule"],
                     format_func={"llm": "LLM agent", "rule": "Rule baseline"}.get)
    iters = st.slider("Max attempts", 1, 15, 8)
    run = st.button("Design converter", type="primary")

if run:
    if request:
        try:
            spec = parse_spec(request)
        except Exception as e:
            st.error(str(e))
            st.stop()
    elif vout >= vin:
        st.error("A buck converter steps down: set output voltage below input voltage.")
        st.stop()
    else:
        spec = {"vin": vin, "vout": vout, "iout": iout, "ripple_mv": ripple,
                "max_l_uh": max_l, "max_c_uf": max_c, "max_f_khz": max_f}
    st.caption("Designing for: " + ", ".join(f"{k} = {v:g}" for k, v in spec.items() if v))
    log = st.status("Designing", expanded=True)
    show = lambda s: log.write(
        f"Attempt {s['iter']}: {'; '.join(s['failures']) or 'all specs met'}. {s['reason']}")
    try:
        history, wave = design(spec, tuner, iters, show)
    except Exception as e:
        st.error(str(e))
        st.stop()
    last = history[-1]
    ok = not last["failures"]
    log.update(label="Design passed" if ok else "Specs not met", state="complete" if ok else "error")
    p, m = last["params"], last["metrics"]
    for col, (name, val) in zip(st.columns(4), [
            ("Inductor", f"{p['L'] * 1e6:.1f} µH"), ("Capacitor", f"{p['C'] * 1e6:.1f} µF"),
            ("Duty cycle", f"{p['D']:.3f}"), ("Frequency", f"{p['f'] / 1e3:.0f} kHz")]):
        col.metric(name, val)
    st.dataframe(pd.DataFrame([{"attempt": h["iter"], **h["metrics"]} for h in history]),
                 hide_index=True)
    df = pd.DataFrame(wave).iloc[::2]
    st.subheader("Output voltage (V)")
    st.line_chart(df, x="time_us", y="vout")
    st.subheader("Inductor current (A)")
    st.line_chart(df, x="time_us", y="il")
    st.download_button("Download SPICE netlist", netlist(spec, p), "buck.cir")
