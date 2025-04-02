import logging
import os
import asyncio
from flask import Flask, jsonify, render_template, request, redirect, url_for, session, flash
from utils.framework import Framework
from utils.agent_manager import AgentManager
from data.models import db, User, APIKey
from llm.providers import LLMProviderManager, LLMProvider

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")

# Configure the database, relative to the app instance folder
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///app.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
# initialize the app with the extension, flask-sqlalchemy >= 3.0.x
with app.app_context():
    db.init_app(app)
    # Create database directory if it doesn't exist
    os.makedirs(os.path.dirname(app.config["SQLALCHEMY_DATABASE_URI"].replace('sqlite:///', '')), exist_ok=True)
    db.create_all()

# Initialize components
framework = Framework()
agent_manager = AgentManager()
llm_provider = LLMProviderManager()

@app.route('/')
def index():
    """Landing page"""
    logger.info("Landing page accessed")
    return render_template('index.html')

@app.route('/agents', methods=['GET'])
def agents():
    """Agent selection and management interface"""
    logger.info("Agents page accessed")

    # Get all available agents with their status
    available_agents = [
        {
            'id': 'motivation_mapping',
            'name': 'Motivation Mapping Agent',
            'description': 'Analyzes and maps user motivations and patterns',
            'active': 'motivation_mapping' in agent_manager.active_agents
        },
        {
            'id': 'goal_setting',
            'name': 'Goal Setting Agent',
            'description': 'Helps establish and track engagement goals',
            'active': 'goal_setting' in agent_manager.active_agents
        },
        {
            'id': 'behavior_monitoring',
            'name': 'Behavior Monitoring Agent',
            'description': 'Monitors and analyzes user behavior patterns',
            'active': 'behavior_monitoring' in agent_manager.active_agents
        },
        {
            'id': 'social_dynamics',
            'name': 'Social Dynamics Agent',
            'description': 'Analyzes social interactions and group dynamics',
            'active': 'social_dynamics' in agent_manager.active_agents
        },
        {
            'id': 'emotional_anchoring',
            'name': 'Emotional Anchoring Agent',
            'description': 'Manages emotional aspects of engagement',
            'active': 'emotional_anchoring' in agent_manager.active_agents
        },
        {
            'id': 'habit_formation',
            'name': 'Habit Formation Agent',
            'description': 'Helps develop and maintain positive habits',
            'active': 'habit_formation' in agent_manager.active_agents
        },
        {
            'id': 'evolution',
            'name': 'Evolution Agent',
            'description': 'Manages system evolution and adaptation',
            'active': 'evolution' in agent_manager.active_agents
        },
        {
            'id': 'analytics',
            'name': 'Analytics Agent',
            'description': 'Provides detailed analytics and insights',
            'active': 'analytics' in agent_manager.active_agents
        }
    ]

    # Get status of active agents
    active_agents = []
    for agent in available_agents:
        if agent['active']:
            status = agent_manager.agent_metrics.get(agent['id'], {})
            active_agents.append({
                'id': agent['id'],
                'name': agent['name'],
                'status': status.get('status', 'Running'),
                'status_color': 'success' if status.get('status') == 'Running' else 'warning',
                'last_update': status.get('last_update', 'Never')
            })

    return render_template('agents.html', 
                         available_agents=available_agents,
                         active_agents=active_agents)

@app.route('/activate_agents', methods=['POST'])
def activate_agents():
    """Handle agent activation/deactivation"""
    logger.info("Processing agent activation request")

    selected_agents = request.form.getlist('selected_agents')

    # Clear previous chat history when selecting new agents
    session.pop('chat_messages', None)

    # Store selected agents in session
    session['selected_agents'] = selected_agents
    logger.debug(f"Selected agents: {selected_agents}")

    # Deactivate all agents not in selection
    for agent_id in agent_manager.active_agents.copy():
        if agent_id not in selected_agents:
            asyncio.run(agent_manager.stop_agent(agent_id))

    # Activate newly selected agents
    for agent_id in selected_agents:
        if agent_id not in agent_manager.active_agents:
            asyncio.run(agent_manager.start_agent(agent_id))

    # Ensure session is saved
    session.modified = True
    logger.info("Redirecting to chat interface")

    # Redirect to chat interface
    return redirect(url_for('chat'))

@app.route('/chat')
def chat():
    """Chat interface for interacting with selected agents"""
    logger.info("Chat interface accessed")

    # Get selected agents from session
    selected_agents = session.get('selected_agents', [])
    if not selected_agents:
        return redirect(url_for('agents'))

    # Get active agents info
    active_agents = []
    for agent_id in selected_agents:
        agent_info = agent_manager.agent_metrics.get(agent_id, {})
        active_agents.append({
            'id': agent_id,
            'name': agent_info.get('name', agent_id.replace('_', ' ').title()),
        })

    # Initialize chat with welcome messages if not exists
    if 'chat_messages' not in session:
        session['chat_messages'] = []

        # Add initial welcome messages from each agent
        for agent in active_agents:
            initial_prompt = f"""You are the {agent['name']}. Start the conversation by:
            1. Briefly introduce yourself (1-2 sentences)
            2. Explain your specific expertise and how you can help
            3. Ask the user to share their goals or challenges related to your area
            4. Be encouraging and supportive

            Keep your response concise and engaging, focusing on getting the user to share their goals."""

            try:
                response = asyncio.run(llm_provider.generate(
                    prompt=initial_prompt,
                    provider=LLMProvider.OPENAI,
                    context={
                        'agent_id': agent['id'],
                        'agent_role': agent['name']
                    }
                ))

                session['chat_messages'].append({
                    'sender': agent['id'],
                    'content': response
                })
            except Exception as e:
                logger.error(f"Error getting initial response from agent {agent['id']}: {e}")
                session['chat_messages'].append({
                    'sender': agent['id'],
                    'content': f"Hello! I am the {agent['name']}. I'm here to help you achieve your goals through my expertise in {agent['id'].replace('_', ' ')}. Could you please share what you'd like to work on?"
                })

        session.modified = True

    # Get chat history from session
    messages = session.get('chat_messages', [])

    return render_template('chat.html',
                         active_agents=active_agents,
                         messages=messages)

@app.route('/send_message', methods=['POST'])
def send_message():
    """Handle sending messages in chat"""
    message = request.form.get('message')
    if not message:
        return redirect(url_for('chat'))

    # Add user message to history
    session['chat_messages'].append({
        'sender': 'user',
        'content': message
    })

    # Get responses from active agents
    selected_agents = session.get('selected_agents', [])
    for agent_id in selected_agents:
        try:
            agent_name = agent_id.replace('_', ' ').title()

            # Create a contextual prompt based on agent role
            role_context = {
                'motivation_mapping': 'Help users understand and align their motivations with their goals. Focus on uncovering underlying motivations and suggesting practical ways to leverage them.',
                'goal_setting': 'Guide users in setting SMART goals and creating actionable plans. Break down large goals into manageable steps.',
                'behavior_monitoring': 'Analyze behavior patterns and suggest specific, achievable improvements. Focus on building positive habits.',
                'social_dynamics': 'Help users understand and improve their social interactions. Provide strategies for better communication and relationship building.',
                'emotional_anchoring': 'Support users in managing emotions and building emotional resilience. Offer practical coping strategies.',
                'habit_formation': 'Guide users in developing sustainable, positive habits. Focus on small, consistent changes.',
                'evolution': 'Help users adapt and grow through change. Identify opportunities for personal/professional development.',
                'analytics': 'Provide data-driven insights and specific, actionable recommendations based on user patterns and goals.'
            }

            agent_prompt = f"""You are the {agent_name}. Your role is to {role_context.get(agent_id, 'assist the user')}.
            Previous context: {[m['content'] for m in session.get('chat_messages', [])[-5:] if m['sender'] == agent_id]}

            User's message: "{message}"

            Respond with:
            1. Address the user's message directly
            2. Provide specific guidance related to your expertise
            3. Ask follow-up questions if needed
            4. Keep responses concise but helpful (2-3 sentences)
            5. If the user hasn't shared goals, guide them to share relevant goals"""

            # Generate response using OpenAI
            response = asyncio.run(llm_provider.generate(
                prompt=agent_prompt,
                provider=LLMProvider.OPENAI,
                context={
                    'agent_id': agent_id,
                    'agent_role': agent_name,
                    'previous_messages': session.get('chat_messages', [])
                }
            ))

            # Add agent response to history
            session['chat_messages'].append({
                'sender': agent_id,
                'content': response
            })

        except Exception as e:
            logger.error(f"Error getting response from agent {agent_id}: {e}")
            error_message = "I apologize, but I'm having trouble processing your message. Could you please rephrase your question or goal?"
            session['chat_messages'].append({
                'sender': agent_id,
                'content': error_message
            })

    session.modified = True
    return redirect(url_for('chat'))

@app.route('/clear_chat')
def clear_chat():
    """Clear chat history"""
    logger.info("Clearing chat history")
    session.pop('chat_messages', None)
    return redirect(url_for('chat'))

@app.route('/health')
def health_check():
    """Health check endpoint"""
    logger.info("Health check endpoint accessed")
    return jsonify({"status": "healthy"})

@app.route('/stats')
def get_stats():
    """Get system statistics"""
    logger.info("Stats endpoint accessed")
    try:
        stats = framework.get_stats()
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/about')
def about():
    """About page"""
    logger.info("About page accessed")
    return render_template('about.html')

@app.route('/use-cases')
def use_cases():
    """Use cases page"""
    logger.info("Use cases page accessed")
    return render_template('use-cases.html')

@app.route('/use-cases-detailed')
def use_cases_detailed():
    """Detailed use cases page"""
    logger.info("Detailed use cases page accessed")
    return render_template('use-cases-detailed.html')

@app.route('/api-access', methods=['GET', 'POST'])
def api_access():
    """API access page with key generation"""
    logger.info("API access page accessed")

    # Demo user for now - in production this would be a logged-in user
    demo_user = User.query.filter_by(email='demo@example.com').first()
    if not demo_user:
        demo_user = User(email='demo@example.com', name='Demo User')
        db.session.add(demo_user)
        db.session.commit()

    if request.method == 'POST':
        key_name = request.form.get('key_name')
        if not key_name:
            flash('Please provide a name for your API key', 'error')
            return redirect(url_for('api_access'))

        try:
            # Generate new API key
            new_api_key = APIKey(
                key=APIKey.generate_key(),
                name=key_name,
                user=demo_user
            )
            db.session.add(new_api_key)
            db.session.commit()

            # Get existing keys for display
            existing_keys = APIKey.query.filter_by(user_id=demo_user.id).all()

            return render_template('api_access.html',
                                new_key=new_api_key.key,
                                existing_keys=existing_keys)

        except Exception as e:
            logger.error(f"Error generating API key: {e}")
            flash('Failed to generate API key', 'error')
            return redirect(url_for('api_access'))

    # GET request - show existing keys
    existing_keys = APIKey.query.filter_by(user_id=demo_user.id).all()
    return render_template('api_access.html', existing_keys=existing_keys)

@app.route('/deactivate-key/<int:key_id>', methods=['POST'])
def deactivate_key(key_id):
    """Deactivate an API key"""
    logger.info(f"Deactivating API key {key_id}")

    try:
        api_key = APIKey.query.get_or_404(key_id)
        api_key.deactivate()
        flash('API key deactivated successfully', 'success')
    except Exception as e:
        logger.error(f"Error deactivating API key: {e}")
        flash('Failed to deactivate API key', 'error')

    return redirect(url_for('api_access'))


@app.route('/api/v1/generate', methods=['POST'])
def generate_response():
    """Generate response from engagement agents"""
    # Check API key
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({"error": "Missing or invalid API key"}), 401

    api_key = auth_header.split(' ')[1]
    key_record = APIKey.query.filter_by(key=api_key, is_active=True).first()
    if not key_record:
        return jsonify({"error": "Invalid or inactive API key"}), 401

    try:
        # Update last used timestamp
        key_record.update_last_used()

        data = request.get_json()
        if not data or 'agent' not in data or 'prompt' not in data:
            return jsonify({"error": "Missing required fields"}), 400

        # Generate response using the specified agent
        agent_id = data['agent']
        prompt = data['prompt']

        response = asyncio.run(llm_provider.generate(
            prompt=prompt,
            provider=LLMProvider.OPENAI,
            context={
                'agent_id': agent_id,
                'agent_role': agent_id.replace('_', ' ').title()
            }
        ))

        return jsonify({
            "success": True,
            "response": response,
            "agent": agent_id
        })

    except Exception as e:
        logger.error(f"Error generating response: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/analyze', methods=['POST'])
def analyze_engagement():
    """Analyze user engagement patterns"""
    # Check API key
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({"error": "Missing or invalid API key"}), 401

    api_key = auth_header.split(' ')[1]
    key_record = APIKey.query.filter_by(key=api_key, is_active=True).first()
    if not key_record:
        return jsonify({"error": "Invalid or inactive API key"}), 401

    try:
        # Update last used timestamp
        key_record.update_last_used()

        data = request.get_json()
        if not data or 'user_id' not in data or 'timeframe' not in data:
            return jsonify({"error": "Missing required fields"}), 400

        # Mock engagement analysis response
        analysis = {
            "user_id": data['user_id'],
            "timeframe": data['timeframe'],
            "metrics": {
                "participation_rate": 0.85,
                "engagement_score": 92,
                "consistency_index": 0.78,
                "peak_activity_times": ["14:00", "19:00"],
                "preferred_content_types": ["challenges", "discussions"]
            },
            "trends": {
                "weekly_growth": "+15%",
                "most_active_day": "Wednesday",
                "engagement_quality": "High"
            },
            "recommendations": [
                "Increase participation in group challenges",
                "Engage more during peak community hours",
                "Contribute to trending topics"
            ]
        }

        return jsonify({
            "success": True,
            "analysis": analysis
        })

    except Exception as e:
        logger.error(f"Error analyzing engagement: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    # Initialize database
    with app.app_context():
        db.create_all()

    # Run the Flask development server
    app.run(host="0.0.0.0", port=5000, debug=True)