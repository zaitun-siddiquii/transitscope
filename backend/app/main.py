import streamlit as st


st.set_page_config(
    page_title="TransitScope",
    page_icon="🚌",
    layout="wide",
)

st.title("🚌 TransitScope")

st.markdown(
    """
    ## Pune Public Transit Accessibility

    TransitScope analyzes how accessible Pune's public transit
    network is across the city's PMC wards.

    Use the **Accessibility** page in the sidebar to explore
    the current network-accessibility analysis.
    """
)

st.info(
    "This is the first working application layer. "
    "Healthcare and education opportunity analysis will be "
    "added after the network benchmark is validated."
)