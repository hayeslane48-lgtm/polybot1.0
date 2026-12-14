"""Website for polybot. Keep in the same folder as polybot.py.

  pip install streamlit requests anthropic
  streamlit run app.py
"""
import streamlit as st
from polybot import GATEWAY, ai_odds, btc_odds, get

st.set_page_config(page_title="Market odds", page_icon="🎯")
st.title("What are the odds?")
link = st.text_input("Polymarket US link", placeholder="https://polymarket.us/event/...")

if link:
    try:
        slug = link.strip().rstrip("/").split("/")[-1].split("?")[0]
        event = get(f"{GATEWAY}/v1/events/slug/{slug}")["event"]
        markets = [m for m in event.get("markets", []) if not m.get("closed")]
        if not markets:
            st.warning("No open markets here. Try a newer link.")
            st.stop()
        i = st.selectbox("Market", range(len(markets)), format_func=lambda n: markets[n].get("title")
                         or markets[n].get("question") or markets[n]["slug"])
        market = markets[i]

        if st.button("Get odds", type="primary"):
            title = f"{event.get('title')} - {market.get('title') or market.get('question') or ''}"
            with st.spinner("Working on it..."):
                p, why = btc_odds(slug) or ai_odds(
                    title, market.get("description") or event.get("description"))
                bbo = get(f"{GATEWAY}/v1/markets/{market['slug']}/bbo")["marketData"]
            ask = float(bbo["bestAsk"]["value"])
            bid = float(bbo["bestBid"]["value"])
            coef = float(market.get("feeCoefficient") or 0)

            st.subheader(title)
            for col, name, chance, cost in zip(
                    st.columns(2), ("Yes / Up", "No / Down"), (p, 1 - p), (ask, 1 - bid)):
                edge = chance - cost - coef * cost * (1 - cost)
                col.metric(name, f"{chance:.0%}")
                col.write(f"Price {cost * 100:.0f}¢, expected {edge * 100:+.1f}¢ per share")
            st.text(why)
    except SystemExit as e:
        st.warning(str(e))
    except Exception as e:
        st.error(f"Couldn't get the odds: {e}")
