# equity_scorer.py
def compute_voice_equity_score(turns, talk_time, interruptions, ignored, idea_stats):
    """Compute overall voice equity scores per speaker."""
    speakers = list(talk_time.keys())
    equity_scores = {}
    
    total_turns = len(turns)
    interruption_counts = {}
    for inter in interruptions:
        interrupted = inter.get('interrupted', '')
        interruption_counts[interrupted] = interruption_counts.get(interrupted, 0) + 1
    
    ack_rates = {}
    for ign in ignored:
        sp = ign['speaker']
        if sp not in ack_rates:
            ack_rates[sp] = {'total': 0, 'acknowledged': 0}
        ack_rates[sp]['total'] += 1
        if ign.get('follow_up_received'):
            ack_rates[sp]['acknowledged'] += 1
    for sp in ack_rates:
        ack_rates[sp] = (ack_rates[sp]['acknowledged'] / ack_rates[sp]['total'] * 100 
                        if ack_rates[sp]['total'] > 0 else 0)
    
    for sp in speakers:
        tt = talk_time.get(sp, {})
        talk_equity = max(0, 100 - abs(tt.get('total_pct_of_meeting', 50) - 100/len(speakers)) * 2)
        
        inter_score = max(0, 100 - interruption_counts.get(sp, 0) * 15)
        ack_score = ack_rates.get(sp, 50)
        
        idea_data = idea_stats.get(sp, {})
        idea_attrib = (idea_data.get('attributed', 0) / max(1, idea_data.get('raised', 1))) * 100
        
        equity_scores[sp] = {
            'Talk Time Equity': round(min(100, max(0, talk_equity)), 1),
            'Interruption Score': round(inter_score, 1),
            'Acknowledgement Rate': round(ack_score, 1),
            'Idea Attribution Score': round(idea_attrib, 1),
            'Assertiveness Balance': 65.0
        }
    
    return equity_scores