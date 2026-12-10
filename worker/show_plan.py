"""Curated show progression stays separate from chat interruptions."""
import hashlib,re

def episodes_for(host,product):return (host or {}).get('productDemos',{}).get(product['id'],[])

def curated_segment(host,product,cursor,language='ko'):
 episodes=episodes_for(host,product)
 if not episodes:return None
 index=cursor%len(episodes);cycle=cursor//len(episodes);episode=episodes[index]
 variants=episode.get('variants') or [episode];d=dict(variants[cycle%len(variants)])
 if language!='ko' and language in d.get('speechByLanguage',{}):d['speech']=d['speechByLanguage'][language]
 if not isinstance(d.get('speech'),str)or not 5<len(d['speech'])<=220 or any(t in d['speech']for t in ['<','>']):raise ValueError('Invalid curated speech')
 if any(not isinstance(d.get(k),str)or not d[k].isascii()or '<'in d[k]or '>'in d[k]for k in ['action','scene']):raise ValueError('Invalid curated visual direction')
 d.update(interactionType='answer',showEpisodeId=episode.get('id',str(index)),showEpisodeTitle=episode.get('title',''),showCycle=cycle,showCursor=cursor)
 return d

def continuation_context(host,product,cursor,language='ko'):
 episodes=episodes_for(host,product)
 if not episodes:return None
 next_segment=curated_segment(host,product,cursor,language)
 previous=curated_segment(host,product,cursor-1,language) if cursor else None
 return {'previousEpisode':previous.get('showEpisodeTitle')if previous else None,'nextEpisode':next_segment['showEpisodeTitle'],'nextAction':next_segment['action'],'nextSpeech':next_segment['speech'],'instruction':'Answer the viewer question briefly using verified product facts. End with a short natural bridge toward the next episode. Do not claim an action already happened unless it is in the previous episode. Do not read these instructions aloud.'}

def remember_answer(history,question,answer,limit=8):
 normalized=re.sub(r'\s+',' ',question.strip()).casefold()
 key=hashlib.sha256(normalized.encode()).hexdigest()
 return ([x for x in history if x.get('questionHash')!=key]+[{'questionHash':key,'question':question[:300],'answer':answer[:240]}])[-limit:]

def advance_cursor(cursor,committed_segment):
 return cursor+1 if committed_segment.get('showEpisodeId') is not None else cursor
