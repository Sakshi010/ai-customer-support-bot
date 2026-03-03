"""
AI Chatbot with Memory
Author: Sakshi
Date: February 2026
Description: Conversational AI with persistent storage
"""

import os

import anthropic
import sqlite3
import json
from datetime import datetime
import os
from dotenv import load_dotenv
# ============================================
# LOAD API KEY FROM ENVIRONMENT
# ============================================
load_dotenv()  # ← ADD THIS - Loads .env file

API_KEY = os.getenv('ANTHROPIC_API_KEY')  # ← CHANGE THIS

# Verify API key exists
if not API_KEY:
    raise ValueError("ANTHROPIC_API_KEY not found in .env file!")

client = anthropic.Anthropic(api_key=API_KEY)
# ============================================
# PART 1: DATABASE SETUP
# ============================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, 'support.db')

def setup_database():
    """Create database and tables for support system"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Support tickets table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            intent TEXT,
            topic TEXT,
            urgency TEXT,
            sentiment TEXT,
            status TEXT DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Conversations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER,
            role TEXT,
            message TEXT,
            intent TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ticket_id) REFERENCES tickets (id)
        )
    ''')
    
    # Analytics table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE,
            total_tickets INTEGER DEFAULT 0,
            resolved_tickets INTEGER DEFAULT 0,
            avg_response_time REAL DEFAULT 0,
            common_intent TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

# ============================================
# PART 2: INTENT CLASSIFICATION
# ============================================

def classify_intent(message):
    """
    Classify customer message into intent categories
    Returns: dict with intent, topic, urgency, sentiment
    """
    
    system_prompt = """You are an intent classification system for customer support.
    
    Analyze the customer message and return JSON:
    {
        "intent": "question" | "complaint" | "feature_request" | "praise" | "technical_issue" | "billing",
        "topic": "shipping" | "product" | "account" | "payment" | "technical" | "general",
        "urgency": "low" | "medium" | "high",
        "sentiment": "positive" | "neutral" | "negative"
    }
    
    Return ONLY JSON."""
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            system=system_prompt,
            messages=[{
                "role": "user",
                "content": f"Classify this customer message:\n\n{message}"
            }]
        )
        
        json_text = response.content[0].text.strip()
        
        # Clean markdown
        if json_text.startswith("```"):
            json_text = "\n".join(json_text.split("\n")[1:-1])
        
        classification = json.loads(json_text)
        return True, classification
    
    except Exception as e:
        # Default classification if AI fails
        return True, {
            "intent": "question",
            "topic": "general",
            "urgency": "medium",
            "sentiment": "neutral"
        }

# ============================================
# PART 3: RESPONSE GENERATION
# ============================================

def generate_response(message, classification, conversation_history):
    """
    Generate appropriate support response based on intent
    """
    
    # Build context-aware system prompt based on classification
    intent = classification.get('intent', 'question')
    sentiment = classification.get('sentiment', 'neutral')
    urgency = classification.get('urgency', 'medium')
    
    system_prompts = {
        "complaint": """You are an empathetic customer support agent handling a complaint.
        - Acknowledge their frustration
        - Apologize sincerely
        - Offer immediate help
        - Be professional but warm""",
        
        "question": """You are a helpful customer support agent answering questions.
        - Be clear and concise
        - Provide specific information
        - Offer additional help if needed""",
        
        "technical_issue": """You are a technical support specialist.
        - Ask clarifying questions
        - Provide step-by-step solutions
        - Be patient and thorough""",
        
        "praise": """You are a customer support agent receiving positive feedback.
        - Thank them sincerely
        - Show appreciation
        - Encourage continued engagement""",
        
        "feature_request": """You are a product support agent handling feature requests.
        - Thank them for the suggestion
        - Explain how feedback is collected
        - Set realistic expectations""",
        
        "billing": """You are a billing support specialist.
        - Be precise about financial matters
        - Offer clear explanations
        - Provide specific next steps"""
    }
    
    system_prompt = system_prompts.get(intent, system_prompts["question"])
    
    # Add urgency context
    if urgency == "high":
        system_prompt += "\n\nIMPORTANT: This is a high-urgency issue. Prioritize immediate action."
    
    # Build conversation context
    context = ""
    if conversation_history:
        context = "Previous conversation:\n"
        for msg in conversation_history[-3:]:  # Last 3 messages
            context += f"{msg['role']}: {msg['message']}\n"
        context += f"\nCustomer (current): {message}"
    else:
        context = f"Customer: {message}"
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=400,
            system=system_prompt,
            messages=[{
                "role": "user",
                "content": context
            }]
        )
        
        return True, response.content[0].text
    
    except Exception as e:
        return False, f"Error generating response: {e}"

# ============================================
# PART 4: DATABASE OPERATIONS
# ============================================

def create_ticket(customer_name, classification):
    """Create a new support ticket"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO tickets (customer_name, intent, topic, urgency, sentiment)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        customer_name,
        classification.get('intent'),
        classification.get('topic'),
        classification.get('urgency'),
        classification.get('sentiment')
    ))
    
    conn.commit()
    ticket_id = cursor.lastrowid
    conn.close()
    
    return ticket_id

def save_conversation(ticket_id, role, message, intent):
    """Save conversation message"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO conversations (ticket_id, role, message, intent)
        VALUES (?, ?, ?, ?)
    ''', (ticket_id, role, message, intent))
    
    conn.commit()
    conn.close()

def get_conversation_history(ticket_id):
    """Get all messages for a ticket"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT role, message, intent, created_at
        FROM conversations
        WHERE ticket_id = ?
        ORDER BY created_at ASC
    ''', (ticket_id,))
    
    messages = cursor.fetchall()
    conn.close()
    
    return [{"role": m[0], "message": m[1], "intent": m[2], "time": m[3]} for m in messages]

def update_ticket_status(ticket_id, status):
    """Update ticket status"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE tickets
        SET status = ?
        WHERE id = ?
    ''', (status, ticket_id))
    
    conn.commit()
    conn.close()

def get_all_tickets():
    """Get all support tickets"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, customer_name, intent, topic, urgency, sentiment, status, created_at
        FROM tickets
        ORDER BY created_at DESC
    ''')
    
    tickets = cursor.fetchall()
    conn.close()
    
    return tickets

def get_ticket_details(ticket_id):
    """Get specific ticket with stats"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get ticket info
    cursor.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,))
    ticket = cursor.fetchone()
    
    # Get message count
    cursor.execute('SELECT COUNT(*) FROM conversations WHERE ticket_id = ?', (ticket_id,))
    message_count = cursor.fetchone()[0]
    
    conn.close()
    
    return ticket, message_count

# ============================================
# PART 5: ANALYTICS
# ============================================

def get_analytics():
    """Get support analytics"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Total tickets
    cursor.execute('SELECT COUNT(*) FROM tickets')
    total_tickets = cursor.fetchone()[0]
    
    # Open tickets
    cursor.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'")
    open_tickets = cursor.fetchone()[0]
    
    # Resolved tickets
    cursor.execute("SELECT COUNT(*) FROM tickets WHERE status = 'resolved'")
    resolved_tickets = cursor.fetchone()[0]
    
    # Most common intent
    cursor.execute('''
        SELECT intent, COUNT(*) as count
        FROM tickets
        GROUP BY intent
        ORDER BY count DESC
        LIMIT 1
    ''')
    common_intent_result = cursor.fetchone()
    common_intent = common_intent_result[0] if common_intent_result else "None"
    
    # Urgent tickets
    cursor.execute("SELECT COUNT(*) FROM tickets WHERE urgency = 'high' AND status = 'open'")
    urgent_tickets = cursor.fetchone()[0]
    
    # Average messages per ticket
    cursor.execute('SELECT AVG(msg_count) FROM (SELECT COUNT(*) as msg_count FROM conversations GROUP BY ticket_id)')
    avg_messages_result = cursor.fetchone()[0]
    avg_messages = round(avg_messages_result, 1) if avg_messages_result else 0
    
    conn.close()
    
    return {
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "resolved_tickets": resolved_tickets,
        "urgent_tickets": urgent_tickets,
        "common_intent": common_intent,
        "avg_messages": avg_messages
    }

# ============================================
# PART 6: MAIN SUPPORT CONVERSATION
# ============================================

def handle_support_conversation(customer_name):
    """Main support conversation flow"""
    
    print(f"\n{'='*60}")
    print(f"💬 SUPPORT SESSION: {customer_name}")
    print(f"{'='*60}")
    
    ticket_id = None
    conversation_history = []
    
    print("\n🤖 Bot: Hello! I'm here to help. What can I assist you with today?")
    
    while True:
        # Get customer message
        message = input(f"\n{customer_name}: ").strip()
        
        if not message:
            print("⚠️  Please type a message")
            continue
        
        # Check for exit commands
        if message.lower() in ['exit', 'quit', 'bye', 'done']:
            if ticket_id:
                update_ticket_status(ticket_id, 'resolved')
                print(f"\n✅ Ticket #{ticket_id} marked as resolved")
            print("👋 Thank you for contacting support. Have a great day!")
            break
        
        # First message - classify and create ticket
        if ticket_id is None:
            print("🔍 Analyzing your request...")
            success, classification = classify_intent(message)
            
            print(f"📋 Detected: {classification.get('intent')} | {classification.get('urgency')} priority")
            
            # Create ticket
            ticket_id = create_ticket(customer_name, classification)
            print(f"🎫 Ticket #{ticket_id} created")
        else:
            # Subsequent messages - reclassify for context
            success, classification = classify_intent(message)
        
        # Save customer message
        save_conversation(ticket_id, "customer", message, classification.get('intent'))
        conversation_history.append({"role": "customer", "message": message})
        
        # Generate response
        print("💭 Generating response...")
        success, bot_response = generate_response(message, classification, conversation_history)
        
        if success:
            print(f"\n🤖 Bot: {bot_response}")
            
            # Save bot response
            save_conversation(ticket_id, "agent", bot_response, "response")
            conversation_history.append({"role": "agent", "message": bot_response})
        else:
            print(f"❌ {bot_response}")

# ============================================
# PART 7: VIEWING SYSTEM
# ============================================

def view_all_tickets():
    """Display all tickets"""
    tickets = get_all_tickets()
    
    if not tickets:
        print("\n📭 No tickets yet")
        return
    
    print(f"\n{'='*80}")
    print(f"SUPPORT TICKETS ({len(tickets)} total)")
    print(f"{'='*80}")
    
    for ticket in tickets:
        ticket_id, customer, intent, topic, urgency, sentiment, status, created = ticket
        
        # Color code by urgency
        urgency_emoji = "🔴" if urgency == "high" else "🟡" if urgency == "medium" else "🟢"
        status_emoji = "✅" if status == "resolved" else "🔵" if status == "open" else "⏸️"
        
        print(f"\n{status_emoji} Ticket #{ticket_id} - {customer}")
        print(f"   Intent: {intent} | Topic: {topic}")
        print(f"   {urgency_emoji} Urgency: {urgency} | Sentiment: {sentiment}")
        print(f"   Status: {status} | Created: {created}")
        print("-"*80)

def view_ticket_conversation(ticket_id):
    """Display full ticket conversation"""
    
    ticket, message_count = get_ticket_details(ticket_id)
    
    if not ticket:
        print("\n❌ Ticket not found")
        return
    
    ticket_id, customer, intent, topic, urgency, sentiment, status, created = ticket
    
    print(f"\n{'='*60}")
    print(f"🎫 TICKET #{ticket_id}: {customer}")
    print(f"{'='*60}")
    print(f"Intent: {intent} | Topic: {topic}")
    print(f"Urgency: {urgency} | Sentiment: {sentiment}")
    print(f"Status: {status}")
    print(f"Created: {created}")
    print(f"Messages: {message_count}")
    print(f"{'='*60}")
    
    # Get conversation
    history = get_conversation_history(ticket_id)
    
    if not history:
        print("\n📭 No messages yet")
        return
    
    print("\n💬 CONVERSATION:")
    print("-"*60)
    
    for msg in history:
        role_emoji = "👤" if msg["role"] == "customer" else "🤖"
        role_label = customer if msg["role"] == "customer" else "Support Bot"
        
        print(f"\n{role_emoji} {role_label}:")
        print(f"   {msg['message']}")
        print(f"   [{msg['time']}]")
    
    print("-"*60)

def show_analytics():
    """Display support analytics dashboard"""
    
    analytics = get_analytics()
    
    print(f"\n{'='*60}")
    print("📊 SUPPORT ANALYTICS DASHBOARD")
    print(f"{'='*60}")
    
    print(f"\n📈 TICKET STATISTICS:")
    print(f"   Total Tickets: {analytics['total_tickets']}")
    print(f"   🔵 Open: {analytics['open_tickets']}")
    print(f"   ✅ Resolved: {analytics['resolved_tickets']}")
    print(f"   🔴 Urgent: {analytics['urgent_tickets']}")
    
    if analytics['total_tickets'] > 0:
        resolution_rate = (analytics['resolved_tickets'] / analytics['total_tickets']) * 100
        print(f"   Resolution Rate: {resolution_rate:.1f}%")
    
    print(f"\n💡 INSIGHTS:")
    print(f"   Most Common Issue: {analytics['common_intent']}")
    print(f"   Avg Messages per Ticket: {analytics['avg_messages']}")
    
    print(f"\n{'='*60}")
# ============================================
# ANALYTICS DATA POPULATION
# ============================================

def save_analytics_snapshot():
    """
    Save current analytics as a snapshot
    Call this daily/hourly to track trends
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get current date
    today = datetime.now().date()
    
    # Calculate stats
    cursor.execute('SELECT COUNT(*) FROM tickets')
    total_tickets = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM tickets WHERE status = 'resolved'")
    resolved_tickets = cursor.fetchone()[0]
    
    # Average response time (simulated - in reality you'd calculate from timestamps)
    # For now, we'll use average messages as a proxy
    cursor.execute('SELECT AVG(msg_count) FROM (SELECT COUNT(*) as msg_count FROM conversations GROUP BY ticket_id)')
    avg_response_result = cursor.fetchone()[0]
    avg_response_time = round(avg_response_result * 2.5, 1) if avg_response_result else 0  # Simulate minutes
    
    # Most common intent
    cursor.execute('''
        SELECT intent, COUNT(*) as count
        FROM tickets
        GROUP BY intent
        ORDER BY count DESC
        LIMIT 1
    ''')
    common_intent_result = cursor.fetchone()
    common_intent = common_intent_result[0] if common_intent_result else "none"
    
    # Check if snapshot for today already exists
    cursor.execute('SELECT id FROM analytics WHERE date = ?', (today,))
    existing = cursor.fetchone()
    
    if existing:
        # Update existing snapshot
        cursor.execute('''
            UPDATE analytics
            SET total_tickets = ?,
                resolved_tickets = ?,
                avg_response_time = ?,
                common_intent = ?
            WHERE date = ?
        ''', (total_tickets, resolved_tickets, avg_response_time, common_intent, today))
        print(f"📊 Updated analytics snapshot for {today}")
    else:
        # Create new snapshot
        cursor.execute('''
            INSERT INTO analytics (date, total_tickets, resolved_tickets, avg_response_time, common_intent)
            VALUES (?, ?, ?, ?, ?)
        ''', (today, total_tickets, resolved_tickets, avg_response_time, common_intent))
        print(f"📊 Created analytics snapshot for {today}")
    
    conn.commit()
    conn.close()

def view_analytics_history():
    """View historical analytics data"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT date, total_tickets, resolved_tickets, avg_response_time, common_intent
        FROM analytics
        ORDER BY date DESC
        LIMIT 30
    ''')
    
    snapshots = cursor.fetchall()
    conn.close()
    
    if not snapshots:
        print("\n📭 No analytics history yet")
        print("💡 Tip: Use 'Save analytics snapshot' to start tracking!")
        return
    
    print(f"\n{'='*70}")
    print("📊 ANALYTICS HISTORY")
    print(f"{'='*70}")
    
    print(f"\n{'Date':<12} {'Tickets':<10} {'Resolved':<10} {'Avg Time':<12} {'Top Issue':<15}")
    print("-"*70)
    
    for snapshot in snapshots:
        date, total, resolved, avg_time, common = snapshot
        resolution_rate = f"{(resolved/total*100):.0f}%" if total > 0 else "0%"
        
        print(f"{date:<12} {total:<10} {resolved:<10} {avg_time:.1f}min{'':<7} {common:<15}")
    
    print("-"*70)
    
    # Calculate trends
    if len(snapshots) >= 2:
        latest = snapshots[0]
        previous = snapshots[1]
        
        ticket_change = latest[1] - previous[1]
        ticket_trend = "📈" if ticket_change > 0 else "📉" if ticket_change < 0 else "➡️"
        
        print(f"\n💡 TRENDS:")
        print(f"   {ticket_trend} Tickets: {ticket_change:+d} since {previous[0]}")
        
        if latest[3] and previous[3]:
            time_change = latest[3] - previous[3]
            time_trend = "⚡" if time_change < 0 else "🐌" if time_change > 0 else "➡️"
            print(f"   {time_trend} Response Time: {time_change:+.1f}min")
# ============================================
# PART 8: MAIN PROGRAM
# ============================================

def main():
    """Main program with menu"""
    print("="*60)
    print("🎧 AI CUSTOMER SUPPORT BOT".center(60))
    print("="*60)
    print("Intelligent support with intent classification")
    print("="*60)
    
    # Setup database
    setup_database()
    
    while True:
        print("\n📋 MENU:")
        print("1. Start support conversation")
        print("2. View all tickets")
        print("3. View ticket details")
        print("4. Show analytics")
        print("5. Save analytics snapshot")  # NEW
        print("6. View analytics history")    # NEW
        print("7. Exit")
        
        choice = input("\nChoice: ").strip()
        
        if choice == "1":
            # Start support session
            customer_name = input("\nEnter customer name: ").strip()
            if not customer_name:
                customer_name = "Customer"
            
            handle_support_conversation(customer_name)
        
        elif choice == "2":
            # View all tickets
            view_all_tickets()
        
        elif choice == "3":
            # View specific ticket
            ticket_id_input = input("\nEnter ticket ID: ").strip()
            
            try:
                ticket_id = int(ticket_id_input)
                view_ticket_conversation(ticket_id)
            except ValueError:
                print("❌ Invalid ticket ID")
        
        elif choice == "4":
            # Show analytics
            show_analytics()
        elif choice == "5":  # NEW
            save_analytics_snapshot()
        
        elif choice == "6":  # NEW
            view_analytics_history()
        
        elif choice == "7":
            print("\n👋 Shutting down support system")
            print("📊 All data saved in support.db")
            break
        
        else:
            print("❌ Invalid choice. Please choose 1-5.")

# ============================================
# RUN THE PROGRAM
# ============================================

if __name__ == "__main__":
    main()