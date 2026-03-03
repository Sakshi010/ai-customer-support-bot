# 🎧 AI Customer Support Bot

Intelligent customer support system with intent classification, sentiment analysis, and automated response generation.

## 🌟 Features

- **Intent Classification**: Automatically categorizes customer requests
- **Sentiment Analysis**: Detects customer emotions
- **Priority Detection**: Flags urgent issues
- **Conversation Tracking**: Complete ticket history
- **Analytics Dashboard**: Performance metrics
- **Context-Aware Responses**: Remembers conversation

## 🛠️ Technologies

- Python 3.12
- Anthropic Claude API (Sonnet 4)
- SQLite database
- Real-time classification
- JSON-structured data

## 📋 Requirements
```bash
pip install anthropic
```

## 🚀 Quick Start

1. Configure API key:
```python
API_KEY = "your-key-here"
```

2. Run the bot:
```bash
python support_bot.py
```

3. Start a support session!

## 💡 Usage Example
```
Choice: 1 (Start support conversation)
Customer name: Rahul

🤖 Bot: Hello! How can I help you today?

Rahul: My order hasn't arrived and it's been 2 weeks!

🔍 Analyzing your request...
📋 Detected: complaint | high priority
🎫 Ticket #1 created

🤖 Bot: I sincerely apologize for the delay...
```

## 📊 Supported Intents

- **Complaints**: Empathetic, solution-focused
- **Questions**: Clear, informative answers
- **Technical Issues**: Step-by-step troubleshooting
- **Feature Requests**: Professional feedback collection
- **Billing**: Precise financial information
- **Praise**: Appreciative responses

## 📈 Analytics Features

- Total tickets handled
- Resolution rate
- Average response time
- Common issues tracking
- Urgency distribution

## 🎯 Real-World Applications

- E-commerce customer support
- SaaS help desk automation
- Technical support triage
- Service businesses

## 📊 What I Learned

- Intent classification systems
- Sentiment analysis
- Context management in conversations
- Building ticket systems
- Analytics and reporting
- Production-grade error handling

## 👤 Author

Built by [Your Name] as part of advanced AI development training

## 📝 License

Open for learning and educational purposes
```

---

## PART C — Creating Requirements Files (10 mins)

### What is requirements.txt?

**Lists all Python packages your project needs.**

**Without it:**
```
Person: "How do I run this?"
You: "Uh... install anthropic, and PyPDF2, and... what else? 🤔"
```

**With it:**
```
Person: "How do I run this?"
You: "pip install -r requirements.txt"
Person: ✅ Works!
```

---

### Create Requirements Files

**File:** `01-ai-chatbot/requirements.txt`
```
anthropic==0.39.0
```

**File:** `02-document-analyzer/requirements.txt`
```
anthropic==0.39.0
PyPDF2==3.0.1
python-docx==1.1.0
```

**File:** `03-support-bot/requirements.txt`
```
anthropic==0.39.0