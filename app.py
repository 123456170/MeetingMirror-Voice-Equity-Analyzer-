import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from collections import defaultdict

# Local modules
from transcript_parser import parse_transcript, extract_speakers
from dominance_analyzer import compute_talk_time, detect_interruptions, detect_ignored_contributions, score_assertiveness
from idea_tracker import get_embedding_model, find_idea_echoes, build_idea_network
from equity_scorer import compute_voice_equity_score
from facilitation_advisor import generate_recommendations

st.set_page_config(page_title="MeetingMirror - Voice Equity Analyzer", layout="wide", page_icon="🪞")

# Custom CSS
st.markdown("""
<style>
    .main { background-color: #04040C; color: #ffffff; }
    .stButton>button { background-color: #FF9500; color: black; }
    .metric-card { background-color: #1a1a2e; padding: 20px; border-radius: 10px; }
    .header-font { font-family: 'JetBrains Mono', monospace; }
</style>
""", unsafe_allow_html=True)

st.title("🪞 MeetingMirror")
st.markdown("**Voice Equity Analyzer** - Local, Private, No API Keys")

# Sidebar
st.sidebar.header("📋 Input")
format_help = """
Supported formats:
- Name: message
- 00:01:23 Name: message (Zoom)
- [00:01] Name said: message (Teams)
- DD/MM/YYYY, HH:MM - Name: message (WhatsApp)
"""
transcript_format = st.sidebar.selectbox("Transcript Format", ["Auto Detect", "Standard", "Zoom", "Teams", "WhatsApp"], help=format_help)

transcript_text = st.sidebar.text_area("Paste Transcript", height=300, placeholder="Paste your meeting transcript here...")
uploaded_file = st.sidebar.file_uploader("Or upload .txt file", type=["txt"])

if uploaded_file:
    transcript_text = uploaded_file.getvalue().decode("utf-8")

st.sidebar.markdown("---")
st.sidebar.success("✅ Offline Mode - All processing local")

if not transcript_text:
    st.info("Paste a transcript or upload a file to begin analysis.")
    st.stop()

# Parse
turns = parse_transcript(transcript_text)
speakers = extract_speakers(turns)

if not turns or not speakers:
    st.error("Could not parse any valid turns from transcript.")
    st.stop()

st.success(f"Parsed {len(turns)} turns from {len(speakers)} speakers.")

# Compute all analyses
talk_time = compute_talk_time(turns)
interruptions = detect_interruptions(turns)
ignored = detect_ignored_contributions(turns)

model = get_embedding_model()
echoes = find_idea_echoes(turns, model)
idea_stats = build_idea_network(turns, echoes)

equity_scores = compute_voice_equity_score(turns, talk_time, interruptions, ignored, idea_stats)
recommendations = generate_recommendations(equity_scores, interruptions, ignored, echoes)

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Talk Time", "⚠️ Interruptions", "👂 Who Gets Heard", "💡 Idea Tracking", "📈 Voice Equity Report"])

with tab1:
    st.header("Talk Time Dominance")
    
    # Donut chart
    df_talk = pd.DataFrame({
        'Speaker': list(talk_time.keys()),
        'Share (%)': [talk_time[s]['total_pct_of_meeting'] for s in talk_time]
    })
    fig_donut = px.pie(df_talk, names='Speaker', values='Share (%)', hole=0.6, 
                       color_discrete_sequence=px.colors.sequential.Oranges)
    st.plotly_chart(fig_donut, use_container_width=True)
    
    # Bar for avg turn
    avg_turns = {s: talk_time[s]['avg_turn_length'] for s in talk_time}
    fig_bar = px.bar(x=list(avg_turns.keys()), y=list(avg_turns.values()), 
                     labels={'x': 'Speaker', 'y': 'Avg Turn Length (words)'},
                     color_discrete_sequence=['#FF9500'])
    st.plotly_chart(fig_bar, use_container_width=True)
    
    # Longest monologues
    st.subheader("Longest Monologues")
    for sp in speakers:
        if sp in talk_time:
            st.metric(f"{sp}", f"{talk_time[sp]['longest_monologue_words']} words")

with tab2:
    st.header("Interruptions & Flow")
    
    if interruptions:
        inter_df = pd.DataFrame(interruptions)
        st.dataframe(inter_df, use_container_width=True)
        
        # Simple network viz (sankey or scatter)
        inter_counts = defaultdict(int)
        for i in interruptions:
            key = f"{i['interrupter']} → {i['interrupted']}"
            inter_counts[key] += 1
        
        if inter_counts:
            sources = []
            targets = []
            values = []
            for k, v in inter_counts.items():
                s, t = k.split(' → ')
                sources.append(s)
                targets.append(t)
                values.append(v)
            
            fig_network = go.Figure(data=[go.Sankey(
                node=dict(pad=15, thickness=20, line=dict(color="#FF9500"), label=list(set(sources+targets))),
                link=dict(source=[list(set(sources+targets)).index(s) for s in sources],
                         target=[list(set(sources+targets)).index(t) for t in targets],
                         value=values)
            )])
            fig_network.update_layout(title_text="Interruption Flow", height=500)
            st.plotly_chart(fig_network, use_container_width=True)
    else:
        st.info("No clear interruptions detected.")

with tab3:
    st.header("Acknowledgement & Visibility")
    
    # Ack rates
    ack_data = {}
    for ign in ignored:
        sp = ign['speaker']
        if sp not in ack_data:
            ack_data[sp] = {'total':0, 'ack':0}
        ack_data[sp]['total'] +=1 
        if ign['follow_up_received']:
            ack_data[sp]['ack'] +=1
    ack_rates = {sp: (d['ack']/d['total']*100 if d['total'] else 0) for sp,d in ack_data.items()}
    
    fig_ack = px.bar(x=list(ack_rates.keys()), y=list(ack_rates.values()), 
                     labels={'y': 'Acknowledgement Rate (%)'}, color_discrete_sequence=['#FF9500'])
    st.plotly_chart(fig_ack)
    
    st.subheader("Ignored Contributions")
    for ign in ignored:
        if not ign['follow_up_received']:
            with st.expander(f"{ign['speaker']}: {ign['turn_text'][:80]}..."):
                st.write(ign['turn_text'])

with tab4:
    st.header("Idea Echo & Attribution")
    
    if echoes:
        for e in echoes[:5]:  # limit
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Original by {e['original_speaker']}**")
                st.info(e['original_turn'])
            with col2:
                st.markdown(f"**Echoed by {e['echo_speaker']}**")
                st.success(e['echo_turn'])
            st.caption(f"Similarity: {e['similarity']}")
            st.divider()
    else:
        st.info("No strong idea echoes detected.")
    
    st.subheader("Idea Network Stats")
    st.json(idea_stats)

with tab5:
    st.header("Overall Voice Equity")
    
    # Radar charts
    for sp in speakers:
        if sp in equity_scores:
            scores = equity_scores[sp]
            categories = list(scores.keys())
            values = list(scores.values())
            
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=sp,
                line_color='#FF9500'
            ))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100])), 
                              title=f"Equity Profile: {sp}")
            st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("Facilitation Recommendations")
    for rec in recommendations:
        pri_color = "🔴" if rec['priority']=='High' else "🟠"
        st.markdown(f"{pri_color} **{rec['finding']}**")
        st.write(rec['recommendation'])
        if rec['evidence_quote']:
            st.caption(rec['evidence_quote'])
        st.divider()

# Download report
if st.button("📥 Download Full Report"):
    report = f"MeetingMirror Report\nSpeakers: {speakers}\n\nEquity Scores:\n{equity_scores}\n\nRecommendations:\n{recommendations}"
    st.download_button("Download TXT", report, file_name="meetingmirror_report.txt")

st.caption("Built with local NLP • spaCy/NLTK/Sentence-Transformers • Private & Secure")