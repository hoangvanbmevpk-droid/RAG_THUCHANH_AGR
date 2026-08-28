import pandas as pd
from bs4 import BeautifulSoup
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

def parse_html_to_blocks(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    blocks = []
    
    for tag in soup.find_all(['p', 'table', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        if tag.name == 'table':
            text = "[Bảng biểu] " + " ".join(tag.stripped_strings)
            blocks.append({'type': 'table', 'text': text})
        else:
            text = tag.get_text(separator=" ", strip=True)
            # handle cases where text might be split across multiple tags
            if text:
                blocks.append({'type': 'text', 'text': text})
    return blocks

df = pd.read_csv('content.csv')
sample_html = df['content_html'].iloc[0]
blocks = parse_html_to_blocks(sample_html)

for b in blocks[15:30]:
    print(b['text'])
