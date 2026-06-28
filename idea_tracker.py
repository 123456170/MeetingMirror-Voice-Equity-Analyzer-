from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import re
import streamlit as st

# Load model (cached)
@st.cache_resource
def get_embedding_model():
    return SentenceTransformer('all-MiniLM-L6-v2')

def find_idea_echoes(turns: list[dict], model, threshold=0.75) -> list[dict]:
    """Find potential idea echoes/attributions."""
    if not turns:
        return []
    
    texts = [t['text'] for t in turns]
    embeddings = model.encode(texts)
    
    echoes = []
    for i in range(len(turns)):
        for j in range(i+1, len(turns)):
            sim = cosine_similarity([embeddings[i]], [embeddings[j]])[0][0]
            if sim > threshold:
                orig = turns[i]
                echo = turns[j]
                # Heuristic for acknowledgement
                orig_ack = False  # simplistic
                echo_ack = any(word in echo['text'].lower() for word in ["yes", "agree", "good"])
                
                echoes.append({
                    'original_speaker': orig['speaker'],
                    'original_turn': orig['text'][:120],
                    'echo_speaker': echo['speaker'],
                    'echo_turn': echo['text'][:120],
                    'similarity': round(sim, 3),
                    'original_acknowledged': orig_ack,
                    'echo_acknowledged': echo_ack,
                    'acknowledgement_quote': ''
                })
    
    return echoes

def build_idea_network(turns, echoes):
    """Build idea contribution network stats."""
    from collections import defaultdict
    speaker_ideas = defaultdict(lambda: {'raised': 0, 'built_upon': 0, 'attributed': 0})
    
    # Basic counts
    for turn in turns:
        speaker_ideas[turn['speaker']]['raised'] += 1
    
    # Echoes contribute to built_upon
    for echo in echoes:
        speaker_ideas[echo['echo_speaker']]['built_upon'] += 1
        if echo['original_speaker'] != echo['echo_speaker']:
            speaker_ideas[echo['original_speaker']]['attributed'] += 1  # simplistic
    
    return dict(speaker_ideas)