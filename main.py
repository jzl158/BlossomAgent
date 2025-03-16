import logging
import os
from flask import Flask, jsonify, render_template, request, redirect, url_for
from utils.framework import Framework
from utils.agent_manager import AgentManager
from data.models import init_db
from llm.llm_interface import LLMInterface

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")

# Initialize components
framework = Framework()
agent_manager = AgentManager()
llm_interface = LLMInterface()

@app.route('/')
def index():
    """Root endpoint providing API documentation"""
    logger.info("Root endpoint accessed")
    return render_template('base.html', title='Home')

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

    # Deactivate all agents not in selection
    for agent_id in agent_manager.active_agents.copy():
        if agent_id not in selected_agents:
            asyncio.run(agent_manager.stop_agent(agent_id))

    # Activate newly selected agents
    for agent_id in selected_agents:
        if agent_id not in agent_manager.active_agents:
            asyncio.run(agent_manager.start_agent(agent_id))

    return redirect(url_for('agents'))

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

async def initialize_system():
    """Initialize all system components"""
    try:
        logger.info("Starting system initialization...")
        init_db()
        await framework.initialize()
        await agent_manager.initialize()
        logger.info("System initialization complete")
    except Exception as e:
        logger.error(f"Failed to initialize system: {e}")
        raise

# Initialize the system at startup
import asyncio
try:
    asyncio.run(initialize_system())
    logger.info("System initialization completed")
except Exception as e:
    logger.error(f"System initialization failed: {e}")
    raise

if __name__ == "__main__":
    # Run the Flask development server
    app.run(host="0.0.0.0", port=5000, debug=True)