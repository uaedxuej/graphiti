"""
Personal Knowledge Graph Chat UI
A Streamlit-based chat interface for interacting with your personal knowledge graph.
"""

import asyncio
import os
from datetime import datetime, timezone

import streamlit as st
from dotenv import load_dotenv

from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType

# Load environment variables
load_dotenv()


def run_async(coro):
    """Helper function to run async code in Streamlit"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(coro)

# Page configuration
st.set_page_config(
    page_title="Personal Knowledge Graph Chat",
    page_icon="🧠",
    layout="wide",
)

# Custom CSS
st.markdown("""
<style>
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .memory-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .fact-item {
        background-color: #e8eaf6;
        padding: 0.5rem;
        border-radius: 0.3rem;
        margin: 0.3rem 0;
        border-left: 3px solid #3f51b5;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_graphiti():
    """Initialize Graphiti connection (cached)"""
    neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    neo4j_user = os.getenv('NEO4J_USER', 'neo4j')
    neo4j_password = os.getenv('NEO4J_PASSWORD', 'demodemo')

    return Graphiti(neo4j_uri, neo4j_user, neo4j_password)


async def initialize_graph():
    """Initialize the graph database with indices"""
    graphiti = get_graphiti()
    await graphiti.build_indices_and_constraints()
    return True


async def add_memory(content: str, memory_type: str = "text"):
    """Add a new memory to the knowledge graph"""
    graphiti = get_graphiti()

    episode_type = EpisodeType.text if memory_type == "text" else EpisodeType.json

    result = await graphiti.add_episode(
        name=f"Chat Memory {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        episode_body=content,
        source=episode_type,
        source_description="chat interface",
        reference_time=datetime.now(timezone.utc),
    )

    return result


async def search_knowledge(query: str, max_results: int = 5):
    """Search the knowledge graph"""
    graphiti = get_graphiti()
    results = await graphiti.search(query, num_results=max_results)
    return results


def main():
    st.title("🧠 Personal Knowledge Graph Chat")
    st.markdown("*Store memories and chat with your personal knowledge graph*")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Initialize button
        if st.button("🔧 Initialize Database", help="Set up database indices (run once)"):
            with st.spinner("Initializing database..."):
                try:
                    run_async(initialize_graph())
                    st.success("Database initialized successfully!")
                except Exception as e:
                    st.error(f"Error initializing database: {e}")

        st.divider()

        st.header("📊 Settings")
        max_results = st.slider("Max search results", 1, 20, 5)

        st.divider()

        st.header("ℹ️ About")
        st.markdown("""
        This chat interface allows you to:
        - 💾 Store memories in your knowledge graph
        - 🔍 Search and retrieve relevant information
        - 💬 Have contextual conversations

        **How to use:**
        1. Click "Initialize Database" (first time only)
        2. Start chatting to store and retrieve memories
        """)

        st.divider()

        # Connection status
        st.header("🔌 Connection")
        neo4j_uri = os.getenv('NEO4J_URI', 'Not set')
        st.text(f"Neo4j: {neo4j_uri}")
        openai_key = os.getenv('OPENAI_API_KEY', 'Not set')
        st.text(f"OpenAI: {'✓ Configured' if openai_key != 'Not set' else '✗ Not set'}")

    # Main chat interface
    col1, col2 = st.columns([2, 1])

    with col1:
        st.header("💬 Chat")

        # Initialize chat history
        if "messages" not in st.session_state:
            st.session_state.messages = []

        # Display chat history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

                # Display search results if available
                if "results" in message and message["results"]:
                    with st.expander(f"📚 Retrieved {len(message['results'])} facts", expanded=False):
                        for i, result in enumerate(message["results"], 1):
                            st.markdown(f"""
                            <div class="fact-item">
                                <strong>Fact {i}:</strong> {result.fact}<br>
                                <small>UUID: {result.uuid[:8]}...</small>
                            </div>
                            """, unsafe_allow_html=True)

        # Chat input
        if prompt := st.chat_input("Type your message or memory..."):
            # Add user message to chat
            st.session_state.messages.append({"role": "user", "content": prompt})

            with st.chat_message("user"):
                st.markdown(prompt)

            # Process the message
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        # Search for relevant knowledge
                        search_results = run_async(search_knowledge(prompt, max_results))

                        # Store the new memory
                        run_async(add_memory(prompt))

                        # Prepare response
                        if search_results:
                            response = f"I found {len(search_results)} relevant facts:\n\n"
                            for i, result in enumerate(search_results, 1):
                                response += f"{i}. {result.fact}\n"
                            response += f"\n✓ Your message has been stored in the knowledge graph."
                        else:
                            response = "I couldn't find any directly relevant information, but I've stored your message in the knowledge graph for future reference."

                        st.markdown(response)

                        # Display results in expander
                        if search_results:
                            with st.expander(f"📚 Retrieved {len(search_results)} facts", expanded=False):
                                for i, result in enumerate(search_results, 1):
                                    st.markdown(f"""
                                    <div class="fact-item">
                                        <strong>Fact {i}:</strong> {result.fact}<br>
                                        <small>UUID: {result.uuid[:8]}... |
                                        Valid from: {result.valid_at if result.valid_at else 'N/A'}</small>
                                    </div>
                                    """, unsafe_allow_html=True)

                        # Add assistant response to chat
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": response,
                            "results": search_results
                        })

                    except Exception as e:
                        error_msg = f"Error: {str(e)}\n\nPlease make sure:\n1. Docker containers are running\n2. Environment variables are set correctly\n3. Database is initialized"
                        st.error(error_msg)
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": error_msg,
                            "results": []
                        })

    with col2:
        st.header("📝 Quick Actions")

        # Add memory form
        with st.form("add_memory_form"):
            st.subheader("Add Memory Directly")
            memory_content = st.text_area("Memory content", placeholder="Enter a fact, event, or information...")
            submit_memory = st.form_submit_button("💾 Store Memory")

            if submit_memory and memory_content:
                with st.spinner("Storing memory..."):
                    try:
                        run_async(add_memory(memory_content))
                        st.success("Memory stored successfully!")
                    except Exception as e:
                        st.error(f"Error storing memory: {e}")

        st.divider()

        # Search form
        with st.form("search_form"):
            st.subheader("Search Knowledge")
            search_query = st.text_input("Search query", placeholder="What do you want to find?")
            submit_search = st.form_submit_button("🔍 Search")

            if submit_search and search_query:
                with st.spinner("Searching..."):
                    try:
                        results = run_async(search_knowledge(search_query, max_results))

                        if results:
                            st.success(f"Found {len(results)} results")
                            for i, result in enumerate(results, 1):
                                st.markdown(f"""
                                <div class="fact-item">
                                    <strong>{i}.</strong> {result.fact}<br>
                                    <small>{result.uuid[:8]}...</small>
                                </div>
                                """, unsafe_allow_html=True)
                        else:
                            st.info("No results found")
                    except Exception as e:
                        st.error(f"Error searching: {e}")

        st.divider()

        # Clear chat button
        if st.button("🗑️ Clear Chat History"):
            st.session_state.messages = []
            st.rerun()


if __name__ == "__main__":
    main()
