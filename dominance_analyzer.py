from collections import defaultdict
import numpy as np

HEDGE_WORDS = ["maybe", "perhaps", "i think", "i'm not sure", "just a thought", 
               "this might be wrong", "correct me if", "could we possibly"]
ASSERTIVE_WORDS = ["we should", "we need to", "i recommend", "the answer is", 
                   "clearly", "obviously", "the solution is", "my proposal"]

def compute_talk_time(turns: list[dict]) -> dict:
    """Compute talk time statistics per speaker."""
    speaker_stats = defaultdict(lambda: {
        'word_count': 0, 'turn_count': 0, 'turns': [],
        'longest_monologue_words': 0
    })
    
    for turn in turns:
        sp = turn['speaker']
        wc = turn['word_count']
        speaker_stats[sp]['word_count'] += wc
        speaker_stats[sp]['turn_count'] += 1
        speaker_stats[sp]['turns'].append(wc)
        if wc > speaker_stats[sp]['longest_monologue_words']:
            speaker_stats[sp]['longest_monologue_words'] = wc
    
    total_words = sum(s['word_count'] for s in speaker_stats.values())
    
    for sp, stats in speaker_stats.items():
        stats['avg_turn_length'] = np.mean(stats['turns']) if stats['turns'] else 0
        stats['max_turn_length'] = max(stats['turns']) if stats['turns'] else 0
        stats['total_pct_of_meeting'] = (stats['word_count'] / total_words * 100) if total_words > 0 else 0
        del stats['turns']  # clean up
    
    return dict(speaker_stats)

def detect_interruptions(turns: list[dict]) -> list[dict]:
    """Detect interruptions and consecutive same-speaker turns."""
    interruptions = []
    for i in range(len(turns) - 1):
        curr = turns[i]
        next_turn = turns[i+1]
        
        # Interruption: short turn followed by different speaker
        if curr['is_very_short'] and curr['speaker'] != next_turn['speaker']:
            interruptions.append({
                'interrupter': next_turn['speaker'],
                'interrupted': curr['speaker'],
                'turn_id': curr['turn_id'],
                'evidence': f"{curr['speaker']}: \"{curr['text'][:100]}...\" interrupted by {next_turn['speaker']}"
            })
        
        # Same speaker twice in a row (monologue continuation, but flag as potential dominance)
        elif curr['speaker'] == next_turn['speaker']:
            pass  # Ignored as per spec, or could flag dominance
    
    return interruptions

def detect_ignored_contributions(turns: list[dict]) -> list[dict]:
    """Detect turns without follow-up acknowledgement."""
    ignored = []
    ack_markers = ["good point", "exactly", "yes", "right", "agree", "building on", 
                   "as mentioned", "that's interesting"]
    
    for i in range(len(turns)):
        turn = turns[i]
        follow_up = False
        if i + 1 < len(turns):
            next_text = turns[i+1]['text'].lower()
            if any(marker in next_text for marker in ack_markers):
                follow_up = True
            # Simple check for question response or reference
            elif turn['speaker'] in next_text or len(turns[i+1]['text'].split()) > 5:
                follow_up = True  # heuristic
        
        ignored.append({
            'speaker': turn['speaker'],
            'turn_text': turn['text'][:150],
            'turn_id': turn['turn_id'],
            'follow_up_received': follow_up
        })
    
    return ignored

def score_assertiveness(turns: list[dict], speaker: str) -> dict:
    """Score assertiveness for a speaker."""
    speaker_turns = [t for t in turns if t['speaker'] == speaker]
    if not speaker_turns:
        return {'hedge_ratio': 0, 'assertive_ratio': 0, 'question_ratio': 0, 'statement_ratio': 0}
    
    total = len(speaker_turns)
    hedges = sum(1 for t in speaker_turns if t['has_hedge'] or any(h in t['text'].lower() for h in HEDGE_WORDS))
    assertives = sum(1 for t in speaker_turns if any(a in t['text'].lower() for a in ASSERTIVE_WORDS))
    questions = sum(1 for t in speaker_turns if t['has_question'])
    
    return {
        'hedge_ratio': hedges / total * 100 if total else 0,
        'assertive_ratio': assertives / total * 100 if total else 0,
        'question_ratio': questions / total * 100 if total else 0,
        'statement_ratio': 100 - (questions / total * 100) if total else 0
    }