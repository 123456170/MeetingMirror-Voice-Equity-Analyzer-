def generate_recommendations(equity_scores, interruptions, ignored_turns, idea_echoes):
    """Generate rule-based facilitation recommendations."""
    recommendations = []
    
    # Talk time
    for sp, scores in equity_scores.items():
        if scores.get('Talk Time Equity', 50) < 40:  # heuristic
            recommendations.append({
                'finding': f'Low participation from {sp}',
                'recommendation': f"Consider directly inviting {sp} to share their perspective.",
                'priority': 'High',
                'evidence_quote': '',
                'speaker_affected': sp
            })
    
    # Interruptions
    inter_count = {}
    for inter in interruptions:
        inted = inter['interrupted']
        inter_count[inted] = inter_count.get(inted, 0) + 1
    for sp, cnt in inter_count.items():
        if cnt > 2:
            recommendations.append({
                'finding': f'{sp} was interrupted frequently',
                'recommendation': f"Establish 'no interruption' ground rules. {sp} was interrupted {cnt} times.",
                'priority': 'High',
                'evidence_quote': '',
                'speaker_affected': sp
            })
    
    # Acknowledgements
    for ign in ignored_turns:
        if not ign['follow_up_received']:
            recommendations.append({
                'finding': f'Unacknowledged contribution by {ign["speaker"]}',
                'recommendation': "Validate contributions; acknowledge points made by quieter participants.",
                'priority': 'Medium',
                'evidence_quote': ign['turn_text'],
                'speaker_affected': ign['speaker']
            })
    
    # Idea echoes
    if idea_echoes:
        recommendations.append({
            'finding': 'Idea attribution issues detected',
            'recommendation': "In future meetings, attribute ideas clearly by referencing the original speaker.",
            'priority': 'Medium',
            'evidence_quote': f"{len(idea_echoes)} potential echoes found.",
            'speaker_affected': 'Multiple'
        })
    
    # Dominant speaker
    dominant = max(equity_scores.keys(), key=lambda s: equity_scores[s].get('Talk Time Equity', 0))  # simplistic
    if any(equity_scores[sp].get('Talk Time Equity', 0) > 70 for sp in equity_scores):
        recommendations.append({
            'finding': 'Dominant speaker present',
            'recommendation': "Use round-robin or structured turns to balance participation.",
            'priority': 'High',
            'evidence_quote': '',
            'speaker_affected': dominant
        })
    
    return recommendations[:10]  # limit