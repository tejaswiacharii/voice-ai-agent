"""Streamlit demo for the Voice AI Agent."""
import streamlit as st

from database.mock_data import seed
from database.mongodb import get_escalated_cases
from database.postgres import create_tables, get_tomorrow_schedule
from graph.runner import CALL_PROMPT, run_call

GOOD = "My fridge is not cooling.\nI live near City Hospital.\n"

# name: (customer, keypad, what the customer says)
SCENARIOS = {
    "Confirm visit": ("C001", "1", GOOD + "Please come tomorrow at 9 AM."),
    "Cancel (waiting list fills slot)": ("C002", "2", ""),
    "Press 7": ("C001", "7", ""),
    "No answer": ("C002", "", ""),
    "Will not be home": ("C003", "1", "Actually, I will not be home."),
    "Vague time": ("C004", "1", GOOD + "Come sometime after lunch, maybe."),
    "Slot is full": ("C007", "3", GOOD + "Please come tomorrow at 11 AM."),
    "Burning smell": ("C006", "1", GOOD + "There is a burning smell."),
    "Unknown price": (
        "C008", "1",
        GOOD + "Please come tomorrow at 2 PM.\n"
        "How much will a chimney motor replacement cost?",
    ),
    "Known price": (
        "C009", "1",
        GOOD + "Please come tomorrow at 4 PM.\n"
        "How much is a washing machine drain pump replacement?",
    ),
    "Do not call": ("C005", "1", "Do not call again."),
    "Hindi": (
        "C010", "1",
        "Mera fridge thanda nahi kar raha hai.\n"
        "Mera ghar City Hospital ke paas hai.\n"
        "Kal shaam 4 baje aana.",
    ),
}


def load_scenario():
    customer, keypad, speech = SCENARIOS[st.session_state.scenario]
    st.session_state.customer = customer
    st.session_state.keypad = keypad
    st.session_state.speech = speech


st.set_page_config(page_title="Voice AI Agent", layout="wide")
st.title("Home Appliance Repair: Voice AI Agent")

if "scenario" not in st.session_state:
    st.session_state.scenario = "Confirm visit"
    load_scenario()

with st.sidebar:
    st.header("Demo data")
    if st.button("Reset schedule"):
        create_tables()
        seed()
        st.success("Schedule reset.")

call_tab, schedule_tab, review_tab = st.tabs(
    ["Simulate call", "Tomorrow's schedule", "Human review"]
)

with call_tab:
    st.selectbox(
        "Scenario", list(SCENARIOS), key="scenario", on_change=load_scenario
    )
    st.info(f"Agent: {CALL_PROMPT}")
    st.text_input("Customer ID", key="customer")
    st.text_input("Keypad input (leave empty for no answer)", key="keypad")
    st.text_area("Customer says (one sentence per line)", key="speech")

    if st.button("Run call", type="primary"):
        transcript = [
            line.strip()
            for line in st.session_state.speech.splitlines()
            if line.strip()
        ]
        try:
            with st.spinner("Agents are working..."):
                result = run_call(
                    st.session_state.customer.strip(),
                    st.session_state.keypad.strip(),
                    transcript,
                )
        except Exception as error:
            st.error(f"Call could not be processed: {error}")
        else:
            st.success(f"Agent: {result['agent_response']}")
            st.write("**Decision:**", result["decision"])
            st.write("**Reason:**", result["decision_reason"])
            if result.get("human_handoff"):
                st.warning(f"Human handoff: {result.get('handoff_reason')}")
            st.subheader("Extracted details")
            st.json(result.get("customer_details", {}))
            st.subheader("Call log")
            for message in result["messages"]:
                st.write("-", message)

with schedule_tab:
    st.dataframe(get_tomorrow_schedule(), hide_index=True)

with review_tab:
    cases = [
        {
            "call_id": case.get("call_id"),
            "customer": case.get("customer_id"),
            "decision": case.get("decision"),
            "why": case.get("handoff_reason"),
        }
        for case in get_escalated_cases()
    ]
    st.dataframe(cases, hide_index=True)