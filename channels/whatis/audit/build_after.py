import json
U="https://youtu.be/"
V={"auto":"XaZ0N9LlI3k","cloud":"r1WpIpA4aUE","dl":"vQCEZZe1QbQ","claude":"uTL2rqtoqBY","chatgpt":"JmJeyAKXF4U","bc":"FGsmuGl2b-A","agent":"qS5gbvZkuLw",
   "qc":"Zmd1ypWeRrg","openai":"dQhLhqSHyoA","prompt":"3lcj5Z5Ve9o","mj":"CN3i30v9nZc","ml":"dbTkR1c-MNM","gemini":"fbiNBKmWphw","genai":"6TIh30X5O-8","ai":"6BASGInecME"}
N={"auto":"What Is Automation?","cloud":"What Is Cloud Computing?","dl":"What Is Deep Learning?","claude":"What Is Claude AI?","chatgpt":"What Is ChatGPT?","bc":"What Is Blockchain?","agent":"What Is an AI Agent?",
   "qc":"What Is Quantum Computing?","openai":"What Is OpenAI?","prompt":"What Is Prompt Engineering?","mj":"What Is Midjourney?","ml":"What Is Machine Learning?","gemini":"What Is Google Gemini?","genai":"What Is Generative AI?","ai":"What Is Artificial Intelligence?"}
FOOT="Subscribe to What Is? for clear 3-4 minute answers to the internet's most searched questions."
def watch(keys): return "Watch next\n"+"\n".join(f"{N[k]} {U}{V[k]}" for k in keys)
def desc(lead, chapters, nxt, tags3):
    parts=[lead]
    if chapters: parts.append("Chapters\n"+"\n".join(chapters))
    parts += [watch(nxt), FOOT, " ".join(tags3)]
    return "\n\n".join(parts)
G=["explained simply","for beginners"]
vids={
"auto":dict(title="What Is Automation? How It Works, With Everyday Examples",
 lead="What is automation? It's using technology to do tasks with little or no human involvement: a trigger starts a process, and the system follows set rules to finish it.\n\nThis video covers how triggers and workflows work, the automation you already use every day, why businesses rely on it, and the real downsides: job displacement and over-automation.",
 ch=["0:00 Intro","0:20 What automation is","1:01 How it works: triggers and workflows","1:55 Automation you use every day","2:15 Why it matters for businesses","2:57 Concerns: jobs and over-automation","3:36 Finding the right balance"],
 nxt=["agent","ai","cloud"],tags=["what is automation","automation explained","business automation","workflow automation","how automation works","automation examples","automation vs ai","process automation"]+G,h=["#Automation","#Technology","#WhatIs"]),
"cloud":dict(title="What Is Cloud Computing? Explained in Under 4 Minutes",
 lead="What is cloud computing? It's renting computing (storage, servers, databases and software) over the internet instead of owning the hardware yourself.\n\nThis video covers how data centers make it work, public vs private vs hybrid clouds, SaaS vs IaaS vs PaaS, the cloud services you already use, and the security and downtime risks.",
 ch=["0:00 Intro","0:19 What cloud computing is","0:48 How it works","1:19 Public, private and hybrid clouds","1:38 SaaS, IaaS and PaaS","2:01 The cloud in everyday life","2:22 Why it matters","2:50 Risks and challenges","3:20 Summary"],
 nxt=["auto","ai","bc"],tags=["what is cloud computing","cloud computing explained","cloud computing for beginners","saas iaas paas","public vs private cloud","hybrid cloud","how the cloud works"]+G,h=["#CloudComputing","#Tech","#WhatIs"]),
"dl":dict(title="What Is Deep Learning? Neural Networks Explained Simply",
 lead="What is deep learning? It's a type of machine learning that uses layered neural networks to learn patterns on its own, which is why it excels at images, audio and text.\n\nThis video covers how deep learning differs from regular machine learning, how neural network layers work, how models are trained, where you already use it, and its limits.",
 ch=["0:00 Intro","0:18 What deep learning is","0:39 Deep learning vs machine learning","0:57 How neural networks work","1:38 How models are trained","1:56 Deep learning you already use","2:21 Why it matters","2:57 Challenges and limits","3:28 Summary"],
 nxt=["ml","ai","genai"],tags=["what is deep learning","deep learning explained","neural networks explained","deep learning vs machine learning","how neural networks work","deep learning for beginners","artificial intelligence"]+G,h=["#DeepLearning","#AI","#WhatIs"]),
"claude":dict(title="What Is Claude AI? Anthropic's AI Assistant Explained",
 lead="What is Claude AI? It's an AI assistant made by Anthropic: a large language model built to answer questions, summarize documents, write, and help with research, with an emphasis on safety.\n\nThis video covers who makes Claude, how it works, what sets it apart, how people use it, and its limitations.",
 ch=["0:00 Intro","0:25 Who makes Claude","0:44 Claude as a large language model","1:06 How Claude works","1:28 What sets it apart","1:51 How people use Claude","2:13 Why it matters: AI safety","2:55 Limitations","3:26 Summary"],
 nxt=["chatgpt","openai","agent"],tags=["what is claude ai","claude ai explained","anthropic claude","claude ai","claude vs chatgpt","ai assistant","large language model","ai safety"]+G,h=["#ClaudeAI","#AI","#WhatIs"]),
"chatgpt":dict(title="What Is ChatGPT? How It Works, Explained Simply",
 lead="What is ChatGPT? It's an AI chatbot built on a large language model: instead of looking up answers like a search engine, it predicts a response one word at a time from patterns in its training.\n\nThis video covers how it works, the autocomplete analogy, how people use it, why it matters, and why you should still verify what it says.",
 ch=["0:00 Intro","0:18 What ChatGPT is","0:43 How large language models work","1:25 The autocomplete analogy","1:39 How people use ChatGPT","2:03 Why it matters","2:42 Limitations and risks","3:20 Summary"],
 nxt=["openai","prompt","claude"],tags=["what is chatgpt","chatgpt explained","how chatgpt works","chatgpt for beginners","large language model","openai chatgpt","ai chatbot","generative ai"]+G,h=["#ChatGPT","#AI","#WhatIs"]),
"bc":dict(title="What Is Blockchain? How It Works (Beyond Crypto)",
 lead="What is blockchain? It's a shared digital ledger copied across many computers, where transactions are grouped into blocks and linked in a chain, so past records are extremely hard to change.\n\nThis video covers how blocks and nodes work, why it powers Bitcoin and Ethereum, uses beyond crypto like supply chains and smart contracts, and the real challenges.",
 ch=["0:00 Intro","0:20 What blockchain is","0:52 How it works","1:32 The shared spreadsheet analogy and crypto","1:55 Uses beyond cryptocurrency","2:13 Why it matters","2:44 Challenges","3:21 Summary"],
 nxt=["cloud","auto","ai"],tags=["what is blockchain","blockchain explained","how blockchain works","blockchain for beginners","blockchain technology","smart contracts","distributed ledger","bitcoin blockchain"]+G,h=["#Blockchain","#Tech","#WhatIs"]),
"agent":dict(title="What Is an AI Agent? How AI That Takes Action Works",
 lead="What is an AI agent? It's an AI system that doesn't just answer: it observes, decides and acts on its own to reach a goal, repeating that loop until the job is done.\n\nThis video covers the perception-decision-action loop, real examples, the technologies agents combine, where they're used, and why safeguards and human oversight matter.",
 ch=["0:00 Intro","0:20 What an AI agent is","0:45 How the agent loop works","1:24 Examples","1:46 The technology behind agents","2:17 Where AI agents are used","2:40 Why they matter","3:01 Risks and human oversight","3:23 Ethical questions","3:55 Summary"],
 nxt=["auto","chatgpt","ai"],tags=["what is an ai agent","ai agent explained","ai agents","agentic ai","how ai agents work","ai agent vs chatbot","autonomous ai","ai automation"]+G,h=["#AIAgents","#AI","#WhatIs"]),
}
new={ # no captions yet: safe definition-level descriptions, no chapters
"qc":("What Is Quantum Computing? Explained Simply","What is quantum computing? It's computing that uses qubits, which follow the rules of quantum physics, to tackle certain problems that are extremely hard for ordinary computers.",["ai","ml","cloud"],["what is quantum computing","quantum computing explained","quantum computer","qubits explained","how quantum computers work","quantum computing for beginners"]+G,["#QuantumComputing","#Tech","#WhatIs"]),
"openai":("What Is OpenAI? The Company Behind ChatGPT, Explained","What is OpenAI? It's the AI research company that created ChatGPT, the DALL-E image models and the GPT family of language models.",["chatgpt","claude","genai"],["what is openai","openai explained","openai chatgpt","who owns chatgpt","openai company","gpt models"]+G,["#OpenAI","#AI","#WhatIs"]),
"prompt":("What Is Prompt Engineering? AI Prompts Explained Simply","What is prompt engineering? It's the skill of writing instructions for AI tools like ChatGPT so they give clearer, more accurate and more useful results.",["chatgpt","genai","ai"],["what is prompt engineering","prompt engineering explained","how to write ai prompts","prompt engineering for beginners","chatgpt prompts","ai prompts"]+G,["#PromptEngineering","#AI","#WhatIs"]),
"mj":("What Is Midjourney? The AI Image Generator Explained","What is Midjourney? It's an AI tool that turns text descriptions into images, one of the best-known AI image generators.",["genai","ai","prompt"],["what is midjourney","midjourney explained","ai image generator","midjourney ai","text to image ai","ai art"]+G,["#Midjourney","#AIArt","#WhatIs"]),
"ml":("What Is Machine Learning? Explained Simply","What is machine learning? It's a branch of artificial intelligence where computers learn patterns from data instead of following only hand-written rules.",["dl","ai","genai"],["what is machine learning","machine learning explained","machine learning for beginners","how machine learning works","machine learning vs ai","artificial intelligence"]+G,["#MachineLearning","#AI","#WhatIs"]),
"gemini":("What Is Google Gemini? Google's AI Explained","What is Google Gemini? It's Google's family of AI models and the AI assistant built on them, Google's answer to tools like ChatGPT.",["chatgpt","claude","openai"],["what is google gemini","google gemini explained","gemini ai","google ai","gemini vs chatgpt","ai assistant"]+G,["#GoogleGemini","#AI","#WhatIs"]),
"genai":("What Is Generative AI? Gen AI Explained Simply","What is generative AI? It's AI that creates new content (text, images, audio or code) by learning patterns from huge amounts of existing examples.",["chatgpt","mj","ml"],["what is generative ai","generative ai explained","gen ai","generative ai for beginners","how generative ai works","ai content creation"]+G,["#GenerativeAI","#AI","#WhatIs"]),
"ai":("What Is Artificial Intelligence? AI Explained Simply","What is artificial intelligence? It's technology that lets computers do things that normally take human intelligence, like understanding language, recognizing images and making decisions.",["ml","dl","genai"],["what is artificial intelligence","what is ai","artificial intelligence explained","ai explained","ai for beginners","how ai works"]+G,["#ArtificialIntelligence","#AI","#WhatIs"]),
}
out=[]
for k,d in vids.items():
    out.append({"id":V[k],"snippet":{"title":d["title"],"description":desc(d["lead"],d["ch"],d["nxt"],d["h"]),"tags":d["tags"],"categoryId":"28","defaultLanguage":"en","defaultAudioLanguage":"en-US"}})
for k,(t,lead,nxt,tags,h) in new.items():
    out.append({"id":V[k],"snippet":{"title":t,"description":desc(lead,None,nxt,h),"tags":tags,"categoryId":"28","defaultLanguage":"en","defaultAudioLanguage":"en"}})
for o in out:
    s=o["snippet"]; assert len(s["title"])<=60, s["title"]; assert len(",".join(s["tags"]))<450
json.dump(out,open("2026-12-17-after.json","w"),indent=1)
for o in out: print(o["id"], len(o["snippet"]["title"]), o["snippet"]["title"])
