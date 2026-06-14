import re
from django import template

register = template.Library()

@register.filter(name='youtube_embed')
def youtube_embed(url):
    if not url:
        return ""
    
    # Regex to extract YouTube ID from various formats
    # Handles: youtube.com/watch?v=ID, youtu.be/ID, youtube.com/embed/ID, etc.
    regex = r'(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^"&?\/\s]{11})'
    match = re.search(regex, url)
    
    if match:
        video_id = match.group(1)
        # Using youtube-nocookie.com often helps with embedding restrictions
        # Added enablejsapi=1 and rel=0 for better compatibility
        return f"https://www.youtube-nocookie.com/embed/{video_id}?autoplay=1&rel=0&enablejsapi=1"
    
    return url

@register.filter(name='dict_get')
def dict_get(dictionary, key):
    if not isinstance(dictionary, dict):
        return None
    return dictionary.get(key)

@register.filter(name='split')
def split(value, key):
    if not isinstance(value, str):
        return [value]
    return [item.strip() for item in value.split(key) if item.strip()]

