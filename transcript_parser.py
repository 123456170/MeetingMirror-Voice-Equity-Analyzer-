import re
from collections import defaultdict
import datetime

def parse_transcript(text: str) -> list[dict]:
    """
    Parse various transcript formats into standardized turns.
    """
    turns = []
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    turn_id = 0
    for line in lines:
        speaker = ""
        message = ""
        timestamp = None
        
        # Format 1: "Name: message text"
        match = re.match(r'^(.+?):\s*(.+)$', line)
        if match:
            speaker = match.group(1).strip()
            message = match.group(2).strip()
        
        # Format 2: Zoom "00:01:23 Name: message"
        zoom_match = re.match(r'^(\d{2}:\d{2}:\d{2})\s+(.+?):\s*(.+)$', line)
        if zoom_match:
            timestamp = zoom_match.group(1)
            speaker = zoom_match.group(2).strip()
            message = zoom_match.group(3).strip()
        
        # Format 3: Teams "[00:01] Name said: message"
        teams_match = re.match(r'^\[(\d{2}:\d{2})\]\s*(.+?)\s+said:\s*(.+)$', line)
        if teams_match:
            timestamp = teams_match.group(1)
            speaker = teams_match.group(2).strip()
            message = teams_match.group(3).strip()
        
        # Format 4: WhatsApp "DD/MM/YYYY, HH:MM - Name: message"
        whatsapp_match = re.match(r'^\d{2}/\d{2}/\d{4},\s*\d{2}:\d{2}\s*-\s*(.+?):\s*(.+)$', line)
        if whatsapp_match:
            speaker = whatsapp_match.group(1).strip()
            message = whatsapp_match.group(2).strip()
        
        # Format 5: Numbered "1. Name - message"
        numbered_match = re.match(r'^\d+\.\s*(.+?)\s*-\s*(.+)$', line)
        if numbered_match:
            speaker = numbered_match.group(1).strip()
            message = numbered_match.group(2).strip()
        
        if speaker and message:
            word_count = len(message.split())
            char_count = len(message)
            has_question = '?' in message or message.lower().startswith(('what', 'how', 'why', 'when', 'where', 'who'))
            has_hedge = any(h in message.lower() for h in ["maybe", "perhaps", "i think", "not sure"])
            is_very_short = word_count < 8
            
            turns.append({
                'turn_id': turn_id,
                'speaker': speaker,
                'text': message,
                'timestamp': timestamp,
                'word_count': word_count,
                'char_count': char_count,
                'has_question': has_question,
                'has_hedge': has_hedge,
                'is_very_short': is_very_short
            })
            turn_id += 1
    
    return turns

def extract_speakers(turns: list[dict]) -> list[str]:
    """Extract unique speaker names."""
    speakers = set()
    for turn in turns:
        if turn['speaker']:
            speakers.add(turn['speaker'])
    return sorted(list(speakers))